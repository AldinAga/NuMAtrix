"""eOtpremnica: asynchronous submission, query by requestId, deemed outcomes and stock."""
import itertools
import unittest

from mock_server import EOT
from support import MockCase

DAY = 86400
POST = EOT + "/requests"


class NoteTests(MockCase):
    def each_variant(self, zones=(1,)):
        for repeat, style, zone, wait in itertools.product(
                ("again", "ignore", "refuse"), ("event", "state"), zones, (0, 90)):
            named = (style == "event") == (wait == 0)     # both forms of the result, without doubling the run
            with self.subTest(repeat=repeat, style=style, zone=zone, wait=wait, named=named):
                self.start(repeat_request=repeat, pending_style=style, zone_hours=zone, processing_time=wait,
                           result_id=named)
                yield

    def registered(self, **kw):
        note = self.client.prepare_note("D-1", **kw)
        self.settle(3)
        self.assertEqual(self.state(note, "notes"), "REGISTERED")
        return note

    def remote(self, note):
        return self.client.row(note, "notes")["document_id"]

    def stock(self):
        return [tuple(r) for r in self.client.rows("SELECT * FROM stock_moves")]

    def test_accepted_post_is_not_a_registered_note(self):
        self.start(processing_time=600)
        note = self.client.prepare_note("D-1")
        self.client.run_once()
        self.assertEqual(self.state(note, "notes"), "SUBMITTED")
        with self.assertRaises(ValueError):
            self.client.depart(note)
        self.settle(4)
        self.client.depart(note)
        self.assertEqual(self.stock(), [(note, "CHAIR", -10)])

    def test_every_fault_and_crash(self):
        faults = ("drop_before", "drop_after", "late", "error_before", "error_after", "garbage", "limit")
        points = ("before_send", "sent", "answered", "before_store")
        for what in faults + points:
            for _ in self.each_variant():
                with self.subTest(what=what):
                    note = self.client.prepare_note("D-1")
                    if what in faults:
                        self.mock.fault(what, POST, "POST")
                    else:
                        self.crash(what)
                    self.settle(8)
                    self.assertEqual(self.state(note, "notes"), "REGISTERED")
                    self.assertSafe()

    def test_success_wins_over_later_duplicate_failure(self):
        """The first request is processed late; the repeat fails as a duplicate of ourselves."""
        for style in ("event", "state"):
            with self.subTest(style=style):
                self.start(pending_style=style)
                note = self.client.prepare_note("D-1")
                self.mock.fault("late", POST, "POST", seconds=405)
                self.client.run_once()
                self.clock.advance(400)
                self.client.run_once()               # nothing found: queued again
                self.clock.advance(1)
                self.mock.fault("late", POST, "POST", seconds=10)
                self.settle(6)
                results = [e["type"] for e in self.mock.feed if not e["type"].endswith("Pending")]
                self.assertEqual(results, ["DocumentRequest.Succeeded", "DocumentRequest.Failed"])
                self.assertEqual(self.state(note, "notes"), "REGISTERED")
                self.assertSafe()

    def test_lost_before_midnight(self):
        """A new date needs a new requestId, but the number stays, so one note at most."""
        for fault in ("drop_before", "drop_after", "late"):
            for _ in self.each_variant(zones=(0, 1)):
                with self.subTest(fault=fault):
                    self.clock.advance(4.99 * 3600)  # 23:59 in Serbia
                    note = self.client.prepare_note("D-1")
                    self.mock.fault(fault, POST, "POST")
                    self.settle(8)
                    self.assertEqual(self.state(note, "notes"), "REGISTERED")
                    self.assertSafe()

    def test_number_already_registered_by_someone_else(self):
        self.mock.add_note("D-1")
        note = self.client.prepare_note("D-1")
        self.settle(3)
        self.assertEqual((self.state(note, "notes"), len(self.mock.notes)), ("MANUAL", 1))
        self.assertSafe()

    def test_pending_for_ever(self):
        self.start(processing_time=30 * DAY)
        note = self.client.prepare_note("D-1")
        self.settle(20)
        self.assertEqual(self.mock.calls.count(("POST", POST)), 1)
        self.assertEqual(sum("still pending" in a for a in self.client.alerts()), 1)
        with self.assertRaises(ValueError):
            self.client.depart(note)

    def test_invalid_document(self):
        note = self.client.prepare_note("D-1", customer="")
        self.settle(3)
        self.assertEqual(self.state(note, "notes"), "REJECTED")
        self.assertSafe()

    def test_wrong_key_stops_only_this_authority(self):
        self.mock.eot_key = "eot-key-2"
        note, invoice = self.client.prepare_note("D-1"), self.client.prepare_invoice("1")
        self.settle(3)
        self.assertEqual(self.state(invoice), "ACKNOWLEDGED")
        self.assertEqual(self.mock.calls.count(("POST", POST)), 1)
        self.client.replace_key("EOT", "eot-key-2")
        self.settle(4)
        self.assertEqual(self.state(note, "notes"), "REGISTERED")
        self.assertSafe()

    def test_request_after_midnight_with_days_in_utc(self):
        """00:30 in Serbia: the authority may file the request under the day before."""
        for named in (True, False):
            with self.subTest(named=named):
                self.start(zone_hours=0, result_id=named)
                self.clock.advance(5.5 * 3600)
                self.registered()

    def test_automatic_receipt_advice_needs_a_person_and_moves_no_stock(self):
        """Private buyer: accepted = 0. Public buyer: everything accepted. Neither is taken over by itself."""
        for public, name in ((False, "Delivered"), (True, "DeliveryConfirmed")):
            with self.subTest(public=public):
                self.start(received_state=name)
                note = self.registered(public=public)
                self.client.depart(note)
                before = self.stock()
                self.mock.physical_receipt(self.remote(note))
                self.clock.advance(7 * DAY)
                self.client.sync_notes()
                self.assertEqual(self.state(note, "notes"), "DEPARTED")
                self.clock.advance(2 * DAY)
                for _ in range(3):
                    self.client.sync_notes()
                self.assertEqual(self.client.row(note, "notes")["remote_state"], f"{name}/ReceiptAdviceCreated")
                self.assertEqual((self.state(note, "notes"), self.stock()), ("DISPUTED", before))
                self.assertEqual(sum("DISPUTED" in a for a in self.client.alerts()), 1)

    def test_automatic_cancellation_does_not_move_stock(self):
        note = self.registered()
        self.client.depart(note)
        before = self.stock()
        self.clock.advance(31 * DAY)
        self.client.sync_notes()
        self.assertEqual((self.state(note, "notes"), self.stock()), ("DISPUTED", before))
        self.assertIn("Cancelled", self.client.row(note, "notes")["remote_state"])


if __name__ == "__main__":
    unittest.main()
