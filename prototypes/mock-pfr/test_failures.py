"""PFR-PROTOCOL.md section 11, F-rows that a mock can show, card states, transport rules."""
import gc
import re
import shutil
import sqlite3
import threading
import unittest
import warnings
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

from mock_pfr import MARKS, RATES, Card, MockPfr
from pfr_client import REJECT_CODES, Client, Store
from support import EARLIER, UID, Rig, cash, closing, problems, sale
from wire import NotLoopback, dumps, loads


class Case(unittest.TestCase):
    def rig(self, **settings):
        rig = Rig(**settings)
        self.addCleanup(rig.close)
        return rig


class Safety(Case):
    def test_only_loopback(self):
        store = Store(":memory:")
        self.addCleanup(store.close)
        for host in ("0.0.0.0", "", "192.0.2.1", "::", "localhost", "example.invalid", "127.0.0.1.example.invalid"):
            with self.subTest(host=host):
                with self.assertRaises(NotLoopback):
                    MockPfr(host)
                with self.assertRaises(ValueError):
                    Client(store, f"http://[{host}]:1" if ":" in host else f"http://{host}:1", UID, start=0)
        with self.assertRaises(ValueError):
            Client(store, "https://127.0.0.1:1", UID, start=0)

    def test_server_listens_on_loopback_and_a_free_port(self):
        host, port = self.rig().mock.server.server_address[:2]
        self.assertEqual(host, "127.0.0.1")
        self.assertGreater(port, 0)

    def test_no_other_host_in_these_files(self):
        zones = "rs|com|org|net|eu|io|gov|ba|me|hr"
        pattern = r"https?://([\w.\-]+)|\b((?:[\w\-]+\.)+(?:%s)\b(?!\())|\b((?:\d+\.){3}\d+)\b" % zones

        def hosts(text):
            return {"".join(m) for m in re.findall(pattern, text)}
        self.assertEqual(hosts("ask " + ".".join(("tap", "purs", "gov", "rs")) + " now"), {".".join(("tap", "purs", "gov", "rs"))})
        for path in Path(__file__).parent.glob("*.*"):
            for host in hosts(path.read_text("utf-8")):
                self.assertTrue(host in ("127.0.0.1", "0.0.0.0", "192.0.2.1") or host.endswith(".invalid"), (path.name, host))

    def test_receipts_are_obvious_dummies(self):
        rig = self.rig()
        rig.issue("S1")
        receipt = loads(rig.mock.ledger[0]["raw"])
        self.assertTrue(receipt["signature"].startswith("MOCK-SIGNATURE-NOT-VALID"))
        self.assertIn(".invalid/", receipt["verificationUrl"])
        self.assertEqual(receipt["tin"], "000000000")

    def test_pin_is_never_stored(self):
        rig = self.rig()
        rig.mock.card.pin = "7391"
        rig.mock.restart()
        self.assertEqual(rig.client.enter_pin("7391"), "0100")
        rig.store.close()
        self.assertNotIn(b"7391", Path(rig.path).read_bytes())
        rig.store = None
        rig.reopen()


class Transport(Case):
    def test_exactly_one_post_whatever_happens(self):
        for fault in ("before_read", "before_sign", "after_sign", "half_reply", ("http", 302), ("http", 503), ("code", "2820")):
            with self.subTest(fault=fault):
                rig = self.rig()
                rig.mock.faults.append(fault)
                self.assertEqual(rig.issue("S1"), "UNKNOWN")
                rig.run("recover", "S1")
                self.assertEqual(len(rig.mock.posts()), 1)

    def test_f02_reply_after_the_timeout(self):
        rig = self.rig(client={"timeout": 0.2})
        rig.mock.faults.append("late_reply")
        self.assertEqual(rig.issue("S1"), "UNKNOWN")
        self.assertEqual(rig.run("recover", "S1"), "SIGNED")
        rig.mock.release_replies.set()
        self.assertEqual((len(rig.mock.posts()), problems(rig)), (1, []))

    def test_every_code_of_section_7(self):
        listed = {"1300", "1999", "2220", "2820", "2899", "4711"} | REJECT_CODES
        for code in sorted(listed):
            for signed in (False, True):
                with self.subTest(code=code, signed=signed):
                    rig = self.rig()
                    rig.mock.faults.append(("code_signed" if signed else "code", code))
                    state = rig.issue("S1")
                    if signed and code in REJECT_CODES:
                        self.assertEqual(state, "SIGNED")  # the lookup corrects the false code
                    else:
                        self.assertEqual(state, "REJECTED" if code in REJECT_CODES else "UNKNOWN")
                    rig.drain()
                    self.assertEqual((problems(rig), len(rig.mock.signed_for("S1"))), ([], 1))

    def test_classification_needs_every_code_to_be_a_rejection(self):
        def kind(status, *codes):
            return Client._classify(status, dumps({"modelState": [{"property": "x", "errors": list(codes)}]}).encode())[0]
        self.assertEqual(kind(400, "2310", "2800"), "rejected")
        self.assertEqual(kind(400, "2310", "1300"), "unknown")
        self.assertEqual(kind(400), "unknown")
        self.assertEqual(kind(500, "2310"), "unknown")
        self.assertEqual(kind(200, "2310"), "unknown")
        for state in (["2310"], [{"errors": None}], [{"errors": ["2310"]}, {"errors": None}], "2310", None):
            self.assertEqual(Client._classify(400, dumps({"modelState": state}).encode())[0], "unknown", state)
        self.assertEqual(kind(409, "2310"), "unknown")
        self.assertEqual(Client._classify(400, b"")[0], "unknown")

    def test_unreadable_answers_are_unknown_or_not_ready(self):
        rig = self.rig()
        rig.issue("S1")
        good = loads(rig.mock.ledger[0]["raw"])
        self.assertEqual(Client._classify(200, dumps(dict(good, totalAmount="1200.00")).encode())[0], "receipt")
        for change in ({"totalAmount": "abc"}, {"totalAmount": []}, {"totalCounter": "101"}, {"totalCounter": True},
                       {"journal": 5}, {"sdcDateTime": "yesterday"}):
            self.assertEqual(Client._classify(200, dumps(dict(good, **change)).encode())[0], "unknown", change)
        status = rig.mock._status()
        for change in ({"sdcDateTime": status["sdcDateTime"][:19]}, {"sdcDateTime": None}, {"currentTaxRates": None},
                       {"gsc": "0100"}, {"currentTaxRates": {"groupId": 1, "taxCategories": [None]}}):
            rig.mock._status = lambda change=change: dict(status, **change)
            self.assertEqual(rig.issue("S2"), "NotReady", change)
        self.assertEqual(len(rig.mock.posts()), 1)

    def test_warning_codes_in_the_second_list_block_too(self):
        rig = self.rig()
        for code in ("1999", "2210"):
            rig.mock.mssc_codes = [code]
            self.assertEqual((rig.issue("S1"), rig.mock.posts()), ("NotReady", []))

    def test_error_reply_is_kept(self):
        rig = self.rig()
        rig.mock.faults.append(("code", "2310"))
        rig.issue("S1")
        att = rig.client._attempt("S1")
        self.assertEqual((att["http"], bytes(att["reply"])), (400, b"2310"))

    def test_what_a_repeated_request_id_does(self):
        """The three product variants, sent directly: the reason why the client never repeats."""
        for repeat, signatures in (("signs_again", 2), ("returns_first", 1), ("rejects", 1)):
            with self.subTest(repeat=repeat):
                rig = self.rig(repeat=repeat)
                att = {"op": "X", "body": dumps(sale()).encode(), "request_id": "a" * 32}
                rig.client._post(att)
                rig.client._post(att)
                self.assertEqual(len(rig.mock.ledger), signatures)

    def test_money_is_exact(self):
        rig = self.rig()
        rig.issue("S1", sale("99.99", "Е"))
        receipt = loads(rig.store.one("SELECT raw FROM receipt")["raw"])
        self.assertEqual((receipt["totalAmount"], receipt["taxItems"][0]["amount"]), (Decimal("99.99"), Decimal("9.0900")))
        with self.assertRaises(TypeError):
            dumps({"amount": 0.1})


