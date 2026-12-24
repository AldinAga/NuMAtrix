"""Throwaway reference client: outbox, unknown outcomes, status sync. Not production code.

It implements the PROPOSED rules of docs/integrations and is written to be safe under every switch
of the mock. Five ideas carry it:

  1. requestId and bytes are stored before the first call and never change.
  2. After an unclear outcome: wait, search, and only then repeat the same bytes with the same ID.
  3. Only a known validation code is a refusal. If an earlier attempt was unclear, a refused repeat
     that the search cannot explain goes to a person, never to a new requestId.
  4. Whatever cannot be decided goes to MANUAL with an alert. Nothing disappears.
  5. Stock follows our own loading document, never a state of the authority.
"""
import hashlib
import http.client
import json
import random
import sqlite3
import uuid
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import urlencode, urlsplit

from mock_server import EOT, SEF, VAT, require_loopback

# Forward order matters: the search takes one status at a time while invoices move on. An invoice
# that moves forward during the search is met again later in the list, never skipped.
STATUSES = ("Draft", "New", "Sending", "Mistake", "Sent", "Approved", "Rejected", "Cancelled", "Storno")
FINAL = ("Cancelled", "Storno")
DUPLICATE = ("InvoiceNumberNotUnique", "EInvoiceNumberDublicate", "GroupVatRecordAlreadyExistsForTaxPeriod",
             "DuplicateCalculationNumber")  # the last one is the mock's own name
REFUSALS = DUPLICATE + (
    "InvoiceDeliveryDateMissing", "GroupVatRecordCannotSelectFutureTaxPeriod",
    "GroupVatRecordCannotSelectCurrentTaxPeriod", "InvoiceForCancellationNotInSpecificStatus",
    "InvoiceCannotBeStornoCancelled",
    "InvalidDocument", "CalculationNumberTooShort")  # the last two are the mock's own names
COMMANDS = {  # allowed states from API.md
    "cancel": ("cancelComments", ("Draft", "New", "Mistake"), "Cancelled"),
    "storno": ("stornoComment", ("Sent", "Approved", "Rejected"), "Storno"),
}
SCHEMA = """BEGIN;
CREATE TABLE IF NOT EXISTS ledger(doc_key TEXT PRIMARY KEY, amount TEXT);
CREATE TABLE IF NOT EXISTS outbox(
  id INTEGER PRIMARY KEY, kind TEXT, doc_key TEXT, number TEXT, request_id TEXT UNIQUE, body BLOB, sha TEXT,
  state TEXT DEFAULT 'PREPARED', maybe INTEGER DEFAULT 0, attempt INTEGER DEFAULT 0, first_attempt REAL,
  next_at REAL DEFAULT 0, lease_until REAL DEFAULT 0, remote_id INTEGER, all_ids TEXT, remote_status TEXT, reason TEXT,
  unread_since REAL);
CREATE UNIQUE INDEX IF NOT EXISTS one_document ON outbox(kind, doc_key) WHERE state <> 'REFUSED';
CREATE TRIGGER IF NOT EXISTS frozen BEFORE UPDATE OF request_id, body, sha ON outbox
  BEGIN SELECT RAISE(ABORT, 'request and bytes are frozen'); END;
CREATE TABLE IF NOT EXISTS commands(
  id INTEGER PRIMARY KEY, outbox_id INTEGER, kind TEXT, comment TEXT, state TEXT DEFAULT 'PREPARED',
  requested REAL, next_at REAL DEFAULT 0, reason TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS one_command ON commands(outbox_id) WHERE state <> 'MANUAL';
CREATE TABLE IF NOT EXISTS notes(
  id INTEGER PRIMARY KEY, number TEXT UNIQUE, customer TEXT, public INTEGER, item TEXT, qty INTEGER,
  issue_date TEXT, request_id TEXT, body BLOB, state TEXT DEFAULT 'QUEUED',
  submissions INTEGER DEFAULT 0, first_attempt REAL, last_attempt REAL, next_at REAL DEFAULT 0, document_id TEXT, remote_state TEXT, reason TEXT, alarmed INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS note_requests(request_id TEXT PRIMARY KEY, note_id INTEGER, day TEXT, body BLOB);
CREATE TABLE IF NOT EXISTS stock_moves(note_id INTEGER PRIMARY KEY, item TEXT, qty INTEGER);
CREATE TABLE IF NOT EXISTS status_history(event_id INTEGER PRIMARY KEY, remote_id INTEGER, status TEXT);
CREATE TABLE IF NOT EXISTS remote_docs(remote_id INTEGER PRIMARY KEY, number TEXT, buyer TEXT, total TEXT);
CREATE TABLE IF NOT EXISTS archive(id INTEGER PRIMARY KEY, at REAL, call TEXT, status INTEGER, body BLOB);
CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY, at REAL, text TEXT);
CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT);
COMMIT;
"""


