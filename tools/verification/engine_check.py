"""Compile the exported DDL in an empty Firebird 3 database and compare it with data/catalog.

The database is created from the DDL text in a temporary directory. Nothing connects to
an existing database. Requires isql (Debian/Ubuntu: firebird3.0-server firebird3.0-utils).

    python tools/verification/engine_check.py --main MAIN.sql [--catalog data/catalog]
"""
import argparse
import csv
import re
import subprocess
import tempfile
from pathlib import Path

MAX_NAME = 31  # Firebird 3.0 identifier limit
TARGET_KINDS = {"0": "TABLE", "5": "PROCEDURE", "14": "GENERATOR"}
# isql cannot parse some multi-line descriptions, and they do not affect the schema.
DESCRIPTION = re.compile(r"COMMENT ON [^']*?\sIS\s+'(?:[^']|'')*';", re.S)
LITERAL_COMMENT_OR_WORD = re.compile(r"'(?:[^']|'')*'|/\*.*?\*/|--[^\n]*|\b\w+\b", re.S)
DEPENDENCY_QUERY = """SET HEADING OFF;
SELECT DISTINCT TRIM(RDB$DEPENDENT_NAME) || '>' || RDB$DEPENDED_ON_TYPE || '>' ||
       TRIM(RDB$DEPENDED_ON_NAME) FROM RDB$DEPENDENCIES
 WHERE RDB$DEPENDENT_TYPE IN (1, 2, 5) AND RDB$DEPENDED_ON_TYPE IN (0, 5, 14)
   AND RDB$DEPENDENT_NAME NOT STARTING WITH 'CHECK_';
"""


def shorten_long_names(sql: str) -> tuple[str, dict[str, str]]:
    """Drop comments and rename identifiers that Firebird 3.0 rejects."""
    renamed: dict[str, str] = {}

    def replace(match: re.Match) -> str:
        token = match[0]
        if token.startswith("'"):
            return token
        if token.startswith(("/*", "--")):
            return " "
        if len(token) <= MAX_NAME:
            return token
        return renamed.setdefault(token.upper(), f"LONG_NAME_{len(renamed)}")

    return LITERAL_COMMENT_OR_WORD.sub(replace, sql), renamed


def isql(isql_path: str, *args: str) -> str:
    done = subprocess.run([isql_path, "-q", "-m", *args], capture_output=True, encoding="latin-1")
    return done.stdout + done.stderr


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", required=True, type=Path)
    parser.add_argument("--catalog", default=Path("data/catalog"), type=Path)
    parser.add_argument("--isql", default="isql-fb")
    args = parser.parse_args()

    # latin-1 keeps every source byte unchanged; the database itself is WIN1250.
    source = args.main.read_bytes().decode("latin-1")
    sql, renamed = shorten_long_names(DESCRIPTION.sub("", source))
    with tempfile.TemporaryDirectory() as tmp:
        database, script, query = (str(Path(tmp, n)) for n in ("empty.fdb", "ddl.sql", "query.sql"))
        sql = re.sub(r"CREATE DATABASE '[^']*'\s+USER '[^']*' PASSWORD '[^']*'",
                     lambda _: f"CREATE DATABASE '{database}'", sql, count=1)
        Path(script).write_text(sql, encoding="latin-1")
        Path(query).write_text(DEPENDENCY_QUERY)
        failures = isql(args.isql, "-i", script).count("Statement failed")
        rows = isql(args.isql, database, "-i", query).split("\n")

    engine = set()
    for row in rows:
        parts = row.strip().split(">")
        if len(parts) == 3 and not parts[2].startswith("RDB$"):
            engine.add((parts[0], TARGET_KINDS[parts[1]], parts[2]))
    with open(args.catalog / "routines.csv", encoding="utf-8") as handle:
        own_table = {row["name"]: row["table"] for row in csv.DictReader(handle)}
    with open(args.catalog / "dependencies.csv", encoding="utf-8") as handle:
        catalog = {(r["source"], r["target_type"], r["target"]) for r in csv.DictReader(handle)}
    # The engine also records a trigger's use of its own row; the catalog leaves that out.
    engine_only = {e for e in engine - catalog if own_table.get(e[0]) != e[2]}

    print(f"renamed identifiers over {MAX_NAME} characters: {len(renamed)}")
    print(f"failed statements: {failures}")
    print(f"dependencies: catalog={len(catalog)} confirmed={len(catalog & engine)} "
          f"catalog_only={len(catalog - engine)} engine_only={len(engine_only)}")
    return 1 if failures or catalog - engine or engine_only else 0


if __name__ == "__main__":
    raise SystemExit(main())