class CardAndPin(Case):
    def test_f08_removed_before_a_sale(self):
        rig = self.rig()
        card = rig.mock.remove_card()
        self.assertEqual(rig.issue("S1"), "NotReady")
        self.assertEqual((rig.mock.posts(), rig.client.state("S1")), ([], None))
        rig.mock.insert_card(card)
        self.assertEqual(rig.issue("S1"), "NotReady")  # the PIN is required again
        rig.pin()
        self.assertEqual(rig.issue("S1"), "SIGNED")

    def test_f09_removed_during_a_request(self):
        for fault, expected in (("card_out_before_sign", "HUMAN_REVIEW"), ("card_out_after_sign", "SIGNED")):
            with self.subTest(fault=fault):
                rig = self.rig()
                rig.mock.faults.append(fault)
                self.assertEqual(rig.issue("S1"), "UNKNOWN")
                self.assertEqual(rig.run("recover", "S1"), "UNKNOWN")  # no card: keep waiting
                rig.mock.insert_card(rig.mock.taken_card)
                rig.pin()
                self.assertEqual(rig.run("recover", "S1"), expected)
                rig.drain()
                self.assertEqual((problems(rig), len(rig.mock.signed_for("S1"))), ([], 1))

    def test_f10_other_card_with_an_open_attempt(self):
        rig = self.rig()
        rig.mock.faults.append("card_out_after_sign")
        rig.issue("S1")
        rig.mock.insert_card(Card("MOCKSE02", 700))
        rig.mock.pin_ok = True
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")
        self.assertEqual(rig.issue("S2"), "Busy")
        rig.drain()
        self.assertEqual((problems(rig), len(rig.mock.signed_for("S1"))), ([], 1))

    def test_wrong_card_without_an_open_attempt(self):
        rig = self.rig()
        rig.mock.insert_card(Card("MOCKSE02", 700))
        rig.mock.pin_ok = True
        self.assertEqual(rig.issue("S1"), "NotReady")
        self.assertEqual(rig.mock.posts(), [])

    def test_wrong_pin_stops_after_two_and_the_card_can_lock(self):
        for status in ("423", "200"):
            with self.subTest(http=status):
                rig = self.rig(wrong_pin=status)
                rig.mock.restart()
                self.assertEqual([rig.run("enter_pin", "1111") for _ in range(3)], ["2100", "2100", "NotReady"])
                self.assertEqual(rig.mock.card.pin_failures, 2)  # the third never reached the card
                rig.reopen()
                self.assertEqual(rig.run("enter_pin", "1111"), "NotReady")  # a restart does not reset the count
                self.assertEqual(rig.run("enter_pin", "1111", manager=True), "2100")
                self.assertEqual(rig.run("enter_pin", "0000", manager=True), "NotReady")  # one attempt, not more
                self.assertEqual((rig.mock.card.pin_failures, rig.mock.card.locked), (3, False))
                self.assertEqual(rig.issue("S1"), "NotReady")
                self.assertEqual(rig.mock.posts(), [])

    def test_pin_attempt_is_counted_before_it_is_sent(self):
        rig = self.rig()
        rig.mock.restart()
        http = rig.client._http

        def crash(method, path, *rest):
            http(method, path, *rest)
            raise KeyboardInterrupt
        rig.client._http = crash
        with self.assertRaises(KeyboardInterrupt):
            rig.client.enter_pin("1111")
        rig.reopen()
        self.assertEqual(rig.client._element()["pin_failures"], rig.mock.card.pin_failures)
        card = rig.mock.remove_card()
        self.assertEqual(rig.run("enter_pin", "1111"), "1300")
        self.assertEqual(rig.client._element()["pin_failures"], 1)  # no card has counted this one
        rig.mock.insert_card(card)
        card.locked = True
        self.assertEqual(rig.run("enter_pin", "0000"), "2110")

    def test_f06_restart_with_nothing_open(self):
        rig = self.rig()
        rig.mock.restart()
        self.assertEqual(rig.issue("S1"), "NotReady")
        self.assertEqual(rig.run("enter_pin", "0000"), "0100")
        self.assertEqual(rig.issue("S1"), "SIGNED")

    def test_f11_limit(self):
        rig = self.rig()
        rig.mock.card.limit = Decimal("4000")
        self.assertEqual([rig.issue(k) for k in ("S1", "S2", "S3")], ["SIGNED"] * 3)  # 1400 only warns
        self.assertEqual(rig.issue("S4"), "SIGNED")
        self.assertEqual(rig.issue("S5"), "NotReady")  # 2210 in the status: nothing is sent
        rig.mock.readout()
        self.assertEqual(rig.issue("S5"), "SIGNED")
        self.assertEqual(problems(rig), [])

    def test_f11_limit_reached_between_status_and_post(self):
        rig = self.rig()
        rig.mock.faults.append(("code", "2210"))
        self.assertEqual(rig.issue("S1"), "REJECTED")
        self.assertIn(("S1", "REJECTED"), rig.client.open_items())
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "SIGNED")
        self.assertEqual(problems(rig), [])


