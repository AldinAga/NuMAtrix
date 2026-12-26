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
                 "ARTIKAL_TARIFA", "ARTIKAL_PAKOVANJA", "ARTIKAL_DIMENZIJE", "PP_GRUPA", "POSLOVNI_PARTNER", "PP_OBJEKAT",
                 "VRSTA_DOKUMENTA")
SET_TABLES = ("CENOVNIK", "CENOVNIK_DNEVNIK", "AKCIJA_IZLAZ", "AKCIJA_IZLAZ_DNEVNIK", "ZAGLAVLJE", "DNEVNIK")  # RM_ in front in the initial set
OPENING_TABLES = ("DNEVNIK_PRIV", "FIN_NALOG", "FIN_NALOG_DNEVNIK", "ZAGLAVLJE_VEZA")  # read for the opening state only
LOOKUP_TABLES = ("AKCIJA_USLOV", "VRSTA_AKCIJE")  # read to understand other rows, not loaded themselves
OTHER_NAMES = {("RM_AKCIJA_IZLAZ", "NOSIOC_AKCIJE"): "NOSIOC_AKCIJE_ID"}  # a column that the two sets name differently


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
        connection.close()
        connection = fdb.connect(database=str(Path(path).resolve()), user="SYSDBA", charset="UTF8")
        view = fdb.TPB()
        view.access_mode, view.isolation_level = fdb.isc_tpb_read, fdb.isc_tpb_concurrency
        connection.begin(tpb=view)
        self.connection = connection
        self.charsets = {}
        self.set = self.rows(f"SELECT POSTING_SET FROM {SAMPLE_MARKER}")[0]["POSTING_SET"]

    def name(self, table):
        return "RM_" + table if self.set == "INITIAL" and table in (*SET_TABLES, *OPENING_TABLES, "TRENUTNO_STANJE") else table

    def rows(self, sql, values=()):
        cursor = self.connection.cursor()
        cursor.execute(sql, values)
        names = [d[0] for d in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def texts(self, table):
        """Text columns of a table: name -> (length in bytes, character set)."""
        if table not in self.charsets:
            self.charsets[table] = {r["N"].strip(): (r["L"], r["C"].strip()) for r in self.rows(
                "SELECT R.RDB$FIELD_NAME AS N, F.RDB$FIELD_LENGTH AS L, C.RDB$CHARACTER_SET_NAME AS C FROM RDB$RELATION_FIELDS R "
                "JOIN RDB$FIELDS F ON F.RDB$FIELD_NAME = R.RDB$FIELD_SOURCE JOIN RDB$CHARACTER_SETS C "
                "ON C.RDB$CHARACTER_SET_ID = F.RDB$CHARACTER_SET_ID WHERE R.RDB$RELATION_NAME = ? "
                "AND F.RDB$FIELD_TYPE IN (14, 37)", (self.name(table),))}
        return self.charsets[table]

    def table(self, table, columns):
        """Texts are read as bytes: one byte that its character set does not know would stop the whole query."""
        texts, names = self.texts(table), columns.split(", ")
        shown = [f"CAST({c} AS VARCHAR({texts[c][0]}) CHARACTER SET OCTETS) AS {c}" if c in texts
                 else f"{OTHER_NAMES.get((self.name(table), c), c)} AS {c}" for c in names]
        rows = self.rows(f"SELECT {', '.join(shown)} FROM {self.name(table)} ORDER BY ID")
        code = {c: "utf-8" if texts[c][1] == "UTF8" else "cp1250" for c in names if c in texts}
        return [{c: v.decode(code[c], "replace") if c in code and v is not None else v for c, v in row.items()} for row in rows]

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
