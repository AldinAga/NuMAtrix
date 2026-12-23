"""Compare the inherited CSV catalogue (03-Technical-Analysis) with the DDL exports.

Usage: python verify_catalog.py --main MAIN.sql --suf SUF.sql --csv DIR
Exit code 1 when any structural catalogue disagrees with the DDL.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

from ddl_parser import parse_file
from dependencies import bodies, extract, strip_comments

csv.field_size_limit(2**31 - 1)


def rows(directory: Path, name: str) -> list[dict[str, str]]:
    with (directory / f"{name}.csv").open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def fingerprint(sql: str) -> str:
    """Ignore whitespace, case and non-ASCII (the catalogue used another decoding)."""
    return re.sub(r"\s+", "", re.sub(r"[^\x00-\x7f]", "?", sql)).upper()


def key(name: str) -> str:
    return name.strip('"').upper()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", required=True)
    parser.add_argument("--suf", required=True)
    parser.add_argument("--csv", required=True, type=Path)
    args = parser.parse_args()
    schemas = {"MAIN": parse_file(args.main), "SUF": parse_file(args.suf, "utf-8")}
    failed = False

    def compare(label: str, catalogue, ddl) -> None:
        nonlocal failed
        left, right = set(catalogue), set(ddl)
        failed |= left != right
        print(f"{'OK  ' if left == right else 'DIFF'} {label}: csv={len(left)} ddl={len(right)} "
              f"only_csv={len(left - right)} only_ddl={len(right - left)}")

    compare("columns",
            ((r["database"], key(r["table"]), int(r["ordinal"]), key(r["column"]), fingerprint(r["definition"]))
             for r in rows(args.csv, "kolone")),
            ((db, t, i, c.upper(), fingerprint(d)) for db, s in schemas.items()
             for t, cols in s.tables.items() for i, (c, d) in enumerate(cols, 1)))
    compare("foreign keys",
            ((key(r["table"]), fingerprint(r["columns"]), key(r["target_table"]), fingerprint(r["target_columns"]))
             for r in rows(args.csv, "relacije_FK")),
            ((f.table, f.columns.upper(), f.target, f.target_columns.upper()) for f in schemas["MAIN"].foreign_keys))
    for name, attribute in (("views", "views"), ("procedure", "procedures"), ("triggeri", "triggers")):
        compare(name, ((r["database"], key(r["name"]), fingerprint(r["definition"])) for r in rows(args.csv, name)),
                ((db, n, fingerprint(getattr(body, "sql", body))) for db, s in schemas.items()
                 for n, body in getattr(s, attribute).items()))

    # Dependencies were always heuristic, so differences are reported but never fail the check.
    main_schema = schemas["MAIN"]
    raw = [r for r in rows(args.csv, "zavisnosti") if r["database"] == "MAIN"]
    inherited = {(r["source_type"], key(r["source"]), r["target_type"], key(r["target"])) for r in raw}
    derived = {edge[:4] for edge in extract(main_schema)}
    code = {(kind, name): strip_comments(sql) for kind, name, sql in bodies(main_schema)}
    own_table = {("TRIGGER", n, "TABLE", t.table) for n, t in main_schema.triggers.items()}
    extra = inherited - derived - own_table
    in_comments = {e for e in extra if not re.search(rf"(?<![\w$]){re.escape(e[3])}(?![\w$])", code[e[:2]], re.I)}
    print(f"INFO dependencies: csv_rows={len(raw)} csv_unique={len(inherited)} derived={len(derived)}")
    print(f"INFO   trigger->own table edges only in csv: {len((inherited - derived) & own_table)}")
    print(f"INFO   other edges only in csv: {len(extra)}, of which comment-only: {len(in_comments)}")
    print(f"INFO   missing from csv: {len(derived - inherited)}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