class Failures(Case):
    def test_f01_not_reachable(self):
        rig = self.rig()
        rig.armed = "intent_saved"
        rig.issue("S1")
        rig.own_mock = False
        rig.mock.close()
        self.assertEqual(rig.issue("S2"), "Busy")
        self.assertEqual(rig.run("send", "S1"), "NotReady")
        with rig.store.lock:  # the PFR stops after the status check
            self.assertEqual(rig.client._send(rig.client._attempt("S1")), "INTENT_SAVED")
        self.assertEqual(rig.mock.ledger, [])

    def test_f03_f05_offline_keeps_issuing(self):
        rig, centre = self.rig(), {}
        rig.mock.extra_codes = ["0220"]

        def vpn_down(number, raw):
            raise OSError("no VPN")
        self.assertEqual(rig.issue("S1"), "SIGNED")
        with self.assertRaises(OSError):
            rig.client.sync(vpn_down)
        self.assertEqual(rig.issue("S2"), "SIGNED")
        rig.client.sync(centre.setdefault)
        self.assertEqual(len(centre), 2)

    def test_f12_f13_clock(self):
        rig = self.rig()
        rig.mock.clock_offset = timedelta(minutes=3)
        self.assertEqual(rig.issue("S1"), "NotReady")
        rig.mock.clock_offset = timedelta(0)
        rig.mock.extra_codes = ["1999"]
        self.assertEqual(rig.issue("S1"), "NotReady")
        rig.mock.extra_codes = []
        rig.client.now = lambda: datetime.now(timezone.utc) - timedelta(minutes=3)
        self.assertEqual(rig.issue("S1"), "NotReady")
        self.assertEqual(rig.mock.posts(), [])

    def test_f14_rates_changed_before_sending(self):
        rig = self.rig()
        rig.mock.switch_rates()
        self.assertEqual(rig.run("issue", "S1", sale(), rates=1), "NotReady")
        self.assertEqual(rig.mock.posts(), [])
        self.assertEqual(rig.run("issue", "S1", sale("1210.00"), rates=2), "SIGNED")

    def test_f15_rates_changed_during_sending(self):
        rig = self.rig()
        rig.mock.faults.append("rates_switch")
        self.assertEqual(rig.issue("S1"), "SIGNED")
        self.assertIsNotNone(rig.store.one("SELECT 1 FROM history WHERE op='S1' AND state='ALERT'"))

    def test_f16_two_tills_on_one_pfr(self):
        rig, results = self.rig(), {}

        def till(name, price):
            for i in range(10):
                results[f"{name}-{i}"] = rig.client.issue(f"{name}-{i}", sale(f"{price + i}.00"), till=name)
        threads = [threading.Thread(target=till, args=args) for args in (("T1", 100), ("T2", 200))]
        [t.start() for t in threads]
        [t.join(20) for t in threads]
        self.assertEqual((len(results), set(results.values())), (20, {"SIGNED"}))
        rig.deliver()
        self.assertEqual((len(rig.mock.ledger), problems(rig), rig.client.reconcile()), (20, [], []))

    def test_f16_second_till_waits_while_the_first_is_unknown(self):
        rig = self.rig()
        rig.mock.faults.append("after_sign")
        self.assertEqual(rig.run("issue", "A", sale(), till="T1"), "UNKNOWN")
        self.assertEqual(rig.run("issue", "B", sale(), till="T2"), "Busy")
        self.assertEqual(rig.run("issue", "A", sale(), till="T2"), "UNKNOWN")  # the same sale on another till
        self.assertEqual(rig.run("recover", "A"), "SIGNED")
        self.assertEqual(rig.run("issue", "B", sale(), till="T2"), "SIGNED")
        self.assertEqual((len(rig.mock.posts()), problems(rig)), (2, []))

    def test_f16_second_issuing_service_cannot_open_the_store(self):
        rig = self.rig()
        with warnings.catch_warnings(record=True) as leaks:
            warnings.simplefilter("always")
            with self.assertRaises(sqlite3.OperationalError):
                Store(rig.path)
            gc.collect()
        self.assertEqual([str(w.message) for w in leaks], [])

    def foreign(self, rig):
        rig.client._post({"op": "FOREIGN", "body": dumps(sale()).encode(), "request_id": "f" * 32})

    def test_f17_foreign_program_nothing_open(self):
        rig = self.rig()
        rig.issue("S1")
        self.foreign(rig)
        self.assertEqual(rig.issue("S2"), "Blocked")
        self.assertIn((102, "UNEXPLAINED"), rig.client.open_items())
        rig.drain()
        self.assertEqual(rig.issue("S2"), "SIGNED")

    def test_f17_foreign_program_with_an_open_attempt(self):
        rig = self.rig(lookup="always_empty")
        rig.mock.faults.append("after_sign")
        rig.issue("S1")
        self.foreign(rig)
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")
        self.assertEqual(rig.run("decide_not_signed", "S1", "Test Manager", "guess", "card", 102), "Conflict")
        self.assertEqual(rig.run("decide_not_signed", "S1", "Test Manager", "typo", "card", 1020), "Conflict")
        self.assertNotIn((103, "UNEXPLAINED"), rig.client.open_items())  # the typed number has created nothing
        rig.drain()
        self.assertEqual((rig.client.state("S1"), len(rig.mock.signed_for("S1"))), ("SIGNED", 1))

    def test_f17_one_foreign_receipt_looks_like_ours(self):
        """Limit of the counter: +1 is only assumed to be ours, so the operation stays open until the data is here."""
        rig = self.rig()
        rig.mock.faults.append("before_sign")
        rig.issue("S1")
        self.foreign(rig)
        self.assertEqual(rig.run("recover", "S1"), "SIGNED_NOT_RECOVERED")
        self.assertIn(("S1", "SIGNED_NOT_RECOVERED"), rig.client.open_items())
        rig.drain()  # the manager sees that the number belongs to another sale
        self.assertEqual((rig.client.state("S1"), len(rig.mock.signed_for("S1"))), ("SIGNED", 1))

    def test_f18_printer_failure(self):
        rig, paper = self.rig(), []

        def broken(text):
            raise OSError("paper jam")
        rig.issue("S1")
        rig.client.print_receipt("S1", broken)
        self.assertEqual((rig.client.state("S1"), rig.client.print_state("S1")), ("SIGNED", "FAILED"))
        rig.client.print_receipt("S1", paper.append)
        self.assertEqual((len(paper), len(rig.mock.posts())), (1, 1))

    def test_f19_same_operation_twice(self):
        rig = self.rig()
        self.assertEqual([rig.issue("S1"), rig.issue("S1")], ["SIGNED", "SIGNED"])
        self.assertEqual(rig.run("issue", "S1", sale("1.00")), "Conflict")
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "Conflict")
        self.assertEqual(len(rig.mock.posts()), 1)

    def test_f20_reply_of_another_sale(self):
        rig = self.rig()
        rig.mock.faults.append("other_receipt")
        self.assertEqual(rig.issue("S1"), "HUMAN_REVIEW")
        self.assertIn((UID, "BLOCKED"), rig.client.open_items())
        rig.drain()
        self.assertEqual((problems(rig), len(rig.mock.signed_for("S1"))), ([], 1))

    def test_f20_reply_is_an_older_receipt_with_the_same_total(self):
        rig = self.rig()
        rig.issue("S1")
        rig.mock.faults.append("older_receipt")
        self.assertEqual(rig.issue("S2"), "HUMAN_REVIEW")  # only the baseline shows the difference
        rig.drain()
        self.assertEqual((problems(rig), len(rig.mock.signed_for("S2"))), ([], 1))

    def test_no_new_attempt_while_the_first_is_not_finished(self):
        rig = self.rig()
        rig.mock.faults.append("before_sign")
        rig.issue("S1")
        for state in ("UNKNOWN", "HUMAN_REVIEW"):
            self.assertEqual(rig.client.state("S1"), state)
            self.assertEqual(rig.run("new_attempt", "S1", sale()), "Conflict")
            rig.run("recover", "S1")
        self.assertEqual(len(rig.mock.posts()), 1)

    def test_database_refuses_a_second_open_or_signed_attempt(self):
        rig = self.rig()
        rig.mock.faults.append("before_sign")
        rig.issue("S1")
        insert = ("INSERT INTO attempt(op,request_id,body,body_hash,uid,base,state) "
                  "SELECT ?,'x',body,body_hash,uid,base,? FROM attempt LIMIT 1")
        with self.assertRaisesRegex(sqlite3.IntegrityError, "attempt.uid"):
            rig.store.db.execute(insert, ("other", "SENDING"))
        with self.assertRaisesRegex(sqlite3.IntegrityError, "attempt.op"):
            rig.store.db.execute(insert, ("S1", "SIGNED"))
        with self.assertRaises(sqlite3.IntegrityError):
            rig.store.db.execute("DELETE FROM history")

    def test_f21_store_restored_from_an_old_copy(self):
        rig = self.rig()
        rig.issue("S1")
        rig.store.close()
        shutil.copy(rig.path, rig.path + ".bak")
        rig.store = None
        rig.reopen()
        rig.issue("S2")
        rig.store.close()
        shutil.copy(rig.path + ".bak", rig.path)
        rig.store = None
        rig.reopen()
        self.assertIsNone(rig.client.state("S2"))
        self.assertIn(("number unknown to the ERP", 102), rig.client.reconcile())
        self.assertEqual(rig.issue("S2"), "Blocked")  # the cashier types the lost sale again
        raw = rig.mock.ledger[1]["raw"]
        self.assertEqual(rig.run("decide_signed", "S1", raw, "Test Manager", evidence="journal"), "Conflict")
        self.assertEqual(rig.run("decide_signed", "S2", raw, "Test Manager", evidence="in the L-PFR journal"), "SIGNED")
        self.assertEqual(rig.run("decide_signed", "S9", raw, "Test Manager", evidence="again"), "Conflict")
        self.assertIsNone(rig.run("release", "Test Manager", "102 imported"))
        self.assertEqual(rig.issue("S2"), "SIGNED")  # nothing is sent: the answer comes from the store
        self.assertEqual(rig.client.print_state("S2"), "SENT_TO_PRINTER")  # ask whether the customer has it
        self.assertEqual((len(rig.mock.signed_for("S2")), rig.issue("S3")), (1, "SIGNED"))

    def test_f21_import_for_an_operation_that_the_old_copy_still_plans(self):
        rig = self.rig()
        for key, doc, _ in closing("K1"):
            rig.docs[key] = doc
        rig.client.plan(closing("K1"))
        rig.step("K1/refund")
        rig.store.close()
        shutil.copy(rig.path, rig.path + ".bak")
        rig.store = None
        rig.reopen()
        rig.step("K1/final")
        rig.store.close()
        shutil.copy(rig.path + ".bak", rig.path)
        rig.store = None
        rig.reopen()
        refund, final = (r["raw"] for r in rig.mock.ledger)
        self.assertEqual(rig.step("K1/final"), "Blocked")
        self.assertEqual(rig.run("decide_signed", "K1/final", refund, "Test Manager", evidence="wrong one"), "Conflict")
        self.assertEqual(rig.run("decide_signed", "K1/final", final, "Test Manager", evidence="in the L-PFR journal"), "SIGNED")
        self.assertEqual((rig.step("K1/final"), len(rig.mock.posts())), ("SIGNED", 2))
        self.assertEqual(problems(rig), [])

    def test_f22_disk_full(self):
        rig = self.rig()
        rig.store.db.execute("PRAGMA query_only=ON")
        with self.assertRaises(sqlite3.Error):
            rig.client.issue("S1", sale())
        self.assertEqual(rig.mock.posts(), [])

    def test_f22_disk_full_after_sending(self):
        rig = self.rig()

        def fill(point):
            if point == "reply_received":
                rig.store.db.execute("PRAGMA query_only=ON")
        rig.client.hook = fill
        rig.docs["S1"] = sale()
        with self.assertRaises(sqlite3.Error):
            rig.client.issue("S1", sale())
        self.assertEqual(rig.client.open_items(), [("S1", "SENDING")])
        rig.store.db.execute("PRAGMA query_only=OFF")
        self.assertEqual(rig.run("recover", "S1"), "SIGNED")
        self.assertEqual((len(rig.mock.posts()), problems(rig)), (1, []))

    def test_f23_unclear_commit(self):
        for point, first in (("signed_saved", "SIGNED"), ("before_commit", "UNKNOWN")):
            with self.subTest(point=point):
                rig = self.rig()

                def fail(p, point=point):
                    if p == point:
                        rig.client.hook = lambda _: None
                        raise sqlite3.OperationalError("disk I/O error")
                rig.client.hook = fail
                self.assertEqual(rig.client.issue("S1", sale()), first)
                self.assertEqual(rig.run("recover", "S1"), "SIGNED")
                self.assertEqual(len(rig.mock.ledger), 1)

    def test_f24_pfr_dies_with_an_open_attempt(self):
        rig, spare = self.rig(), MockPfr()
        self.addCleanup(spare.close)
        spare.card = Card("MOCKSE02", 700)
        rig.mock.faults.append("after_sign")
        rig.issue("S1")
        rig.own_mock = False
        rig.mock.close()
        self.assertEqual(rig.run("recover", "S1"), "UNKNOWN")
        rig.client.escalate("S1", "Test Manager", "device is dead")
        other = Client(rig.store, spare.url, "MOCKSE02", start=700)
        self.assertEqual(other.issue("S2", sale()), "SIGNED")
        self.assertEqual(other.issue("S1", sale()), "HUMAN_REVIEW")  # this sale stays with the dead device
        self.assertEqual(len(spare.ledger), 1)
        for source, last in (("ESF", 100), ("device journal", 99)):
            self.assertEqual(rig.run("decide_not_signed", "S1", "Test Manager", "nothing there", source, last), "Conflict")
        # The same card in a spare device shows the number, and it has moved.
        self.assertEqual(rig.run("decide_not_signed", "S1", "Test Manager", "nothing there", "card", 101), "Conflict")
        self.assertIn((101, "UNEXPLAINED"), rig.client.open_items())

    def test_f25_wrong_receipt_is_cancelled_by_refund(self):
        rig = self.rig()
        rig.issue("S1")
        self.assertEqual(rig.issue("S1/cancel", sale(transactionType=1)), "NotReady")  # no reference
        rig.docs["S1/cancel"] = sale(transactionType=1, referentDocumentNumber="@S1")
        self.assertEqual(rig.issue("S1/cancel"), "SIGNED")
        self.assertEqual(problems(rig), [])


