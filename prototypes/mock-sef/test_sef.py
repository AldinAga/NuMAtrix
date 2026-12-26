"""SEF: invoices, cancel and storno, status sync, subscription, collective VAT record."""
import itertools
import json
import sqlite3
import unittest

from mock_server import SEF, VAT, error
from reference_client import Client, Unclear
from support import MockCase

UBL = SEF + "/sales-invoice/ubl"
DAY = 86400
FAULTS = ("drop_before", "drop_after", "late", "error_before", "error_after", "garbage", "limit",
          "status_401", "status_404", "status_408", "status_409", "status_413")
# Every combination of the four unknowns that decide whether a repeated upload is safe.
VARIANTS = [dict(zip(("request_memory", "request_scope", "duplicate_number", "search_lag"), v)) for v in
            itertools.product((None, 0), ("company", "key"), ("accept", "refuse"), (0, 100))]
AMOUNTS = {"baseAmount20": 1000, "calculatedVat20": 200, "baseAmount10": 0, "calculatedVat10": None}


class InvoiceTests(MockCase):
    def each_variant(self):
        for switches in VARIANTS:
            with self.subTest(**switches):
                self.start(**switches)
                yield switches

    def test_normal_upload_is_followed_to_sent(self):
        self.start(auto_advance=True)
        row = self.client.prepare_invoice("1")
        self.client.run_once()
        self.assertEqual(self.state(row), "ACKNOWLEDGED")
        self.client.poll_open()
        self.client.poll_open()
        self.assertEqual(self.client.row(row)["remote_status"], "Sent")
        self.assertSafe()

    def test_same_request_id_creates_one_invoice_and_repeats_the_answer(self):
        row = self.client.row(self.client.prepare_invoice("1"))
        answers = {self.client.call("SEF", "POST", UBL, {"requestId": row["request_id"]}, row["body"])
                   for _ in range(5)}
        self.assertEqual((len(answers), len(self.mock.invoices)), (1, 1))

    def test_document_and_outbox_row_are_stored_together(self):
        self.crash("mid_prepare", lambda: self.client.prepare_invoice("1"))
        self.assertEqual(self.client.rows("SELECT * FROM ledger"), [])
        self.client.prepare_invoice("1")
        self.settle(1)
        self.assertSafe()

    def test_crash_at_every_point(self):
        for point in ("before_send", "sent", "answered", "before_store"):
            for switches in self.each_variant():
                with self.subTest(point=point):
                    row = self.client.prepare_invoice("1")
                    self.crash(point)
                    self.assertEqual(len(self.mock.invoices), 0 if point == "before_send" else 1)
                    self.settle()
                    self.assertEqual(self.state(row), "ACKNOWLEDGED")
                    self.assertSafe()

    def test_every_network_fault(self):
        for fault in FAULTS:
            for switches in self.each_variant():
                with self.subTest(fault=fault):
                    row = self.client.prepare_invoice("1")
                    self.mock.fault(fault, UBL)
                    self.client.run_once()
                    self.assertNotEqual(self.state(row), "REFUSED")
                    self.client.replace_key("SEF", "sef-key-1")   # after the false 401
                    self.settle()
                    self.assertEqual(self.state(row), "ACKNOWLEDGED")
                    self.assertSafe()

    def test_search_failure_postpones_the_repeat(self):
        self.start(request_memory=0)
        row = self.client.prepare_invoice("1")
        self.mock.fault("drop_after", UBL)
        self.client.run_once()
        self.clock.advance(400)
        self.mock.fault("error_before", "/ids")
        self.client.run_once()
        self.assertEqual((self.state(row), self.uploads()), ("UNKNOWN", 1))
        self.settle()
        self.assertEqual((self.state(row), self.uploads()), ("ACKNOWLEDGED", 1))

    def test_request_id_protects_when_the_search_is_blind(self):
        self.start(search_lag=7200)
        self.client.prepare_invoice("1")
        self.mock.fault("drop_after", UBL)
        self.settle()
        self.assertEqual((self.uploads(), len(self.mock.invoices)), (2, 1))
        self.assertSafe()

    def test_invoice_moving_between_states_is_not_missed_by_the_search(self):
        """The search asks one status at a time; the invoice moves just before the n-th question."""
        for n in range(1, 10):
            with self.subTest(question=n):
                self.start(request_memory=0)
                self.client.prepare_invoice("1")
                self.mock.fault("drop_after", UBL)
                self.client.run_once()
                self.clock.advance(400)
                plain, asked = self.client.read, []

                def read(system, method, path, query=None):
                    asked.append(path.endswith("/ids"))
                    if asked[-1] and sum(asked) == n:
                        self.mock.set_status(next(iter(self.mock.invoices)), "Sent")
                    return plain(system, method, path, query)
                self.client.read = read
                self.settle(2)
                self.assertEqual(self.uploads(), 1)
                self.assertSafe()

    def test_number_already_used_by_someone_else(self):
        """For example ACIS sent it. Never renumber, never adopt."""
        self.start(duplicate_number="refuse")
        self.mock.add_invoice("1", "Buyer Example", "1200.00")
        row = self.client.prepare_invoice("1")
        self.settle()
        self.assertEqual((self.state(row), len(self.mock.invoices)), ("MANUAL", 1))
        self.assertSafe()

    def test_duplicate_reported_at_once_but_not_found(self):
        """The search is blind, so nobody knows whose invoice it is. Not REFUSED: that would allow a new ID."""
        self.start(duplicate_number="refuse", search_lag=99999)
        self.mock.add_invoice("1", "Buyer Example", "1200.00")
        row = self.client.prepare_invoice("1")
        self.settle()
        self.assertEqual((self.state(row), self.uploads(), len(self.mock.invoices)), ("MANUAL", 1, 1))
        self.assertSafe()

    def test_search_finds_an_invoice_that_could_not_be_delivered(self):
        self.start(request_memory=0)
        row = self.client.prepare_invoice("1")
        self.mock.fault("drop_after", UBL)
        self.client.run_once()
        self.mock.set_status(next(iter(self.mock.invoices)), "Mistake")
        self.settle(4)
        self.assertEqual((self.uploads(), self.state(row)), (1, "ACKNOWLEDGED"))
        self.assertSafe()

    def test_duplicate_reported_for_our_own_lost_upload(self):
        """The refusal belongs to the repeat; the first upload was accepted."""
        self.start(duplicate_number="refuse", request_memory=0, search_lag=360)
        row = self.client.prepare_invoice("1")
        self.mock.fault("drop_after", UBL)
        self.settle(1, 345)                          # the search still sees nothing, so the client repeats
        self.client.hook = lambda point: point == "before_send" and self.clock.advance(30)
        self.client.run_once()
        self.assertEqual((self.uploads(), self.state(row)), (2, "ACKNOWLEDGED"))
        self.assertSafe()

    def test_refused_document_needs_a_new_row(self):
        row = self.client.prepare_invoice("1", total="wrong")
        self.settle(2)
        self.assertEqual(self.state(row), "REFUSED")
        second = self.client.prepare_invoice("1")
        self.settle(2)
        self.assertEqual(self.state(second), "ACKNOWLEDGED")
        self.assertSafe()

    def test_store_rejects_second_row_and_changed_request(self):
        row = self.client.prepare_invoice("1")
        with self.assertRaises(sqlite3.IntegrityError):
            self.client.prepare_invoice("1")
        for change in ("request_id='x'", "body=x'00'", "sha='x'"):
            with self.assertRaises(sqlite3.IntegrityError), self.client.db:
                self.client.db.execute(f"UPDATE outbox SET {change} WHERE id=?", (row,))

    def test_refused_repeat_of_an_unclear_upload_needs_a_person(self):
        """The first upload exists, the search cannot see it yet, and the repeat is refused for another reason."""
        self.start(request_memory=0, search_lag=7200)
        row = self.client.prepare_invoice("1")
        self.mock.fault("drop_after", UBL)
        self.settle(1)
        self.mock._upload = lambda q, body: error(400, "InvoiceDeliveryDateMissing")
        self.settle(1)
        del self.mock._upload
        self.assertEqual((self.uploads(), self.state(row)), (2, "MANUAL"))
        with self.assertRaises(sqlite3.IntegrityError):
            self.client.prepare_invoice("1", total="1300.00")
        self.assertSafe()

    def test_refused_repeat_finds_our_own_first_upload(self):
        """As above, but the search can see the first upload by the time the repeat is refused."""
        self.start(request_memory=0, search_lag=360)
        row = self.client.prepare_invoice("1")
        self.mock.fault("drop_after", UBL)
        self.settle(1, 345)
        self.mock._upload = lambda q, body: error(400, "InvoiceDeliveryDateMissing")
        self.client.hook = lambda point: point == "before_send" and self.clock.advance(30)
        self.client.run_once()
        self.assertEqual((self.uploads(), self.state(row)), (2, "ACKNOWLEDGED"))
        self.assertSafe()

    def test_unrecognised_refusal_is_unclear(self):
        """An unknown code, or a known code in an answer that is no error object, proves nothing."""
        for answer in (error(400, "SomethingNew"), (400, b"InvoiceDeliveryDateMissing"), (400, b"[]")):
            with self.subTest(answer=answer):
                self.start()
                row = self.client.prepare_invoice("1")
                self.mock._upload = lambda q, body: answer
                self.settle(3)
                self.assertEqual(self.state(row), "UNKNOWN")
                self.assertEqual(sum("not recognised" in a for a in self.client.alerts()), 1)
                del self.mock._upload
                self.settle(4)
                self.assertEqual(self.state(row), "ACKNOWLEDGED")
                self.assertSafe()

    def test_the_checks_see_a_refused_row_whose_invoice_exists(self):
        row = self.client.prepare_invoice("1")
        self.client.run_once()
        self.client.db.execute("UPDATE outbox SET state='REFUSED' WHERE id=?", (row,))
        self.client.alert("1")
        self.assertEqual(self.violations(), ["1 is REFUSED here, but the authority has it"])

    def test_our_number_with_another_buyer_or_total_is_not_adopted(self):
        for buyer, total in (("Other Buyer", "1200.00"), ("Buyer Example", "1200.50")):
            with self.subTest(buyer=buyer, total=total):
                self.start()
                self.mock.add_invoice("1", buyer, total)
                row = self.client.prepare_invoice("1")
                self.mock.fault("drop_before", UBL)
                self.settle(4)
                self.assertEqual((self.state(row), len(self.mock.invoices)), ("MANUAL", 1))
                self.assertSafe()

    def test_total_keeps_its_decimals(self):
        self.client.prepare_invoice("1", total="1200.55")
        self.client.run_once()
        self.assertEqual(next(iter(self.mock.invoices.values()))["Total"], "1200.55")
        self.assertSafe()

    def test_search_reaches_back_over_midnight(self):
        self.start(request_memory=0)
        self.clock.advance(4.97 * 3600)              # 23:58 in Serbia
        row = self.client.prepare_invoice("1")
        self.mock.fault("drop_after", UBL)
        self.settle(4)
        self.assertEqual((self.state(row), self.uploads()), ("ACKNOWLEDGED", 1))
        self.assertSafe()

    def test_retry_after_is_honoured(self):
        self.client.prepare_invoice("1")
        self.client.prepare_invoice("2")
        self.mock.fault("limit", UBL)
        self.client.run_once()
        self.clock.advance(119)
        self.client.run_once()
        self.assertEqual(len(self.mock.calls), 1)
        self.clock.advance(1)
        self.client.run_once()
        self.assertGreater(len(self.mock.calls), 1)
        self.settle()
        self.assertSafe()

    def test_every_answer_of_a_write_is_archived(self):
        self.client.prepare_invoice("1")
        self.mock.fault("error_after", UBL)
        self.settle(1)
        self.client.prepare_invoice("2")
        self.settle(1)
        kept = [(r["status"], b"SalesInvoiceId" in r["body"]) for r in self.client.rows("SELECT * FROM archive")]
        self.assertEqual(kept, [(500, False), (200, True)])

    def test_store_is_durable_unless_a_test_says_otherwise(self):
        client = Client(self.path, self.mock.url, "k", "k", self.clock)
        self.addCleanup(client.close)
        self.assertEqual(client.db.execute("PRAGMA synchronous").fetchone()[0], 2)     # FULL

    def test_old_unknown_goes_to_a_person_counted_from_the_first_attempt(self):
        row = self.client.prepare_invoice("1")
        for _ in range(14):                          # every attempt is lost, two hours apart
            self.mock.fault("drop_before", UBL)
            self.client.run_once()
            self.clock.advance(7200)
        self.assertEqual(self.state(row), "MANUAL")
        self.assertSafe()

    def test_wrong_key_stops_the_queue_and_resumes_with_old_ids(self):
        for switches in self.each_variant():
            first = self.client.prepare_invoice("1")
            self.mock.fault("drop_after", UBL)
            self.client.run_once()                   # invoice 1 exists, the answer is lost
            self.mock.sef_key = "sef-key-2"
            self.client.prepare_invoice("2")
            self.settle()
            stopped_at = len(self.mock.calls)
            self.settle(3)
            self.assertEqual(len(self.mock.calls), stopped_at)
            self.assertEqual(sum("key refused" in a for a in self.client.alerts()), 1)
            ids = [r[0] for r in self.client.rows("SELECT request_id FROM outbox ORDER BY id")]
            self.client.replace_key("SEF", "sef-key-2")
            self.keys[0] = "sef-key-2"
            self.settle()
            self.assertEqual(ids, [r[0] for r in self.client.rows("SELECT request_id FROM outbox ORDER BY id")])
            self.assertEqual(self.state(first), "ACKNOWLEDGED")
            self.assertSafe()

    def test_night_window(self):
        rows = [self.client.prepare_invoice(str(n)) for n in range(3)]
        self.mock.closed = True
        self.settle(20)
        self.mock.closed = False
        self.settle()
        self.assertEqual({self.state(r) for r in rows}, {"ACKNOWLEDGED"})
        self.assertSafe()

    def test_regular_maintenance_from_one_to_six(self):
        self.clock.advance(6.5 * 3600)               # 01:30 in Serbia
        row = self.client.prepare_invoice("1")
        self.settle(3)
        self.assertEqual((self.state(row), self.mock.calls), ("PREPARED", []))     # paused, nothing sent
        self.clock.advance(5 * 3600)
        self.settle()
        self.assertEqual(self.state(row), "ACKNOWLEDGED")
        self.assertSafe()

    def test_later_calls_use_the_sales_id(self):
        """The upload answer also holds InvoiceId, which is the ID of the buyer's side."""
        row = self.client.row(self.client.prepare_invoice("1"))
        self.client.run_once()
        ids = json.loads(self.client.row(row["id"])["all_ids"])
        self.assertNotEqual(ids["InvoiceId"], ids["SalesInvoiceId"])
        self.assertEqual(self.client.row(row["id"])["remote_id"], ids["SalesInvoiceId"])

    def test_search_reads_each_document_once(self):
        """The search has to open the UBL, because no answer contains the number."""
        for n in range(5):
            self.mock.add_invoice(f"X-{n}", "Buyer Example", "1.00")
        for number in ("1", "2"):
            self.client.prepare_invoice(number)
            self.mock.fault("drop_before", UBL)
            self.settle(3)
        self.assertEqual(self.mock.calls.count(("GET", SEF + "/sales-invoice/xml")), 6)
        self.assertSafe()

    def test_two_workers_send_once(self):
        self.client.prepare_invoice("1")
        other = self.connect()
        self.addCleanup(other.close)
        run, plain = [], self.hook

        def hook(point):
            if point == "before_send" and not run:
                run.append(1)
                other.run_once()
            plain(point)
        self.client.hook = hook
        self.client.run_once()
        self.assertEqual((len(run), self.uploads()), (1, 1))
        self.assertSafe()

    def test_worker_with_expired_lease_neither_sends_nor_writes(self):
        row = self.client.prepare_invoice("1")
        other = self.connect()
        self.addCleanup(other.close)
        run = []

        def hook(point):
            if point == "before_send" and not run:
                run.append(1)
                for _ in range(3):
                    self.clock.advance(400)
                    other.run_once()
        self.client.hook = hook
        self.client.run_once()
        self.assertEqual((self.uploads(), self.client.row(row)["attempt"]), (1, 2))
        self.assertSafe()

    def test_key_is_not_stored(self):
        self.client.prepare_invoice("1")
        self.mock.fault("limit", UBL)
        self.settle(3)
        self.client.db.commit()
        with open(self.path, "rb") as f:
            self.assertNotIn(b"sef-key-1", f.read())


