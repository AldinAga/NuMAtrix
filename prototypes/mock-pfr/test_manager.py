"""Decisions of a person (section 9), advances (section 5), alerts (section 12), and a random run of wrong decisions."""
import random
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

from mock_pfr import Card, MockPfr
from pfr_client import Client, Conflict, NotReady
from support import EARLIER, UID, Rig, cash, closing, problems, sale
from wire import dumps, loads

WHO, OTHER = "Test Manager", "MOCKSE02"


class Case(unittest.TestCase):
    def rig(self, **settings):
        rig = Rig(**settings)
        self.addCleanup(rig.close)
        return rig

    def second(self, rig, start=500):
        """Another L-PFR of the same shop."""
        mock = MockPfr(threads=False)
        self.addCleanup(mock.close)
        mock.card = Card(OTHER, start)
        return mock, Client(rig.store, mock.url, OTHER, start=start, settle=lambda: None)

    def foreign(self, rig, doc=None):
        rig.client._post({"op": "FOREIGN", "body": dumps(doc or sale()).encode(), "request_id": "f" * 32})

    def refused(self, call, *args, **kwargs):
        with self.assertRaises((Conflict, NotReady)):
            call(*args, **kwargs)


class LostStore(Case):
    """F-21: the PFR has a receipt that the store does not know, or only plans."""

    def lost(self, *operations, before=lambda rig: None):
        rig = self.rig()
        rig.docs = {key: doc for key, doc, _ in operations}
        rig.client.plan(operations)
        before(rig)
        rig.copy_store()
        rig.step(operations[-1][0])
        rig.copy_store(back=True)
        self.assertEqual(rig.step(operations[-1][0]), "Blocked")
        return rig

    def test_planned_sale_whose_receipt_is_only_in_esf(self):
        rig = self.lost(("S1", sale(), None))
        self.assertEqual(rig.run("decide_exists", "S1", 102, WHO, "typo"), "Conflict")
        self.assertEqual(rig.client.state("S1"), "PLANNED")  # a refused decision leaves nothing behind
        self.assertIsNone(rig.run("decide_exists", "S1", 101, WHO, "ESF"))
        rig.run("release", WHO, "101 is S1")
        self.assertEqual((rig.issue("S1"), rig.run("new_attempt", "S1", sale())), ("SIGNED_NOT_RECOVERED", "Conflict"))
        self.assertIn(("S1", "SIGNED_NOT_RECOVERED"), rig.client.open_items())
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[0]["raw"], WHO), "SIGNED")  # the data came later
        self.assertEqual(rig.client.print_state("S1"), "SENT_TO_PRINTER")  # the customer may have it
        self.assertEqual((len(rig.mock.ledger), problems(rig)), (1, []))

    def test_final_receipt_of_a_closing_that_is_only_in_esf(self):
        rig = self.lost(*closing("K1"), before=lambda rig: rig.step("K1/refund"))
        self.assertIsNone(rig.run("decide_exists", "K1/final", 102, WHO, "ESF"))
        rig.run("release", WHO, "102 is K1/final")
        self.assertEqual((rig.step("K1/final"), len(rig.mock.ledger)), ("SIGNED_NOT_RECOVERED", 2))
        self.assertEqual(rig.run("decide_signed", "K1/final", rig.mock.ledger[1]["raw"], WHO), "SIGNED")

    def test_unknown_sale_and_a_wrong_decision_about_it(self):
        rig = self.rig()
        rig.copy_store()
        rig.issue("S1")
        rig.copy_store(back=True)
        self.assertIsNone(rig.run("decide_exists", "X1", 101, WHO, "ESF"))
        rig.run("reopen", "X1", WHO, "it is S1")
        self.assertEqual(rig.client.state("X1"), "HUMAN_REVIEW")
        self.assertEqual(rig.run("decide_not_signed", "X1", WHO, "x", "card", 101), "Conflict")
        rig.run("explain", 101, WHO, "S1, entered next")
        self.assertEqual(rig.run("decide_not_signed", "X1", WHO, "wrong key", "card", 101), "NOT_SIGNED")
        self.assertIsNone(rig.run("decide_exists", "S1", 101, WHO, "ESF"))
        self.assertEqual((rig.client.state("S1"), problems(rig)), ("SIGNED_NOT_RECOVERED", []))

    def test_imported_receipt_must_match_the_planned_sale(self):
        rig = self.lost(("S1", sale(), None))
        self.foreign(rig, sale("7.00"))
        rig.issue("S1")
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[1]["raw"], WHO), "Conflict")
        self.assertEqual(rig.client.state("S1"), "PLANNED")
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[0]["raw"], WHO), "SIGNED")

    def test_import_shows_the_numbers_before_it(self):
        rig = self.rig()
        self.foreign(rig)
        self.foreign(rig, sale("7.00"))
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[1]["raw"], WHO, evidence="journal"), "SIGNED")
        self.assertIn((101, "UNEXPLAINED"), rig.client.open_items())
        self.assertEqual((rig.issue("S2"), rig.run("release", WHO, "x")), ("Blocked", "Conflict"))

    def test_number_without_data_shows_the_numbers_before_it(self):
        rig = self.rig()
        self.foreign(rig)
        self.foreign(rig, sale("7.00"))
        self.assertIsNone(rig.run("decide_exists", "S1", 102, WHO, "ESF"))
        self.assertIn((101, "UNEXPLAINED"), rig.client.open_items())
        self.assertEqual(rig.issue("S2"), "Blocked")

    def test_imported_refund_of_a_closing_is_not_for_the_customer(self):
        rig = self.rig()
        rig.client.plan(closing("K1"))
        rig.copy_store()
        rig.docs = {key: doc for key, doc, _ in closing("K1")}
        rig.step("K1/refund")
        rig.copy_store(back=True)
        self.assertEqual(rig.run("decide_signed", "K1/refund", rig.mock.ledger[0]["raw"], WHO), "SIGNED")
        self.assertEqual(rig.client.print_state("K1/refund"), "NOT_FOR_CUSTOMER")
        rig.run("release", WHO, "101 imported")
        self.assertEqual(rig.step("K1/final"), "SIGNED")

    def test_import_under_a_wrong_key_is_reported_hours_later(self):
        rig = self.rig()
        rig.copy_store()
        rig.issue("S1")
        raw = rig.mock.ledger[0]["raw"]
        rig.copy_store(back=True)
        rig.run("decide_signed", "X1", raw, WHO)
        rig.mock.clock_offset = timedelta(hours=2)
        rig.client.now = lambda: datetime.now(timezone.utc) + timedelta(hours=2)
        self.assertEqual(rig.issue("S1"), "SIGNED")  # nothing can stop this one
        self.assertIn(("possible duplicate", ("X1", "S1")), rig.client.reconcile())