class Unclear(Exception):
    """The outcome is unknown, or a read gave nothing usable."""


class NotNow(Exception):
    """The queue of one authority is stopped or paused; this call was not processed."""


class Refused(Exception):
    """A definite negative answer."""


def invoice_xml(number, buyer, total):
    return f"<Invoice><ID>{number}</ID><Buyer>{buyer}</Buyer><Total>{total}</Total></Invoice>".encode()


def lower_names(record):
    """The document shows VAT answers both as groupVatId and as GroupVatId."""
    return {k[:1].lower() + k[1:]: v for k, v in record.items()}


def local_day(t):
    # Fixed UTC+1 keeps the prototype free of a time zone package; real code needs Europe/Belgrade.
    return datetime.fromtimestamp(t + 3600, timezone.utc).date()


def night(t):
    """SEF is closed every day from 01:00 to 06:00."""
    return 1 <= datetime.fromtimestamp(t + 3600, timezone.utc).hour < 6


def error_code(raw):
    try:
        return json.loads(raw)["code"]
    except (ValueError, KeyError, TypeError):
        return None


def days(first, last):
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


class Client:
    def __init__(self, db, url, sef_key, eot_key, now, hook=lambda point: None, *, settle=300, lease=60,
                 max_age=86400, pending_limit=1800, timeout=5.0, subscribe_header="ApiKey"):
        target = urlsplit(url)
        if target.scheme != "http" or target.username is not None:
            raise ValueError("refused: only plain http to the local mock")
        self.host, self.port = require_loopback(target.hostname or ""), target.port
        self.keys = {"SEF": sef_key, "EOT": eot_key}
        self.now, self.hook, self.settle, self.lease = now, hook, settle, lease
        self.max_age, self.pending_limit, self.timeout = max_age, pending_limit, timeout
        self.subscribe_header = subscribe_header
        self.rng = random.Random(1)
        self.db = sqlite3.connect(db)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA synchronous=FULL")      # an unclear attempt must survive a power loss
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    # --- small helpers --------------------------------------------------------------------------
    def rows(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def meta(self, key, default=None):
        row = self.db.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()
        return row[0] if row else default

    def set_meta(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES(?,?)", (key, str(value)))

    def alert(self, text):
        self.db.execute("INSERT INTO alerts(at, text) VALUES(?,?)", (self.now(), text))

    def alerts(self):
        return [r["text"] for r in self.rows("SELECT text FROM alerts ORDER BY id")]

    def later(self, attempt=1):
        return self.now() + self.settle + self.rng.uniform(0, 10 * 2 ** min(attempt, 6))

    # --- transport ------------------------------------------------------------------------------
    def call(self, system, method, path, query=None, body=None, ctype="application/json", header=None,
             affects_queue=True):
        """Return the 200 body, or raise Unclear, NotNow or Refused. No redirects, no proxy."""
        write = method == "POST" and not path.endswith(("/ids", "/changes"))
        headers = {header or {"SEF": "ApiKey", "EOT": "Api-key"}[system]: self.keys[system], "Content-Type": ctype}
        conn = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        try:
            conn.request(method, path + ("?" + urlencode(query) if query else ""), body, headers)
            if write:
                self.hook("sent")
            answer = conn.getresponse()
            status, raw, wait = answer.status, answer.read(), answer.getheader("Retry-After")
        except (OSError, http.client.HTTPException) as e:
            raise Unclear(type(e).__name__) from e
        finally:
            conn.close()
        if write:
            self.hook("answered")                    # answer in memory only, nothing stored
        with self.db:
            if write:
                self.db.execute("INSERT INTO archive(at, call, status, body) VALUES(?,?,?,?)",
                                (self.now(), f"{method} {path}", status, raw))
            if status in (401, 403) and affects_queue:
                self.set_meta("stopped:" + system, status)
                self.alert(f"{system}: key refused ({status}), queue stopped")
            if status == 429 and affects_queue:
                self.set_meta("paused:" + system, self.now() + float(wait or 60))
        if status in (401, 403, 429):
            raise NotNow(status)
        if status == 200:
            return raw
        if status == 400 and error_code(raw) in REFUSALS:
            raise Refused(error_code(raw))
        raise Unclear(f"HTTP {status}" + (", not recognised" if 400 <= status < 500 else ""))

    def read(self, system, method, path, query=None):
        """A read whose answer must be complete JSON; anything else proves nothing."""
        try:
            return json.loads(self.call(system, method, path, query), parse_float=Decimal)
        except (ValueError, Refused) as e:
            raise Unclear(f"unusable read: {e}") from e

    def runnable(self, system):
        if system == "SEF" and night(self.now()):
            return False
        return self.meta("stopped:" + system) is None and self.now() >= float(self.meta("paused:" + system, 0))

    def replace_key(self, system, key):
        self.keys[system] = key
        with self.db:
            self.db.execute("DELETE FROM meta WHERE k=?", ("stopped:" + system,))

    # --- documents ------------------------------------------------------------------------------
    def prepare(self, kind, doc_key, number, body, amount):
        """Document and outbox row in one transaction, before any network call."""
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO ledger VALUES(?,?)", (doc_key, str(amount)))
            self.hook("mid_prepare")
            return self.db.execute(
                "INSERT INTO outbox(kind, doc_key, number, request_id, body, sha) VALUES(?,?,?,?,?,?)",
                (kind, doc_key, number, str(uuid.uuid4()), body, hashlib.sha256(body).hexdigest())).lastrowid

    def prepare_invoice(self, number, buyer="Buyer Example", total="1200.00"):
        return self.prepare("INVOICE", f"INV/2027/{number}", number, invoice_xml(number, buyer, total), total)

    def prepare_vat(self, year, period, number, **amounts):
        """One active collective record per period. None means "not used", 0 is an amount."""
        body = json.dumps({"year": year, "vatPeriod": period, "calculationNumber": number, **amounts}).encode()
        return self.prepare("VAT", f"VAT/{year}/{period}", number, body, amounts)

    def row(self, row_id, table="outbox"):
        return self.db.execute(f"SELECT * FROM {table} WHERE id=?", (row_id,)).fetchone()

    def run_once(self):
        """One pass of the worker over everything that is due."""
        work = [("SEF", "outbox", ("PREPARED", "UNKNOWN", "IN_FLIGHT"), self._send),
                ("SEF", "commands", ("PREPARED", "UNKNOWN"), self._command),
                ("EOT", "notes", ("QUEUED", "SUBMITTED", "UNCERTAIN"), self._note)]
        for system, table, states, step in work:
            marks = ",".join("?" * len(states))
            for r in self.rows(f"SELECT id FROM {table} WHERE state IN ({marks}) AND next_at<=? ORDER BY id",
                               *states, self.now()):
                if not self.runnable(system):
                    break
                try:
                    step(r["id"])
                except NotNow:
                    break

    # --- invoice and collective VAT record ------------------------------------------------------
    def _send(self, row_id):
        now = self.now()
        with self.db:                                # restart or a dead worker: outcome unknown
            self.db.execute("UPDATE outbox SET state='UNKNOWN', maybe=1, next_at=lease_until+? "
                            "WHERE id=? AND state='IN_FLIGHT' AND lease_until<=?", (self.settle, row_id, now))
            before = self.row(row_id)
            claimed = self.db.execute(
                "UPDATE outbox SET state='IN_FLIGHT', attempt=attempt+1, lease_until=?, "
                "first_attempt=COALESCE(first_attempt, ?) WHERE id=? AND state IN ('PREPARED','UNKNOWN') AND next_at<=?",
                (now + self.lease, now, row_id, now)).rowcount
        if not claimed:
            return
        row = self.row(row_id)
        try:
            # VAT creation has no requestId at all, so it is searched before the first call too.
            if before["state"] == "UNKNOWN" or row["kind"] == "VAT":
                if self._settle_by_search(row):
                    return
                # Age counts from the FIRST attempt: repeated attempts do not renew the ID at SEF.
                if now - row["first_attempt"] > self.max_age:
                    return self._finish(row, "MANUAL", reason="not found, too old to repeat")
            self.hook("before_send")
            if self.now() >= row["lease_until"]:
                return                               # another worker may own the row now
            self._post(row)
        except NotNow:                               # raised by the search; _post handles its own
            self._finish(row, "UNKNOWN" if row["maybe"] else "PREPARED")
            raise
        except Unclear as e:
            sent = str(e) != "search"
            if "not recognised" in str(e) and str(e) != row["reason"]:
                with self.db:
                    self.alert(f"{row['kind']} {row['number']}: {e}, treated as unclear")
            self._finish(row, "UNKNOWN" if sent or row["maybe"] else "PREPARED", maybe=int(sent or row["maybe"]),
                         next_at=self.later(row["attempt"]), reason=str(e))

    def _request_id(self, row):
        return row["request_id"]

    def _post(self, row):
        try:
            if row["kind"] == "INVOICE":
                raw = self.call("SEF", "POST", SEF + "/sales-invoice/ubl", {"requestId": self._request_id(row)},
                                row["body"], "application/xml")
                key = "SalesInvoiceId"
            else:
                raw, key = self.call("SEF", "POST", VAT, body=row["body"]), "groupVatId"
        except Refused as e:
            duplicate = any(code in str(e) for code in DUPLICATE)
            if (row["maybe"] or duplicate) and self._settle_by_search(row):
                return
            # REFUSED allows a new requestId. So it needs a first attempt that was answered in order.
            # A search that finds nothing proves nothing, and a duplicate is never renumbered.
            return self._finish(row, "MANUAL" if duplicate or row["maybe"] else "REFUSED", reason=str(e))
        except NotNow:                               # that 401 or 429 were not processed is stated nowhere
            self._finish(row, "UNKNOWN", maybe=1, next_at=self.later(row["attempt"]))
            raise
        try:
            ids = json.loads(raw)
            if row["kind"] == "VAT":
                ids = lower_names(ids)
            remote_id = int(ids[key])
        except (ValueError, KeyError, TypeError) as e:
            raise Unclear("unreadable answer") from e
        self.hook("before_store")
        self._finish(row, "ACKNOWLEDGED", remote_id=remote_id, all_ids=json.dumps(ids))

    def _finish(self, row, state, **values):
        """Write a result only if this worker still owns this attempt."""
        values = {"next_at": 0, **values, "state": state}
        with self.db:
            sets = ", ".join(f"{k}=?" for k in values)
            done = self.db.execute(f"UPDATE outbox SET {sets} WHERE id=? AND attempt=? AND state='IN_FLIGHT'",
                                   (*values.values(), row["id"], row["attempt"])).rowcount
            if done and state in ("MANUAL", "REFUSED"):
                self.alert(f"{row['kind']} {row['number']}: {state}, {values.get('reason')}")

    def _settle_by_search(self, row):
        """True if the search decided the row. Raises Unclear if the search was not complete."""
        try:
            found, others = self._search(row)
        except Unclear as e:
            raise Unclear("search") from e
        if not found and not others:
            return False
        same = len(found) == 1 and not others and self._same(row, found[0])
        if same and row["maybe"]:                    # our own earlier attempt
            f = found[0]
            self._finish(row, "ACKNOWLEDGED", remote_id=f.get("InvoiceId") or f.get("groupVatId"),
                         reason="found by search")
        else:
            self._finish(row, "MANUAL", reason=f"authority already has {len(found)} with this number, "
                                               f"{len(others)} other for the period")
        return True

    def _search(self, row):
        first, last = local_day(row["first_attempt"]) - timedelta(days=1), local_day(self.now())
        if row["kind"] == "VAT":
            sent = json.loads(row["body"])
            records = self.vat_records(first, last)
            found = [r for r in records if r["calculationNumber"] == row["number"]]
            return found, [r for r in records if r not in found and r["vatRecordingStatus"] == 10
                           and (r["year"], r["vatPeriod"]) == (sent["year"], sent["vatPeriod"])]
        return [i for i in self.scan(first, last) if i["Number"] == row["number"]], []

    def scan(self, first, last):
        """All outgoing invoices of the period. There is no search by number, so each one is read."""
        ids = []
        for status in STATUSES:
            answer = self.read("SEF", "POST", SEF + "/sales-invoice/ids",
                               {"status": status, "dateFrom": first, "dateTo": last})
            ids += [i for i in answer["SalesInvoiceIds"] if i not in ids]
        return [self.remote_doc(i) for i in ids]

    def remote_doc(self, invoice_id):
        """Number, buyer and total are only in the UBL. It never changes, so it is read once."""
        known = self.db.execute("SELECT number, buyer, total FROM remote_docs WHERE remote_id=?", (invoice_id,)).fetchone()
        if not known:
            try:
                doc = ET.fromstring(self.call("SEF", "GET", SEF + "/sales-invoice/xml", {"invoiceId": invoice_id}))
                known = [doc.findtext(tag) for tag in ("ID", "Buyer", "Total")]
            except (ET.ParseError, Refused) as e:
                raise Unclear(f"unusable read: {e}") from e
            if None in known:
                raise Unclear("incomplete UBL")
            with self.db:
                self.db.execute("INSERT OR IGNORE INTO remote_docs VALUES(?,?,?,?)", (invoice_id, *known))
        return {"InvoiceId": invoice_id, **dict(zip(("Number", "Buyer", "Total"), known))}

    def vat_records(self, first, last):
        return [lower_names(r) for r in self.read("SEF", "GET", VAT, {"dateFrom": first, "dateTo": last})]

    @staticmethod
    def _same(row, remote):
        if row["kind"] == "VAT":
            sent = json.loads(row["body"], parse_float=Decimal)
            return remote["vatRecordingStatus"] == 10 and all(remote.get(k) == v for k, v in sent.items())
        doc = ET.fromstring(row["body"])
        return (doc.findtext("Buyer"), Decimal(doc.findtext("Total"))) == (remote["Buyer"], Decimal(remote["Total"]))

    # --- cancel and storno: no requestId, so read the state, then repeat ------------------------
    def request_command(self, row_id, kind, comment):
        if self.row(row_id)["state"] != "ACKNOWLEDGED":
            raise ValueError("the invoice itself is not settled yet")
        with self.db:
            return self.db.execute("INSERT INTO commands(outbox_id, kind, comment, requested) VALUES(?,?,?,?)",
                                   (row_id, kind, comment, self.now())).lastrowid

    def _command(self, command_id):
        cmd = self.row(command_id, "commands")
        invoice = self.row(cmd["outbox_id"])
        field, allowed, target = COMMANDS[cmd["kind"]]
        try:
            status = self.refresh(invoice)
            if status in allowed:
                with self.db:
                    self.db.execute("UPDATE commands SET state='UNKNOWN' WHERE id=?", (command_id,))
                self.hook("before_send")
                try:
                    self.call("SEF", "POST", f"{SEF}/sales-invoice/{cmd['kind']}",
                              body=json.dumps({"invoiceId": invoice["remote_id"], field: cmd["comment"]}))
                    self.hook("before_store")
                except Refused:
                    pass                             # the state read below decides
                status = self.refresh(invoice)
            state, reason = ("DONE", None) if status == target else ("MANUAL", f"status is {status}")
            with self.db:
                self.db.execute("UPDATE commands SET state=?, reason=? WHERE id=?", (state, reason, command_id))
                if state == "MANUAL":
                    self.alert(f"{cmd['kind']} of {invoice['number']}: {reason}")
        except Unclear as e:
            # From the request, not the first call: an unreadable invoice may prevent any call.
            old = self.now() - cmd["requested"] > self.max_age
            with self.db:
                self.db.execute("UPDATE commands SET next_at=?, state=CASE WHEN ? THEN 'MANUAL' ELSE state END, "
                                "reason=? WHERE id=?", (self.later(), old, str(e), command_id))
                if old:
                    self.alert(f"{cmd['kind']} of {invoice['number']}: no clear result, too old to go on")

    # --- status: notification is a hint, polling is the truth -----------------------------------
    def refresh(self, row):
        """Read one invoice with our own key and store its status."""
        remote = self.read("SEF", "GET", SEF + "/sales-invoice", {"invoiceId": row["remote_id"]})
        status, ok = remote["Status"], remote["InvoiceId"] == row["remote_id"]
        with self.db:
            self.db.execute("UPDATE outbox SET remote_status=?, unread_since=NULL WHERE id=?", (status, row["id"]))
            if not ok or status not in STATUSES:     # never map to the nearest known state
                self.db.execute("UPDATE outbox SET state='MANUAL', reason=? WHERE id=?",
                                (f"unexpected status {status} or ID", row["id"]))
                self.alert(f"INVOICE {row['number']}: unexpected status {status} or ID")
            elif status == "Mistake" != row["remote_status"]:
                self.alert(f"INVOICE {row['number']}: SEF could not deliver it, a person cancels or sends again")
        return status

    def on_notification(self, payload):
        """Untrusted: it may only cause a read of an invoice that we already know."""
        for row in self.rows("SELECT * FROM outbox WHERE kind='INVOICE' AND remote_id=?", payload.get("SalesInvoiceId")):
            self._poll(row)

    def _poll(self, row):
        """One unreadable invoice must not stop the others. One alert: at once if SEF does not know the
        ID, otherwise when it has been unreadable for longer than the age limit."""
        try:
            self.refresh(row)
        except Unclear as e:
            since, now, missing = row["unread_since"], self.now(), "HTTP 404" in str(e)
            with self.db:
                if since is None:
                    self.db.execute("UPDATE outbox SET unread_since=? WHERE id=?", (now, row["id"]))
                if since != -1 and (missing or now - (since or now) > self.max_age):
                    # -1 marks the alert as given until the next successful read
                    self.db.execute("UPDATE outbox SET unread_since=-1 WHERE id=?", (row["id"],))
                    self.alert(f"INVOICE {row['number']}: {'not found at SEF' if missing else 'unreadable'}, {e}")

    def poll_open(self):
        for row in self.rows("SELECT * FROM outbox WHERE kind='INVOICE' AND state='ACKNOWLEDGED' "
                             "AND COALESCE(remote_status,'') NOT IN (?,?)", *FINAL):
            self._poll(row)

    def sync_changes(self):
        """Load finished days, one day of overlap. The watermark moves only after a complete day."""
        yesterday = local_day(self.now()) - timedelta(days=1)
        mark = date.fromisoformat(self.meta("watermark", str(yesterday - timedelta(days=1))))
        if (yesterday - mark).days > 28:             # history is kept for one month only
            self.poll_open()
            with self.db:
                self.alert(f"no status sync since {mark}: open invoices were read one by one")
                self.set_meta("watermark", yesterday - timedelta(days=2))
            mark = yesterday - timedelta(days=2)
        for day in days(mark, yesterday):
            for e in self.read("SEF", "POST", SEF + "/sales-invoice/changes", {"date": day}):
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO status_history VALUES(?,?,?)",
                                    (e["EventId"], e["SalesInvoiceId"], e["NewInvoiceStatus"]))
                self.on_notification(e)              # current status is read, event order does not matter
                self.hook("mid_sync")
            with self.db:
                self.set_meta("watermark", max(day, mark))

    def renew_subscription(self):
        """Daily job. A failure, also 401 because of the header question, must not stop the queue."""
        try:
            self.call("SEF", "POST", SEF + "/subscribe", header=self.subscribe_header, affects_queue=False)
            failures = 0
        except (Unclear, NotNow, Refused):
            failures = int(self.meta("subscription_failures", 0)) + 1
        with self.db:
            self.set_meta("subscription_failures", failures)
            if failures == 2:
                self.alert("subscription failed twice; polling continues")

    def reconcile(self, first, last):
        """What does the authority hold that we do not? The last line of defence."""
        problems = []
        ours = {(r["kind"], r["remote_id"]) for r in self.rows("SELECT kind, remote_id FROM outbox")}
        for inv in self.scan(first, last):
            if ("INVOICE", inv["InvoiceId"]) not in ours:
                problems.append(f"invoice {inv['Number']} ({inv['InvoiceId']}) is not linked in the ERP")
        for rec in self.vat_records(first, last):
            if rec["vatRecordingStatus"] == 10 and ("VAT", rec["groupVatId"]) not in ours:
                problems.append(f"VAT record {rec['calculationNumber']} ({rec['groupVatId']}) is not linked in the ERP")
        with self.db:
            for p in problems:
                self.alert(p)
        return problems

    # --- dispatch note --------------------------------------------------------------------------
    def prepare_note(self, number, customer="Customer Example", item="CHAIR", qty=10, public=False):
        with self.db:
            note_id = self.db.execute("INSERT INTO notes(number, customer, item, qty, public) VALUES(?,?,?,?,?)",
                                      (number, customer, item, qty, int(public))).lastrowid
            self._build(note_id)
        return note_id

    def _build(self, note_id):
        """New date and new requestId, always the same number. Runs inside the caller's transaction."""
        n, today, rid = self.row(note_id, "notes"), str(local_day(self.now())), str(uuid.uuid4())
        body = (f'<DespatchAdvice public="{n["public"]}"><ID>{n["number"]}</ID><IssueDate>{today}</IssueDate>'
                f'<Customer>{n["customer"]}</Customer></DespatchAdvice>').encode()
        self.db.execute("UPDATE notes SET issue_date=?, request_id=?, body=? WHERE id=?", (today, rid, body, note_id))

    def _set_note(self, note_id, state, alert=False, **values):
        values["state"] = state
        with self.db:
            sets = ", ".join(f"{k}=?" for k in values)
            self.db.execute(f"UPDATE notes SET {sets} WHERE id=?", (*values.values(), note_id))
            if alert:
                self.alert(f"note {self.row(note_id, 'notes')['number']}: {state}, {values.get('reason')}")

    def _note(self, note_id):
        n = self.row(note_id, "notes")
        try:
            if n["state"] == "QUEUED":
                self._submit(note_id)
            else:
                self._resolve(n)
        except Unclear as e:
            n = self.row(note_id, "notes")
            late = self.now() - (n["last_attempt"] or self.now()) > self.pending_limit and not n["alarmed"]
            self._set_note(note_id, n["state"], late, next_at=self.now() + 60, alarmed=int(late or n["alarmed"]),
                           reason=f"no result can be read: {e}")

    def _submit(self, note_id):
        with self.db:                                # everything is stored before the call
            if self.row(note_id, "notes")["issue_date"] != str(local_day(self.now())):
                self._build(note_id)                 # the issue date must be today
            n = self.row(note_id, "notes")
            self.db.execute("UPDATE notes SET state='UNCERTAIN', submissions=submissions+1, next_at=0, "
                            "first_attempt=COALESCE(first_attempt,?), last_attempt=? WHERE id=?", (self.now(), self.now(), note_id))
            self.db.execute("INSERT OR IGNORE INTO note_requests VALUES(?,?,?,?)",
                            (n["request_id"], note_id, n["issue_date"], n["body"]))
        self.hook("before_send")
        edge = uuid.uuid4().hex
        body = (f'--{edge}\r\nContent-Disposition: form-data; name="RequestId"\r\n\r\n{n["request_id"]}\r\n'
                f'--{edge}\r\nContent-Disposition: form-data; name="File"; filename="note.xml"\r\n'
                f'Content-Type: application/xml\r\n\r\n').encode() + n["body"] + f"\r\n--{edge}--\r\n".encode()
        # Any answer but 200 raises and leaves the note UNCERTAIN: only the query decides.
        self.call("EOT", "POST", EOT + "/requests", body=body, ctype=f"multipart/form-data; boundary={edge}")
        self.hook("before_store")
        self._set_note(note_id, "SUBMITTED")         # taken for processing, still no note

    def _changes(self, path, note_id):
        """Events of every request ever made for this note. A result is filed under the day on which it
        came, so each day is read from the one before the request (UTC days) to today."""
        events = {}
        for r in self.rows("SELECT * FROM note_requests WHERE note_id=?", note_id):
            for d in days(date.fromisoformat(r["day"]) - timedelta(days=1), local_day(self.now())):
                events.update((e["id"], e) for e in self._feed(path, d, r["request_id"]))
        return list(events.values())

    def _feed(self, path, day, request_id=None):
        """Newest first, so a new event shifts the pages. Read again until one pass was undisturbed."""
        for _ in range(5):
            page, events, totals = 0, [], set()
            while True:
                query = {"date": day, "page": page, **({"requestId": request_id} if request_id else {})}
                answer = self.read("EOT", "GET", EOT + path, query)
                events += answer["items"]
                totals.add(answer["totalCount"])
                page += 1
                if not answer["items"] or len(events) >= answer["totalCount"]:
                    break
            if totals == {len({e["id"] for e in events})}:
                return events
        raise Unclear("the feed keeps moving")

    def _document_ids(self, note_id, events):
        """The result may name the document or not; the supplier feed names it under the same requestId."""
        ids = {e["data"].get("documentId") for e in events}
        if None in ids:
            ids |= {e["data"]["despatchAdvice"]["id"] for e in self._changes("/suppliers/changes", note_id)
                    if e["type"].endswith(".DespatchAdviceCreated")}
        if ids == {None}:
            raise Unclear("success without a document ID")
        return ids - {None}

    def _register(self, n, document_id, sent):
        """The valid content is the XML of the request that won, not the last one that we built."""
        self._set_note(n["id"], "REGISTERED", document_id=document_id, reason=None,
                       request_id=sent["request_id"], body=sent["body"], issue_date=sent["day"])

    def _number_exists(self, n):
        """Our number is registered, but none of our requests shows a success. Whose note is it?"""
        sent = self.rows("SELECT * FROM note_requests WHERE note_id=? ORDER BY day", n["id"])
        ids = {e["data"]["despatchAdvice"]["id"]
               for d in days(date.fromisoformat(sent[0]["day"]) - timedelta(days=1), local_day(self.now()))
               for e in self._feed("/suppliers/changes", d) if e["data"]["despatchAdvice"]["documentNumber"] == n["number"]}
        if not ids and self.now() - n["last_attempt"] < self.pending_limit:
            return self._set_note(n["id"], n["state"], next_at=self.now() + 60)      # our success may still appear
        for document_id in ids:
            xml = self.call("EOT", "GET", f"{EOT}/suppliers/despatch-advices/{document_id}/xml/download")
            for r in sent:
                if r["body"] == xml:
                    return self._register(n, document_id, r)
        self._set_note(n["id"], "MANUAL", True, reason="number exists, but not with our content")

    def _resolve(self, n):
        events = self._changes("/requests/changes", n["id"])
        kind = {k: [e for e in events if e["type"].endswith("." + k)] for k in ("Succeeded", "Failed", "Pending")}
        ids = self._document_ids(n["id"], kind["Succeeded"]) if kind["Succeeded"] else set()
        if len(ids) == 1:
            # One success wins over any later failure: a repeat may fail as a duplicate of ourselves.
            return self._register(n, ids.pop(), self.db.execute(
                "SELECT * FROM note_requests WHERE request_id=?", (kind["Succeeded"][0]["requestId"],)).fetchone())
        if ids:
            return self._set_note(n["id"], "MANUAL", True, reason="several documents for one note")
        if len(kind["Pending"]) > len(kind["Failed"]):
            late = self.now() - n["last_attempt"] > self.pending_limit and not n["alarmed"]
            return self._set_note(n["id"], n["state"], late, next_at=self.now() + 60, alarmed=int(late or n["alarmed"]),
                                  reason="still pending; the truck waits, no second note")
        codes = {m["code"] for e in kind["Failed"] for m in e["data"]["businessMessages"]}
        if "DocumentNumberAlreadyExists" in codes:
            return self._number_exists(n)
        if codes - {"IssueDateDoesNotMatchCurrentCalendarDate"}:
            # An attempt without a result of its own may still succeed, and REJECTED allows a new note.
            refused = len(kind["Failed"]) >= n["submissions"]
            return self._set_note(n["id"], "REJECTED" if refused else "MANUAL", True, reason=", ".join(sorted(codes)))
        if self.now() - n["last_attempt"] < self.settle:
            return self._set_note(n["id"], n["state"], next_at=n["last_attempt"] + self.settle)
        if self.now() - n["first_attempt"] > self.max_age:
            return self._set_note(n["id"], "MANUAL", True, reason="no result, too old to repeat")
        self._set_note(n["id"], "QUEUED", next_at=0)  # same number; same ID and bytes while the date holds

    def depart(self, note_id):
        """Our own loading document: the only place where stock moves."""
        n = self.row(note_id, "notes")
        if n["state"] != "REGISTERED":
            raise ValueError("no registered note, the vehicle must not leave")
        with self.db:
            self.db.execute("INSERT INTO stock_moves VALUES(?,?,?)", (note_id, n["item"], -n["qty"]))
            self.db.execute("UPDATE notes SET state='DEPARTED' WHERE id=?", (note_id,))

    def sync_notes(self):
        """Copy the authority's view. An automatic document always needs a person and moves no stock."""
        notes = self.rows("SELECT * FROM notes WHERE state IN ('REGISTERED','DEPARTED')")
        today, automatic = local_day(self.now()), {}
        first = date.fromisoformat(self.meta("note_watermark", str(today - timedelta(days=40))))
        for d in days(first - timedelta(days=1), today):
            for e in self._feed("/suppliers/changes", d):
                about = e["data"].get("receiptAdvice") or e["data"].get("applicationResponse") or {}
                if about.get("isAutogenerated"):
                    automatic[e["data"]["despatchAdvice"]["id"]] = e["type"].split(".")[1]
        for n in notes:
            status = self.read("EOT", "GET", f"{EOT}/suppliers/despatch-advices/{n['document_id']}")["status"]
            view = "/".join(filter(None, (status, automatic.get(n["document_id"]))))
            if n["document_id"] in automatic or status == "Cancelled":    # never ours; a start may have gone unrecorded
                self._set_note(n["id"], "DISPUTED", True, remote_state=view, reason=f"automatic or cancelled: {view}")
            else:
                self._set_note(n["id"], n["state"], remote_state=view)
        with self.db:
            self.set_meta("note_watermark", today)
