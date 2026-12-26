"""Whole run on real engines: build the samples, load, reconcile, then break the result on purpose.

    NXR_BENCH=/path/bench.fdb NXR_PG_PORT=5490 python -m unittest discover -s prototypes/data-model/tests

NXR_BENCH is made by `parity/parity.py build`; the PostgreSQL server is a throwaway one on 127.0.0.1
with the user `admin`. Without both variables these tests are skipped.
"""
import contextlib
import functools
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
DATABASE = f"nxr_bench_t{os.getpid()}_"  # two runs can share a server; each needs its own copy of the bench
BENCH, PORT = os.environ.get("NXR_BENCH"), int(os.environ.get("NXR_PG_PORT", 0))
WALK = HERE / "mapping" / "crosswalk.sample.json"

# (what breaks, SQL, the check that has to see it)
SALE = "(SELECT MIN(l.id) FROM document_line l JOIN document d ON d.id = l.document_id WHERE l.direction = 'OUT')"
PACK = ("source_table = 'ARTIKAL_PAKOVANJA' AND source_id = "  # the first row belongs to item 11
        "(SELECT MIN(source_id) FROM import_map WHERE source_table = 'ARTIKAL_PAKOVANJA')")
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
    ("old prices raised", "UPDATE price_list_entry SET price_net = price_net + 100 WHERE valid_from = '2026-01-01'", "R6"),
    ("old prices lost", "DELETE FROM price_list_entry WHERE valid_from = '2026-01-01' AND price_list_id = 1", "R6"),
    ("prices valid from another day", "UPDATE price_list_entry SET valid_from = valid_from + 60", "R6"),
    ("currency of a partner's list", "UPDATE price_list_entry SET currency_code = 'EUR' WHERE price_list_id = 4", "R6"),
    ("invented tax of an item", "INSERT INTO item_tax VALUES (1, '2026-06-01', 3)", "R5"),
    ("invented tax rate", "INSERT INTO tax_rate VALUES (1, '2026-06-01', 25)", "R5"),
    ("invented barcode", "INSERT INTO item_barcode VALUES ('999', 4, false)", "R5"),
    ("pieces per unit held back for a false reason", f"DELETE FROM item_packaging WHERE item_id = 11; INSERT INTO import_quarantine "
     f"SELECT source_table, source_id, 'PACKAGING_EMPTY' FROM import_map WHERE {PACK}; "
     "INSERT INTO import_issue (severity, code, source_table, source_id, detail) SELECT 'INFO', 'PACKAGING_EMPTY', source_table, "
     f"source_id, 'x' FROM import_map WHERE {PACK}; DELETE FROM import_map WHERE {PACK}", "R1"),
    ("invented pieces per unit", "INSERT INTO item_packaging VALUES (20, 12)", "R5"),
    ("lines in the other order", "UPDATE document_line SET line_no = -line_no; UPDATE document_line l SET line_no = 1 + line_no - "
     "(SELECT MIN(line_no) FROM document_line m WHERE m.document_id = l.document_id)", "R5"),
    ("due date without payment terms", "UPDATE document SET due_date = document_date WHERE due_date IS NULL", "R5"),
    ("document with a new number", "UPDATE document SET series_id = 1, series_number = id", "R5"),
    ("document of a shop's computer", "UPDATE document SET origin_node = 'X', origin_number = id", "R5"),
    ("document marked as new", "UPDATE document SET origin = 'NATIVE', status = 'DRAFT'", "R5"),
    ("kind of a movement", "UPDATE stock_movement SET kind = 'VALUE' WHERE kind = 'RETAIL'", "R5"),
    ("offer lost", "DELETE FROM price_rule_discount WHERE price_rule_id = 3; DELETE FROM price_rule WHERE id = 3", "R6"),
    ("discount of an offer", "UPDATE price_rule_discount SET percent = percent + 1 WHERE price_rule_id = 3", "R6"),
    ("offer for another group", "UPDATE price_rule SET partner_group_id = 1 WHERE id = 3", "R6"),
    ("offer ends a second later", "UPDATE price_rule SET valid_to = valid_to + interval '1 second' WHERE id = 3", "R6"),
    ("invented offer", "INSERT INTO price_rule (id, site_id, audience, scope, decided_on, valid_from, valid_to, currency_code, price_net) VALUES "
     "(999, 1, 'EVERYONE', 'ALL_ITEMS', '2026-01-01', '2026-01-01', '2027-01-01', 'RSD', 1)", "R6"),
    ("partner's group lost", "UPDATE partner SET partner_group_id = NULL", "R5"),
    ("messages lost", "DELETE FROM import_issue", "R8"),
    ("everything held back without a word", "INSERT INTO import_quarantine SELECT source_table, source_id, 'X' FROM import_map WHERE "
     "source_table IN ('ZAGLAVLJE', 'DNEVNIK'); DELETE FROM import_map WHERE source_table IN ('ZAGLAVLJE', 'DNEVNIK'); "
     "DELETE FROM stock_balance; DELETE FROM stock_movement; DELETE FROM stock_reservation; DELETE FROM document_line_discount; "
     "DELETE FROM document_link; DELETE FROM import_document_flags; DELETE FROM document_line; DELETE FROM document", "R1"),
]
# Columns that hold nothing about ACIS, so a change in them is not a difference.
NOT_COMPARED = {"import_run.id", "import_run.started_at", "import_issue.id", "import_issue.detail", "stock_movement.id",
                "stock_reservation.id"}
