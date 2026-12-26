"""Developer tool: derive expected/objects.csv and settings_columns.csv from the DDL exports.

The files hold names, counts and one-way hashes. They contain no source text. Run it again only
when the exports change:

    python make_expected.py --main MAIN.sql --suf SUF.sql
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / "metadata")]

import ddl_parser  # noqa: E402
import privacy  # noqa: E402
import settings_export  # noqa: E402
from schema_check import column_hash, source_hash, trigger_type  # noqa: E402

HEADER = ["db", "type", "name", "table", "detail", "hash"]


def skip_parentheses(sql: str, pos: int) -> int:
    depth = 0
    while pos < len(sql):
        char = sql[pos]
        if char in "'\"":
            pos = sql.index(char, pos + 1)
        depth += (char == "(") - (char == ")")
        pos += 1
        if depth == 0:
            return pos
    raise ValueError("unbalanced parentheses")


def body(sql: str, head: re.Pattern) -> str:
    """Text after the AS that ends the header, as RDB$...SOURCE stores it."""
    pos = head.match(sql).end()
    while True:
        rest = sql[pos:].lstrip()
        pos = len(sql) - len(rest)
        if rest.startswith("("):
            pos = skip_parentheses(sql, pos)
        elif m := re.match(r"RETURNS\b", rest, re.I):
            pos += m.end()
        elif m := re.match(r"AS\b", rest, re.I):
            return sql[pos + m.end():]
        else:
            raise ValueError("header not understood: " + rest[:60])


def column_type(definition: str, domains) -> str:
    m = re.match(r'"([^"]+)"|([\w$]+)', definition)
    name = m[1] or m[2].upper()
    return name if name in domains else "*"


def objects(db: str, path: Path) -> list[list]:
    schema = ddl_parser.parse_file(path)
    rows = []
    for name, columns in schema.tables.items():
        described = [(c, column_type(d, schema.domains), "NOT NULL" in d.upper()) for c, d in columns]
        rows.append([db, "TABLE", name, "", len(columns), column_hash(described)])
    rows += [[db, "DOMAIN", name, "", "", ""] for name in schema.domains]
    rows += [[db, "GENERATOR", name, "", "", ""] for name in schema.generators]
    rows += [[db, "VIEW", n, "", "", source_hash(body(s, ddl_parser.VIEW_RE))] for n, s in schema.views.items()]
    rows += [[db, "PROCEDURE", n, "", "", source_hash(body(s, ddl_parser.PROC_RE))]
             for n, s in schema.procedures.items()]
    for name, t in schema.triggers.items():
        text = t.sql[ddl_parser.TRIGGER_RE.match(t.sql).end():]
        rows.append([db, "TRIGGER", name, t.table,
                     f"{trigger_type(t.event)}/{t.position}/{int(t.active)}", source_hash(text)])
    rows += [[db, "INDEX", name, table, int(unique), ""] for name, table, unique, _ in schema.indices]
    for table, kind, text in schema.constraints:
        m = re.match(r'CONSTRAINT\s+("[^"]+"|[\w$]+)', text, re.I)
        rows.append([db, kind, ddl_parser.unquote(m[1]) if m else "", table, "", ""])
    return sorted(rows, key=lambda r: [str(c) for c in r])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--main", required=True, type=Path)
    parser.add_argument("--suf", required=True, type=Path)
    args = parser.parse_args()
    rows = objects("MAIN", args.main) + objects("SUF", args.suf)
    privacy.write_csv(HERE / "expected" / "objects.csv", HEADER, rows)
    print(f"{len(rows)} objects")
    tables = ddl_parser.parse_file(args.main).tables
    columns = [[table, column] for table in settings_export.TABLES for column, _ in tables[table]]
    privacy.write_csv(HERE / "expected" / "settings_columns.csv", ["table", "column"], columns)
    print(f"{len(columns)} settings columns")


if __name__ == "__main__":
    main()
