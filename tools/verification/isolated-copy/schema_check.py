"""TASK-0002-010: compare the live RDB$ tables of a copy with the objects known from the exports."""
from __future__ import annotations

import hashlib
import re
from collections import defaultdict

import guard
import privacy

EVENTS = {"INSERT": 1, "UPDATE": 2, "DELETE": 3}
USER_OBJECT = "COALESCE({0}.RDB$SYSTEM_FLAG, 0) = 0"


def digest(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def source_hash(text: str | None) -> str:
    """Hash of the code without white space, without a leading AS and without non-ASCII letters.

    Letters outside ASCII occur in comments and texts, and the export and the engine encode them
    differently. A change that touches only such letters is therefore not detected.
    """
    text = re.sub(r"^\s*AS\b", "", text or "", flags=re.I)
    return digest(re.sub(r"[^\x21-\x7e]", "", text).rstrip(";^"))


def column_hash(columns: list[tuple[str, str, bool]]) -> str:
    """Two hashes: with and without NOT NULL, because a restore without the validity check drops it."""
    return (digest("|".join(f"{name}:{domain}:{int(required)}" for name, domain, required in columns)) + "/" +
            digest("|".join(f"{name}:{domain}" for name, domain, _ in columns)))


def trigger_type(event: str) -> int:
    """RDB$TRIGGER_TYPE for a table trigger, for example BEFORE INSERT OR UPDATE = 17."""
    words = event.upper().split()
    value = 0
    for shift, name in enumerate(w for w in words if w in EVENTS):
        value |= EVENTS[name] << (1 + 2 * shift)
    return value - (0 if words[0] == "AFTER" else 1)


def live_objects(engine, database) -> dict[tuple[str, str], tuple]:
    """(type, name) -> (table, detail, hash)"""
    found: dict[tuple[str, str], tuple] = {}

    def select(columns, source):
        return engine.select(database, columns, source)

    columns = defaultdict(list)
    for r in select({"T": "TRIM(F.RDB$RELATION_NAME)", "C": "TRIM(F.RDB$FIELD_NAME)",
                     "D": "TRIM(F.RDB$FIELD_SOURCE)", "N": "COALESCE(F.RDB$NULL_FLAG, 0)"},
                    "FROM RDB$RELATION_FIELDS F JOIN RDB$RELATIONS R ON R.RDB$RELATION_NAME = F.RDB$RELATION_NAME "
                    f"WHERE {USER_OBJECT.format('R')} AND R.RDB$VIEW_BLR IS NULL "
                    "ORDER BY F.RDB$RELATION_NAME, F.RDB$FIELD_POSITION, F.RDB$FIELD_NAME"):
        domain = "*" if re.fullmatch(r"RDB\$\d+", r["D"]) else r["D"]
        columns[r["T"]].append((r["C"], domain, r["N"] == "1"))
    for table, described in columns.items():
        found["TABLE", table] = ("", str(len(described)), column_hash(described))

    for kind, table, name, extra in (("DOMAIN", "RDB$FIELDS", "RDB$FIELD_NAME", "AND X.RDB$FIELD_NAME NOT SIMILAR TO 'RDB$[0-9]+[ ]*'"),
                                     ("GENERATOR", "RDB$GENERATORS", "RDB$GENERATOR_NAME", ""),
                                     ("EXCEPTION", "RDB$EXCEPTIONS", "RDB$EXCEPTION_NAME", ""),
                                     ("ROLE", "RDB$ROLES", "RDB$ROLE_NAME", ""),
                                     ("PACKAGE", "RDB$PACKAGES", "RDB$PACKAGE_NAME", ""),
                                     ("FUNCTION", "RDB$FUNCTIONS", "RDB$FUNCTION_NAME", "")):
        for r in select({"N": f"TRIM(X.{name})"}, f"FROM {table} X WHERE {USER_OBJECT.format('X')} {extra}"):
            found[kind, r["N"]] = ("", "", "")

    for r in select({"N": "TRIM(R.RDB$RELATION_NAME)", "S": "R.RDB$VIEW_SOURCE"},
                    f"FROM RDB$RELATIONS R WHERE {USER_OBJECT.format('R')} AND R.RDB$VIEW_BLR IS NOT NULL"):
        found["VIEW", r["N"]] = ("", "", source_hash(clean_blob(r["S"])))
    for r in select({"N": "TRIM(P.RDB$PROCEDURE_NAME)", "S": "P.RDB$PROCEDURE_SOURCE"},
                    f"FROM RDB$PROCEDURES P WHERE {USER_OBJECT.format('P')}"):
        found["PROCEDURE", r["N"]] = ("", "", source_hash(clean_blob(r["S"])))
    for r in select({"N": "TRIM(T.RDB$TRIGGER_NAME)", "R": "TRIM(COALESCE(T.RDB$RELATION_NAME, ''))",
                     "D": "T.RDB$TRIGGER_TYPE || '/' || COALESCE(T.RDB$TRIGGER_SEQUENCE, 0) || '/' || "
                          "IIF(COALESCE(T.RDB$TRIGGER_INACTIVE, 0) = 1, 0, 1)",
                     "S": "T.RDB$TRIGGER_SOURCE"},
                    f"FROM RDB$TRIGGERS T WHERE {USER_OBJECT.format('T')}"):
        found["TRIGGER", r["N"]] = (r["R"], r["D"], source_hash(clean_blob(r["S"])))

    kinds = {"PRIMARY KEY": "PK", "FOREIGN KEY": "FK", "UNIQUE": "UNIQUE", "CHECK": "CHECK"}
    for r in select({"N": "TRIM(C.RDB$CONSTRAINT_NAME)", "K": "TRIM(C.RDB$CONSTRAINT_TYPE)",
                     "T": "TRIM(C.RDB$RELATION_NAME)"},
                    "FROM RDB$RELATION_CONSTRAINTS C JOIN RDB$RELATIONS R ON R.RDB$RELATION_NAME = C.RDB$RELATION_NAME "
                    f"WHERE {USER_OBJECT.format('R')} AND C.RDB$CONSTRAINT_TYPE <> 'NOT NULL'"):
        found[kinds[r["K"]], r["N"]] = (r["T"], "", "")
    for r in select({"N": "TRIM(I.RDB$INDEX_NAME)", "T": "TRIM(I.RDB$RELATION_NAME)",
                     "U": "COALESCE(I.RDB$UNIQUE_FLAG, 0)", "A": "COALESCE(I.RDB$INDEX_INACTIVE, 0)"},
                    f"FROM RDB$INDICES I WHERE {USER_OBJECT.format('I')} AND NOT EXISTS "
                    "(SELECT 1 FROM RDB$RELATION_CONSTRAINTS C WHERE C.RDB$INDEX_NAME = I.RDB$INDEX_NAME)"):
        found["INDEX", r["N"]] = (r["T"], r["U"] + (" neaktivan" if r["A"] == "1" else ""), "")
    # The kit's own marker is not part of the legacy schema.
    return {k: v for k, v in found.items() if guard.MARKER_TABLE not in (k[1], v[0])}


def clean_blob(text: str | None) -> str:
    """In list mode isql prints the ID of a blob on the first line and its text below."""
    return re.sub(r"^\s*[0-9a-f]+:[0-9a-f]+[ ]*(\n|$)", "", text or "")


def without_restore_effects(objects: dict, options: list[str]) -> dict:
    """Leave out what a restore without checks or without indexes changes by itself."""
    result = {}
    for key, (table, detail, content) in objects.items():
        if key[0] == "TABLE" and "-n" in options:
            content = content.partition("/")[2]
        if key[0] == "INDEX" and "-i" in options:
            detail = detail.split()[0]
        result[key] = (table, detail, content)
    return result


def compare(expected: list[dict], live: dict[tuple[str, str], tuple],
            options: list[str] = ()) -> tuple[list[list], list[list]]:
    """Return a summary per object type and a list of differences."""
    known, unnamed = {}, defaultdict(int)
    for e in expected:
        if e["name"]:
            known[e["type"], e["name"]] = (e["table"], e["detail"], e["hash"])
        else:
            unnamed[e["type"], e["table"]] += 1
    known, live = without_restore_effects(known, options), without_restore_effects(live, options)
    differences = []
    for key in sorted(known.keys() | live.keys()):
        kind, name = key
        if key not in live:
            differences.append([kind, name, known[key][0], "nema u kopiji"])
        elif key not in known:
            if unnamed.get((kind, live[key][0]), 0) > 0 and re.fullmatch(r"INTEG_\d+", name):
                unnamed[kind, live[key][0]] -= 1
                continue
            differences.append([kind, name, live[key][0], "nema u izvozu"])
        else:
            for index, label in enumerate(("druga tabela", "druga svojstva", "drugi sadržaj")):
                if known[key][index] != live[key][index]:
                    differences.append([kind, name, live[key][0], label])
    for (kind, table), count in sorted(unnamed.items()):
        differences += [[kind, "", table, "nema u kopiji"]] * count
    kinds = sorted({e["type"] for e in expected} | {k for k, _ in live})
    summary = [[k, sum(e["type"] == k for e in expected), sum(kind == k for kind, _ in live),
                sum(d[0] == k for d in differences)] for k in kinds]
    return summary, differences


def run(context) -> str:
    totals = []
    expected = privacy.read_csv(context.expected / "objects.csv")
    for db, database in context.databases.items():
        live = live_objects(context.engine, database)
        summary, differences = compare([e for e in expected if e["db"] == db], live, context.restore_options.get(db, []))
        differences = [[kind, context.public_name(kind, name), context.public_name("TABELA", table), what]
                       for kind, name, table, what in differences]
        privacy.write_csv(context.out / f"sema-{db}-zbir.csv", ["vrsta", "u izvozu", "u kopiji", "razlika"], summary)
        privacy.write_csv(context.out / f"sema-{db}-razlike.csv", ["vrsta", "ime", "tabela", "razlika"], differences)
        privacy.write_csv(context.out / f"sema-{db}-prava.csv", ["ko", "pravo", "objekata"], [
            # Database users can be people, so only the roles of the system keep their name.
            [who if who in ("SYSDBA", "PUBLIC") else context.public_name("KORISNIK", who), p, n]
            for who, p, n in ((r["U"], r["P"], r["N"]) for r in context.engine.select(
                database, {"U": "TRIM(P.RDB$USER)", "P": "TRIM(P.RDB$PRIVILEGE)",
                           "N": "COUNT(DISTINCT P.RDB$RELATION_NAME)"},
                "FROM RDB$USER_PRIVILEGES P JOIN RDB$RELATIONS R ON R.RDB$RELATION_NAME = P.RDB$RELATION_NAME "
                f"WHERE {USER_OBJECT.format('R')} GROUP BY 1, 2 ORDER BY 1, 2"))])
        totals.append(f"{db}: {len(live)} objekata, razlika {len(differences)}")
    return "; ".join(totals)