class CommandTests(MockCase):
    def acknowledged(self, status):
        row = self.client.prepare_invoice("1")
        self.client.run_once()
        self.mock.set_status(self.client.row(row)["remote_id"], status)
        return row

    def test_storno_and_cancel_after_every_fault(self):
        for kind, start, target in (("storno", "Sent", "Storno"), ("cancel", "New", "Cancelled")):
            for repeat in ("refuse", "accept"):
                for fault in ("drop_before", "drop_after", "error_before", "error_after", "garbage", "limit"):
                    with self.subTest(kind=kind, repeat=repeat, fault=fault):
                        self.start(repeat_storno=repeat)
                        row = self.acknowledged(start)
                        cmd = self.client.request_command(row, kind, "invented reason")
                        self.mock.fault(fault, "/" + kind)
                        self.settle(4)
                        self.assertEqual(self.state(cmd, "commands"), "DONE")
                        self.assertEqual(self.client.row(row)["remote_status"], target)
                        self.assertEqual(self.mock.storno_applied, int(kind == "storno"))

    def test_storno_crash_at_every_point(self):
        for point in ("before_send", "sent", "answered", "before_store"):
            with self.subTest(point=point):
                self.start(repeat_storno="accept")
                cmd = self.client.request_command(self.acknowledged("Sent"), "storno", "invented reason")
                self.crash(point)
                self.settle(3)
                self.assertEqual((self.state(cmd, "commands"), self.mock.storno_applied), ("DONE", 1))

    def test_lost_cancel_never_turns_into_storno(self):
        row = self.acknowledged("New")
        cmd = self.client.request_command(row, "cancel", "invented reason")
        self.mock.fault("drop_before", "/cancel")
        self.client.run_once()
        self.mock.set_status(self.client.row(row)["remote_id"], "Sent")
        self.settle(3)
        self.assertEqual((self.state(cmd, "commands"), self.mock.storno_applied), ("MANUAL", 0))
        self.assertTrue(any("status is Sent" in a for a in self.client.alerts()))

    def test_cancel_that_came_too_late_does_not_block_a_storno(self):
        row = self.acknowledged("Sent")
        self.client.request_command(row, "cancel", "invented reason")
        self.settle(1)
        cmd = self.client.request_command(row, "storno", "invented reason")
        with self.assertRaises(sqlite3.IntegrityError):
            self.client.request_command(row, "storno", "invented reason")
        self.settle(1)
        self.assertEqual((self.state(cmd, "commands"), self.mock.storno_applied), ("DONE", 1))

    def test_storno_is_not_repeated_for_ever(self):
        cmd = self.client.request_command(self.acknowledged("Sent"), "storno", "invented reason")
        for _ in range(100):
            self.mock.fault("error_before", "/storno")
            self.client.run_once()
            self.clock.advance(1200)
        self.assertEqual(self.state(cmd, "commands"), "MANUAL")
        self.assertEqual(sum("storno of 1" in a for a in self.client.alerts()), 1)

    def test_storno_whose_invoice_cannot_be_read_goes_to_a_person(self):
        """The state is unknown before the first call, so nothing is ever sent."""
        cmd = self.client.request_command(self.acknowledged("Sent"), "storno", "invented reason")
        self.assertEqual(self.violations(), ["storno of 1 silently stuck in PREPARED"])
        for _ in range(100):
            self.mock.fault("error_before", SEF + "/sales-invoice", "GET")
            self.client.run_once()
            self.clock.advance(1200)
        self.assertEqual((self.state(cmd, "commands"), self.mock.storno_applied), ("MANUAL", 0))
        self.assertEqual(sum("storno of 1" in a for a in self.client.alerts()), 1)
        self.assertSafe()

    def test_the_checks_see_a_storno_that_did_not_happen(self):
        cmd = self.client.request_command(self.acknowledged("Sent"), "storno", "invented reason")
        self.client.db.execute("UPDATE commands SET state='DONE' WHERE id=?", (cmd,))
        self.assertEqual(self.violations(), ["storno of 1 is DONE here, but the invoice is Sent"])

    def test_no_command_while_the_invoice_is_unsettled(self):
        row = self.client.prepare_invoice("1")
        with self.assertRaises(ValueError):
            self.client.request_command(row, "storno", "invented reason")