class OneOpenAttempt(Case):
    def test_nothing_is_assigned_to_another_sale_while_an_attempt_is_open(self):
        rig = self.rig(lookup="always_empty")
        rig.mock.faults.append("after_sign")
        self.assertEqual(rig.issue("S1"), "UNKNOWN")
        raw = rig.mock.ledger[0]["raw"]
        for decide, what in (("decide_signed", raw), ("decide_exists", 101)):
            self.assertEqual(rig.run(decide, "X1", what, WHO, "journal"), "Busy")
        self.assertIsNone(rig.client.state("X1"))
        self.assertEqual(rig.run("recover", "S1"), "SIGNED_NOT_RECOVERED")  # the lock is free, 101 is taken
        for decide, what in (("decide_signed", raw), ("decide_exists", 101)):
            self.assertEqual(rig.run(decide, "X1", what, WHO, "journal"), "Conflict")
        self.assertEqual(rig.run("decide_signed", "S1", raw, WHO), "SIGNED")

    def test_only_the_element_of_the_attempt_decides(self):
        rig = self.rig(lookup="always_empty")
        mock, other = self.second(rig)
        rig.armed = "intent_saved"
        rig.issue("S1")
        other.store = rig.store  # the crash has reopened it
        self.refused(other.send, "S1")
        self.refused(other.cancel, "S1", WHO)
        rig.mock.faults.append("after_sign")
        self.assertEqual(rig.run("send", "S1"), "UNKNOWN")
        self.refused(other.recover, "S1")
        self.refused(other.escalate, "S1", WHO, "x")
        rig.client.escalate("S1", WHO, "x")
        self.refused(other.decide_signed, "S1", rig.mock.ledger[0]["raw"], WHO)
        self.refused(other.decide_exists, "S1", 501, WHO, "x")
        self.refused(other.decide_not_signed, "S1", WHO, "x", "card", 500)
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[0]["raw"], WHO), "SIGNED")
        self.assertEqual(mock.ledger, [])

    def test_no_new_attempt_on_another_element_while_a_number_may_be_the_old_one(self):
        rig = self.rig(client={"counter_proof": True})
        mock, other = self.second(rig)
        rig.client.settle = lambda: None
        rig.mock.faults.append("late_sign")
        rig.issue("S1")
        self.assertEqual(rig.run("recover", "S1"), "NOT_SIGNED")
        rig.mock.finish_late()
        self.assertEqual(rig.issue("S2"), "Blocked")  # now the number is known, and unexplained
        self.refused(other.new_attempt, "S1", sale())
        self.refused(other.reopen, "S1", WHO, "x")
        self.assertEqual(mock.ledger, [])

    def test_receipt_of_a_rejected_attempt_after_a_cancelled_one(self):
        rig = self.rig(lookup="always_empty", last_number="delayed")
        rig.mock.faults.append(("code_signed", "2310"))
        self.assertEqual(rig.issue("S1"), "REJECTED")
        first = rig.client._attempt("S1")["request_id"]
        rig.armed = "intent_saved"
        rig.run("new_attempt", "S1", sale("1000.00"))
        rig.client.cancel("S1", WHO)
        for _ in range(3):
            rig.client._status()  # now the number shows
        self.assertEqual(rig.issue("S2"), "Blocked")
        self.assertEqual(rig.run("reopen", "S1", WHO, "101"), "Conflict")  # which attempt?
        rig.run("reopen", "S1", WHO, "101", first)
        self.assertEqual(rig.run("decide_signed", "S1", rig.mock.ledger[0]["raw"], WHO), "SIGNED")
        self.assertEqual(len(rig.mock.signed_for("S1")), 1)

    def test_rejection_is_not_believed_when_the_last_number_is_unreadable(self):
        rig = self.rig(lookup="always_empty")
        rig.mock.faults.append(("code_signed", "2804"))

        def hide(point):
            if point == "check_reject":
                rig.mock.last_number = "missing"
        rig.client.hook = hide
        self.assertEqual(rig.issue("S1"), "UNKNOWN")

    def test_element_is_not_released_with_unexplained_numbers(self):
        rig = self.rig()
        rig.issue("S1")
        self.foreign(rig)
        self.assertEqual([rig.issue("S2"), rig.run("release", WHO, "x"), rig.issue("S2")], ["Blocked", "Conflict", "Blocked"])


