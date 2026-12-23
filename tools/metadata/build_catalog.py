"""Build the derived catalogue in data/catalog from the MAIN and SUF DDL exports.

Usage: python build_catalog.py --main MAIN.sql --suf SUF.sql --out ../../data/catalog

The output holds names, counts and relations only: no SQL bodies, no comments.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from ddl_parser import Schema, parse_file
from dependencies import Edge, extract, reachable
from modules import MODULES, module_of


def write_csv(path: Path, header: list[str], rows) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def source_modules(schema: Schema, edges: list[Edge]) -> dict[tuple[str, str], str]:
    """Trigger -> module of its table; others -> module most written, else most read."""
    touched: dict[tuple[str, str], dict[str, Counter]] = defaultdict(lambda: {"W": Counter(), "R": Counter()})
    for edge in edges:
        if edge.target_type == "TABLE":
            touched[edge.source_type, edge.source][edge.mode][module_of(edge.target)] += 1
    result = {key: (hits["W"] or hits["R"]).most_common(1)[0][0] for key, hits in touched.items()}
    result |= {("TRIGGER", name): module_of(trigger.table) for name, trigger in schema.triggers.items()}
    return result


def summary(schema: Schema) -> dict:
    kinds = Counter(kind for _, kind, _ in schema.constraints)
    lines = lambda items: sum(sql.count("\n") + 1 for sql in items)
    return {
        "source_bytes": schema.source_bytes, "sha256": schema.sha256,
        "undecodable_bytes": schema.undecodable, "statements": schema.statements,
        "domains": len(schema.domains), "generators": len(schema.generators),
        "generators_above_zero": sum(value > 0 for value in schema.generators.values()),
        "tables": len(schema.tables), "columns": schema.column_count, "views": len(schema.views),
        "procedures": len(schema.procedures), "triggers": len(schema.triggers),
        "inactive_triggers": sum(not t.active for t in schema.triggers.values()),
        "explicit_indices": len(schema.indices), "primary_keys": kinds["PK"], "foreign_keys": kinds["FK"],
        "unique_constraints": kinds["UNIQUE"], "check_constraints": kinds["CHECK"],
        "id_suffixed_columns": sum(c.endswith("_ID") for cols in schema.tables.values() for c, _ in cols),
        "comments": dict(sorted(schema.comments.items())),
        "sql_lines": {"procedures": lines(schema.procedures.values()), "views": lines(schema.views.values()),
                      "triggers": lines(t.sql for t in schema.triggers.values())},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", required=True)
    parser.add_argument("--suf", required=True)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    schema = parse_file(args.main)
    edges = extract(schema)
    info = {"MAIN": summary(schema), "SUF": summary(parse_file(args.suf, "utf-8"))}
    info["MAIN"]["dependency_edges"] = len(edges)
    (args.out / "summary.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")

    used_by, written_by = defaultdict(set), defaultdict(set)
    for edge in edges:
        used_by[edge.target].add((edge.source_type, edge.source))
        if edge.mode == "W":
            written_by[edge.target].add(edge.source)
    fk_in = Counter(fk.target for fk in schema.foreign_keys)
    fk_out = Counter(fk.table for fk in schema.foreign_keys)
    triggers = Counter(t.table for t in schema.triggers.values())
    with_pk = {table for table, kind, _ in schema.constraints if kind == "PK"}

    write_csv(args.out / "tables.csv",
              ["table", "module", "columns", "has_pk", "fk_in", "fk_out", "referencing_objects", "writing_objects",
               "triggers", "generator_value", "has_rm_twin"],
              ([t, module_of(t), len(cols), int(t in with_pk), fk_in[t], fk_out[t], len(used_by[t]),
                len(written_by[t]), triggers[t], schema.generators.get(f"GEN_{t}_ID", ""),
                int(f"RM_{t}" in schema.tables)] for t, cols in sorted(schema.tables.items())))

    routines = [("PROCEDURE", n, "", "", "", sql) for n, sql in schema.procedures.items()]
    routines += [("VIEW", n, "", "", "", sql) for n, sql in schema.views.items()]
    routines += [("TRIGGER", n, t.table, t.event, t.position, t.sql) for n, t in schema.triggers.items()]
    modules = source_modules(schema, edges)
    write_csv(args.out / "routines.csv",
              ["type", "name", "table", "event", "position", "module", "lines", "db_callers", "procedures_reached"],
              ([kind, name, table, event, position, modules.get((kind, name), "UNCLASSIFIED"), sql.count("\n") + 1,
                len(used_by[name]), len(reachable(edges, name))]
               for kind, name, table, event, position, sql in sorted(routines, key=lambda r: r[:2])))

    write_csv(args.out / "dependencies.csv", list(Edge._fields), edges)
    write_csv(args.out / "foreign_keys.csv", ["table", "columns", "target", "target_columns", "rule"],
              sorted((fk.table, fk.columns, fk.target, fk.target_columns, fk.rule) for fk in schema.foreign_keys))

    coupling: Counter = Counter()
    for edge in edges:
        if edge.target_type == "TABLE":
            coupling["CODE", modules[edge.source_type, edge.source], module_of(edge.target)] += 1
    for fk in schema.foreign_keys:
        coupling["FK", module_of(fk.table), module_of(fk.target)] += 1
    write_csv(args.out / "module_coupling.csv", ["kind", "from_module", *MODULES],
              ([kind, source, *(coupling[kind, source, target] for target in MODULES)]
               for kind in ("CODE", "FK") for source in MODULES))


if __name__ == "__main__":
    main()