class StatusTests(MockCase):
    def sent(self, *numbers):
        rows = [self.client.prepare_invoice(n) for n in numbers]
        self.client.run_once()
        return rows

    def statuses(self):
        return [r[0] for r in self.client.rows("SELECT remote_status FROM outbox ORDER BY id")]

    def change(self, row, status):
        self.mock.set_status(self.client.row(row)["remote_id"], status)

    def deliver(self):
        while self.mock.callbacks:
            self.client.on_notification(self.mock.callbacks.popleft())

    def test_partial_sync_repeats_the_day(self):
        for zone in (0, 1):
            with self.subTest(zone=zone):
                self.start(zone_hours=zone)
                rows = self.sent("1", "2", "3")
                for r in rows:
                    self.change(r, "Sent")
                self.clock.advance(DAY)
                self.crash("mid_sync", self.client.sync_changes)
                self.assertEqual(self.statuses().count("Sent"), 1)
                self.assertNotEqual(self.client.meta("watermark"), "2027-01-11")
                self.client.sync_changes()
                self.client.sync_changes()           # a repeated day changes nothing
                self.assertEqual(self.statuses(), ["Sent"] * 3)
                self.assertEqual(len(self.client.rows("SELECT * FROM status_history")), 3)
                self.assertEqual(self.client.meta("watermark"), "2027-01-11")

    def test_day_not_yet_finished_for_the_authority(self):
        """00:30 in Serbia is still yesterday in UTC, so the authority refuses the day."""
        self.start(zone_hours=0)
        self.clock.advance(5.5 * 3600)
        with self.assertRaises(Unclear):
            self.client.sync_changes()
        self.assertNotEqual(self.client.meta("watermark"), "2027-01-11")
        self.clock.advance(6 * 3600)                 # after the night
        self.client.sync_changes()
        self.assertEqual(self.client.meta("watermark"), "2027-01-11")

    def test_outage_longer_than_the_history(self):
        row, = self.sent("1")
        self.client.sync_changes()
        self.change(row, "Approved")
        self.clock.advance(40 * DAY)
        self.client.sync_changes()
        self.assertEqual(self.statuses(), ["Approved"])
        self.assertTrue(any("no status sync since" in a for a in self.client.alerts()))

    def test_subscription_covers_only_the_next_day(self):
        row, = self.sent("1")
        self.client.renew_subscription()
        self.change(row, "Sending")
        self.assertEqual(len(self.mock.callbacks), 0)
        self.clock.advance(DAY)
        self.change(row, "Sent")
        self.assertEqual(len(self.mock.callbacks), 1)
        self.deliver()
        self.assertEqual(self.statuses(), ["Sent"])
        self.clock.advance(DAY)                      # not renewed
        self.change(row, "Approved")
        self.assertEqual(len(self.mock.callbacks), 0)
        self.client.poll_open()
        self.assertEqual(self.statuses(), ["Approved"])

    def test_lost_callback_is_found_by_polling(self):
        row, = self.sent("1")
        self.client.renew_subscription()
        self.clock.advance(DAY)
        self.change(row, "Sent")
        self.mock.callbacks.clear()
        self.assertEqual(self.statuses(), [None])
        self.client.poll_open()
        self.assertEqual(self.statuses(), ["Sent"])

    def test_repeated_reordered_and_forged_callbacks(self):
        row, = self.sent("1")
        self.client.renew_subscription()
        self.clock.advance(DAY)
        for status in ("Sending", "Sent", "Approved"):
            self.change(row, status)
        self.mock.callbacks.reverse()
        self.mock.callbacks.extend(list(self.mock.callbacks))
        self.mock.callbacks.append({"SalesInvoiceId": self.client.row(row)["remote_id"], "NewInvoiceStatus": "Storno"})
        self.mock.callbacks.append({"SalesInvoiceId": 999999, "NewInvoiceStatus": "Sent"})
        self.deliver()
        self.assertEqual(self.statuses(), ["Approved"])

    def test_wrong_subscription_header_does_not_stop_invoices(self):
        """The document says both ApiKey and Token. A wrong guess costs notifications only."""
        self.start(subscribe_header="Token")
        self.client.renew_subscription()
        self.client.renew_subscription()
        self.assertEqual(sum("subscription failed twice" in a for a in self.client.alerts()), 1)
        self.sent("1")
        self.assertSafe()
        self.reopen(subscribe_header="Token")
        self.client.renew_subscription()
        self.assertEqual(self.client.meta("subscription_failures"), "0")

    def test_three_hours_in_sending_become_a_send_error(self):
        row, = self.sent("1")
        self.change(row, "Sending")
        self.clock.advance(3 * 3600)
        self.client.poll_open()
        self.client.poll_open()
        self.assertEqual(self.statuses(), ["Mistake"])
        self.assertEqual(sum("could not deliver" in a for a in self.client.alerts()), 1)
        cmd = self.client.request_command(row, "cancel", "invented reason")
        self.client.run_once()
        self.assertEqual(self.state(cmd, "commands"), "DONE")

    def test_one_unreadable_invoice_does_not_stop_the_others(self):
        for fault, alarm in (("missing", "not found"), ("status_408", "unreadable")):
            with self.subTest(fault=fault):
                self.start()
                rows = self.sent("1", "2")
                self.change(rows[1], "Rejected")
                first = self.client.row(rows[0])["remote_id"]
                if fault == "missing":
                    del self.mock.invoices[first]
                for _ in range(3):
                    if fault != "missing":
                        self.mock.fault(fault, SEF + "/sales-invoice", "GET")
                    self.client.poll_open()
                    self.clock.advance(DAY)
                self.assertEqual(self.client.row(rows[1])["remote_status"], "Rejected")
                self.assertEqual([alarm in a for a in self.client.alerts()], [True])

    def test_invoice_that_disappears_after_a_failed_read_is_reported(self):
        row, = self.sent("1")
        self.mock.fault("status_408", SEF + "/sales-invoice", "GET")
        self.client.poll_open()
        self.assertEqual(self.client.alerts(), [])
        self.mock.invoices.clear()
        self.client.poll_open()
        self.client.poll_open()
        self.assertEqual(sum("not found" in a for a in self.client.alerts()), 1)

    def test_unreadable_invoice_does_not_stop_the_sync(self):
        rows = self.sent("1", "2")
        for r in rows:
            self.change(r, "Sent")
        del self.mock.invoices[self.client.row(rows[0])["remote_id"]]
        self.clock.advance(DAY)
        self.client.sync_changes()
        self.assertEqual(self.client.row(rows[1])["remote_status"], "Sent")
        self.assertEqual(self.client.meta("watermark"), "2027-01-11")

    def test_reconcile_names_what_is_only_at_the_authority(self):
        self.sent("1")
        self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
        self.client.run_once()
        period = "2027-01-10", "2027-01-12"
        self.assertEqual(self.client.reconcile(*period), [])
        self.mock.add_invoice("FOREIGN", "Buyer Example", "1.00")
        self.mock.add_vat({"year": 2026, "vatPeriod": 11, "calculationNumber": "PORTAL", "baseAmount20": 5})
        problems = self.client.reconcile(*period)
        self.assertEqual([p.split()[:3] for p in problems], [["invoice", "FOREIGN", problems[0].split()[2]],
                                                             ["VAT", "record", "PORTAL"]])
        self.assertEqual(self.client.alerts(), problems)

    def test_rejected_invoice_is_still_followed(self):
        row, = self.sent("1")
        for status in ("Rejected", "Approved"):
            self.change(row, status)
            self.client.poll_open()
            self.assertEqual(self.statuses(), [status])

    def test_answer_about_another_invoice_is_not_believed(self):
        row, = self.sent("1")
        plain = self.client.read
        self.client.read = lambda *a, **k: {**plain(*a, **k), "InvoiceId": 999}
        self.client.poll_open()
        self.assertEqual(self.state(row), "MANUAL")
        self.assertSafe()

    def test_unknown_status_stops_that_invoice_only(self):
        rows = self.sent("1", "2")
        self.change(rows[0], "Teleported")
        self.change(rows[1], "Sent")
        self.client.poll_open()
        self.assertEqual([self.state(r) for r in rows], ["MANUAL", "ACKNOWLEDGED"])
        self.assertSafe()


