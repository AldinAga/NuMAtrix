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
        faults = ("drop_before", "drop_after", "late", "error_before", "error_after", "garbage", "limit",
                  "status_404", "status_408", "status_409")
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

    def test_own_duplicate_failure_read_before_the_success(self):
        """F8, the other order of reading: at first only the failed repeat can be seen."""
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
                plain, hide = self.client.read, [True]

                def read(system, method, path, query=None):
                    answer = plain(system, method, path, query)
                    items = [e for e in answer.get("items", []) if not (
                        hide and e["type"].endswith((".Succeeded", ".DespatchAdviceCreated")))]
                    return {**answer, "items": items, "totalCount": len(items)}
                self.client.read = read
                self.settle(2)
                self.assertIn(self.state(note, "notes"), ("SUBMITTED", "UNCERTAIN"))
                hide.clear()
                self.settle(3)
                self.assertEqual(self.state(note, "notes"), "REGISTERED")
                self.assertSafe()

    def test_lost_answer_and_then_an_outage(self):
        """F6: after the outage the client asks first. The paper note itself is not built."""
        note = self.client.prepare_note("D-1")
        self.mock.fault("drop_after", POST, "POST")
        self.client.run_once()
        self.mock.closed = True
        self.settle(20)
        self.assertEqual(self.state(note, "notes"), "UNCERTAIN")
        self.assertEqual(sum("no result can be read" in a for a in self.client.alerts()), 1)
        with self.assertRaises(ValueError):
            self.client.depart(note)
        self.mock.closed = False
        self.settle(3)
        self.assertEqual((self.state(note, "notes"), self.mock.calls.count(("POST", POST))), ("REGISTERED", 1))
        self.assertSafe()

    def test_result_that_comes_days_later(self):
        self.start(processing_time=3 * DAY)
        sent = self.mock.serbian_day()
        self.mock.serbian_day = lambda: sent         # the issue date is judged by the day of sending
        note = self.client.prepare_note("D-1")
        self.settle(5, DAY)
        self.assertEqual((self.state(note, "notes"), self.mock.calls.count(("POST", POST))), ("REGISTERED", 1))
        self.assertSafe()

    def test_first_request_wins_after_the_note_was_rebuilt(self):
        """Two XML versions were sent. The valid content is the one that succeeded, not the last one."""
        self.clock.advance(4.9 * 3600)               # 23:54 in Serbia
        note = self.client.prepare_note("D-1")
        first = self.client.row(note, "notes")["body"]
        self.mock.fault("late", POST, "POST", seconds=355)
        self.client.run_once()
        plain = self.client.read                     # the first result stays invisible until the repeat is out
        self.client.read = lambda *a, **k: {"items": [], "totalCount": 0}
        self.settle(2)
        self.client.read = plain
        self.settle(3)
        kept = [r["body"] for r in self.client.rows("SELECT body FROM note_requests ORDER BY day")]
        self.assertEqual((len(kept), kept[0] == first, kept[1] == first), (2, True, False))
        self.assertEqual(self.client.row(note, "notes")["body"], first)
        self.assertSafe()

    def test_feed_with_many_pages_and_a_shift_while_reading(self):
        for n in range(5):
            self.mock.add_note(f"X-{n}")
        plain, shifted = self.client.read, []

        def read(system, method, path, query=None):
            answer = plain(system, method, path, query)
            if not shifted:
                shifted.append(self.mock.add_note("NEW"))
            return answer
        self.client.read = read
        numbers = [e["data"]["despatchAdvice"]["documentNumber"]
                   for e in self.client._feed("/suppliers/changes", self.mock.serbian_day())]
        self.assertEqual(sorted(numbers), ["NEW"] + [f"X-{n}" for n in range(5)])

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

    def test_number_exists_with_our_own_content(self):
        """The result of our request is not shown, but the registered XML is one that we sent."""
        note = self.client.prepare_note("D-1")
        self.mock.add_note("D-1", xml=self.client.row(note, "notes")["body"])
        self.settle(3)
        self.assertEqual((self.state(note, "notes"), len(self.mock.notes)), ("REGISTERED", 1))
        self.assertSafe()

    def test_number_exists_but_cannot_be_found(self):
        note = self.client.prepare_note("D-1")
        self.mock.add_note("D-1")
        self.mock.supplier_feed.clear()
        self.settle(3)
        self.assertNotEqual(self.state(note, "notes"), "MANUAL")
        self.settle(6)
        self.assertEqual((self.state(note, "notes"), self.mock.calls.count(("POST", POST))), ("MANUAL", 1))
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

    def test_rejection_with_an_earlier_unclear_attempt_needs_a_person(self):
        """The repeat fails for a passing reason, then the first request is processed after all."""
        note = self.client.prepare_note("D-1")
        self.mock.fault("late", POST, "POST", seconds=3000)
        self.client.run_once()
        self.clock.advance(400)
        self.client.run_once()                       # nothing found: queued again
        self.clock.advance(1)
        register = self.mock._register

        def fail(req):
            req["done"] = True
            self.mock._publish(req, "Failed", businessMessages=[{"code": "PassingError", "severity": "Error"}])
        self.mock._register = fail
        self.settle(2)
        self.mock._register = register
        self.settle(10)
        self.mock.tick()                             # the client asks no more, but time goes on there
        self.assertEqual((self.state(note, "notes"), len(self.mock.notes)), ("MANUAL", 1))
        self.assertSafe()

    def test_the_checks_see_a_rejected_note_that_exists(self):
        note = self.registered()
        self.client.db.execute("UPDATE notes SET state='REJECTED' WHERE id=?", (note,))
        self.client.alert("D-1")
        self.assertEqual(self.violations(), ["note D-1 is REJECTED here, but the authority has it"])

    def test_several_documents_for_one_note_need_a_person(self):
        note = self.client.prepare_note("D-1")
        rid = self.client.row(note, "notes")["request_id"]
        self.client._changes = lambda path, note_id: [
            {"id": n, "type": "DocumentRequest.Succeeded", "requestId": rid, "data": {"documentId": f"doc-{n}"}}
            for n in (1, 2)]
        self.settle(2)
        self.assertEqual(self.state(note, "notes"), "MANUAL")
        self.assertIn("several documents", self.client.row(note, "notes")["reason"])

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

    def test_note_sync_reads_every_day_since_the_last_one(self):
        note = self.registered()
        self.client.depart(note)
        self.client.sync_notes()
        self.mock.physical_receipt(self.remote(note))
        self.clock.advance(14 * DAY)                 # the automatic receipt advice is six days old
        self.client.sync_notes()
        self.assertEqual(self.state(note, "notes"), "DISPUTED")

    def test_cancellation_by_hand_in_the_portal_needs_a_person(self):
        note = self.registered()
        self.client.depart(note)
        before = self.stock()
        remote = self.mock.notes[self.remote(note)]
        remote.update(State="Cancelled", reason="by hand")
        self.mock._system_event(remote, "DespatchAdviceCancelled", "applicationResponse", {"isAutogenerated": False})
        self.client.sync_notes()
        self.assertEqual((self.state(note, "notes"), self.stock()), ("DISPUTED", before))
        self.assertEqual(sum("DISPUTED" in a for a in self.client.alerts()), 1)
        self.assertSafe()

    def test_automatic_cancellation_does_not_move_stock(self):
        """A person decides, also without a recorded departure: the start may be missing, not the journey."""
        for departed in (True, False):
            with self.subTest(departed=departed):
                self.start()
                note = self.registered()
                if departed:
                    self.client.depart(note)
                before = self.stock()
                self.clock.advance(31 * DAY)
                self.client.sync_notes()
                self.assertEqual((self.state(note, "notes"), self.stock()), ("DISPUTED", before))
                self.assertIn("Cancelled", self.client.row(note, "notes")["remote_state"])
                self.assertSafe()


if __name__ == "__main__":
    unittest.main()