class Advances(Case):
    def paid(self, *amounts):
        """An order with one Advance-Sale per positive and one returned advance per negative amount."""
        rig, last = self.rig(), None
        for i, amount in enumerate(amounts):
            reference = {"referentDocumentNumber": "@" + last} if last else {}
            last = f"A{i}"
            doc = sale(amount.strip("-"), invoiceType=4, transactionType=int(amount[0] == "-"), **reference)
            self.assertEqual(rig.issue(last, doc), "SIGNED")
        return rig, last

    def close(self, rig, last, amount, name="K", paid=None):
        final = sale("120000.00", payment=cash(paid or Decimal(120000) - Decimal(amount)),
                     referentDocumentNumber=f"@{name}/refund")
        refund = sale(amount, invoiceType=4, transactionType=1, referentDocumentNumber="@" + last)
        return rig.run("plan", [(name + "/refund", refund, None), (name + "/final", final, name + "/refund")])

    def test_closing_takes_only_the_open_balance(self):
        rig, last = self.paid("30000.00", "20000.00", "-20000.00", "10000.00")
        self.assertEqual(self.close(rig, last, "60000.00"), "NotReady")  # credits 20,000 twice
        self.assertEqual(self.close(rig, last, "40000.01"), "NotReady")
        self.assertIsNone(self.close(rig, last, "40000.00"))

    def test_proforma_before_the_advance_does_not_hide_the_balance(self):
        rig = self.rig()
        rig.issue("P", sale("120000.00", invoiceType=1))
        rig.issue("A", sale("50000.00", invoiceType=4, referentDocumentNumber="@P"))
        self.assertEqual(self.close(rig, "A", "50000.01"), "NotReady")
        self.assertIsNone(self.close(rig, "A", "50000.00"))

    def test_refunds_that_refer_to_the_same_advance(self):
        rig, _ = self.paid("50000.00", "-20000.00")
        self.assertEqual(self.close(rig, "A0", "50000.00"), "NotReady")
        self.assertIsNone(self.close(rig, "A0", "30000.00"))

    def test_cancelled_receipts_do_not_count(self):
        rig, last = self.paid("50000.00", "-20000.00")
        cancel = {"invoiceType": 4, "transactionType": 1, "buyerId": "10:000000000"}  # the seller's own number
        self.assertEqual(rig.issue("C0", sale("19000.00", referentDocumentNumber="@A1", **cancel)), "NotReady")
        self.assertEqual(rig.issue("C1", sale("20000.00", referentDocumentNumber="@A1", **cancel)), "SIGNED")
        self.assertEqual(rig.issue("C2", sale("20000.00", referentDocumentNumber="@A1", **cancel)), "NotReady")
        self.assertEqual(self.close(rig, "C1", "50000.01"), "NotReady")
        self.assertIsNone(self.close(rig, "C1", "50000.00"))

    def test_one_closing_refund_serves_one_final_receipt(self):
        rig, last = self.paid("50000.00")
        self.close(rig, last, "50000.00")
        self.assertEqual(rig.run("issue", "K/refund", loads(rig.client._operation("K/refund")["content"])), "SIGNED")
        again = sale("100000.00", payment=cash("50000.00"), referentDocumentNumber="@K/refund")
        self.assertEqual(rig.issue("Z", again), "NotReady")
        self.assertEqual(rig.run("plan", [("Z", again, "K/refund")]), "NotReady")
        self.assertEqual(rig.run("issue", "K/final", loads(rig.client._operation("K/final")["content"])), "SIGNED")
        self.assertEqual(rig.run("plan", [("Z", again, "K/refund")]), "NotReady")

    def test_closing_refund_with_a_final_receipt_is_not_cancelled_alone(self):
        """Otherwise the advance is open again while the final receipt, sent or planned, still uses it."""
        cancel = {"invoiceType": 4, "transactionType": 1, "buyerId": "10:000000000"}
        for final_sent in (True, False):
            with self.subTest(final_sent=final_sent):
                rig, last = self.paid("50000.00")
                self.close(rig, last, "50000.00")
                for key in ("K/refund", "K/final")[:1 + final_sent]:
                    self.assertEqual(rig.run("issue", key, loads(rig.client._operation(key)["content"])), "SIGNED")
                undo = sale("50000.00", referentDocumentNumber="@K/refund", **cancel)
                self.assertEqual(rig.issue("C", undo), "NotReady")
                self.assertEqual(self.close(rig, "K/refund", "50000.00", name="L"), "NotReady")

    def test_returned_advance_is_no_closing(self):
        rig, last = self.paid("50000.00", "-50000.00")
        final = sale("120000.00", payment=cash("70000.00"), referentDocumentNumber="@" + last)
        self.assertEqual(rig.issue("Z", final), "NotReady")
        self.assertNotIn(rig.run("plan", [("Z", final, last)]), (None, "SIGNED"))
        self.assertIsNone(rig.client.state("Z"))

    def test_daily_check_finds_two_imported_finals(self):
        rig = self.rig()
        for i, reference in enumerate(("90", "101", "101")):
            self.foreign(rig, sale(f"{i + 1}.00", invoiceType=0 if i else 4, transactionType=0 if i else 1,
                                   **dict(EARLIER, referentDocumentNumber=f"{UID}-{UID}-{reference}")))
        for key, record in zip(("AR", "P1", "P2"), rig.mock.ledger):
            self.assertEqual(rig.run("decide_signed", key, record["raw"], WHO), "SIGNED")
        self.assertIn(("advance used twice", ("AR", "P1", "P2")), rig.client.reconcile())