class VatTests(MockCase):
    def each_variant(self):
        for duplicate, lag in itertools.product(("accept", "refuse"), (0, 100)):
            with self.subTest(duplicate=duplicate, lag=lag):
                self.start(duplicate_vat=duplicate, search_lag=lag)
                yield

    def test_every_fault_gives_one_record(self):
        for fault in FAULTS:
            for _ in self.each_variant():
                with self.subTest(fault=fault):
                    row = self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
                    self.mock.fault(fault, VAT, "POST")
                    self.client.run_once()
                    self.client.replace_key("SEF", "sef-key-1")
                    self.settle()
                    self.assertEqual(self.state(row), "ACKNOWLEDGED")
                    self.assertEqual(len(self.mock.vat), 1)
                    self.assertSafe()

    def test_crash_at_every_point(self):
        for point in ("before_send", "sent", "answered", "before_store"):
            for _ in self.each_variant():
                with self.subTest(point=point):
                    row = self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
                    self.crash(point)
                    self.settle()
                    self.assertEqual((self.state(row), len(self.mock.vat)), ("ACKNOWLEDGED", 1))
                    self.assertSafe()

    def test_no_repeat_without_a_successful_search(self):
        self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
        self.mock.fault("drop_after", VAT, "POST")
        self.client.run_once()
        self.clock.advance(400)
        for _ in range(3):
            self.mock.fault("garbage", VAT, "GET")
            self.client.run_once()
            self.clock.advance(400)
        self.assertEqual(self.mock.calls.count(("POST", VAT)), 1)
        self.settle()
        self.assertEqual(len(self.mock.vat), 1)
        self.assertSafe()

    def test_period_already_recorded_by_hand(self):
        self.mock.add_vat({"year": 2026, "vatPeriod": 12, "calculationNumber": "PORTAL", "baseAmount20": 5})
        row = self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
        self.settle(2)
        self.assertEqual((self.state(row), len(self.mock.vat)), ("MANUAL", 1))
        self.assertSafe()

    def test_different_amounts_are_not_adopted(self):
        """Zero and null differ."""
        row = self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
        self.mock.fault("drop_after", VAT, "POST")
        self.client.run_once()
        next(iter(self.mock.vat.values()))["baseAmount10"] = None
        self.settle(3)
        self.assertEqual(self.state(row), "MANUAL")

    def test_one_active_record_per_period(self):
        self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
        with self.assertRaises(sqlite3.IntegrityError):
            self.client.prepare_vat(2026, 12, "V-2", **AMOUNTS)

    def test_first_request_processed_late_is_refused_by_the_authority(self):
        """There is no requestId, but only one recorded collective record per period is allowed."""
        self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
        self.mock.fault("late", VAT, "POST", seconds=5000)
        self.settle(20)
        self.assertEqual(self.mock.calls.count(("POST", VAT)), 2)
        self.assertEqual((len(self.mock.vat), self.client.reconcile("2027-01-11", "2027-01-12")), (1, []))
        self.assertSafe()

    def test_refused_repeat_finds_our_own_first_record(self):
        """The first request is processed between our search and our repeat."""
        row = self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
        self.mock.fault("late", VAT, "POST", seconds=410)
        self.settle(1, 400)
        self.client.hook = lambda point: point == "before_send" and self.clock.advance(20)
        self.client.run_once()
        self.assertEqual((self.mock.calls.count(("POST", VAT)), self.state(row)), (2, "ACKNOWLEDGED"))
        self.assertSafe()

    def test_checks_of_the_authority(self):
        for period, number, code in (((2027, 1), "V-1", "CurrentTaxPeriod"), ((2027, 2), "V-2", "FutureTaxPeriod"),
                                     ((2026, 12), "V", "TooShort")):
            with self.subTest(code=code):
                row = self.client.prepare_vat(*period, number, **AMOUNTS)
                self.settle(2)
                self.assertEqual((self.state(row), len(self.mock.vat)), ("REFUSED", 0))
                self.assertIn(code, self.client.row(row)["reason"])

    def test_number_already_used_in_another_period(self):
        for duplicate in ("accept", "refuse"):
            with self.subTest(duplicate=duplicate):
                self.start(duplicate_vat=duplicate)
                self.mock.add_vat({"year": 2026, "vatPeriod": 11, "calculationNumber": "V-1", "baseAmount20": 5})
                row = self.client.prepare_vat(2026, 12, "V-1", **AMOUNTS)
                self.settle(2)
                self.assertEqual((self.state(row), len(self.mock.vat)), ("MANUAL", 1))

    def test_both_spellings_of_the_answer(self):
        self.start(vat_answer="pascal")
        rows = [self.client.prepare_vat(2026, 11, "V-1", **AMOUNTS), self.client.prepare_vat(2026, 12, "V-2", **AMOUNTS)]
        self.mock.fault("drop_after", VAT, "POST")
        self.settle()
        self.assertEqual({self.state(r) for r in rows}, {"ACKNOWLEDGED"})
        self.assertSafe()


if __name__ == "__main__":
    unittest.main()
