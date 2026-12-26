"""Compare initial (RM_X) and final (X) twins in a Firebird DDL export.

Usage: python tools/metadata/rm_twins.py MAIN.sql [--detail NAME]

Five comparisons, all on text without comments:
  tables      columns, types, keys and indices of every X / RM_X pair
  routines    triggers on twin tables, and procedures and views paired by name
  branches    procedures that handle both twins in one body: statements that touch
              RM_ tables against statements that touch the final tables
  halves      the same procedures, split by the conditions on the RM_DOKUMENT flag:
              every statement that runs only for 0 against those that run only for 1,
              so assignments without a table name are compared too
  crossed     code of one twin that uses a table of the other twin, or passes the flag
              of the other twin; the first three remove the marker and cannot see it

Without --detail only names and counts are printed. --detail prints fragments of the
legacy source for local reading; do not commit them (ADR-0007).
"""
from __future__ import annotations

import argparse
import difflib
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ddl_parser import Schema, parse_file  # noqa: E402

TOKEN = re.compile(r"'(?:[^']|'')*'|\"[^\"]*\"|[\w$]+|<>|!=|<=|>=|\|\||\S")
SPLIT = {"THEN", "BEGIN", "ELSE", "END", "DO"}


@dataclass
class Difference:
    kind: str
    final: str
    initial: str
    only_final: list[str] = field(default_factory=list)
    only_initial: list[str] = field(default_factory=list)

    @property
    def equal(self) -> bool:
        return not self.only_final and not self.only_initial


def strip_comments(sql: str) -> str:
    return re.sub(r"('(?:[^']|'')*')|/\*.*?\*/|--[^\n]*", lambda m: m[1] or " ", sql, flags=re.S)


def twin_name(name: str) -> str:
    """Name without the RM marker: RM_A_BI, A_RM_BI and VW_RM_A all lose it."""
    return re.sub(r"(\b|_)RM_", r"\1", name.upper())


def tokens(sql: str) -> list[str]:
    found = TOKEN.findall(strip_comments(sql))
    return [t if t[0] in "'\"" else t.upper() for t in found]


def statements(sql: str) -> list[list[str]]:
    result: list[list[str]] = [[]]
    for token in tokens(sql):
        if token == ";":
            result.append([])
        elif token in SPLIT:
            result += [[token], []]
        else:
            result[-1].append(token)
    return [s for s in result if s]


# Tables of the initial set whose name is not simply RM_ + the final name (checked by columns).
OTHER_NAMES = {
    "RM_DNEVNIK_CASSASCONTO_DET": "DNEVNIK_CASSASCONTO_DETALJI",
    "RM_FIN_NALOG_PLAN_DNEV": "FIN_NALOG_PLAN_DNEVNIK",
    "KNJIGA_PRIHODA_I_RASHODA_RM": "KNJIGA_PRIHODA_I_RASHODA",
    "KNJIGA_TRGOVACKA_RM": "KNJIGA_TRGOVACKA",
    "KONTO_RM_TRENUTNO_STANJE": "KONTO_TRENUTNO_STANJE",
    "RM_ZARADA_OBUSTAVA_OBRAC": "ZARADA_OBUSTAVA_OBRACUN",
    "RM_ZARADA_PRIMANJA_DNEV": "ZARADA_PRIMANJA_DNEVNIK",
}

# The same column under two names; compare_tables still reports the difference.
RENAMED = {"NOSIOC_AKCIJE_ID": "NOSIOC_AKCIJE", "BBROJ_MESECI": "BROJ_MESECI"} | {
    twin_name(initial): final for initial, final in OTHER_NAMES.items()}


def normal(statement: list[str]) -> str:
    """One statement as text: no RM marker and no optional colon before variables."""
    names = (t if t[0] in "'\"" else twin_name(t) for t in statement if t != ":")
    return " ".join(RENAMED.get(name, name) for name in names)


def is_flag_only(final: str, initial: str) -> bool:
    """True for calls that differ in one argument: 0 in the final and 1 in the initial twin."""
    a, b = final.split(), initial.split()
    changed = [(x, y) for x, y in zip(a, b) if x != y]
    return len(a) == len(b) and "EXECUTE PROCEDURE" in final and changed == [("0", "1")]


def drop_expected(final: list[str], initial: list[str]) -> tuple[list[str], list[str]]:
    """Remove differences that every twin must have: own ID generator and the RM flag."""
    generator = re.compile(r"NEW \. ID = GEN_ID \( \S+ , 1 \)")
    left = [s for s in final if not generator.fullmatch(s)]
    right = [s for s in initial if not generator.fullmatch(s)]
    for statement in list(left):
        match = next((s for s in right if s == statement or is_flag_only(statement, s)), None)
        # a statement that is equal on both sides was moved, and stays in the report
        if match is not None and match != statement:
            left.remove(statement)
            right.remove(match)
    return left, right