class Alerts(Case):
    def test_last_number_not_available_or_lower(self):
        rig = self.rig()
        rig.issue("S1")
        rig.deliver()
        self.assertEqual(rig.client.reconcile(), [])
        rig.mock.card.counter = 95
        self.assertEqual(rig.client.reconcile(), [("last number lower than known", (95, 101))])
        rig.mock.last_number = "missing"
        self.assertEqual(rig.client.reconcile(), [("last number not available", UID)])

    def test_wrong_pins_are_counted_since_the_card_was_registered(self):
        rig = self.rig()
        for pin, total in (("1111", 1), ("0000", 1), ("2222", 2), ("0000", 2)):
            rig.run("enter_pin", pin)
            self.assertEqual(rig.client._element()["pin_total"], total)
        alerts = [f for f in rig.client.reconcile() if f[0] == "alert"]
        self.assertEqual(len(alerts), 2)
        self.assertIn("2 wrong PINs", alerts[-1][1][1])

    def test_every_assignment_by_hand_is_shown_to_a_second_person(self):
        rig = self.rig()
        for _ in range(3):
            self.foreign(rig)
        rig.issue("S1")
        rig.run("explain", 101, WHO, "foreign")
        rig.run("decide_exists", "X2", 102, WHO, "ESF")
        rig.run("decide_signed", "X3", rig.mock.ledger[2]["raw"], WHO)
        text = " ".join(f[1][1] for f in rig.client.reconcile() if f[0] == "alert")
        for n in (101, 102, 103):
            self.assertIn(f"{UID} {n} ", text)


