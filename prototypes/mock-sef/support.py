"""Shared test helpers: simulated crashes, a fresh client on the same store, and the final checks."""
import os
import tempfile
import time
import unittest
import uuid
import xml.etree.ElementTree as ET
from collections import Counter

from mock_server import Clock, MockAuthority
from reference_client import COMMANDS, Client


class Crash(BaseException):
    """Power loss. Not an Exception, so no handler in the client can swallow it."""


class BlindClient(Client):
    """Broken on purpose: after an unclear outcome it sends again under a new requestId, unsearched."""

    def _request_id(self, row):
        return str(uuid.uuid4())

    def _search(self, row):
        return [], []


class MockCase(unittest.TestCase):
    client_class = Client

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.start()

    def start(self, **switches):
        """A new mock and a new store."""
        if hasattr(self, "mock"):
            self.stop()
        self.clock = Clock()
        self.mock = MockAuthority(self.clock, **switches)
        self.path = os.path.join(self.folder.name, f"{uuid.uuid4()}.db")
        self.crash_point = None
        self.asked = {}                              # (table, row ID) -> what the test asked for
        self.keys = ["sef-key-1", "eot-key-1"]
        self.client = self.connect()

    def stop(self):
        self.client.close()
        self.mock.close()

    def tearDown(self):
        self.stop()

    def connect(self, **settings):
        client = self.client_class(self.path, self.mock.url, *self.keys, self.clock, self.hook, **settings)
        client.db.execute("PRAGMA synchronous=OFF")  # speed; we simulate a dead process, not a dead disk
        self._record(client)
        return client

    def _record(self, client):
        """Remember the request outside the client, so that a client which alters it is caught."""
        invoice, vat, note = client.prepare_invoice, client.prepare_vat, client.prepare_note

        def prepare_invoice(number, buyer="Buyer Example", total="1200.00"):
            row_id = invoice(number, buyer, total)
            self.asked["outbox", row_id] = {"Number": number, "Buyer": buyer, "Total": total}
            return row_id

        def prepare_vat(year, period, number, **amounts):
            row_id = vat(year, period, number, **amounts)
            self.asked["outbox", row_id] = {"year": year, "vatPeriod": period, "calculationNumber": number, **amounts}
            return row_id

        def prepare_note(number, customer="Customer Example", **values):
            note_id = note(number, customer, **values)
            self.asked["notes", note_id] = {"ID": number, "Customer": customer}
            return note_id
        client.prepare_invoice, client.prepare_vat, client.prepare_note = prepare_invoice, prepare_vat, prepare_note

    def hook(self, point):
        if point == "before_send":
            self.arrived = len(self.mock.calls)
        if point == self.crash_point:
            self.crash_point = None
            if point == "sent":                      # let the request reach the mock before we "die"
                limit = time.monotonic() + 1
                while len(self.mock.calls) == self.arrived and time.monotonic() < limit:
                    time.sleep(0.001)
                with self.mock.lock:
                    pass
            raise Crash(point)

    def crash(self, point, action=None):
        """Run until the named point, die there, reopen the store in a new client."""
        self.crash_point = point
        with self.assertRaises(Crash):
            (action or self.client.run_once)()
        self.reopen()

    def reopen(self, **settings):
        self.client.close()
        self.client = self.connect(**settings)

    def settle(self, rounds=12, step=400):
        for _ in range(rounds):
            self.client.run_once()
            self.clock.advance(step)

    def state(self, row_id, table="outbox"):
        return self.client.row(row_id, table)["state"]

    def uploads(self):
        return self.mock.calls.count(("POST", "/api/publicApi/sales-invoice/ubl"))

    def violations(self):
        """Compare the mock's truth with the client's store. An empty list means safe and complete."""
        bad, c = [], self.client
        with self.mock.lock:
            self.mock.tick()                         # late requests are processed even if nobody asks
            invoices = Counter(i["Number"] for i in self.mock.invoices.values())
            records = Counter((r["year"], r["vatPeriod"]) for r in self.mock.vat.values()
                              if r["vatRecordingStatus"] == 10)
            notes = Counter(n["Number"] for n in self.mock.notes.values())
        for what, counts in (("invoices", invoices), ("VAT records", records), ("notes", notes)):
            bad += [f"{n} {what} for {key}" for key, n in counts.items() if n > 1]
        alerts = "\n".join(c.alerts())
        for r in c.rows("SELECT * FROM outbox"):
            if r["state"] == "ACKNOWLEDGED":
                remote = (self.mock.invoices if r["kind"] == "INVOICE" else self.mock.vat).get(r["remote_id"])
                if not remote:
                    bad.append(f"{r['number']} acknowledged, but the authority does not have it")
                elif any(remote.get(k) != v for k, v in self.asked["outbox", r["id"]].items()):
                    bad.append(f"{r['number']} differs from what was asked for")
            elif r["state"] == "REFUSED" and (
                    any(i["rid"] == r["request_id"] for i in self.mock.invoices.values()) if r["kind"] == "INVOICE"
                    else any(v["calculationNumber"] == r["number"] for v in self.mock.vat.values())):
                bad.append(f"{r['number']} is REFUSED here, but the authority has it")
            elif r["state"] not in ("MANUAL", "REFUSED") or r["number"] not in alerts:
                bad.append(f"{r['number']} silently stuck in {r['state']}")
        for m in c.rows("SELECT c.*, o.number, o.remote_id FROM commands c JOIN outbox o ON o.id = c.outbox_id"):
            name, status = f"{m['kind']} of {m['number']}", self.mock.invoices[m["remote_id"]]["Status"]
            if m["state"] == "DONE" and status != COMMANDS[m["kind"]][2]:
                bad.append(f"{name} is DONE here, but the invoice is {status}")
            elif m["state"] not in ("DONE", "MANUAL") or m["state"] == "MANUAL" and name not in alerts:
                bad.append(f"{name} silently stuck in {m['state']}")
        for n in c.rows("SELECT * FROM notes"):
            if n["state"] in ("REGISTERED", "DEPARTED"):
                remote = self.mock.notes.get(n["document_id"])
                if not remote:
                    bad.append(f"note {n['number']} registered, but the authority does not have it")
                elif remote["xml"] != n["body"] or any(ET.fromstring(remote["xml"]).findtext(k) != v
                                                       for k, v in self.asked["notes", n["id"]].items()):
                    bad.append(f"note {n['number']} differs from what was sent or asked for")
            elif n["state"] == "REJECTED" and {r["body"] for r in c.rows(
                    "SELECT body FROM note_requests WHERE note_id=?", n["id"])} & {
                    r["xml"] for r in self.mock.notes.values()}:
                bad.append(f"note {n['number']} is REJECTED here, but the authority has it")
            elif n["state"] not in ("MANUAL", "REJECTED", "DISPUTED") or n["number"] not in alerts:
                bad.append(f"note {n['number']} silently stuck in {n['state']}")
        if len(c.rows("SELECT * FROM ledger")) != len({r["doc_key"] for r in c.rows("SELECT doc_key FROM outbox")}):
            bad.append("a document without an outbox row")
        return bad

    def assertSafe(self):
        self.assertEqual(self.violations(), [])
