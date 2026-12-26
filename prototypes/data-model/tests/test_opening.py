"""The opening state on real engines. Needs NXR_BENCH and NXR_PG_PORT, as test_engines.py does."""
import contextlib
import datetime as dt
import functools
import shutil
import sys
import unittest
from decimal import Decimal
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_engines import BENCH, DATABASE, PORT, WALK  # noqa: E402

DAY = dt.date(2026, 6, 15)
SAMPLES = (("clean", "final", False), ("initial", "initial", False), ("defects", "final", True))
LINE = "(SELECT MIN(document_line_id) FROM stock_movement)"
ORDER_LINE = "(SELECT MIN(l.id) FROM document_line l JOIN order_terms t USING (document_id))"
FAULTS = [
    ("stock of an item lost everywhere", f"DELETE FROM stock_balance WHERE (site_id, item_id) = (SELECT site_id, item_id FROM stock_movement "
     f"WHERE document_line_id = {LINE}); DELETE FROM stock_movement WHERE document_line_id = {LINE}; DELETE FROM document_line WHERE id = "
     "(SELECT MIN(l.id) FROM document_line l JOIN document d ON d.id = l.document_id WHERE d.display_number LIKE 'OPENING%')", "O3"),
    ("balance changed alone", "UPDATE stock_balance SET quantity = quantity + 1 WHERE item_id = 5", "O3"),
    ("value by a cent", "UPDATE stock_movement SET cost_amount = cost_amount + 0.01 WHERE item_id = 5", "O3"),
    ("reservation lost", "DELETE FROM stock_reservation WHERE item_id = 24", "O3"),
    ("an old price left in", "INSERT INTO price_list_entry SELECT price_list_id, item_id, tier, DATE '2000-01-01', currency_code, price_net, "
     "price_gross FROM price_list_entry LIMIT 1", "O2"),
    ("an offer lost", "DELETE FROM price_rule_discount WHERE price_rule_id = 3; DELETE FROM price_rule WHERE id = 3", "O2"),
    ("an old document left in", "INSERT INTO document (document_kind_id, site_id, status, origin, display_number, document_date, currency_code) "
     "VALUES (90002, 1, 'POSTED', 'MIGRATED', 'X', '2026-01-10', 'RSD')", "O5"),
    ("an order lost", f"DELETE FROM document_line_discount WHERE document_line_id = {ORDER_LINE}; DELETE FROM document_line WHERE id = {ORDER_LINE}", "O5"),
    ("delivered quantity lost", "DELETE FROM order_opening", "O5"),
    ("agreed advance lost", "DELETE FROM order_terms WHERE advance_amount <> 0", "O5"),
    ("an unpaid amount lost", "DELETE FROM open_item WHERE kind = 'PAYABLE'", "O6"),
    ("a settled amount left in", "INSERT INTO open_item (partner_id, kind, reference, item_date, amount) VALUES (9, 'RECEIVABLE', 'X', '2026-05-05', 700)", "O6"),
    ("the same sum in two parts", "INSERT INTO open_item (partner_id, kind, reference, item_date, amount) VALUES (6, 'RECEIVABLE', 'X', '2026-06-03', 1), "
     "(6, 'RECEIVABLE', 'X', '2026-06-03', -1)", "O6"),
    ("an advance untied from its order", "UPDATE open_item SET order_document_id = NULL", "O6"),
    ("an amount moved to another partner", "UPDATE open_item SET partner_id = 7 WHERE partner_id = 6", "O6"),
    ("another day", "UPDATE import_run SET opening_day = opening_day - 14", "O3"),
    ("a wrong count of what is not booked", "UPDATE import_issue SET detail = '9' || detail WHERE code = 'DOCUMENTS_NOT_BOOKED'", "O6"),
    ("messages lost", "DELETE FROM import_issue", "O7"),
    ("an item lost", "DELETE FROM item_attribute WHERE item_id = 5", "O1"),
]
NOT_COMPARED = {"import_run.id", "import_run.started_at", "import_issue.id", "import_issue.detail", "stock_movement.id", "stock_reservation.id"}