class Silent(Client):
    """Broken on purpose: assignments by hand are not shown."""

    def _alert(self, *args):
        pass


class RandomDecisions(Case):
    """People who decide at random, with two elements and lost stores. The ledgers of both mocks are the truth.

    A second signature of one sale cannot always be prevented here; it must always be reported.
    """
    SEEDS = 150
    KEYS = ("S1", "S2", "S3", "S4", "S5", "S6", "X1", "K/refund", "K/final")

    @classmethod
    def setUpClass(cls):
        cls.mocks = MockPfr(threads=False), MockPfr(threads=False)

    @classmethod
    def tearDownClass(cls):
        for mock in cls.mocks:
            mock.close()

    def sequence(self, seed, client_class=Client):
        """Returns the keys that were signed twice, and the receipts that nothing reports."""
        rnd = random.Random(seed)
        settings = [dict(lookup=rnd.choice(("keeps", "always_empty")), last_number=rnd.choice(("correct", "delayed")))
                    for _ in self.mocks]
        rig = Rig(client_class, mock=self.mocks[0], **settings[0])
        self.mocks[1].reset(**settings[1])
        self.mocks[1].card = Card(OTHER, 500)
        self.mocks[1].owner = self.mocks[0].owner
        docs = {f"S{i}": sale(f"{10 * (i % 4 + 1)}.00") for i in range(1, 7)}

        def clients():
            for mock, uid, start in zip(self.mocks, (UID, OTHER), (100, 500)):
                client = client_class(rig.store, mock.url, uid, start=start, settle=lambda: None)
                post = client._post

                def told(att, post=post):
                    self.mocks[0].owner[att["request_id"]] = att["op"]
                    return post(att)
                client._post = told
                yield client

        def attempt(call, *args, **kwargs):
            try:
                return call(*args, **kwargs)
            except (Conflict, NotReady):
                return None
        try:
            pair = list(clients())
            attempt(pair[0].plan, closing("K"))
            for key, doc, _ in closing("K"):
                docs[key] = doc
            rig.copy_store()
            pair = list(clients())
            for _ in range(rnd.randint(40, 80)):
                i = rnd.randrange(2)
                client, mock = pair[i], self.mocks[i]

                def pick(*states):
                    """Mostly an operation for which the action makes sense, sometimes any."""
                    keys = [r["key"] for r in rig.store.all("SELECT key,state FROM operation") if r["state"] in states]
                    return rnd.choice(keys if keys and rnd.random() < 0.9 else self.KEYS)
                taken = {r["n"] for r in rig.store.all("SELECT n FROM number_log WHERE uid=? AND kind<>'UNEXPLAINED'", client.uid)}
                record = rnd.choice([r for r in mock.ledger if r["n"] not in taken] or mock.ledger or [None])
                number = record["n"] if record else 101
                if rnd.random() < 0.35:
                    mock.faults.append(rnd.choice(("late_sign", "after_sign", ("code_signed", "2804"), ("code", "2310"))))
                action = rnd.choices(("issue", "new", "recover", "signed", "exists", "explain", "not_signed", "reopen",
                                      "release", "change", "send", "cancel", "late", "restore", "backup"),
                                     (6, 6, 6, 3, 2, 5, 5, 2, 5, 1, 2, 1, 3, .4, .4))[0]
                if action in ("issue", "new", "change"):
                    planned = ("PLANNED",) if rnd.random() < 0.4 else ()
                    key = pick(*("REJECTED", "NOT_SIGNED", "CANCELLED") if action == "new" else planned)
                    doc = docs.get(key) or sale("10.00")
                    if not key.startswith("K") and rnd.random() < 0.2:
                        doc = sale(rnd.choice(("11.00", "20.00")))
                    call = {"issue": client.issue, "new": client.new_attempt, "change": client.change}[action]
                    more = (WHO,) if action == "change" else ()
                    if rnd.random() < 0.15:  # the program stops before sending: this intent can be sent or cancelled
                        with patch.object(client, "_send", return_value="INTENT_SAVED"):
                            attempt(call, key, doc, *more)
                    else:
                        attempt(call, key, doc, *more)
                elif action == "recover":
                    key = pick("UNKNOWN")
                    attempt(client.recover, key)
                    attempt(client.escalate, key, WHO, "x")
                elif action == "signed" and record:
                    attempt(client.decide_signed, pick("HUMAN_REVIEW", "SIGNED_NOT_RECOVERED"), record["raw"], WHO)
                elif action == "exists":
                    attempt(client.decide_exists, pick("HUMAN_REVIEW", "PLANNED"), number, WHO, "x")
                elif action == "explain":
                    attempt(client.explain, number, WHO, "x")
                elif action == "not_signed":
                    last = mock.card.counter - (rnd.random() < 0.2)
                    attempt(client.decide_not_signed, pick("HUMAN_REVIEW"), WHO, "x", "card", last)
                elif action == "reopen":
                    attempt(client.reopen, pick("SIGNED_NOT_RECOVERED", "REJECTED", "NOT_SIGNED", "CANCELLED"), WHO, "x",
                            rnd.choice((None, record and record["rid"])))
                elif action == "release":
                    attempt(client.release, WHO, "x")
                elif action == "send":
                    attempt(client.send, pick("INTENT_SAVED"))
                elif action == "cancel":
                    attempt(client.cancel, pick("INTENT_SAVED"), WHO)
                elif action == "late":
                    mock.finish_late()
                elif action in ("restore", "backup"):
                    rig.copy_store(back=action == "restore")
                    pair = list(clients())
            reports = []
            for client, mock in zip(pair, self.mocks):
                mock.finish_late()
                mock.last_number = "correct"
                reports.append(client.reconcile())
            twice = [key for key in self.KEYS if sum(len(m.signed_for(key)) for m in self.mocks) > 1]
            return twice, self.hidden(rig, reports)
        finally:
            rig.close()

    def hidden(self, rig, reports):
        """Receipts that are not stored under their own sale and that no report names. A sale has one stored receipt,
        so every second signature is among those that a report must name."""
        found = []
        for mock, uid, report in zip(self.mocks, (UID, OTHER), reports):
            for record in mock.ledger:
                n = record["n"]
                log = rig.store.one("SELECT * FROM number_log WHERE uid=? AND n=?", uid, n)
                kind, op = (log["kind"], log["op"]) if log else (None, None)
                if not ((kind, op) == ("SIGNED", record["key"])
                        or ("number unknown to the ERP", n) in report or ("open", (n, "UNEXPLAINED")) in report
                        or any(f[0] == "alert" and f"{uid} {n} " in f[1][1] for f in report)
                        or kind == "NOT_RECOVERED" and ("open", (op, "SIGNED_NOT_RECOVERED")) in report):
                    found.append((uid, n, record["key"], kind, op))
        return found

    def test_second_signature_is_always_reported(self):
        twice = 0
        for seed in range(self.SEEDS):
            with self.subTest(seed=seed):
                signed_twice, hidden = self.sequence(seed)
                twice += len(signed_twice)
                self.assertEqual(hidden, [])
        self.assertGreater(twice, 10, "the decisions are too tame to prove anything")

    def test_the_run_notices_missing_reports(self):
        self.assertTrue(any(self.sequence(seed, Silent)[1] for seed in range(self.SEEDS)))


if __name__ == "__main__":
    unittest.main()