class LateReceipt(Case):
    """A receipt appears after the attempt was closed as REJECTED or NOT_SIGNED."""

    def attach(self, rig, key="S1"):
        raw = rig.mock.signed_for(key)[0]["raw"]
        self.assertEqual(rig.issue("S2"), "Blocked")
        rig.run("reopen", key, "Test Manager", "101 is in the journal")
        self.assertEqual(rig.client.state(key), "HUMAN_REVIEW")
        self.assertEqual(rig.run("decide_signed", key, raw, "Test Manager"), "SIGNED")
        rig.run("release", "Test Manager", "101 belongs to " + key)
        self.assertEqual((rig.issue("S2"), len(rig.mock.signed_for(key)), problems(rig)), ("SIGNED", 1, []))

    def late(self, rig):
        rig.client.settle = rig.options["settle"] = lambda: None
        rig.mock.faults.append("late_sign")
        rig.issue("S1")
        rig.run("recover", "S1")

    def test_after_not_signed(self):
        rig = self.rig(client={"counter_proof": True})
        self.late(rig)
        self.assertEqual(rig.run("reopen", "S1", "Test Manager", "a feeling"), "Conflict")
        rig.mock.finish_late()
        self.attach(rig)

    def test_after_a_false_rejection_that_the_number_did_not_show(self):
        rig = self.rig(lookup="always_empty", last_number="delayed")
        rig.mock.faults.append(("code_signed", "2804"))
        self.assertEqual(rig.issue("S1"), "REJECTED")
        for _ in range(3):
            rig.client._status()
        self.attach(rig)

    def test_false_rejection_is_not_believed_when_the_number_moved(self):
        rig = self.rig(lookup="always_empty")
        rig.mock.faults.append(("code_signed", "2804"))
        self.assertEqual(rig.issue("S1"), "UNKNOWN")
        self.assertEqual(rig.run("recover", "S1"), "SIGNED_NOT_RECOVERED")

    def test_number_of_another_sale_cannot_be_taken(self):
        rig = self.rig(client={"counter_proof": True})
        self.late(rig)
        self.assertEqual(rig.issue("S0"), "SIGNED")  # 101
        rig.mock.finish_late()  # 102
        self.assertEqual(rig.issue("S2"), "Blocked")
        rig.run("reopen", "S1", "Test Manager", "102 is unexplained")
        self.assertEqual(rig.run("decide_exists", "S1", 101, "Test Manager", "typo"), "Conflict")
        self.assertIsNone(rig.run("decide_exists", "S1", 102, "Test Manager", "journal"))
        self.assertEqual(problems(rig), [])

    def test_receipt_of_an_earlier_attempt(self):
        """The first attempt is signed late, and the second one has other content."""
        rig = self.rig(client={"counter_proof": True})
        self.late(rig)
        first = rig.client._attempt("S1")["request_id"]
        rig.mock.faults.append(("code", "2804"))
        self.assertEqual(rig.run("new_attempt", "S1", sale("1100.00")), "REJECTED")
        rig.mock.finish_late()
        raw = rig.mock.ledger[0]["raw"]
        self.assertEqual(rig.issue("S2"), "Blocked")
        rig.run("reopen", "S1", "Test Manager", "101", first)
        self.assertEqual(rig.run("decide_signed", "S1", raw, "Test Manager"), "SIGNED")
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "Conflict")
        self.assertEqual(problems(rig), [])