# The schema accepts these only together with another column; FAULTS changes them.
NOT_ALONE = {"document.series_id", "document.series_number", "document.origin_node", "document.origin_number", "document.origin",
             "stock_movement.kind", "price_rule.audience", "price_rule.scope", "price_rule.valid_to"}
# What PostgreSQL must refuse. CLOSED: posted documents and stock. WRONG: rows that contradict each other.
SERIES = "INSERT INTO document_series (id, site_id, document_kind_id, series_year) VALUES (1, 2, 90002, 2026); "
CLOSED = [
    "UPDATE stock_movement SET quantity = 1", "DELETE FROM stock_movement", "TRUNCATE stock_movement",
    "UPDATE stock_reservation SET quantity = 1", "DELETE FROM stock_reservation",
    "UPDATE document SET status = 'DRAFT'", "UPDATE document SET document_date = document_date + 1", "DELETE FROM document",
    "UPDATE document_line SET net_amount = 2 * net_amount", "DELETE FROM document_line_discount",
    "INSERT INTO document_line_discount SELECT MIN(id), 9, 1, 1 FROM document_line",
    "UPDATE document_line SET document_id = document_id + 1", "TRUNCATE document CASCADE",
    "INSERT INTO stock_movement (document_id, document_line_id, site_id, item_id, movement_date, kind, quantity, cost_amount, "
    "retail_amount) SELECT l.document_id, l.id, d.site_id, l.item_id, d.document_date, 'QUANTITY', 1, 0, 0 FROM document_line l "
    "JOIN document d ON d.id = l.document_id LEFT JOIN stock_movement m ON m.document_line_id = l.id WHERE m.id IS NULL LIMIT 1",
]
WRONG = [
    "INSERT INTO stock_movement (document_id, document_line_id, site_id, item_id, movement_date, kind, quantity, cost_amount, "
    "retail_amount) SELECT l.document_id, l.id, d.site_id + 1, l.item_id, d.document_date, 'QUANTITY', 1, 0, 0 FROM document_line l "
    "JOIN document d ON d.id = l.document_id LEFT JOIN stock_movement m ON m.document_line_id = l.id WHERE m.id IS NULL LIMIT 1",
    "INSERT INTO document (document_kind_id, site_id, status, origin, display_number, document_date, currency_code) "
    "VALUES (90002, 1, 'POSTED', 'NATIVE', 'X', '2026-06-01', 'RSD')",
    SERIES + "INSERT INTO document (document_kind_id, site_id, status, origin, display_number, document_date, currency_code, series_id, "
    "series_number) VALUES (90002, 1, 'POSTED', 'NATIVE', 'X', '2026-06-01', 'RSD', 1, 1)",  # a number of another site
    "UPDATE document SET reverses_document_id = (SELECT MIN(id) FROM document) WHERE id > (SELECT MIN(id) FROM document)",
    "UPDATE document SET reverses_document_id = id",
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
            admin.execute(f"DROP DATABASE IF EXISTS {DATABASE}{name}")
            admin.execute(f"CREATE DATABASE {DATABASE}{name}")
        cls.addClassCleanup(cls.drop_database, name)

    @classmethod
    def drop_database(cls, name):
        with cls.psycopg.connect(host="127.0.0.1", port=PORT, user="admin", dbname="postgres", autocommit=True) as admin:
            admin.execute(f"DROP DATABASE IF EXISTS {DATABASE}{name}")

    @classmethod
    def load(cls, name, source=None):
        return cls.migrate.migrate(cls.source[source or name], DATABASE + name, PORT, WALK)

    def open_source(self, name):
        """The source does not change while the target is broken again and again, so each query runs once."""
        source = self.reconcile.Source(self.source[name])
        self.addCleanup(source.close)
        source.rows = functools.cache(source.rows)
        return source

    def result(self, name):
        return self.reconcile.reconcile(self.source[name], DATABASE + name, PORT, WALK)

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
            "ITEM_WITHOUT_UNIT", "LINE_IN_AND_OUT", "PRICE_LIST_FOR_SUBITEMS", "CODE_BLANK", "CODE_REPEATED",
            "PRICE_REPLACED_SAME_DAY", "PRICE_LIST_NOT_FOR_USE", "ACIS_SKIPS_NULL_COUNTER_SITE", "COST_SIGN_DIFFERS",
            "COUNTER_SITE_UNUSABLE", "DOCUMENT_NUMBER_REPEATED", "NET_PLUS_VAT_IS_NOT_GROSS", "PARTNER_FLAG_UNKNOWN",
            "TEXT_MAY_BE_DAMAGED", "BARCODE_REPEATED", "EXCHANGE_RATE_MISSING", "FOREIGN_CURRENCY", "EXCHANGE_RATE_IGNORED",
            "FARMER_COMPENSATION", "GROUP_PARENT_BROKEN", "LINES_IN_ANOTHER_TABLE", "LINE_TAX_UNKNOWN", "PAYMENT_TERMS_UNUSUAL",
            "PARTNER_PRICE_RANK_UNCLEAR", "RESERVATION_FOR_UNKNOWN_SITE", "QUANTITY_EMPTY", "CORRECTION_NOT_COUNTED",
            "DOCUMENT_WITHOUT_LINES", "PIECES_DO_NOT_DIVIDE", "LINE_TAX_EMPTY", "LINE_AMOUNT_EMPTY", "VAT_DIFFERS_FROM_RATE",
            "LINK_TO_MISSING_DOCUMENT", "DOCUMENT_MARKED_REVERSED", "NAME_BLANK", "FLAG_UNUSUAL",
            "COST_EMPTY", "DOCUMENT_NUMBER_DAMAGED", "PARTNER_GROUP_UNKNOWN", "PROMOTION_FOR_OTHER_HOLDER", "PROMOTION_FOR_OTHER_ITEMS",
            "PROMOTION_CONDITION_UNCLEAR", "PROMOTION_BY_QUANTITY_OR_AMOUNT", "PROMOTION_VALUE_UNCLEAR", "PROMOTION_REFERENCE_UNKNOWN",
            "PROMOTION_NEVER_USED", "PROMOTION_SAME_DAY", "PROMOTION_ORDER_UNUSUAL", "PROMOTION_WITHOUT_USABLE_LINES"}, seen)
        stock = {f["what"]: f["detail"] for f in got["findings"] if f["class"] == "ACIS" and f["check"] == "R2"}
        self.assertIn("2 stock rows", stock["site 2, item 44"])     # the row that was entered twice
        self.assertIn("site 3, item 45", stock)                     # the row changed by hand
        self.assertIn("site 3, item 13", stock)                     # pieces per unit changed after the sales
        for place in ("site 1, item 26", "site 2, item 26", "site 5, item 26", "site 5, item 27", "site 5, item 28", "site 3, item 12"):
            self.assertNotIn(place, stock)                          # unusual reservations: the same as in ACIS
        with self.reconcile.open_target(PORT, DATABASE + "defects") as target:
            def one(sql):
                return target.execute(sql).fetchall()
            self.assertEqual(one("SELECT site_id, SUM(quantity) FROM stock_reservation WHERE item_id = 12 GROUP BY 1"), [(3, 1)])
            self.assertEqual(one("SELECT site_id, quantity FROM stock_balance WHERE site_id = 5 ORDER BY item_id"), [(5, 4)] * 3)
            self.assertEqual(one("SELECT id, parent_id FROM item_group WHERE id > 2 ORDER BY id"), [(3, None), (4, 3), (5, 3)])
            self.assertEqual(one("SELECT COUNT(*) FROM price_list_entry e JOIN price_list l ON l.id = e.price_list_id "
                                 "WHERE l.code = 'PARTNER-4'"), [(90,)])  # a list that lost the day for the site
            self.assertEqual(one("SELECT id, name FROM item WHERE id IN (50, 51, 53) ORDER BY id"),
                             [(50, "OR"), (51, "O\ufffdR"), (53, "ACIS-53")])
            self.assertEqual(one("SELECT l.code, p.tier FROM partner_price_list p JOIN price_list l ON l.id = p.price_list_id "
                                 "WHERE partner_id = 10 ORDER BY 1"), [("SITE-1", 3), ("SITE-2", 3), ("SITE-3", 3)])
            self.assertEqual(one("SELECT tax_category_id FROM document_line WHERE item_id = 48 AND tax_category_id = 2"), [(2,)])
        self.assertIn("OBJEKAT.TEKST_ZA_STAMPU_ZAGLAVLJA", got["figures"]["columns_with_data_not_carried"])

    def test_acis_itself_refuses_lines_without_item_or_header(self):
        self.assertEqual([r.split(":")[0] for r in self.refused["defects"]],
                         ["ITEM_MISSING", "ITEM_ZERO", "LINE_WITHOUT_HEADER"])

    def test_every_planted_fault_is_noticed(self):
        source = self.open_source("clean")
        with self.reconcile.open_target(PORT, DATABASE + "clean") as target:
            for what, sql, check in FAULTS:
                with self.subTest(what):
                    target.execute("SET LOCAL session_replication_role = replica")  # past triggers and foreign keys
                    changed = target.execute(sql.split(";")[-1] if ";" not in sql else sql)
                    self.assertNotEqual(changed.rowcount, 0, "the fault changed nothing")
                    got = self.reconcile.Reconciliation(source, target, WALK.read_bytes()).run()
                    self.assertFalse(got["loaded_correctly"])
                    self.assertIn(check, {f["check"] for f in got["findings"] if f["class"] == "LOAD"})
                target.rollback()

    def test_hiding_a_held_row_is_noticed(self):
        source = self.open_source("defects")
        with self.reconcile.open_target(PORT, DATABASE + "defects") as target:
            target.execute("DELETE FROM import_quarantine WHERE source_table = 'ZAGLAVLJE'")
            got = self.reconcile.Reconciliation(source, target, WALK.read_bytes()).run()
            self.assertIn("R1", {f["check"] for f in got["findings"] if f["class"] == "LOAD"})
            target.rollback()

    def test_schema_refuses_wrong_rows(self):
        with self.reconcile.open_target(PORT, DATABASE + "clean") as target:
            for sql in CLOSED + WRONG:
                with self.subTest(sql[:70]):
                    if sql in WRONG:  # the keys and checks have to refuse it without help from the triggers
                        target.execute("ALTER TABLE document DISABLE TRIGGER USER; ALTER TABLE stock_movement DISABLE TRIGGER USER")
                    with self.assertRaises(self.psycopg.IntegrityError):
                        target.execute(sql)
                target.rollback()

    def test_a_draft_can_still_be_changed(self):
        with self.reconcile.open_target(PORT, DATABASE + "clean") as target:
            target.execute("INSERT INTO document (id, document_kind_id, site_id, status, origin, display_number, document_date, "
                           "currency_code) VALUES (5, 90002, 1, 'DRAFT', 'NATIVE', 'X', '2026-06-01', 'RSD')")
            target.execute("INSERT INTO document_line SELECT 5, 5, 1, item_id, direction, quantity, list_price_net, list_price_gross, "
                           "net_amount, vat_amount, gross_amount, tax_category_id, unit_cost, cost_amount, retail_price_gross, "
                           "retail_amount, note FROM document_line LIMIT 1")
            for sql in ("UPDATE document_line SET quantity = 7 WHERE id = 5", "UPDATE document SET note = 'x' WHERE id = 5",
                        "DELETE FROM document_line WHERE id = 5", "DELETE FROM document WHERE id = 5"):
                self.assertEqual(target.execute(sql).rowcount, 1, sql)
            target.rollback()

    def test_a_change_in_any_column_is_noticed(self):
        """One value of every column is changed, so no field can be loaded without being checked."""
        source = self.open_source("clean")
        words = ["'WAREHOUSE'", "'RETAIL'", "'SERVICE'", "'GOODS'", "'DRAFT'", "'NATIVE'", "'IN'", "'OUT'", "'SALE'", "'PURCHASE'",
                 "'VALUE'", "'NONE'", "'SETTLES'", "'INITIAL'", "'FIX'", "'EUR'", "'RSD'"]
        with self.reconcile.open_target(PORT, DATABASE + "clean") as target:
            columns = target.execute("SELECT table_name, column_name, data_type FROM information_schema.columns "
                                     "WHERE table_schema = 'public' ORDER BY 1, ordinal_position").fetchall()
            for table, column, kind in columns:
                if f"{table}.{column}" in NOT_COMPARED | NOT_ALONE or not target.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                    continue
                values = {"boolean": [f"NOT {column}"], "date": [f"COALESCE({column}, '2026-01-01') + 1"],
                          "timestamp without time zone": ["now()"]}.get(kind) or (
                    [f"COALESCE({column}, '') || 'x'", "'x'", *words] if "char" in kind
                    else [f"COALESCE({column}, 0) + 1", f"{column} - 1", f"{column} + 1000000", "9"])
                with self.subTest(f"{table}.{column}"):
                    for value in values:
                        try:
                            target.execute("SET LOCAL session_replication_role = replica")
                            changed = target.execute(f"UPDATE {table} SET {column} = {value} WHERE ctid = (SELECT ctid FROM {table} "
                                                     f"WHERE {column} IS DISTINCT FROM {value} LIMIT 1)").rowcount
                        except self.psycopg.Error:
                            changed = 0
                        if changed:
                            break
                        target.rollback()
                    self.assertEqual(changed, 1, "no other value was accepted")
                    got = self.reconcile.Reconciliation(source, target, WALK.read_bytes()).run()
                    self.assertFalse(got["loaded_correctly"])
                target.rollback()

    def test_a_sale_finds_the_same_price_as_in_acis(self):
        """Every partner, site and item on three days, against the procedure with which ACIS prices a sale.

        Where the list has no net price for the partner on that day, ACIS reads the copy of the current price in
        its stock table; the test shows that, and that every other price is the same. The model has no such copy.
        Promotions, which ACIS looks at first, start later in the sample and have a test of their own."""
        import fdb
        lookup = """
            WITH chosen AS (SELECT s.site_id, COALESCE(p.price_list_id, s.price_list_id) AS list, COALESCE(p.tier, 1) AS tier,
                                   s.price_list_id AS site_list
                            FROM site_price_list s LEFT JOIN partner_price_list p ON p.site_id = s.site_id AND p.partner_id = %(partner)s
                            WHERE s.site_id = %(site)s)
            SELECT DISTINCT ON (e.item_id, e.price_list_id = c.list AND e.tier = c.tier) e.item_id,
                   e.price_net, e.price_gross, e.currency_code, e.price_list_id = c.list AND e.tier = c.tier
            FROM price_list_entry e JOIN chosen c ON (e.price_list_id, e.tier) IN ((c.list, c.tier), (c.site_list, 1))
            WHERE e.valid_from <= %(day)s
            ORDER BY e.item_id, e.price_list_id = c.list AND e.tier = c.tier, e.valid_from DESC"""
        for name in ("clean", "defects"):
            acis = fdb.connect(database=self.source[name], user="SYSDBA", charset="UTF8")
            self.addCleanup(acis.close)
            cursor, compared, copies = acis.cursor(), 0, 0
            cursor.execute("SELECT ID FROM POSLOVNI_PARTNER WHERE CENOVNIK_ID > 0")
            with_a_list = {r[0] for r in cursor.fetchall()}
            cursor.execute("SELECT OBJEKAT_ID, ARTIKAL_ID, PROD_CENA_BEZ_P, PROD_CENA_SA_P FROM TRENUTNO_STANJE ORDER BY ID DESC")
            copy = {r[:2]: r[2:] for r in cursor.fetchall()}
            with self.reconcile.open_target(PORT, DATABASE + name) as target:
                items = [r[0] for r in target.execute("SELECT id FROM item WHERE id <= 60 ORDER BY id")]
                unclear = {r[0] for r in target.execute("SELECT source_id FROM import_issue WHERE code = 'PARTNER_PRICE_RANK_UNCLEAR'")}
                for partner, site, day in ((p, s, d) for p in range(1, 21) for s in (1, 2, 3)
                                           for d in ("2026-02-01", "2026-04-15", "2026-06-26")):
                    if partner in unclear:
                        continue
                    found = {}
                    listed = target.execute("SELECT 1 FROM partner_price_list WHERE partner_id = %s AND site_id = %s",
                                            (partner, site)).fetchone()
                    for item, net, gross, currency, chosen in target.execute(
                            lookup, {"partner": partner, "site": site, "day": day}):
                        if net or gross:
                            found[item] = net, gross, currency, chosen  # the chosen list comes after the list of the site
                    cursor.execute("UPDATE ZAGLAVLJE SET OBJEKAT_ID = ?, POSLOVNI_PARTNER_ID = ?, DATUM_DOKUMENTA = ?, KURS = 1, "
                                   "ADRESA_PP_ID = 0 WHERE ID = (SELECT MAX(ID) FROM ZAGLAVLJE WHERE VRSTA_DOKUMENTA_ID = 90002)",
                                   (site, partner, day))
                    cursor.execute("SELECT MAX(ID) FROM ZAGLAVLJE WHERE VRSTA_DOKUMENTA_ID = 90002")
                    document = cursor.fetchone()[0]
                    for item in items:
                        price = item in found and found[item][3] and (listed or partner not in with_a_list)
                        if not price and (site, item) not in copy:
                            continue
                        cursor.execute("EXECUTE PROCEDURE P_IZRAC_CENU_ZA_IZLAZ(?, 0, 0, ?, 1, 0, 0)", (document, item))
                        with self.subTest(name, partner=partner, site=site, day=day, item=item):
                            self.assertEqual(cursor.fetchone()[:2], found[item][:2] if price else copy[site, item])
                        compared, copies = compared + bool(price), copies + (not price)
                    acis.rollback()
            self.assertGreater(compared, 5_000)
            self.assertGreater(copies, 100)

    def test_an_offer_gives_the_same_price_as_in_acis(self):
        """Every partner and item on days inside and outside the offers, with two ways to pay, against the ACIS procedure that
        looks for offers. The rule here is ACIS's own: levels in turn, and each value from the first offer that has it."""
        import datetime as dt
        import decimal
        import fdb
        scopes = ("ITEM", "ITEM_GROUP", "ALL_ITEMS")
        turns = [(a, "ITEM") for a in ("PARTNER", "PARTNER_GROUP", "EVERYONE")]
        turns += [(a, s) for a in ("PARTNER", "PARTNER_GROUP", "EVERYONE") for s in scopes[1:]]
        four = decimal.Decimal("0.0001")

        def offer(rules, discounts, rates, partner, group, item, items_group, site, method, moment):
            net = gross = 0
            steps = {}
            for audience, scope in turns:
                fits = [r for r in rules if r["site_id"] == site and (r["audience"], r["scope"]) == (audience, scope)
                        and r["partner_id"] in (None, partner) and r["partner_group_id"] in (None, group)
                        and r["item_id"] in (None, item) and r["item_group_id"] in (None, items_group)
                        and r["valid_from"] <= moment <= r["valid_to"]]
                special = [r for r in fits if r["payment_method_id"] == method]
                fits = special or [r for r in fits if r["payment_method_id"] is None]
                for r in sorted(fits, key=lambda r: r["decided_on"], reverse=True):
                    rate = 100 if r["currency_code"] == "EUR" else 1
                    net, gross = net or (r["price_net"] or 0) * rate, gross or (r["price_gross"] or 0) * rate
                    for step, percent, on_gross in discounts.get(r["id"], ()):
                        steps.setdefault(step, (percent, int(on_gross)))
                if net or 1 in steps:
                    break
            if not (net and gross) and (net or gross):  # BR-PRC-011: ACIS then works out both, the gross price from the net one
                net = net or (gross * 100 / (100 + rates[item])).quantize(four, decimal.ROUND_HALF_UP)
                gross = (net + net * rates[item] / 100).quantize(four, decimal.ROUND_HALF_UP)
            return net, gross, steps

        acis = fdb.connect(database=self.source["clean"], user="SYSDBA", charset="UTF8")
        self.addCleanup(acis.close)
        cursor = acis.cursor()
        cursor.execute("SELECT CURRENT_TIME FROM RDB$DATABASE")
        clock = cursor.fetchone()[0].replace(microsecond=0)
        with self.reconcile.open_target(PORT, DATABASE + "clean") as target:
            from psycopg.rows import dict_row
            rules = target.cursor(row_factory=dict_row).execute("SELECT * FROM price_rule").fetchall()
            discounts = {}
            for number, *step in target.execute("SELECT price_rule_id, step_no, percent, on_gross FROM price_rule_discount"):
                discounts.setdefault(number, []).append(step)
            groups = dict(target.execute("SELECT id, partner_group_id FROM partner").fetchall())
            items = dict(target.execute("SELECT id, item_group_id FROM item WHERE id <= 16").fetchall())
            rates = dict(target.execute("SELECT t.item_id, r.percent FROM item_tax t JOIN tax_rate r USING (tax_category_id)").fetchall())
        found = 0
        for partner, site, method, day in ((p, s, m, d) for p in range(1, 9) for s in (1, 2) for m in (1, 2)
                                           for d in ("2026-06-30", "2026-07-01", "2026-07-15", "2026-12-31", "2027-01-01")):
            cursor.execute("UPDATE ZAGLAVLJE SET OBJEKAT_ID = ?, POSLOVNI_PARTNER_ID = ?, DATUM_DOKUMENTA = ?, KURS = 100, "
                           "ADRESA_PP_ID = 0, NACIN_PLACANJA_ID = ? WHERE ID = (SELECT MAX(ID) FROM ZAGLAVLJE WHERE VRSTA_DOKUMENTA_ID "
                           "= 90002)", (site, partner, day, method))
            cursor.execute("SELECT MAX(ID) FROM ZAGLAVLJE WHERE VRSTA_DOKUMENTA_ID = 90002")
            document = cursor.fetchone()[0]
            moment = dt.datetime.combine(dt.date.fromisoformat(day), clock)
            for item, items_group in items.items():
                cursor.execute("SELECT OUT_CENA_BEZ_P, OUT_CENA_SA_P, OUT_RABAT, OUT_RABAT_2, OUT_RABAT_2_NA_BRUTO, OUT_RABAT_3 "
                               "FROM P_NADJI_CENU_IZLAZ(?, 0, 0, 0, ?, 1)", (document, item))
                net, gross, steps = offer(rules, discounts, rates, partner, groups[partner], item, items_group, site, method, moment)
                first, second, third = (steps.get(n, (0, 0)) for n in (1, 2, 3))
                with self.subTest(partner=partner, site=site, method=method, day=day, item=item):
                    self.assertEqual(tuple(value or 0 for value in cursor.fetchone()), (net, gross, first[0], *second, third[0]))
                found += bool(net or steps)
            acis.rollback()
        self.assertGreater(found, 500)

    def test_every_message_is_checked(self):
        """A message that is lost, invented or given another weight is a fault of the load."""
        source = self.open_source("defects")
        with self.reconcile.open_target(PORT, DATABASE + "defects") as target:
            codes = target.execute("SELECT code, MIN(source_table), MIN(severity) FROM import_issue GROUP BY 1 ORDER BY 1").fetchall()
            self.assertGreater(len(codes), 40)
            for code, table, severity in codes:
                first = f"id = (SELECT MIN(id) FROM import_issue WHERE code = '{code}')"
                for what, sql in {
                    "lost": f"DELETE FROM import_issue WHERE {first}",
                    "another weight": "UPDATE import_issue SET severity = CASE severity WHEN 'INFO' THEN 'REVIEW' ELSE 'INFO' END "
                                      f"WHERE {first}",
                    "invented": "INSERT INTO import_issue (severity, code, source_table, source_id, detail) "
                                f"SELECT '{severity}', '{code}', source_table, MIN(source_id), 'x' FROM import_map m WHERE "
                                f"source_table = '{table}' AND NOT EXISTS (SELECT 1 FROM import_issue i WHERE i.code = '{code}' "
                                "AND i.source_id = m.source_id) GROUP BY source_table" if table != "PARAMETAR" else
                                f"INSERT INTO import_issue (severity, code, source_table, source_id, detail) VALUES ('{severity}', '{code}', "
                                "'PARAMETAR', 122, 'x')",  # settings are not loaded, so they have no trace
                }.items():
                    with self.subTest(f"{code} {what}"):
                        self.assertEqual(target.execute(sql).rowcount, 1)
                        got = self.reconcile.Reconciliation(source, target, WALK.read_bytes()).run()
                        self.assertFalse(got["loaded_correctly"])
                    target.rollback()

    def test_a_line_cannot_slip_into_a_document_that_is_being_posted(self):
        self.new_database("posting")
        self.load("posting", "clean")
        line = ("INSERT INTO document_line SELECT {0}, 5, {0}, item_id, direction, quantity, list_price_net, list_price_gross, net_amount, "
                "vat_amount, gross_amount, tax_category_id, unit_cost, cost_amount, retail_price_gross, retail_amount, note "
                "FROM document_line WHERE id > 100 ORDER BY id LIMIT 1")
        with self.reconcile.open_target(PORT, DATABASE + "posting") as first, \
                self.reconcile.open_target(PORT, DATABASE + "posting") as second:
            first.execute(SERIES.replace("(1, 2,", "(1, 1,") + "INSERT INTO document (id, document_kind_id, site_id, status, origin, "
                          "display_number, document_date, currency_code, series_id, series_number) VALUES (5, 90002, 1, 'DRAFT', "
                          "'NATIVE', 'X', '2026-06-01', 'RSD', 1, 1)")
            first.execute(line.format(5))
            first.commit()
            # the line comes first: posting has to wait for it
            second.execute(line.format(6))
            first.execute("SET LOCAL lock_timeout = '300ms'")
            with self.assertRaises(self.psycopg.errors.LockNotAvailable):
                first.execute("UPDATE document SET status = 'POSTED' WHERE id = 5")
            first.rollback()
            second.rollback()
            # posting comes first: the line has to wait, and is then refused
            first.execute("UPDATE document SET status = 'POSTED' WHERE id = 5")
            second.execute("SET LOCAL lock_timeout = '300ms'")
            with self.assertRaises(self.psycopg.errors.LockNotAvailable):
                second.execute(line.format(6))
            second.rollback()
            first.commit()
            with self.assertRaises(self.psycopg.IntegrityError):
                second.execute(line.format(6))
            second.rollback()

    def test_price_lists_by_payment_method_are_held_back(self):
        import fdb
        path = str(Path(self.folder.name, "method.fdb"))
        shutil.copyfile(self.source["clean"], path)
        self.source["method"] = path
        with contextlib.closing(fdb.connect(database=path, user="SYSDBA", charset="UTF8")) as acis:
            acis.cursor().execute("UPDATE OR INSERT INTO PARAMETAR (ID, VREDNOST) VALUES (171, 1) MATCHING (ID)")
            acis.commit()
        self.new_database("method")
        self.load("method")
        got = self.result("method")
        self.assertEqual(got["count"]["LOAD"], 0, got["findings"][:5])
        self.assertFalse(got["nothing_held_back"])
        with self.reconcile.open_target(PORT, DATABASE + "method") as target:
            self.assertEqual(target.execute("SELECT COUNT(*) FROM price_list_entry").fetchone(), (0,))

    def test_a_lost_reference_needs_its_own_message(self):
        source = self.open_source("defects")
        noted = "(SELECT MIN(source_id) FROM import_issue WHERE code = 'COUNTER_SITE_UNUSABLE')"
        with self.reconcile.open_target(PORT, DATABASE + "defects") as target:
            for column in ("partner_id", "payment_method_id"):
                target.execute("SET LOCAL session_replication_role = replica")
                self.assertEqual(target.execute(f"UPDATE document SET {column} = NULL WHERE id = {noted}").rowcount, 1)
                got = self.reconcile.Reconciliation(source, target, WALK.read_bytes()).run()
                self.assertFalse(got["loaded_correctly"], column)
                target.rollback()

    def test_loading_twice_gives_the_same_rows(self):
        self.new_database("again")
        self.load("again", "clean")

        def dump(name):
            command = [Path(os.environ.get("PGBIN", "/opt/pg18/bin"), "pg_dump"), "-h", "127.0.0.1", "-p", str(PORT), "-U", "admin",
                       "--data-only", "--exclude-table=import_run", "--restrict-key=x", DATABASE + name]
            text = subprocess.run(list(map(str, command)), capture_output=True, text=True, check=True).stdout
            return [line for line in text.splitlines() if "setval" not in line]  # other tests take numbers

        self.assertEqual(dump("clean"), dump("again"))

    def test_a_failed_load_leaves_nothing_and_a_second_load_is_refused(self):
        self.new_database("broken")
        with mock.patch.object(self.migrate, "BALANCE", "SELECT 1 / 0"), self.assertRaises(self.psycopg.Error):
            self.load("broken", "clean")
        with self.reconcile.open_target(PORT, DATABASE + "broken") as target:
            self.assertEqual(target.execute("SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'public'").fetchone()[0], 0)
        with self.assertRaises(SystemExit):
            self.load("clean")

    def test_a_bench_without_the_sample_marker_is_refused(self):
        from common import Refused, Source
        with self.assertRaises(Refused):
            Source(BENCH)

    def test_the_mapping_lists_every_column_of_the_source_tables(self):
        import csv

        from common import OTHER_NAMES
        listed = {}
        with open(HERE / "mapping" / "acis-to-nexoris.csv", newline="", encoding="utf-8") as file:
            for r in csv.DictReader(file):
                listed.setdefault(r["source_table"], set()).add(r["source_column"])
        source = self.open_source("clean")
        for table, columns in listed.items():
            for name in {table, "RM_" + table} & {r["T"].strip() for r in source.rows(
                    "SELECT RDB$RELATION_NAME AS T FROM RDB$RELATIONS")}:
                real = {r["C"].strip() for r in source.rows(
                    "SELECT RDB$FIELD_NAME AS C FROM RDB$RELATION_FIELDS WHERE RDB$RELATION_NAME = ?", (name,))}
                real = {{own: c for (t, c), own in OTHER_NAMES.items() if t == name}.get(c, c) for c in real}
                self.assertEqual(columns, real, name)


if __name__ == "__main__":
    unittest.main()