def code(sql: str) -> list[str]:
    """Normalised statements of a routine, without its header."""
    match = re.search(r"\bPOSITION\s+\d+", sql, re.I) or re.search(r"\b(?:PROCEDURE|VIEW)\s+\S+", sql, re.I)
    return [normal(s) for s in statements(sql[match.end():] if match else sql)]


def _declared(lines: list[str]) -> list[tuple[str, str]]:
    found = [re.search(r"\bDECLARE (?:VARIABLE )?(\S+) (.*)", line) for line in lines]
    return [(m[1], m[2]) for m in found if m]


def unify_locals(final: list[str], initial: list[str]) -> list[str]:
    """Give local variables of the initial twin the names of the final one.

    Only names that exist on one side are paired, in order of declaration, and only when
    both sides have the same list of types; otherwise the text stays as it is.
    """
    left, right = _declared(final), _declared(initial)
    names_left, names_right = {n for n, _ in left}, {n for n, _ in right}
    only_left = [v for v in left if v[0] not in names_right]
    only_right = [v for v in right if v[0] not in names_left]
    if [t for _, t in only_left] != [t for _, t in only_right]:
        return initial
    names = {b: a for (a, _), (b, _) in zip(only_left, only_right)}
    return [" ".join(names.get(word, word) for word in line.split(" ")) for line in initial]


def diff_lines(final: list[str], initial: list[str]) -> tuple[list[str], list[str]]:
    only_final, only_initial = [], []
    matcher = difflib.SequenceMatcher(None, final, initial, autojunk=False)
    for tag, a, b, c, d in matcher.get_opcodes():
        if tag != "equal":
            only_final += final[a:b]
            only_initial += initial[c:d]
    return drop_expected(only_final, only_initial)


def table_pairs(schema: Schema) -> dict[str, str]:
    """Final table to initial table: RM_ + name first, then the pairs with other names."""
    pairs = {t: "RM_" + t for t in schema.tables if "RM_" + t in schema.tables}
    return pairs | {f: i for i, f in OTHER_NAMES.items() if f in schema.tables and i in schema.tables}


def with_domain_default(schema: Schema, column: str) -> str:
    """A column without its own DEFAULT takes the one of its domain; writing the same one is no difference."""
    name = column.split('"')[1] if column.startswith('"') else column.split(" ")[0]
    default = re.search(r"\bDEFAULT\s+('[^']*'|\S+)", schema.domains.get(name, ""), re.I)
    if not default or re.search(r"\bDEFAULT\b", column, re.I):
        return column
    kind, constraint, _ = column.partition(" NOT NULL")
    return f"{kind} DEFAULT {default[1]}{constraint}"


def compare_tables(schema: Schema) -> list[Difference]:
    def shape(table: str) -> set[str]:
        items = {f"column {n} {twin_name(with_domain_default(schema, t))}" for n, t in schema.tables[table]}
        items |= {"key " + twin_name(re.sub(r"^CONSTRAINT\s+\S+\s+", "", body, flags=re.I))
                  for t, _, body in schema.constraints if t == table}
        return items | {f"index {'unique ' if u else ''}{cols.upper()}"
                        for _, t, u, cols in schema.indices if t == table}

    result = []
    for name, other in table_pairs(schema).items():
        final, initial = shape(name), shape(other)
        result.append(Difference("RENAMED" if other in OTHER_NAMES else "TABLE", name, other,
                                 sorted(final - initial), sorted(initial - final)))
    return result


def _pair(final: dict[str, str], initial: dict[str, str]) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    """Pair by name without the marker, then by the most similar body."""
    pairs, left, right = [], dict(final), dict(initial)
    by_name = {twin_name(n): n for n in left}
    for name in list(right):
        if other := by_name.get(twin_name(name)):
            if other in left:
                pairs.append((other, name))
                del left[other], right[name]
    scores = sorted(((difflib.SequenceMatcher(None, code(a), code(b), autojunk=False).ratio(), m, n)
                     for m, a in left.items() for n, b in right.items()), reverse=True)
    for score, m, n in scores:
        if score >= 0.5 and m in left and n in right:
            pairs.append((m, n))
            del left[m], right[n]
    return pairs, sorted(left), sorted(right)