class LastNumber(Case):
    """Section 6: format of lastInvoiceNumber, a new card, a product that does not deliver it."""

    def test_new_card(self):
        for form in ("absent", "null", "empty", "0"):
            with self.subTest(form=form):
                rig = self.rig(client={"start": 0}, new_card=form)
                rig.mock.card.counter = 0
                rig.mock.faults.append("before_sign")
                self.assertEqual(rig.issue("S1"), "UNKNOWN")
                self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")  # empty is no proof during recovery
                rig.drain()
                self.assertEqual((problems(rig), rig.mock.ledger[0]["n"]), ([], 1))

    def test_empty_is_zero_only_on_a_card_registered_as_new(self):
        rig = self.rig(new_card="empty")  # the register says 100
        rig.mock.card.counter = 0
        self.assertEqual((rig.issue("S1"), rig.mock.posts()), ("NotReady", []))

    def test_missing_number_stops_issuing(self):
        rig = self.rig(last_number="missing")
        self.assertEqual((rig.issue("S1"), rig.client.state("S1"), rig.mock.posts()), ("NotReady", None, []))

    def test_number_that_disappears_during_recovery(self):
        rig = self.rig(lookup="always_empty", client={"counter_proof": True})
        rig.mock.faults.append("before_sign")
        rig.issue("S1")
        rig.mock.last_number = "missing"
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")

    def test_formats(self):
        client = self.rig().client
        for bare, number in ((False, None), (True, 7)):  # only for a product that documents it
            client.bare_number = bare
            self.assertEqual([client._number({"lastInvoiceNumber": v}) for v in ("7", 7)], [number, number])
        for value, number in ((f"{UID}-{UID}-7", 7), ("-7", None), (-7, None), (f"{UID}-7", None), (f"MOCKSE02-{UID}-7", None),
                              (f"{UID}-MOCKSE02-7", None), ("", None), (None, None), ("7a", None)):
            self.assertEqual(client._number({"lastInvoiceNumber": value}), number, value)


