"""PFR-PROTOCOL.md section 11, rows P-1 to P-10, one by one and with a durable store."""
import unittest
from decimal import Decimal

from support import Rig, closing, problems, sale


class PowerLoss(unittest.TestCase):
    def rig(self, **settings):
        rig = Rig(durable=True, **settings)
        self.addCleanup(rig.close)
        return rig

    def test_these_tests_use_a_durable_store(self):
        self.assertEqual(self.rig().store.one("PRAGMA synchronous")[0], 3)  # EXTRA

    def once(self, rig, key="S1"):
        self.assertEqual(len(rig.mock.signed_for(key)), 1)
        self.assertEqual(problems(rig), [])

    def crash(self, point, *faults, **settings):
        rig = self.rig(**settings)
        rig.mock.faults.extend(faults)
        rig.armed = point
        self.assertEqual(rig.issue("S1"), "CRASH")
        return rig

    def test_p01_before_the_intent(self):
        rig = self.crash("before_intent")
        self.assertIsNone(rig.client.state("S1"))
        self.assertEqual(rig.mock.posts(), [])
        self.assertEqual(rig.issue("S1"), "SIGNED")
        self.once(rig)

    def test_p02_intent_saved(self):
        rig = self.crash("intent_saved")
        self.assertEqual(rig.client.state("S1"), "INTENT_SAVED")
        self.assertEqual(rig.mock.posts(), [])
        self.assertEqual(rig.issue("S2"), "Busy")  # the lock survived the restart
        request_id = rig.client._attempt("S1")["request_id"]
        self.assertEqual(rig.run("send", "S1"), "SIGNED")
        self.assertEqual(rig.mock.posts()[0][2], request_id)
        self.once(rig)

    def test_p02_cancel_instead_of_send(self):
        rig = self.crash("intent_saved")
        rig.client.cancel("S1", "Test Kasir")
        self.assertEqual((rig.mock.ledger, rig.client.open_items()), ([], []))
        self.assertEqual(rig.issue("S2"), "SIGNED")

    def test_p03_sending_saved_but_nothing_sent(self):
        rig = self.crash("sending_saved")
        self.assertEqual(rig.client.state("S1"), "UNKNOWN")  # although the PFR never saw it
        self.assertEqual(rig.run("send", "S1"), "UNKNOWN")  # sending again is not possible
        self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")
        self.assertEqual(rig.mock.posts(), [])
        rig.drain()
        self.once(rig)

    def test_p04_pfr_loses_power_before_signing(self):
        for client_dies in (False, True):
            with self.subTest(client_dies=client_dies):
                rig = self.rig()
                rig.mock.faults.append("power_before_sign")
                rig.armed = "no_reply" if client_dies else None
                rig.issue("S1")
                self.assertEqual(rig.client.state("S1"), "UNKNOWN")
                self.assertEqual(rig.run("recover", "S1"), "UNKNOWN")  # the PIN is missing
                rig.pin()
                self.assertEqual(rig.run("recover", "S1"), "HUMAN_REVIEW")
                rig.drain()
                self.once(rig)

    def test_p05_pfr_loses_power_after_signing(self):
        for lookup, expected in (("keeps", "SIGNED"), ("lost_at_restart", "SIGNED_NOT_RECOVERED")):
            with self.subTest(lookup=lookup):
                rig = self.rig(lookup=lookup)
                rig.mock.faults.append("power_after_sign")
                self.assertEqual(rig.issue("S1"), "UNKNOWN")
                rig.pin()
                self.assertEqual(rig.run("recover", "S1"), expected)
                self.assertEqual(rig.run("new_attempt", "S1", sale()), "Conflict")  # closed for issuing
                rig.drain()
                self.once(rig)

    def test_p06_reply_received_not_saved(self):
        rig = self.crash("reply_received")
        self.assertEqual(rig.client.state("S1"), "UNKNOWN")
        self.assertEqual(rig.run("recover", "S1"), "SIGNED")
        self.once(rig)

    def test_p06_crash_inside_the_saving_transaction(self):
        rig = self.crash("before_commit")
        self.assertEqual(rig.client.state("S1"), "UNKNOWN")
        self.assertIsNone(rig.store.one("SELECT 1 FROM receipt"))
        self.assertEqual(rig.run("recover", "S1"), "SIGNED")
        self.once(rig)

    def test_p07_saved_not_printed(self):
        rig = self.crash("signed_saved")
        self.assertEqual((rig.client.state("S1"), rig.client.print_state("S1")), ("SIGNED", "PENDING"))
        self.assertIn(("open", ("S1", "PENDING")), rig.client.reconcile())  # nobody may forget it
        requests, paper = len(rig.mock.requests), []
        rig.client.print_receipt("S1", paper.append)
        self.assertEqual(len(paper), 1)
        self.assertIn("OVO NIJE FISKALNI RACUN", paper[0])
        self.assertEqual(len(rig.mock.requests), requests, "printing must not call the PFR")
        self.once(rig)

    def test_p08_during_printing(self):
        rig = self.rig()
        rig.issue("S1")
        requests, paper = len(rig.mock.requests), []
        rig.armed = "printed"
        self.assertEqual(rig.run("print_receipt", "S1", paper.append), "CRASH")
        self.assertEqual(rig.client.open_items(), [("S1", "SENT_TO_PRINTER")])
        self.assertEqual(rig.run("print_receipt", "S1", paper.append), "Conflict")  # ask the cashier first
        rig.client.answer_print("S1", complete=False)
        rig.client.print_receipt("S1", paper.append)
        rig.client.answer_print("S1", complete=True)
        self.assertEqual(paper[0], paper[1])
        self.assertEqual(rig.run("print_receipt", "S1", paper.append), "Conflict")  # now it would be a Copy
        self.assertEqual(len(rig.mock.requests), requests)
        self.once(rig)

    def test_p09_not_yet_at_the_centre(self):
        rig, centre = self.rig(), {}
        rig.issue("S1")
        rig.armed = "centre_sent"
        self.assertEqual(rig.run("sync", centre.setdefault), "CRASH")
        calls = []
        rig.client.sync(lambda number, raw: (calls.append(number), centre.setdefault(number, raw)))
        self.assertEqual(len(calls), 1)  # sent twice, stored once
        self.assertEqual(len(centre), 1)
        self.once(rig)