@unittest.skipUnless(BENCH and PORT, "NXR_BENCH and NXR_PG_PORT are not set")
class Opening(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import tempfile

        import psycopg

        import migrate
        import opening
        import opening_check
        import sample
        cls.psycopg, cls.migrate, cls.opening, cls.checker = psycopg, migrate, opening, opening_check
        cls.folder = tempfile.TemporaryDirectory(prefix="nxr-opening-")
        cls.addClassCleanup(cls.folder.cleanup)
        cls.source = {}
        for name, which, defects in SAMPLES:
            cls.source[name] = str(Path(cls.folder.name, f"{name}.fdb"))
            sample.build(BENCH, cls.source[name], which, defects, opening=True)
            cls.database(f"s_{name}")
            migrate.migrate(cls.source[name], DATABASE + "s_" + name, PORT, WALK)
            cls.database(f"o_{name}")
            cls.make(name)

    @classmethod
    def database(cls, name):
        with cls.psycopg.connect(host="127.0.0.1", port=PORT, user="admin", dbname="postgres", autocommit=True) as admin:
            admin.execute(f"DROP DATABASE IF EXISTS {DATABASE}{name}")
            admin.execute(f"CREATE DATABASE {DATABASE}{name}")
        cls.addClassCleanup(cls.drop, name)

    @classmethod
    def drop(cls, name):
        with cls.psycopg.connect(host="127.0.0.1", port=PORT, user="admin", dbname="postgres", autocommit=True) as admin:
            admin.execute(f"DROP DATABASE IF EXISTS {DATABASE}{name}")

    @classmethod
    def make(cls, name, day=DAY, target=None, staging=None):
        return cls.opening.make(cls.source[name], DATABASE + "s_" + (staging or name), DATABASE + "o_" + (target or name), day, PORT, WALK)

    def result(self, name, target=None):
        return self.checker.check(self.source[name], DATABASE + "s_" + name, DATABASE + "o_" + (target or name), PORT, WALK)

    @contextlib.contextmanager
    def opened(self, name):
        """Connections on which the target can be broken again and again; each ACIS query runs once."""
        source = self.checker.Source(self.source[name])
        self.addCleanup(source.close)
        kept = functools.cache(source.rows)
        source.rows = lambda *a: [dict(r) for r in kept(*a)]
        with self.checker.open_target(PORT, DATABASE + "s_" + name) as staging, self.checker.open_target(PORT, DATABASE + "o_" + name) as target:
            yield target, lambda: self.checker.OpeningCheck(source, staging, target, WALK.read_bytes()).run()

    def test_clean_opening_equals_acis_in_both_sets(self):
        for name in ("clean", "initial"):
            with self.subTest(name):
                got = self.result(name)
                self.assertEqual([got["count"][c] for c in ("LOAD", "ACIS", "HELD")], [0, 0, 0], got["findings"][:5])
                self.assertGreater(got["figures"]["stock"]["places"], 200)

    def test_amounts_and_orders_are_those_that_were_entered(self):
        """Against numbers written by hand in sample.py, without any of the programs' own rules."""
        with self.checker.open_target(PORT, DATABASE + "o_clean") as target:
            def one(sql):
                return target.execute(sql).fetchall()
            self.assertEqual(one("SELECT partner_id, kind, amount, due_date, order_document_id IS NOT NULL FROM open_item ORDER BY 1, 2"), [
                (3, "ADVANCE_RECEIVED", 150, None, True), (4, "ADVANCE_PAID", 500, None, True), (4, "PAYABLE", 960, dt.date(2026, 7, 19), False),
                (6, "RECEIVABLE", 600, None, False), (8, "RECEIVABLE", Decimal("250.55"), dt.date(2026, 5, 2), False)])
            self.assertEqual(one("SELECT k.code, d.partner_id, l.item_id, l.quantity, COALESCE(o.delivered_quantity, 0) FROM document_line l JOIN document d "
                                 "ON d.id = l.document_id JOIN document_kind k ON k.id = d.document_kind_id LEFT JOIN order_opening o ON "
                                 "o.document_line_id = l.id WHERE k.flow = 'ORDER' ORDER BY 2, 3"), [
                ("SALES_ORDER", 3, 21, 2, 0), ("SALES_ORDER", 3, 22, 1, 0), ("PURCHASE_ORDER", 4, 30, 10, 0), ("SALES_ORDER", 5, 23, 4, 3),
                ("SALES_ORDER", 5, 24, 1, 0)])
            self.assertEqual(one("SELECT net_amount, vat_amount, gross_amount FROM document_line l JOIN document d ON d.id = l.document_id "
                                 "WHERE d.partner_id = 4"), [(1350, 270, 1620)])
            self.assertEqual(one("SELECT delivery_date, advance_percent, advance_amount FROM order_terms WHERE advance_amount > 0"),
                             [(dt.date(2026, 7, 10), 30, 150)])
            self.assertEqual(one("SELECT site_id, item_id, quantity FROM stock_reservation ORDER BY 2"), [(1, 24, 2), (1, 25, 1)])

    def test_nothing_of_the_history_is_in_the_new_database(self):
        with self.checker.open_target(PORT, DATABASE + "o_clean") as target:
            self.assertEqual(target.execute("SELECT k.code, COUNT(*) FROM document d JOIN document_kind k ON k.id = d.document_kind_id "
                                            "GROUP BY 1 ORDER BY 1").fetchall(),
                             [("OPENING_RESERVATION", 1), ("OPENING_STOCK", 4), ("PURCHASE_ORDER", 1), ("SALES_ORDER", 2)])
            self.assertEqual(target.execute("SELECT DISTINCT movement_date FROM stock_movement").fetchall(), [(DAY,)])
            self.assertEqual(target.execute("SELECT COUNT(*) FROM stock_movement m JOIN item i ON i.id = m.item_id WHERE i.kind = 'SERVICE'").fetchone(), (0,))
            self.assertEqual(target.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM price_list_entry WHERE valid_from <= %s GROUP BY "
                                            "price_list_id, item_id, tier) x", (DAY,)).fetchone(), (1,))

    def test_what_is_unclear_is_held_back_or_reported(self):
        got = self.result("defects")
        self.assertEqual(got["count"]["LOAD"], 0, [f for f in got["findings"] if f["class"] == "LOAD"][:5])
        self.assertFalse(got["nothing_blocked"])
        self.assertLessEqual({
            "ORDER_MARK_EMPTY", "ORDER_MARKED_REVERSED", "ORDER_KIND_NOT_IN_CROSSWALK", "ORDER_WITHOUT_LINES", "ORDER_QUANTITY_UNCLEAR",
            "ORDER_DELIVERY_SHARED", "ORDER_DELIVERED_NOT_CLOSED", "ORDER_CUSTOMER_IS_CONTACT", "ORDER_WITHOUT_PARTNER", "ORDER_NOT_COUNTED_BY_ACIS",
            "ORDER_PARTLY_DELIVERED", "ORDER_DELIVERY_DOES_NOT_FIT", "ADVANCE_DIFFERS_FROM_ORDER", "ADVANCE_WITHOUT_ORDER", "EXCHANGE_RATE_MISSING",
            "ITEM_NOT_LOADED", "BALANCE_WITHOUT_DATE", "BALANCE_WITHOUT_PARTNER", "BALANCE_PARTNER_UNCLEAR", "BALANCE_ROW_REVERSED",
            "BALANCE_CLOSES_UNKNOWN_ROW", "BALANCE_LINKS_IN_A_CIRCLE", "BALANCE_ON_OTHER_SIDE", "BALANCE_IN_FOREIGN_CURRENCY",
            "OPENING_NEGATIVE_STOCK", "OPENING_VALUE_WITHOUT_QUANTITY", "OPENING_COST_UNUSABLE", "OPENING_WITHOUT_PRICE",
            "OPENING_PRICE_PER_PIECE", "ORDER_HAS_OTHER_DOCUMENTS", "ORDER_HAS_RETURN", "ORDER_FOLLOWED_BY_ORDER", "ORDER_PROCESSED_LATER",
            "ADDRESS_OF_ANOTHER_PARTNER", "TEXT_MAY_BE_DAMAGED", "LINE_TAX_EMPTY", "BALANCE_WITHOUT_ACCOUNT", "PARTNER_ACCOUNT_NOT_LISTED",
            "BALANCE_CLOSES_LATER_ROW", "BALANCE_FOREIGN_REST", "DOCUMENT_BOOKED_LATER", "DOCUMENTS_NOT_BOOKED", "DOCUMENTS_WITHOUT_PARTNER",
            "ITEM_WITHOUT_UNIT", "PROMOTION_FOR_OTHER_HOLDER"}, {m.split()[1] for m in got["figures"]["messages"]})
        with self.checker.open_target(PORT, DATABASE + "o_defects") as target:
            amounts = dict(target.execute("SELECT partner_id, SUM(amount) FROM open_item WHERE partner_id IN (12, 13, 15, 16) GROUP BY 1").fetchall())
            self.assertEqual(amounts, {12: 40, 13: 50, 15: -35, 16: 1170})  # 90 - 40 - 10; 80 - 30; overpaid; in euros
            self.assertEqual(target.execute("SELECT amount, item_date, due_date FROM open_item WHERE partner_id = 18").fetchall(),
                             [(150, dt.date(2026, 6, 10), dt.date(2026, 6, 20))])  # paid in part before the invoice
            self.assertEqual(target.execute("SELECT l.item_id, l.quantity, COALESCE(o.delivered_quantity, 0) FROM document_line l JOIN order_terms t "
                                            "USING (document_id) LEFT JOIN order_opening o ON o.document_line_id = l.id WHERE l.item_id IN (36, 37) "
                                            "AND l.quantity IN (2, 4) ORDER BY 1").fetchall(),
                             [(36, 2, 0), (37, 4, 2)])  # set aside is not delivered; 3 delivered and 1 returned
            self.assertEqual(target.execute("SELECT COUNT(*) FROM import_issue WHERE code = 'DOCUMENT_BOOKED_LATER'").fetchone(), (4,))
            self.assertEqual(target.execute("SELECT COUNT(*) FROM import_issue WHERE code = 'ORDER_FOLLOWED_BY_ORDER'").fetchone(), (3,))
            self.assertEqual(target.execute("SELECT detail LIKE '2 documents%, 1 name a contact' FROM import_issue WHERE code = "
                                            "'DOCUMENTS_WITHOUT_PARTNER'").fetchall(), [(True,)])
            self.assertEqual(target.execute("SELECT COUNT(*) FROM open_item i JOIN document d ON d.id = i.order_document_id "
                                            "WHERE d.partner_id <> i.partner_id").fetchone(), (0,))  # a supplier's advance on a customer's order
            self.assertEqual(target.execute("SELECT foreign_currency, foreign_amount FROM open_item WHERE partner_id = 16").fetchall(), [("EUR", 10)])

    def test_every_planted_fault_is_noticed(self):
        with self.opened("clean") as (target, check):
            for what, sql, expected in FAULTS:
                with self.subTest(what):
                    target.execute("SET LOCAL session_replication_role = replica")
                    self.assertNotEqual(target.execute(sql).rowcount, 0, "the fault changed nothing")
                    got = check()
                    self.assertFalse(got["correct"])
                    self.assertIn(expected, {f["check"] for f in got["findings"] if f["class"] == "LOAD"})
                target.rollback()

    def test_a_change_in_any_column_is_noticed(self):
        words = ["'WAREHOUSE'", "'RETAIL'", "'SERVICE'", "'GOODS'", "'DRAFT'", "'NATIVE'", "'IN'", "'OUT'", "'SALE'", "'PURCHASE'", "'VALUE'",
                 "'NONE'", "'QUANTITY'", "'INITIAL'", "'FIX'", "'EUR'", "'RSD'", "'PARTNER'", "'EVERYONE'", "'ITEM'", "'ALL_ITEMS'", "'PAYABLE'",
                 "'ADVANCE_PAID'", "'ADVANCE_RECEIVED'"]
        with self.opened("defects") as (target, check):
            checks = target.execute("SELECT conrelid::regclass::text, conname FROM pg_constraint WHERE contype = 'c'").fetchall()
            for table, column, kind in target.execute("SELECT table_name, column_name, data_type FROM information_schema.columns WHERE "
                                                      "table_schema = 'public' ORDER BY 1, ordinal_position").fetchall():
                if f"{table}.{column}" in NOT_COMPARED or not target.execute(f"SELECT 1 FROM {table} LIMIT 1").fetchone():
                    continue
                values = {"boolean": [f"NOT {column}"], "date": [f"COALESCE({column}, '2026-01-01') + 1"],
                          "timestamp without time zone": [f"{column} + interval '1 second'"]}.get(kind) or (
                    [f"COALESCE({column}, '') || 'x'", "'x'", *words] if "char" in kind
                    else [f"COALESCE({column}, 0) + 1", f"{column} - 1", f"{column} + 1000000", "9"])
                with self.subTest(f"{table}.{column}"):
                    changed = 0
                    for value in values:
                        try:
                            target.execute("SET LOCAL session_replication_role = replica")
                            for owner, rule in checks:  # a column that may only change together with another one
                                if owner == table:
                                    target.execute(f'ALTER TABLE {table} DROP CONSTRAINT "{rule}"')
                            changed = target.execute(f"UPDATE {table} SET {column} = {value} WHERE ctid = (SELECT ctid FROM {table} "
                                                     f"WHERE {column} IS DISTINCT FROM {value} LIMIT 1)").rowcount
                        except self.psycopg.Error:
                            changed = 0
                        if changed:
                            break
                        target.rollback()
                    self.assertEqual(changed, 1, "no other value was accepted")
                    self.assertFalse(check()["correct"])
                target.rollback()

    def test_every_message_is_checked(self):
        with self.opened("defects") as (target, check):
            codes = target.execute("SELECT code, MIN(id) FROM import_issue GROUP BY 1 ORDER BY 1").fetchall()
            for code, number in codes:
                for sql in (f"DELETE FROM import_issue WHERE id = {number}",
                            f"UPDATE import_issue SET source_id = source_id + 500000000 WHERE id = {number}"):
                    with self.subTest(sql[:6] + code):
                        self.assertEqual(target.execute(sql).rowcount, 1)
                        self.assertFalse(check()["correct"])
                    target.rollback()

    def test_the_day_decides_what_counts(self):
        self.database("o_later")
        self.make("clean", dt.date(2026, 7, 1), "later")
        got = self.result("clean", "later")
        self.assertEqual([got["count"][c] for c in ("LOAD", "ACIS", "HELD")], [0, 0, 0], got["findings"][:5])
        with self.checker.open_target(PORT, DATABASE + "o_later") as target:
            self.assertEqual(target.execute("SELECT COUNT(*) FROM open_item WHERE partner_id = 8").fetchone(), (0,))  # paid on 20 June
            self.assertEqual(target.execute("SELECT COUNT(*) FROM document WHERE partner_id = 7").fetchone(), (1,))   # ordered on 16 June
            self.assertEqual(target.execute("SELECT COUNT(*) FROM stock_reservation").fetchone(), (5,))

    def test_a_day_on_which_no_offer_is_valid_any_more(self):
        for name in ("clean", "defects"):
            self.database("o_2027")
            self.make(name, dt.date(2027, 1, 1), "2027")
            got = self.result(name, "2027")
            self.assertEqual(got["count"]["LOAD"], 0, got["findings"][:5])
            with self.checker.open_target(PORT, DATABASE + "o_2027") as target:
                self.assertEqual(target.execute("SELECT COUNT(*) FROM price_rule").fetchone()[0], 0 if name == "clean" else mock.ANY)

    def changed(self, name, *statements):
        """A copy of a sample in which these statements were run."""
        from harness.bench import connect
        self.source[name] = str(Path(self.folder.name, f"{name}.fdb"))
        shutil.copyfile(self.source["clean"], self.source[name])
        connection = connect(Path(self.source[name]))
        for sql in statements:
            connection.cursor().execute(sql)
        connection.commit()
        connection.close()

    def test_a_staging_database_of_another_copy_is_refused(self):
        self.changed("newer", "UPDATE ARTIKAL SET NAZIV = 'RENAMED' WHERE ID = 5")
        self.database("o_newer")
        with self.assertRaisesRegex(SystemExit, "not a correct load"):
            self.make("newer", staging="clean")
        got = self.checker.check(self.source["newer"], DATABASE + "s_clean", DATABASE + "o_clean", PORT, WALK)
        self.assertFalse(got["correct"])

    def test_what_the_staging_load_held_back_blocks_the_opening(self):
        self.changed("held", "UPDATE ARTIKAL SET JEDINICA_MERE_ID = NULL WHERE ID = 58")
        self.database("s_held")
        self.migrate.migrate(self.source["held"], DATABASE + "s_held", PORT, WALK)
        self.database("o_held")
        self.make("held")
        got = self.result("held")
        self.assertTrue(got["correct"], got["findings"][:5])
        self.assertFalse(got["nothing_blocked"])

    def test_a_closed_ledger_is_not_taken_for_a_settled_one(self):
        for what, *statements in (
                ("all amounts 0", "UPDATE FIN_NALOG_DNEVNIK SET DUGUJE = 0, POTRAZUJE = 0"),
                ("no ledger", "DELETE FROM FIN_NALOG_DNEVNIK"),
                ("closed by one row that is linked to nothing",  # account 11 is that of partner 6, who owes 600
                 "UPDATE FIN_NALOG_DNEVNIK SET KONTO_ID = 11, DUGUJE = 0, POTRAZUJE = 600, DATUM = '2026-06-14', ZAGLAVLJE_ID = 0, "
                 "ID_REDA_ZA_ZATVARANJE = 0 WHERE ID = (SELECT MIN(ID) FROM FIN_NALOG_DNEVNIK WHERE KONTO_ID <> 11)",
                 "DELETE FROM FIN_NALOG_DNEVNIK WHERE KONTO_ID <> 11")):
            with self.subTest(what):
                self.changed("closed", *statements)
                self.database("o_closed")
                self.make("closed", staging="clean")
                got = self.checker.check(self.source["closed"], DATABASE + "s_clean", DATABASE + "o_closed", PORT, WALK)
                self.assertEqual((got["correct"], got["nothing_blocked"]), (True, False), got["findings"][:5])
                self.assertIn("BLOCK LEDGER_HAS_NOTHING_OPEN", got["figures"]["messages"])

    def test_a_wrong_staging_database_or_a_full_target_is_refused(self):
        self.database("o_refused")
        with self.assertRaises(SystemExit):
            self.make("clean", target="refused", staging="initial")
        with self.assertRaises(SystemExit):
            self.make("clean")
        with mock.patch.object(self.opening, "BALANCE", "SELECT 1 / 0"), self.assertRaises(self.psycopg.Error):
            self.make("clean", target="refused")
        with self.checker.open_target(PORT, DATABASE + "o_refused") as target:
            self.assertEqual(target.execute("SELECT COUNT(*) FROM pg_tables WHERE schemaname = 'public'").fetchone(), (0,))

    def test_orders_and_unpaid_amounts_do_not_change_the_load_of_the_history(self):
        import reconcile
        for name in ("clean", "initial"):
            got = reconcile.reconcile(self.source[name], DATABASE + "s_" + name, PORT, WALK)
            self.assertEqual(got["count"]["LOAD"], 0, got["findings"][:5])


if __name__ == "__main__":
    unittest.main()