class Content(Case):
    def test_receipt_must_match_in_every_field(self):
        rig = self.rig()
        rig.docs["S1"] = sale(transactionType=1, **EARLIER)
        rig.issue("S1")
        att, good = rig.client._attempt("S1"), loads(rig.mock.ledger[0]["raw"])
        self.assertIsNone(rig.client._mismatch(att, good))
        for change in ({"invoiceCounterExtension": "ПП"}, {"invoiceCounter": "1/101ПП"}, {"requestedBy": "MOCKSE02"},
                       {"signedBy": "MOCKSE02"}, {"totalAmount": Decimal("1")}, {"totalCounter": 102},
                       {"journal": good["journal"].replace("-90", "-901")}):
            with self.subTest(change=change):
                self.assertIsNotNone(rig.client._mismatch(att, dict(good, **change)))

    def test_esir_number_is_not_our_key(self):
        rig = self.rig()
        rig.issue("S1")
        body = loads(rig.client._attempt("S1")["body"])
        self.assertEqual(body["invoiceNumber"], "000/0.0-MOCK")
        self.assertNotIn("S1", dumps(body))

    def test_reference_carries_the_original_time(self):
        rig = self.rig()
        rig.issue("S1")
        rig.issue("R1", sale(transactionType=1, referentDocumentNumber="@S1"))
        body = loads(rig.client._attempt("R1")["body"])
        self.assertEqual(body["referentDocumentDT"], loads(rig.mock.ledger[0]["raw"])["sdcDateTime"])
        bare = sale(transactionType=1, referentDocumentNumber=f"{UID}-{UID}-90")
        self.assertEqual(rig.issue("R2", bare), "NotReady")  # a refund without the time would get today's rates
        self.assertEqual(rig.issue("R3", sale(referentDocumentDT=EARLIER["referentDocumentDT"])), "NotReady")

    def test_refund_after_a_rate_change_uses_the_old_rates(self):
        rig, old = self.rig(), {"З": Decimal("8")}
        with patch.dict(RATES[1], old):
            rig.issue("S1", sale(label="З"))
            rig.mock.switch_rates()
            self.assertEqual(rig.issue("S2", sale(label="З")), "NotReady")  # not a label of today
            self.assertEqual(rig.issue("R1", sale(label="З", transactionType=1, referentDocumentNumber="@S1")), "SIGNED")
            self.assertEqual(loads(rig.mock.ledger[1]["raw"])["taxGroupRevision"], 1)
        self.assertIsNone(rig.store.one("SELECT 1 FROM history WHERE state='ALERT'"))
        self.assertEqual(problems(rig), [])

    def test_sale_that_refers_to_a_receipt_from_before_a_rate_change_stops(self):
        rig = self.rig()
        self.assertEqual(rig.issue("A1", sale("50.00", invoiceType=4)), "SIGNED")
        self.assertEqual(rig.issue("A2", sale("50.00", invoiceType=4, referentDocumentNumber="@A1")), "SIGNED")
        rig.mock.switch_rates()
        self.assertEqual(rig.issue("A3", sale("50.00", invoiceType=4, referentDocumentNumber="@A2")), "NotReady")
        self.assertEqual(len(rig.mock.posts()), 2)

    def test_payments_and_change(self):
        def pay(*parts):
            return sale("349.90", payment=[{"amount": Decimal(a), "paymentType": t} for a, t in parts])
        rig = self.rig()
        self.assertEqual(rig.issue("S1", pay(("200.00", 1), ("200.00", 2))), "SIGNED")  # 50.10 change
        self.assertEqual(rig.issue("S2", pay(("349.89", 1))), "NotReady")
        self.assertEqual(rig.issue("S3", pay(("400.00", 2))), "NotReady")
        self.assertEqual(len(rig.mock.ledger), 1)
        for name, kind in (("R", {"transactionType": 1}), ("A", {"transactionType": 1, "invoiceType": 4})):
            for amount in ("349.89", "400.00"):  # change exists only on a sale
                self.assertEqual(rig.issue(name + amount, sale("349.90", payment=cash(amount), **kind, **EARLIER)), "NotReady")
        self.assertEqual(rig.issue("N1", sale("10.00", payment=cash("20.00") + [{"amount": Decimal(-10), "paymentType": 2}])), "NotReady")

    def test_final_receipt_after_an_advance(self):
        """120,000 less 80,000 in advance: the customer pays 40,000."""
        for paid, plan in (("40000.00", None), ("50000.00", None), ("39999.99", "NotReady")):
            with self.subTest(paid=paid):
                rig = self.rig()
                self.assertEqual(rig.run("plan", closing("K1", paid)), plan)
                self.assertEqual(rig.client.open_items() == [], plan is not None)  # all or nothing
                if plan is None:
                    rig.docs = {key: doc for key, doc, _ in closing("K1", paid)}
                    rig.drain()
                    self.assertEqual((problems(rig), len(rig.mock.ledger)), ([], 2))

    def test_closing_that_cannot_be_finished_is_stopped_before_the_refund(self):
        rig = self.rig()
        refund, (key, final, after) = closing("K1")
        total = [dict(final["items"][0], totalAmount=Decimal("80000.00"))]
        for change in ({"items": total, "payment": cash("0")},  # fully prepaid: the payment line is an open question
                       {"items": [dict(total[0], totalAmount=Decimal("79999.99"))], "payment": cash("0")},
                       {"referentDocumentNumber": EARLIER["referentDocumentNumber"]}):
            with self.subTest(change=change):
                self.assertEqual(rig.run("plan", [refund, (key, dict(final, **change), after)]), "NotReady")
        self.assertEqual((rig.mock.posts(), rig.client.open_items()), ([], []))

    def test_only_a_stored_refund_of_an_advance_lowers_the_amount_due(self):
        rig = self.rig()
        rig.issue("P1", sale("80.00", invoiceType=1))
        rig.issue("A1", sale("80.00", invoiceType=4))
        for reference in ("@P1", "@A1"):
            self.assertEqual(rig.issue("S" + reference, sale("120.00", payment=cash("40.00"), referentDocumentNumber=reference)), "NotReady")
        self.assertEqual(rig.issue("S3", sale("120.00", payment=cash("40.00"), **EARLIER)), "NotReady")

    def test_refund_of_a_sale_after_an_advance_is_an_open_question(self):
        rig = self.rig()
        rig.client.plan(closing("K1"))
        rig.docs = {key: doc for key, doc, _ in closing("K1")}
        rig.drain()
        refund = sale("120000.00", transactionType=1, referentDocumentNumber="@K1/final")
        self.assertEqual((rig.issue("R1", refund), len(rig.mock.posts())), ("NotReady", 2))