class AdvanceClosing(unittest.TestCase):
    """P-10. Two operations in a fixed order, saved together before the first is sent."""

    def setUp(self):
        self.rig = Rig(durable=True)
        self.addCleanup(self.rig.close)
        for key, doc, _ in closing("K1"):
            self.rig.docs[key] = doc
        self.rig.client.plan(closing("K1"))

    def test_p10_interrupted_between_the_two(self):
        rig = self.rig
        rig.armed = "signed_saved"
        self.assertEqual(rig.step("K1/refund"), "CRASH")
        self.assertEqual(rig.client.open_items(), [("K1/final", "PLANNED")])
        self.assertIn(("open", ("K1/final", "PLANNED")), rig.client.reconcile())  # daily check 7
        self.assertEqual(rig.step("K1/refund"), "SIGNED")  # pressing the first again changes nothing
        self.assertEqual(rig.step("K1/final"), "SIGNED")
        self.assertEqual([len(rig.mock.signed_for(k)) for k in rig.docs], [1, 1])
        refund, final = rig.mock.ledger
        self.assertIn(f"Реф. број: MOCKSE01-MOCKSE01-{refund['n']}", final["raw"].decode())
        self.assertEqual(rig.client.print_state("K1/refund"), "NOT_FOR_CUSTOMER")
        self.assertEqual(rig.run("print_receipt", "K1/refund", print), "Conflict")
        rig.deliver()
        self.assertEqual((problems(rig), rig.client.reconcile()), ([], []))

    def test_final_waits_until_the_refund_is_signed_with_data(self):
        rig = self.rig
        self.assertEqual(rig.issue("K1/final"), "NotReady")
        rig.mock.lookup = "always_empty"
        rig.mock.faults.append("after_sign")
        rig.step("K1/refund")
        self.assertEqual(rig.step("K1/refund"), "SIGNED_NOT_RECOVERED")
        self.assertEqual(rig.issue("K1/final"), "NotReady")
        rig.drain()
        self.assertEqual(problems(rig), [])

    def test_card_instead_of_cash_after_the_refund_is_signed(self):
        rig, card = self.rig, [{"amount": Decimal("40000.00"), "paymentType": 2}]
        rig.step("K1/refund")
        final = dict(rig.docs["K1/final"], payment=card)
        self.assertEqual(rig.run("issue", "K1/final", final), "Conflict")  # only as a recorded change
        self.assertEqual(rig.run("change", "K1/final", dict(final, transactionType=1), "Test Kasir"), "Conflict")
        self.assertEqual(rig.run("change", "K1/final", dict(final, referentDocumentNumber="X"), "Test Kasir"), "NotReady")
        self.assertIsNone(rig.run("change", "K1/final", final, "Test Kasir"))
        self.assertIn('"paymentType":1', rig.store.one("SELECT note FROM history WHERE state='CHANGED'")["note"])
        rig.docs["K1/final"] = final
        self.assertEqual(rig.step("K1/final"), "SIGNED")
        self.assertEqual(rig.client._operation("K1/final")["after"], "K1/refund")
        self.assertEqual(problems(rig), [])
        self.assertEqual(rig.run("change", "K1/final", final, "Test Kasir"), "Conflict")

    def test_rates_change_after_the_refund_is_signed(self):
        rig = self.rig
        rig.step("K1/refund")
        rig.mock.switch_rates()
        self.assertEqual(rig.step("K1/final"), "NotReady")  # it refers to a receipt from before the change
        self.assertEqual((len(rig.mock.posts()), rig.client.state("K1/final")), (1, "PLANNED"))

    def test_label_of_the_final_is_checked_before_the_refund_is_sent(self):
        rig = self.rig
        rig.docs["K1/final"]["items"][0]["labels"] = ["Ж"]
        self.assertIsNone(rig.run("change", "K1/final", rig.docs["K1/final"], "Test Kasir"))
        self.assertEqual((rig.step("K1/refund"), rig.mock.posts()), ("NotReady", []))

    def test_cancelling_the_unsent_final_keeps_it_owed(self):
        rig = self.rig
        rig.step("K1/refund")
        rig.armed = "intent_saved"
        rig.step("K1/final")
        rig.client.cancel("K1/final", "Test Kasir")
        self.assertEqual(rig.client.open_items(), [("K1/final", "PLANNED")])
        self.assertEqual(rig.step("K1/final"), "SIGNED")


if __name__ == "__main__":
    unittest.main()
