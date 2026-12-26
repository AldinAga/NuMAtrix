"""List literal parameter, document kind and document type IDs in a Firebird DDL export.

Usage: python tools/metadata/hard_coded_ids.py MAIN.sql [--csv FILE]

Reads procedures, triggers and views without comments. Three groups:
  PARAMETAR  literal IDs in statements that read table PARAMETAR, with the variable that receives the value
  VRSTA      literals compared with, or assigned to, a document kind (VRSTA_DOKUMENTA_ID and its variables)
  TIP        the same for a document type (TIP_DOKUMENTA and its variables)
Zero is left out: the code uses it as "not set".
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from ddl_parser import Schema, parse_file  # noqa: E402
from rm_twins import strip_comments  # noqa: E402

GROUPS = ("PARAMETAR", "VRSTA", "TIP")
NAMES = {"VRSTA": r"VRSTA_DOKUMENTA\.ID|\w*VRST[AE]_?DOKUMENTA(?:_ID)?|\w*VRSTA_VEZANOG_DOKUMENTA(?:_ID)?",
         "TIP": r"TIP_DOKUMENTA\.ID|\w*TIP_?DOKUMENTA\w*"}
PARAMETER = re.compile(r"\bFROM\s+PARAMETAR\b([^;]*)", re.I)
PARAMETER_ID = re.compile(r"(?<![\w$])ID\s*(?:=\s*'?(\d+)|IN\s*\(([\d\s,']+)\))", re.I)
VALUES = r"\s*(?:=|<>|!=|(?:NOT\s+)?IN)\s*(\(\s*'?\d[\d\s,']*\)|'?\d+\b)"
KIND_QUERY = re.compile(r"\bFROM\s+VRSTA_DOKUMENTA\s+WHERE\s+ID\s*=\s*'?(\d+)", re.I)
REVERSED = r"(?<![\w.])(\d+)\s*(?:=|<>)\s*:?(?:\w+\.)?(?:{})\b"

Usage = dict[int, dict[str, set[str]]]


def routines(schema: Schema) -> dict[str, str]:
    bodies = {n: s for n, s in schema.procedures.items()}
    bodies |= {n: t.sql for n, t in schema.triggers.items()}
    bodies |= {n: s for n, s in schema.views.items()}
    return {n: strip_comments(s) for n, s in bodies.items()}


def find(schema: Schema) -> tuple[dict[str, Usage], list[str]]:
    """Return {group: {id: {routine: names}}} and the routines whose parameter ID is not a literal."""
    found: dict[str, Usage] = {g: defaultdict(lambda: defaultdict(set)) for g in GROUPS}
    unresolved = []
    for name, body in routines(schema).items():
        for match in PARAMETER.finditer(body):
            ids = [int(n) for m in PARAMETER_ID.finditer(match[1]) for n in re.findall(r"\d+", m[0])]
            into = re.search(r"\bINTO\s+([^;]*)", match[1], re.I)
            names = {v.upper() for v in re.findall(r"[\w$]+", into[1])} if into else set()
            for number in ids:
                found["PARAMETAR"][number][name] |= names
            if not ids:
                unresolved.append(name)
        for group, pattern in NAMES.items():
            hits = [(m[1], m[2]) for m in re.finditer(rf"\b({pattern})\b{VALUES}", body, re.I)]
            hits += [("", m[1]) for m in re.finditer(REVERSED.format(pattern), body, re.I)]
            if group == "VRSTA":
                hits += [("ID", m[1]) for m in KIND_QUERY.finditer(body)]
            for variable, values in hits:
                for number in map(int, re.findall(r"\d+", values)):
                    if number:
                        found[group][number][name].add(variable.upper())
    return found, unresolved


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source")
    parser.add_argument("--csv", help="write group, ID, routine and variables to this file")
    args = parser.parse_args()
    found, unresolved = find(parse_file(args.source))
    for group in GROUPS:
        ids = found[group]
        print(f"{group}: {len(ids)} different IDs in {len({r for u in ids.values() for r in u})} routines")
        print("  " + ", ".join(map(str, sorted(ids))))
    print(f"parameter read without a literal ID: {', '.join(unresolved) or 'none'}")
    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(["group", "id", "routine", "names"])
            for group in GROUPS:
                for number, users in sorted(found[group].items()):
                    for routine, names in sorted(users.items()):
                        writer.writerow([group, number, routine, " ".join(sorted(names - {""}))])
    return 0


if __name__ == "__main__":
    sys.exit(main())