class Definitions(Case):
    def test_restart_during_check_reject_is_unknown(self):
        rig = self.rig()
        rig.mock.faults.append(("code", "2310"))
        rig.armed = "check_reject"
        self.assertEqual(rig.issue("S1"), "CRASH")
        self.assertEqual(rig.client.state("S1"), "UNKNOWN")
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")  # not REJECTED: the saved code is only evidence

    def test_lookup_without_a_card_is_no_answer(self):
        rig = self.rig()
        rig.mock.faults.append("after_sign")
        rig.issue("S1")
        rig._card = rig.mock.remove_card()
        self.assertEqual(rig.client._lookup(rig.client._attempt("S1"))[0], "error")

    def test_unknown_type_mark_needs_a_manager_with_evidence(self):
        rig = self.rig()
        with patch.dict(MARKS, {(0, 0): "NS"}):  # the mock now prints other letters than the table
            self.assertEqual(rig.issue("S1"), "HUMAN_REVIEW")
        raw = rig.mock.ledger[0]["raw"]
        self.assertEqual(rig.run("decide_signed", "S1", raw, "Test Manager"), "Conflict")
        good = loads(raw)
        for change in ({"totalAmount": Decimal(1)}, {"requestedBy": "MOCKSE02"}, {"invoiceNumber": f"{UID}-{UID}-7"},
                       {"invoiceCounterExtension": "ПР", "invoiceCounter": "1/101ПР"},  # a refund is no sale
                       {"totalCounter": 100, "invoiceNumber": f"{UID}-{UID}-100", "invoiceCounter": "1/100NS"}):
            other = dumps(dict(good, **change)).encode()
            self.assertEqual(rig.run("decide_signed", "S1", other, "Test Manager", "vendor letter"), "Conflict", change)
        self.assertEqual(rig.run("decide_signed", "S1", raw, "Test Manager", "vendor letter 7"), "SIGNED")
        self.assertIn("vendor letter 7", rig.store.one("SELECT note FROM history WHERE state='OTHER_MARK'")["note"])
        self.assertEqual(problems(rig), [])

    def test_manager_knows_only_the_number(self):
        rig = self.rig(lookup="always_empty")
        rig.issue("S0")
        rig.client.counter_proof = False
        rig.mock.faults.append("after_sign")
        rig.issue("S1")
        rig.client._post({"op": "FOREIGN", "body": dumps(sale()).encode(), "request_id": "f" * 32})
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")
        for number in (100, 101, 104, 1020):  # before the baseline, stored for S0, higher than the PFR's last number
            self.assertEqual(rig.run("decide_exists", "S1", number, "Test Manager", "typo"), "Conflict")
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[0]["raw"], "Test Manager"), "Conflict")
        self.assertIsNone(rig.run("decide_exists", "S1", 102, "Test Manager", "seen in the journal"))
        self.assertIn(("S1", "SIGNED_NOT_RECOVERED"), rig.client.open_items())
        self.assertIn((103, "UNEXPLAINED"), rig.client.open_items())
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "Conflict")
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[1]["raw"], "Test Manager"), "SIGNED")
        self.assertEqual(problems(rig), [])

    def test_return_from_signed_not_recovered(self):
        rig = self.rig()
        rig.mock.faults.append("before_sign")
        rig.issue("S1")
        rig.client._post({"op": "FOREIGN", "body": dumps(sale()).encode(), "request_id": "f" * 32})
        self.assertEqual(rig.run("recover", "S1"), "SIGNED_NOT_RECOVERED")
        rig.armed = "intent_saved"  # the lock is free, so another sale may start
        self.assertEqual(rig.issue("S2"), "CRASH")
        self.assertEqual(rig.run("reopen", "S1", "Test Manager", "101 is foreign"), "Busy")
        self.assertEqual(rig.run("send", "S2"), "SIGNED")
        rig.run("reopen", "S1", "Test Manager", "101 is foreign")
        self.assertEqual((rig.client.state("S1"), rig.issue("S3")), ("HUMAN_REVIEW", "Busy"))
        self.assertEqual(rig.run("decide_not_signed", "S1", "Test Manager", "x", "card", 101), "Conflict")  # 101 is open again
        rig.run("explain", 101, "Test Manager", "foreign program")
        self.assertEqual(rig.run("decide_not_signed", "S1", "Test Manager", "not in the journal", "card", 101), "NOT_SIGNED")
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "Blocked")
        rig.run("release", "Test Manager", "101 explained")
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "SIGNED")


