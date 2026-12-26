"""Opening the two databases: a source with the mark of the invented sample, a target on this computer by name."""
import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "parity"))
from harness.bench import Refused, has_table, open_bench  # noqa: E402

SAMPLE_MARKER = "NXR_INVENTED_SAMPLE"
TARGET_PREFIX = "nxr_bench_"
MASTER_TABLES = ("JEDINICA_MERE", "TARIFA", "NACIN_PLACANJA", "OBJEKAT", "ARTIKAL_GRUPA", "ARTIKAL", "ARTIKAL_BARKOD",
                 "ARTIKAL_TARIFA", "ARTIKAL_PAKOVANJA", "ARTIKAL_DIMENZIJE", "POSLOVNI_PARTNER", "PP_OBJEKAT",
                 "VRSTA_DOKUMENTA")
SET_TABLES = ("CENOVNIK", "CENOVNIK_DNEVNIK", "ZAGLAVLJE", "DNEVNIK")  # RM_ in front in the initial set


def mapping(*dispositions):
    """Rows of the column mapping with one of these dispositions."""
    with open(HERE / "mapping" / "acis-to-nexoris.csv", newline="", encoding="utf-8") as file:
        return [r for r in csv.DictReader(file) if r["disposition"] in dispositions]


class Source:
    """One consistent, read-only view of an invented ACIS database."""

    def __init__(self, path):
        import fdb

        connection = open_bench(path)  # a local file built by the parity tool; never a server
        if not has_table(connection, SAMPLE_MARKER):
            connection.close()
            raise Refused(f"{path} does not hold the invented sample; real data needs the owner's approval")
        connection.rollback()
        view = fdb.TPB()
        view.access_mode, view.isolation_level = fdb.isc_tpb_read, fdb.isc_tpb_concurrency
        connection.begin(tpb=view)
        self.connection = connection
        self.set = self.rows(f"SELECT POSTING_SET FROM {SAMPLE_MARKER}")[0]["POSTING_SET"]

    def name(self, table):
        return "RM_" + table if self.set == "INITIAL" and table in (*SET_TABLES, "TRENUTNO_STANJE") else table

    def rows(self, sql, values=()):
        cursor = self.connection.cursor()
        cursor.execute(sql, values)
        names = [d[0] for d in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def table(self, table, columns="*"):
        return self.rows(f"SELECT {columns} FROM {self.name(table)} ORDER BY ID")

    def close(self):
        self.connection.rollback()
        self.connection.close()


def open_target(port, database):
    """A throwaway PostgreSQL database on this machine, recognised by its name."""
    if not database.startswith(TARGET_PREFIX):
        raise Refused(f"the target database must be named {TARGET_PREFIX}...")
    import psycopg

    # hostaddr as well, because the environment variable PGHOSTADDR would otherwise win over host
    return psycopg.connect(host="127.0.0.1", hostaddr="127.0.0.1", port=port, user="admin", dbname=database)
