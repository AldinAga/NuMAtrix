"""Run the legacy numbering procedure on an empty Firebird 3 database with invented rows.

The procedure is read from the DDL export at run time; no legacy source is stored here.
Only the tables it reads are created, without triggers. Nothing connects to an existing database.
Requires the Firebird 3 engine and `pip install fdb`.

    python tools/verification/numbering_check.py --main MAIN.sql
"""
import argparse
import re
import sys
import tempfile
from pathlib import Path

import fdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "metadata"))
import ddl_parser  # noqa: E402

PROCEDURE = "P_DODELI_BROJ_DOKUMENTA"
TABLES = ["ZAGLAVLJE", "RM_ZAGLAVLJE", "VRSTA_DOKUMENTA", "OBJEKAT", "PARAMETAR", "OSNOVNI_PODACI"]
CALL = f"SELECT BROJ_DOKUMENTA FROM {PROCEDURE}(?, 1, ?, ?, ?, ?)"


def build(schema: ddl_parser.Schema, path: str) -> fdb.Connection:
    con = fdb.create_database(f"CREATE DATABASE '{path}' USER 'SYSDBA' DEFAULT CHARACTER SET WIN1250")
    for table in TABLES:
        # Only integer columns and the two text marks matter here; the original domains add nothing.
        columns = [name for name, _ in schema.tables[table]]
        body = ", ".join(f'"{c}" ' + ("VARCHAR(50)" if c.startswith("OZNAKA") else "INTEGER") for c in columns)
        con.execute_immediate(f"CREATE TABLE {table} ({body})")
    con.commit()
    source = re.sub(r"^\s*(CREATE\s+OR\s+ALTER|CREATE|ALTER)", "CREATE", schema.procedures[PROCEDURE], flags=re.I)
    con.execute_immediate(source)
    con.commit()
    cur = con.cursor()
    cur.execute("INSERT INTO PARAMETAR (ID, VREDNOST, NUM_VREDNOST) VALUES (285, 0, 0)")
    cur.execute("INSERT INTO OSNOVNI_PODACI (ID, GODINA_RADA) VALUES (1, 2026)")
    cur.execute("INSERT INTO OBJEKAT (ID, BROJ_OBJEKTA, POCETNI_BROJ_DOKUMENTA) VALUES (1, 3, 1)")
    for kind, cash, year in ((1, 0, 0), (2, 0, 1), (3, 1, 0), (4, 0, 0)):
        cur.execute("INSERT INTO VRSTA_DOKUMENTA (ID, NOMENKLATURA_ZA_KES_PLACANJE, POCETAK_BROJ_DOK_JE_GODINA,"
                    " DOZVOLITI_ISTI_BROJ_DOKUMENTA, BR_DOK_NE_FORMIRATI_PO_OBJEKTU) VALUES (?, ?, ?, 0, 0)",
                    (kind, cash, year))
    con.commit()
    return con


def next_number(con, kind, initial=1, firm=0, payment=1, daily=0):
    cur = con.cursor()
    try:
        cur.execute(CALL, (kind, initial, firm, payment, daily))
        return cur.fetchone()[0]
    except fdb.DatabaseError as error:
        return "ERROR " + str(error.args[0]).replace("\n", " ")[:160]


def save(con, kind, number, payment=1, table="RM_ZAGLAVLJE"):
    con.cursor().execute(f"INSERT INTO {table} (ID, VRSTA_DOKUMENTA_ID, OBJEKAT_ID, BROJ_DOKUMENTA, NACIN_PLACANJA_ID)"
                         " VALUES (0, ?, 1, ?, ?)", (kind, number, payment))


def sequence(con, kind, count, **options):
    numbers = []
    for _ in range(count):
        number = next_number(con, kind, **options)
        numbers.append(number)
        if not isinstance(number, int):
            break
        save(con, kind, number, options.get("payment", 1))
    con.commit()
    return numbers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", required=True, type=Path)
    args = parser.parse_args()
    schema = ddl_parser.parse_file(args.main)
    with tempfile.TemporaryDirectory() as tmp:
        path = str(Path(tmp, "empty.fdb"))
        first = build(schema, path)
        print("plain sequence:            ", sequence(first, 1, 3))
        print("after the last is deleted: ", end=" ")
        first.cursor().execute("DELETE FROM RM_ZAGLAVLJE WHERE VRSTA_DOKUMENTA_ID = 1 AND BROJ_DOKUMENTA = 3")
        first.commit()
        print(next_number(first, 1))
        print("year at the start:         ", sequence(first, 2, 6))
        print("cash separately, cash:     ", sequence(first, 3, 2, payment=2))
        print("cash separately, other:    ", sequence(first, 3, 2, payment=1))
        print("daily numbering:           ", next_number(first, 1, daily=1))
        save(first, 4, 7)
        first.commit()
        first.cursor().execute("UPDATE PARAMETAR SET VREDNOST = 1, NUM_VREDNOST = 1000")
        first.commit()
        first.cursor().execute("DELETE FROM RM_ZAGLAVLJE WHERE VRSTA_DOKUMENTA_ID IN (1, 4)")
        first.commit()
        print("285 on, 1000, other:       ", sequence(first, 1, 2, payment=1))
        print("285 on, 1000, cash (empty):", next_number(first, 4, payment=2))
        first.cursor().execute("UPDATE PARAMETAR SET VREDNOST = 0")
        first.cursor().execute("DELETE FROM RM_ZAGLAVLJE")
        first.commit()

        second = fdb.connect(database=path, user="SYSDBA", charset="WIN1250")
        a = next_number(first, 1)
        save(first, 1, a)
        b = next_number(second, 1)
        save(second, 1, b)
        first.commit()
        second.commit()
        cur = first.cursor()
        cur.execute("SELECT BROJ_DOKUMENTA, COUNT(*) FROM RM_ZAGLAVLJE GROUP BY 1")
        print("two open transactions:      A =", a, " B =", b, " stored (number, rows) =", cur.fetchall())
        second.close()
        first.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