class CounterProof(Case):
    def test_off_by_default(self):
        rig = self.rig()
        rig.mock.faults.append("before_sign")
        rig.issue("S1")
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")

    def test_not_after_a_change_of_device(self):
        rig = self.rig(client={"counter_proof": True})
        rig.mock.faults.append("before_sign")
        rig.issue("S1")
        rig.mock.serial = "MOCK-DEVICE-2"
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")

    def test_number_is_read_twice(self):
        rig = self.rig(client={"counter_proof": True}, last_number="delayed", lookup="always_empty", delay=2)
        rig.mock.faults.append("after_sign")
        rig.issue("S1")
        self.assertEqual(rig.run("recover", "S1"), "SIGNED_NOT_RECOVERED")  # the second reading shows it

    def test_settling_time_is_used(self):
        rig = self.rig(client={"counter_proof": True})  # the rig signs late work during the settling time
        rig.mock.faults.append("late_sign")
        rig.issue("S1")
        self.assertEqual(rig.run("recover", "S1"), "SIGNED")

    def test_wrongly_switched_on_is_caught_by_daily_check_1(self):
        """`lastInvoiceNumber` lags behind: the duplicate happens, and the shop sees the extra number."""
        rig = self.rig(client={"counter_proof": True}, last_number="delayed", lookup="always_empty")
        rig.mock.delay = 1000
        rig.mock.faults.append("after_sign")
        rig.issue("S1")
        self.assertEqual(rig.run("recover", "S1"), "NOT_SIGNED")  # wrong, as feared
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "SIGNED")
        self.assertEqual(len(rig.mock.signed_for("S1")), 2)
        self.assertIn(("open", (101, "UNEXPLAINED")), rig.client.reconcile())
        self.assertEqual(rig.issue("S2"), "Blocked")

    def test_signed_after_the_settling_time(self):
        rig = self.rig(client={"counter_proof": True})
        rig.client.settle = lambda: None
        rig.mock.faults.append("late_sign")
        rig.issue("S1")
        self.assertEqual(rig.run("recover", "S1"), "NOT_SIGNED")
        rig.mock.finish_late()
        self.assertIn(("number unknown to the ERP", 101), rig.client.reconcile())
        self.assertEqual(rig.run("new_attempt", "S1", sale()), "Blocked")  # no second receipt
        self.assertEqual(len(rig.mock.signed_for("S1")), 1)


class DailyCheck(Case):
    def test_clean_day_and_lookalikes(self):
        rig = self.rig()
        rig.issue("S1", sale("10.00"))
        rig.issue("S2", sale("20.00"))
        rig.deliver()
        self.assertEqual(rig.client.reconcile(), [])
        rig.issue("S3", sale("10.00"))  # legal, but a person must look
        rig.client.delivered("S3")
        self.assertEqual(rig.client.reconcile(), [("possible duplicate", ("S1", "S3"))])

    def test_same_sale_under_a_new_key(self):
        """Typed again on another till, and on another L-PFR of the shop."""
        rig, spare = self.rig(), MockPfr()
        self.addCleanup(spare.close)
        spare.card = Card("MOCKSE02", 700)
        other = Client(rig.store, spare.url, "MOCKSE02", start=700)
        self.assertEqual(rig.client.issue("S1", sale(), till="T1"), "SIGNED")
        self.assertEqual(rig.client.issue("S1-again", sale(), till="T2"), "SIGNED")
        self.assertEqual(other.issue("S1-spare", sale(), till="T3"), "SIGNED")
        pairs = [("S1", "S1-again"), ("S1", "S1-spare"), ("S1-again", "S1-spare")]
        for client in (rig.client, other):
            self.assertEqual([f[1] for f in client.reconcile() if f[0] == "possible duplicate"], pairs)

    def test_same_sale_hours_after_a_doubtful_one(self):
        rig = self.rig()
        rig.mock.faults.append("after_sign")
        rig.issue("S1")
        rig.run("recover", "S1")
        rig.mock.clock_offset = timedelta(hours=3)
        rig.client.now = lambda: datetime.now(timezone.utc) + timedelta(hours=3)
        rig.issue("S2")
        self.assertIn(("possible duplicate", ("S1", "S2")), rig.client.reconcile())


if __name__ == "__main__":
    unittest.main()