def fold_aliases(words: list[str]) -> list[str]:
    """Replace a table alias with the table, for tables that a view uses only once."""
    used = [(words[i + 1], words[i + 2]) for i in range(len(words) - 2) if words[i] in ("FROM", "JOIN")]
    count = Counter(table for table, _ in used)
    names = {alias: table for table, alias in used
             if count[table] == 1 and re.fullmatch(r"\w+", alias)
             and alias not in ("ON", "LEFT", "RIGHT", "INNER", "JOIN", "WHERE", "GROUP", "ORDER", "UNION")}
    result: list[str] = []
    for word in words:
        if word in names and result and result[-1] == names[word]:
            continue
        result.append(names.get(word, word))
    return result


def compare_routines(schema: Schema) -> tuple[list[Difference], list[tuple[str, str]]]:
    """Return differences of paired routines and the routines without a twin."""
    result, single = [], []

    def add(kind: str, final: dict[str, str], initial: dict[str, str], report_final: bool = True) -> None:
        pairs, left, right = _pair(final, initial)
        split = (lambda sql: fold_aliases(" ".join(code(sql)).split())) if kind == "VIEW" else code
        for m, n in pairs:
            one, two = split(final[m]), split(initial[n])
            result.append(Difference(kind, m, n, *diff_lines(one, unify_locals(one, two))))
        single.extend((kind, n) for n in (left if report_final else []) + right)

    def header(name: str) -> str:
        trigger = schema.triggers[name]
        return f"{'ACTIVE' if trigger.active else 'INACTIVE'} {trigger.event} POSITION {trigger.position}"

    for table, other in table_pairs(schema).items():
        def on(target: str) -> dict[str, str]:
            return {n: t.sql for n, t in schema.triggers.items() if t.table == target}
        start = len(result)
        add("TRIGGER", on(table), on(other))
        for item in result[start:]:
            if header(item.final) != header(item.initial):
                item.only_final.append(header(item.final))
                item.only_initial.append(header(item.initial))
    for kind, group in (("PROCEDURE", schema.procedures), ("VIEW", schema.views)):
        marked = {n: s for n, s in group.items() if twin_name(n) != n}
        plain = {n: s for n, s in group.items() if n in {twin_name(m) for m in marked}}
        add(kind, plain, marked)
    return result, single


def compare_branches(schema: Schema) -> list[Difference]:
    """Compare the statements on RM_X with those on X inside one procedure or trigger."""
    pairs = table_pairs(schema)
    twins, initials = set(pairs), set(pairs.values())
    result = []
    bodies = {n: s for n, s in schema.procedures.items()} | {n: t.sql for n, t in schema.triggers.items()}
    for name, sql in bodies.items():
        final, initial = Counter(), Counter()
        for statement in statements(sql):
            words = set(statement)
            if words & initials:
                initial[normal(statement)] += 1
            elif words & twins and statement[0] != "CREATE":
                final[normal(statement)] += 1
        if final and initial:
            result.append(Difference("BRANCH", name, name, sorted((final - initial).elements()),
                                     sorted((initial - final).elements())))
    return result


def flag_parameter(sql: str) -> tuple[int, str] | None:
    """Position and name of the input parameter that selects the twin."""
    found = tokens(sql)
    if "(" not in found[:4]:
        return None
    start = found.index("(")
    depth, position = 0, 0
    for index in range(start, len(found)):
        token = found[index]
        depth += {"(": 1, ")": -1}.get(token, 0)
        if depth == 0:
            return None
        if depth == 1 and token == ",":
            position += 1
        if depth == 1 and re.fullmatch(r"(?:INP_)?RM_DOKUMENT", token):
            return position, token
    return None


def flag_values(condition: list[str], flag: str, possible: frozenset[int]) -> frozenset[int]:
    """Flag values for which a condition holds; all of them when it tests something else."""
    words = [t for t in condition if t != ":"]
    allowed = {flag, "(", ")", "=", "<>", ",", "AND", "OR", "NOT", "IN"}
    if flag not in words or any(t not in allowed and not t.isdigit() for t in words):
        return possible
    text = re.sub(r"IN \(([\d ,]+)\)", r"in (\1,)", " ".join(words))
    for old, new in ((" = ", " == "), ("<>", "!="), ("AND", "and"), ("OR", "or"), ("NOT", "not")):
        text = text.replace(old, new)
    return frozenset(v for v in possible if eval(text, {"__builtins__": {}}, {flag: v}))  # noqa: S307


def normal_raw(statement: list[str]) -> str:
    return " ".join(t for t in statement if t != ":")


