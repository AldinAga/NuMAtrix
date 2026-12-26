"""Whole run on real engines: build the samples, load, reconcile, then break the result on purpose.

    NXR_BENCH=/path/bench.fdb NXR_PG_PORT=5490 python -m unittest discover -s prototypes/data-model/tests

NXR_BENCH is made by `parity/parity.py build`; the PostgreSQL server is a throwaway one on 127.0.0.1
with the user `admin`. Without both variables these tests are skipped.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
BENCH, PORT = os.environ.get("NXR_BENCH"), int(os.environ.get("NXR_PG_PORT", 0))
WALK = HERE / "mapping" / "crosswalk.sample.json"

# (what breaks, SQL, the check that has to see it)
SALE = "(SELECT MIN(l.id) FROM document_line l JOIN document d ON d.id = l.document_id WHERE l.direction = 'OUT')"
FAULTS = [
    ("line lost", f"DELETE FROM document_line_discount; DELETE FROM stock_movement WHERE document_line_id = {SALE}; "
                  f"DELETE FROM document_line WHERE id = {SALE}", "R1"),
    ("line lost together with its trace", f"DELETE FROM document_line_discount; DELETE FROM stock_movement WHERE document_line_id = {SALE}; "
     f"DELETE FROM import_map WHERE source_table = 'DNEVNIK' AND source_id = {SALE}; DELETE FROM document_line WHERE id = {SALE}", "R1"),
    ("trace lost", "DELETE FROM import_map WHERE source_table = 'ARTIKAL' AND source_id = 7", "R1"),
    ("invented document", "INSERT INTO document (document_kind_id, site_id, status, origin, display_number, document_date, "
     "currency_code) VALUES (90002, 1, 'DRAFT', 'NATIVE', 'X', '2026-06-01', 'RSD')", "R1"),
    ("quantity changed everywhere", f"UPDATE document_line SET quantity = quantity + 1 WHERE id = {SALE}; UPDATE stock_movement "
     f"SET quantity = quantity - 1 WHERE document_line_id = {SALE}; UPDATE stock_balance b SET quantity = m.q FROM (SELECT "
     "site_id, item_id, SUM(quantity) q FROM stock_movement GROUP BY 1, 2) m WHERE (m.site_id, m.item_id) = (b.site_id, b.item_id)", "R2"),
    ("balance changed alone", "UPDATE stock_balance SET quantity = quantity + 1 WHERE site_id = 1 AND item_id = 5", "R7"),
    ("balance row lost", "DELETE FROM stock_balance WHERE site_id = 1 AND item_id = 5", "R7"),
    ("value changed by a cent", "UPDATE stock_balance SET cost_amount = cost_amount + 0.01 WHERE site_id = 1 AND item_id = 5", "R3"),
    ("two lines exchange a cent of VAT", "UPDATE document_line l SET vat_amount = vat_amount + s.d, net_amount = net_amount - s.d "
     "FROM (SELECT id, CASE WHEN row_number() OVER (ORDER BY id) = 1 THEN 0.01 ELSE -0.01 END d FROM document_line "
     "WHERE document_id = (SELECT MIN(id) FROM document) ORDER BY id LIMIT 2) s WHERE s.id = l.id", "R5"),
    ("gross changed by a cent", f"UPDATE document_line SET gross_amount = gross_amount + 0.01 WHERE id = {SALE}", "R4"),
    ("retail value of a movement", f"UPDATE stock_movement SET retail_amount = retail_amount + 0.01 WHERE document_line_id = {SALE}", "R5"),
    ("line moved to another item", f"UPDATE document_line SET item_id = item_id + 1 WHERE id = {SALE}", "R5"),
    ("partner of a document", "UPDATE document SET partner_id = 4, partner_address_id = NULL WHERE id = (SELECT MIN(id) FROM "
     "document WHERE partner_id = 1)", "R5"),
    ("date one day later", "UPDATE document SET document_date = document_date + 1 WHERE id = (SELECT MIN(id) FROM document)", "R5"),
    ("movement date", f"UPDATE stock_movement SET movement_date = movement_date + 1 WHERE document_line_id = {SALE}", "R7"),
    ("days to pay", "UPDATE document SET due_date = due_date + 1 WHERE id = (SELECT MIN(id) FROM document WHERE due_date IS NOT NULL)", "R5"),
    ("document number", "UPDATE document SET display_number = display_number || '0' WHERE id = (SELECT MIN(id) FROM document)", "R5"),
    ("discount lost", "DELETE FROM document_line_discount WHERE document_line_id = (SELECT MIN(document_line_id) FROM document_line_discount)", "R5"),
    ("link lost", "DELETE FROM document_link WHERE from_document_id = (SELECT MIN(from_document_id) FROM document_link)", "R5"),
    ("ACIS mark changed", "UPDATE import_document_flags SET booked = 9 WHERE document_id = (SELECT MIN(document_id) FROM import_document_flags)", "R5"),
    ("letter in a name", "UPDATE item SET name = replace(name, 'Č', 'C') WHERE id = 3", "R5"),
    ("item code", "UPDATE item SET code = '3' WHERE id = 3", "R5"),
    ("item kind", "UPDATE item SET kind = 'SERVICE' WHERE id = 3", "R5"),
    ("site kind", "UPDATE site SET kind = 'RETAIL' WHERE id = 1", "R5"),
    ("document kind", "UPDATE document_kind SET flow = 'PURCHASE' WHERE id = 90002", "R5"),
    ("tax rate", "UPDATE tax_rate SET percent = 18 WHERE tax_category_id = 1", "R5"),
    ("tax of an item", "UPDATE item_tax SET tax_category_id = 2 WHERE item_id = 1", "R5"),
    ("barcode on another item", "UPDATE item_barcode SET item_id = 4 WHERE item_id = 3", "R5"),
    ("dimension", "UPDATE item_attribute SET attribute_value = '61' WHERE item_id = 1 AND attribute_code = 'WIDTH'", "R5"),
    ("partner VAT mark", "UPDATE partner SET is_vat_registered = NOT is_vat_registered WHERE id = 2", "R5"),
    ("partner price rank", "UPDATE partner_price_list SET tier = 1", "R5"),
    ("price by a cent", "UPDATE price_list_entry SET price_net = price_net + 0.01 WHERE item_id = 8 AND tier = 1", "R6"),
    ("old price taken for the new one", "UPDATE price_list_entry SET valid_from = '2026-06-30' WHERE item_id = 8 "
     "AND valid_from = '2026-01-01'", "R6"),
    ("price currency", "UPDATE price_list_entry SET currency_code = 'EUR' WHERE item_id = 8", "R6"),
    ("reservation lost", "DELETE FROM stock_reservation WHERE item_id = 21", "R2"),
]
# What the schema itself must refuse, on PostgreSQL. The movement rules hold on top of the application.
REFUSED = [
    "UPDATE stock_movement SET quantity = 1",
    "DELETE FROM stock_movement",
    "TRUNCATE stock_movement",
    "INSERT INTO stock_movement (document_id, document_line_id, site_id, item_id, movement_date, kind, quantity, cost_amount, "
    "retail_amount) SELECT l.document_id, l.id, d.site_id + 1, l.item_id, d.document_date, 'QUANTITY', 1, 0, 0 FROM document_line l "
    "JOIN document d ON d.id = l.document_id LEFT JOIN stock_movement m ON m.document_line_id = l.id WHERE m.id IS NULL LIMIT 1",
    "INSERT INTO document (document_kind_id, site_id, status, origin, display_number, document_date, currency_code) "
    "VALUES (90002, 1, 'POSTED', 'NATIVE', 'X', '2026-06-01', 'RSD')",
    "UPDATE document SET counter_site_id = site_id",
    "UPDATE document SET partner_id = 5 WHERE partner_address_id IS NOT NULL",
    "UPDATE document SET exchange_rate = 0",
    "UPDATE item SET code = '00001' WHERE id = 2",
    "DELETE FROM item WHERE id = 1",
]


@unittest.skipUnless(BENCH and PORT, "NXR_BENCH and NXR_PG_PORT are not set")
class Engines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg

        import migrate
        import reconcile
        import sample
        cls.psycopg, cls.migrate, cls.reconcile, cls.sample = psycopg, migrate, reconcile, sample
        cls.folder = tempfile.TemporaryDirectory(prefix="nxr-model-")
        cls.addClassCleanup(cls.folder.cleanup)
        cls.source, cls.refused = {}, {}
        for name, which, defects in (("clean", "final", False), ("initial", "initial", False), ("defects", "final", True)):
            cls.source[name] = str(Path(cls.folder.name, f"{name}.fdb"))
            cls.refused[name] = sample.build(BENCH, cls.source[name], which, defects)
            cls.new_database(name)
            cls.load(name)

    @classmethod
    def new_database(cls, name):
        with cls.psycopg.connect(host="127.0.0.1", port=PORT, user="admin", dbname="postgres", autocommit=True) as admin:
            admin.execute(f"DROP DATABASE IF EXISTS nxr_bench_t_{name}")
            admin.execute(f"CREATE DATABASE nxr_bench_t_{name}")
        cls.addClassCleanup(cls.drop_database, name)

    @classmethod
    def drop_database(cls, name):
        with cls.psycopg.connect(host="127.0.0.1", port=PORT, user="admin", dbname="postgres", autocommit=True) as admin:
            admin.execute(f"DROP DATABASE IF EXISTS nxr_bench_t_{name}")

    @classmethod
    def load(cls, name, source=None):
        return cls.migrate.migrate(cls.source[source or name], f"nxr_bench_t_{name}", PORT, WALK)

    def result(self, name):
        return self.reconcile.reconcile(self.source[name], f"nxr_bench_t_{name}", PORT, WALK)

    def test_clean_sample_has_no_unexplained_difference(self):
        for name in ("clean", "initial"):
            with self.subTest(name):
                got = self.result(name)
                self.assertEqual((got["count"]["LOAD"], got["count"]["ACIS"], got["count"]["HELD"]), (0, 0, 0),
                                 got["findings"][:5])
                self.assertGreater(got["figures"]["fields_compared"], 20_000)
                stock = got["figures"]["stock"]
                self.assertEqual(stock["quantity_equal_in_acis_table"], stock["places"])

    def test_damage_is_held_back_or_reported_and_the_rest_still_agrees(self):
        got = self.result("defects")
        self.assertEqual(got["count"]["LOAD"], 0, [f for f in got["findings"] if f["class"] == "LOAD"][:5])
        self.assertFalse(got["nothing_held_back"])
        seen = {code.split()[1] for code in got["figures"]["issues"]}
        self.assertLessEqual({
            "DOCUMENT_KIND_NOT_IN_CROSSWALK", "DOCUMENT_WITHOUT_DATE", "DOCUMENT_WITHOUT_SITE", "ITEM_NOT_LOADED",
            "ITEM_WITHOUT_UNIT", "LINE_IN_AND_OUT", "PRICE_LIST_FOR_SUBITEMS", "ITEM_CODE_BLANK", "ITEM_CODE_REPEATED",
            "PRICE_REPLACED_SAME_DAY", "PRICE_LIST_NOT_FOR_USE", "ACIS_SKIPS_NULL_COUNTER_SITE", "COST_SIGN_DIFFERS",
            "COUNTER_SITE_UNUSABLE", "DOCUMENT_NUMBER_REPEATED", "NET_PLUS_VAT_IS_NOT_GROSS", "PARTNER_FLAG_UNKNOWN",
            "TEXT_MAY_BE_DAMAGED"}, seen)
        stock = {f["what"]: f["detail"] for f in got["findings"] if f["class"] == "ACIS" and f["check"] == "R2"}
        self.assertIn("2 stock rows", stock["site 2, item 44"])     # the row that was entered twice
        self.assertIn("site 3, item 45", stock)                     # the row changed by hand
        self.assertIn("site 3, item 13", stock)                     # pieces per unit changed after the sales

    def test_acis_itself_refuses_lines_without_item_or_header(self):
        self.assertEqual([r.split(":")[0] for r in self.refused["defects"]],
                         ["ITEM_MISSING", "ITEM_ZERO", "LINE_WITHOUT_HEADER"])

    def test_every_planted_fault_is_noticed(self):
        walk = json.loads(WALK.read_text(encoding="utf-8"))
        source = self.reconcile.Source(self.source["clean"])
        self.addCleanup(source.close)
        with self.reconcile.open_target(PORT, "nxr_bench_t_clean") as target:
            for what, sql, check in FAULTS:
                with self.subTest(what):
                    target.execute("SET LOCAL session_replication_role = replica")  # past triggers and foreign keys
                    changed = target.execute(sql.split(";")[-1] if ";" not in sql else sql)
                    self.assertNotEqual(changed.rowcount, 0, "the fault changed nothing")
                    got = self.reconcile.Reconciliation(source, target, walk).run()
                    self.assertFalse(got["loaded_correctly"])
                    self.assertIn(check, {f["check"] for f in got["findings"] if f["class"] == "LOAD"})
                target.rollback()

    def test_hiding_a_held_row_is_noticed(self):
        walk = json.loads(WALK.read_text(encoding="utf-8"))
        source = self.reconcile.Source(self.source["defects"])
        self.addCleanup(source.close)
        with self.reconcile.open_target(PORT, "nxr_bench_t_defects") as target:
            target.execute("DELETE FROM import_quarantine WHERE source_table = 'ZAGLAVLJE'")
            got = self.reconcile.Reconciliation(source, target, walk).run()
            self.assertIn("R1", {f["check"] for f in got["findings"] if f["class"] == "LOAD"})
            target.rollback()

    def test_schema_refuses_wrong_rows(self):
        with self.reconcile.open_target(PORT, "nxr_bench_t_clean") as target:
            for sql in REFUSED:
                with self.subTest(sql[:70]), self.assertRaises(self.psycopg.IntegrityError):
                    target.execute(sql)
                target.rollback()

    def test_loading_twice_gives_the_same_rows(self):
        self.new_database("again")
        self.load("again", "clean")

        def dump(name):
            command = [Path(os.environ.get("PGBIN", "/opt/pg18/bin"), "pg_dump"), "-h", "127.0.0.1", "-p", str(PORT), "-U", "admin",
                       "--data-only", "--exclude-table=import_run", "--restrict-key=x", f"nxr_bench_t_{name}"]
            text = subprocess.run(list(map(str, command)), capture_output=True, text=True, check=True).stdout
            return [line for line in text.splitlines() if "setval" not in line]  # other tests take numbers

        self.assertEqual(dump("clean"), dump("again"))

    def test_a_failed_load_leaves_nothing_and_a_second_load_is_refused(self):
        self.new_database("broken")
        with mock.patch.object(self.migrate, "BALANCE", "SELECT 1 / 0"), self.assertRaises(self.psycopg.Error):
            self.load("broken", "clean")
        with self.reconcile.open_target(PORT, "nxr_bench_t_broken") as target:
            self.assertEqual(target.execute("SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'public'").fetchone()[0], 0)
        with self.assertRaises(SystemExit):
            self.load("clean")

    def test_a_bench_without_the_sample_marker_is_refused(self):
        from common import Refused, Source
        with self.assertRaises(Refused):
            Source(BENCH)

    def test_the_mapping_lists_every_column_of_the_source_tables(self):
        import csv
        listed = {}
        with open(HERE / "mapping" / "acis-to-nexoris.csv", newline="", encoding="utf-8") as file:
            for r in csv.DictReader(file):
                listed.setdefault(r["source_table"], set()).add(r["source_column"])
        source = self.reconcile.Source(self.source["clean"])
        self.addCleanup(source.close)
        for table, columns in listed.items():
            for name in {table, "RM_" + table} & {r["T"].strip() for r in source.rows(
                    "SELECT RDB$RELATION_NAME AS T FROM RDB$RELATIONS")}:
                real = {r["C"].strip() for r in source.rows(
                    "SELECT RDB$FIELD_NAME AS C FROM RDB$RELATION_FIELDS WHERE RDB$RELATION_NAME = ?", (name,))}
                self.assertEqual(columns, real, name)


if __name__ == "__main__":
    unittest.main()
