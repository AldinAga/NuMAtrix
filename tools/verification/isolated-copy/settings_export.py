"""TASK-0002-011: export the configuration tables without people, texts of unknown content and secrets.

The request is in docs/database/hard-coded-ids.md. Every table is listed here with the text columns
that may leave the machine. A text in any other column is replaced by a fixed word. A column that is
not in the exports (expected/settings_columns.csv) leaves without its name and without any value.
"""
from __future__ import annotations

import re

import privacy
from engine import literal, quote

NAMES = {"NAZIV"}
# Notes and descriptions (NAPOMENA, OPIS...) are free text. No pattern recognises a person in them, so they stay closed.
RULES = {"NAZIV", "FUNKCIJA"}
# Table: text columns that may leave after the check in privacy.scrub.
TABLES: dict[str, set[str]] = {
    "VERZIJA": set(),
    "PARAMETAR": {"NAZIV", "VARIJABLA_U_KODU"},  # KAR_VREDNOST can hold paths, addresses and passwords
    "PARAMETAR_OBJEKAT": set(),
    "VRSTA_DOKUMENTA": {"NAZIV", "NAZIV_ZA_KORISNIKA", "OZNAKA_DOK_ZA_NEGOTOVINSKA_DOK",
                        "OZNAKA_DOK_ZA_GOTOVINSKA_DOK", "MEDJUNARODNA_OZNAKA_DOKUMENTA"},
    "TIP_DOKUMENTA": NAMES,
    "VRSTA_DOKUMENTA_POC_KON": set(),
    "FIN_NALOG_GRUPA": {"NAZIV", "PREFIKS", "SUFIKS", "OZNAKA_STRING"},
    "KONTO": {"OZNAKA", "NAZIV", "STRANA_KNJIZENJA_ZA_POPDV", "STRANA_KNJIZENJA_ZA_EEPP"},
    "KONTO_NAD": {"OZNAKA", "NAZIV", "AOP_BILANS_USPEHA", "AOP_BILANS_STANJA"},
    "KNJIZENJE_DOKUMENTA": RULES,
    "KNJIZENJE_VARIJANTA": RULES,
    "KNJIZENJE_USLOV": RULES,
    "KNJIZENJE_STRANA": NAMES,
    "KNJIZENJE_KONTO_OPISNO": RULES,
    "KNJIZENJE_NACIN_FORM": RULES,
    "KNJIZENJE_POLJE_DNEVNIKA": RULES,
    "KNJIZENJE_POLJE_PROC": RULES,
    "KNJIZENJE_PROC_BAZE": RULES,
    "KNJIZENJE_PROC_POLJE": RULES,
}
# Who changed a row and when is not needed.
DROPPED = {"KORISNIK_ID", "KORISNIK", "DATUM_RADA", "VREME_RADA", "OZNAKA_PRE_IZMENE", "MODIFIKOVAN_ZAPIS"}
# The statutory chart ends at three digits. Longer accounts are the company's own and can name a person.
STATUTORY_ACCOUNT = re.compile(r"\d{1,3}")
PARAMETERS = ("PARAMETAR", "PARAMETAR_OBJEKAT")
NUMERIC = {7, 8, 10, 16, 27}
TEXT = {14, 37}


def columns_of(engine, database, table: str) -> dict[str, int]:
    rows = engine.select(database, {"N": "TRIM(R.RDB$FIELD_NAME)", "T": "F.RDB$FIELD_TYPE"},
                         "FROM RDB$RELATION_FIELDS R JOIN RDB$FIELDS F ON F.RDB$FIELD_NAME = R.RDB$FIELD_SOURCE "
                         f"WHERE R.RDB$RELATION_NAME = {literal(table)} ORDER BY R.RDB$FIELD_POSITION")
    return {r["N"]: int(r["T"]) for r in rows}


def safe_value(table: str, column: str, value: str | None, is_text: bool, row: dict, closed: set[str],
               known: bool = True) -> str:
    """`closed` holds IDs of parameters whose name says that the value is a secret or identifies somebody."""
    if value is None:
        return "NULL"
    if not known:
        return privacy.HIDDEN
    if table in PARAMETERS and column not in ("ID", "PARAMETAR_ID", "OBJEKAT_ID", "NAZIV", "VARIJABLA_U_KODU") \
            and row.get("PARAMETAR_ID" if table == "PARAMETAR_OBJEKAT" else "ID") in closed:
        return privacy.masked(value)
    if not is_text:
        return privacy.scrub(value)
    if column not in TABLES[table]:
        return privacy.masked(value)
    if table.startswith("KONTO") and column == "NAZIV" and not STATUTORY_ACCOUNT.fullmatch(row.get("OZNAKA") or ""):
        return privacy.masked(value)
    return privacy.scrub(value, name_of_setting=table == "PARAMETAR")


def secret_parameters(rows: list[dict]) -> set[str]:
    """IDs of parameters whose name says that the value opens something or identifies somebody."""
    return {r["ID"] for r in rows if privacy.SENSITIVE_WORD.search(" ".join(
        (r.get(c) or "").replace("_", " ") for c in ("NAZIV", "VARIJABLA_U_KODU")))}


def run(context) -> str:
    database = context.databases["MAIN"]
    overview, exported, closed = [], 0, set()
    columns = {(r["table"], r["column"]) for r in privacy.read_csv(context.expected / "settings_columns.csv")}
    for table in TABLES:
        types = {c: t for c, t in columns_of(context.engine, database, table).items()
                 if t in NUMERIC | TEXT and c not in DROPPED}
        if not types:
            overview.append([table, "nema tabele", "", ""])
            continue
        rows = context.engine.select(database, {c: quote(c) for c in types}, f"FROM {quote(table)} ORDER BY 1")
        privacy.write_csv(context.private / "podesavanja" / f"{table}.csv", list(types),
                          [list(r.values()) for r in rows])
        if table == "PARAMETAR":  # Listed before PARAMETAR_OBJEKAT, which refers to it.
            closed = secret_parameters(rows)
        safe = [[safe_value(table, c, r[c], types[c] in TEXT, r, closed, (table, c) in columns) for c in types] for r in rows]
        privacy.write_csv(context.out / "podesavanja" / f"{table}.csv",
                          [c if (table, c) in columns else context.pseudonyms.label("KOL", c) for c in types], safe)
        hidden = sum(value == privacy.HIDDEN for r in safe for value in r)
        overview.append([table, "izvezeno", len(rows), hidden])
        exported += 1

    known = {row["id"] for row in privacy.read_csv(context.expected / "parameter_ids.csv")}
    present = {r["ID"] for r in context.engine.select(database, {"ID": "ID"}, "FROM PARAMETAR")}
    missing = sorted(known - present, key=int)
    privacy.write_csv(context.out / "podesavanja-pregled.csv", ["tabela", "stanje", "redova", "sakrivenih polja"], overview)
    privacy.write_csv(context.out / "podesavanja-nedostaju-parametri.csv", ["id"], [[m] for m in missing])
    return f"{exported} od {len(TABLES)} tabela; parametara iz koda kojih nema u tabeli: {len(missing)}"