def split_by_flag(sql: str, flag: str, text=normal) -> dict[int, list[str]]:
    """Statements that run only for the final (0) and only for the initial document (1)."""
    found = tokens(sql)
    begin = found.index("BEGIN")
    result: dict[int, list[str]] = {0: [], 1: []}

    def emit(statement: list[str], values: frozenset[int]) -> None:
        if statement and len(values) == 1:
            result[next(iter(values))].append(text(statement))

    def until(at: int, stop: str) -> int:
        depth = 0
        while at < len(found) and (depth or found[at] != stop):
            depth += {"(": 1, "CASE": 1, ")": -1, "END": -1}.get(found[at], 0)
            at += 1
        return at

    def block(at: int, values: frozenset[int]) -> int:
        if at >= len(found):
            return at
        if found[at] == "BEGIN":
            at += 1
            while at < len(found) and found[at] != "END":
                at = block(at, values)
            return at + 1
        if found[at] == "IF":
            end = until(at + 1, "THEN")
            condition = found[at + 1:end]
            yes = flag_values(condition, flag, values)
            tests_flag = flag_values(condition, flag, frozenset({0, 1, -1})) != frozenset({0, 1, -1})
            if not tests_flag:
                emit(found[at:end], values)
            at = block(end + 1, yes)
            if at < len(found) and found[at] == "ELSE":
                if not tests_flag:
                    emit(["ELSE"], values)
                at = block(at + 1, values - yes if tests_flag else values)
            return at
        if found[at] in ("FOR", "WHILE"):
            end = until(at + 1, "DO")
            emit(found[at:end], values)
            return block(end + 1, values)
        end = until(at, ";")
        emit(found[at:end], values)
        return end + 1

    block(begin, frozenset({0, 1}))
    return result


def compare_halves(schema: Schema) -> list[Difference]:
    result = []
    for name, sql in schema.procedures.items():
        if flag := flag_parameter(sql):
            sides = split_by_flag(sql, flag[1])
            if sides[0] and sides[1]:
                result.append(Difference("HALF", name, name, *diff_lines(sides[0], sides[1])))
    return result


def find_crossed(schema: Schema) -> list[Difference]:
    """Statements that use the other twin: only_final from the final side, only_initial from the initial."""
    pairs = table_pairs(schema)
    twins, initials = set(pairs), set(pairs.values())
    flags = {n: f[0] for n, s in schema.procedures.items() if (f := flag_parameter(s))}

    def crossed(statement: list[str], initial: bool) -> bool:
        words = set(statement)
        if statement[0] in ("SELECT", "UPDATE", "INSERT", "DELETE", "FOR"):
            return bool(words & (twins if initial else initials))
        if statement[:2] == ["EXECUTE", "PROCEDURE"] and statement[2] in flags and "(" in statement:
            arguments, depth = [[]], 0
            for token in statement[statement.index("(") + 1:]:
                if token == ")" and depth == 0:
                    break
                depth += {"(": 1, ")": -1}.get(token, 0)
                if token == "," and depth == 0:
                    arguments.append([])
                else:
                    arguments[-1].append(token)
            value = arguments[flags[statement[2]]] if flags[statement[2]] < len(arguments) else []
            return value == (["0"] if initial else ["1"])
        return False

    result = []
    for name, trigger in schema.triggers.items():
        initial = trigger.table in initials
        if initial or trigger.table in twins:
            found = [normal_raw(s) for s in statements(trigger.sql) if crossed(s, initial)]
            result.append(Difference("CROSSED", name, name, [] if initial else found, found if initial else []))
    for name, sql in schema.procedures.items():
        if flag := flag_parameter(sql):
            sides = {side: [raw.split(" ") for raw in lines]
                     for side, lines in split_by_flag(sql, flag[1], normal_raw).items()}
            result.append(Difference("CROSSED", name, name,
                                     [" ".join(s) for s in sides[0] if crossed(s, False)],
                                     [" ".join(s) for s in sides[1] if crossed(s, True)]))
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source")
    parser.add_argument("--detail", help="print the differing fragments of one object, or ALL")
    args = parser.parse_args()
    schema = parse_file(args.source)
    tables, branches = compare_tables(schema), compare_branches(schema)
    routines, single = compare_routines(schema)
    for title, items in (("tables", [t for t in tables if t.kind == "TABLE"]),
                         ("renamed tables", [t for t in tables if t.kind == "RENAMED"]),
                         ("routines", routines), ("branches", branches),
                         ("halves", compare_halves(schema)), ("crossed", find_crossed(schema))):
        print(f"{title}: {len(items)} pairs, {sum(not i.equal for i in items)} differ")
        for item in items:
            if not item.equal:
                print(f"  {item.kind} {item.final} / {item.initial}: "
                      f"-{len(item.only_final)} +{len(item.only_initial)}")
                if args.detail in ("ALL", item.final, item.initial):
                    for sign, lines in (("-", item.only_final), ("+", item.only_initial)):
                        for line in lines:
                            print(f"      {sign} {line}")
    print(f"without a twin: {len(single)}")
    for kind, name in single:
        print(f"  {kind} {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
