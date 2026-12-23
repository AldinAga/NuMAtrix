"""TASK-0002-012, first half: rows per table and the last month in which a row was added."""
from __future__ import annotations

from collections import Counter

import privacy
from engine import QueryError, QueryTimeout, quote
from schema_check import USER_OBJECT

RECENT_DAYS = 365


def state(rows: int, dated: int, recent: int) -> str:
    """Inactive means: every row has a date and none is recent. Without dates nothing is concluded."""
    if rows == 0:
        return "prazna"
    if recent > 0:
        return "u upotrebi"
    return "neaktivna" if dated == rows else "nepoznato"


def coarse(count: int) -> str:
    """A handful of rows in a table such as sick leaves says something about one person."""
    return "1-9" if 0 < count < 10 else str(count)


def run(context) -> str:
    totals = []
    for db, database in context.databases.items():
        tables = [r["T"] for r in context.engine.select(
            database, {"T": "TRIM(R.RDB$RELATION_NAME)"},
            f"FROM RDB$RELATIONS R WHERE {USER_OBJECT.format('R')} AND R.RDB$VIEW_BLR IS NULL ORDER BY 1")
            if r["T"] != context.marker]
        dated_tables = {r["T"] for r in context.engine.select(
            database, {"T": "TRIM(F.RDB$RELATION_NAME)"},
            "FROM RDB$RELATION_FIELDS F WHERE F.RDB$FIELD_NAME = 'DATUM_RADA'")}
        limit = f"DATEADD(-{RECENT_DAYS} DAY TO DATE '{context.reference_date}')"
        result, states = [], Counter()
        for number, table in enumerate(tables, 1):
            if number % 200 == 0:
                print(f"   {db}: {number} od {len(tables)} tabela", flush=True)
            columns = {"N": "COUNT(*)"}
            if table in dated_tables:
                columns.update(D="COUNT(DATUM_RADA)", R=f"COALESCE(SUM(IIF(DATUM_RADA >= {limit}, 1, 0)), 0)",
                               L="EXTRACT(YEAR FROM MAX(DATUM_RADA)) || '-' || "
                                 "LPAD(EXTRACT(MONTH FROM MAX(DATUM_RADA)), 2, '0')")
            try:
                r = context.engine.select(database, columns, f"FROM {quote(table)}", timeout=context.timeout)[0]
            except (QueryError, QueryTimeout) as error:
                context.note(f"{db}.{table}", error)
                result.append([context.public_name("TABELA", table), "", "", "", "nije izmereno"])
                states["nije izmereno"] += 1
                continue
            rows, dated, recent = int(r["N"]), int(r.get("D") or 0), int(r.get("R") or 0)
            label = state(rows, dated, recent)
            states[label] += 1
            result.append([context.public_name("TABELA", table), coarse(rows), coarse(recent) if table in dated_tables else "", r.get("L") or "", label])
        privacy.write_csv(context.out / f"tabele-{db}.csv",
                          ["tabela", "redova", f"dodato u poslednjih {RECENT_DAYS} dana", "poslednji mesec", "stanje"],
                          result)
        totals.append(f"{db}: " + ", ".join(f"{k} {v}" for k, v in sorted(states.items())))
    return "; ".join(totals)
