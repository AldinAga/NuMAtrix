"""Throwaway reference client for PFR-PROTOCOL.md sections 7, 9, 10 and 12. Not production code.

One `Store` belongs to one issuing service (section 2). One `Client` serves one security element.
`hook(point)` is called at named moments, so that a test can kill the program there.
"""
import hashlib
import http.client
import re
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import urlsplit

from wire import dumps, loads, require_loopback

OPEN = ("INTENT_SAVED", "SENDING", "CHECK_REJECT", "UNKNOWN", "HUMAN_REVIEW")
REJECT_CODES = {"1500", "2100", "2110", "2210", "2230", "2300", "2310", "2400", "2410", "2800", "2801",
                "2802", "2803", "2804", "2805", "2806", "2807", "2808", "2809"}
BLOCKING_STATUS = REJECT_CODES | {"1300", "1999", "2220"}
NEVER_REJECTED_HTTP = {404, 408, 409, 429}
ESIR_NUMBER = "000/0.0-MOCK"  # a real ESIR sends its approval number and version here, and nothing else
# invoiceCounterExtension that proves the receipt type. Taken from the help article; confirm per product.
MARKS = {(0, 0): "ПП", (0, 1): "ПР", (1, 0): "РП", (1, 1): "РР", (2, 0): "КП", (2, 1): "КР",
         (3, 0): "ОП", (3, 1): "ОР", (4, 0): "АП", (4, 1): "АР"}
COMPLETE = ("invoiceNumber", "totalCounter", "transactionTypeCounter", "invoiceCounter", "invoiceCounterExtension",
            "requestedBy", "signedBy", "sdcDateTime", "totalAmount", "taxItems",
            "taxGroupRevision", "verificationUrl", "signature", "journal")

SCHEMA = """
CREATE TABLE IF NOT EXISTS element(uid TEXT PRIMARY KEY, start INTEGER, blocked TEXT, pin_failures INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS operation(key TEXT PRIMARY KEY, content TEXT NOT NULL, after TEXT, state TEXT NOT NULL,
  till TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS attempt(id INTEGER PRIMARY KEY, op TEXT NOT NULL REFERENCES operation(key),
  request_id TEXT NOT NULL UNIQUE, body BLOB NOT NULL, body_hash TEXT NOT NULL, uid TEXT NOT NULL,
  baseline INTEGER, base INTEGER NOT NULL, rates INTEGER, state TEXT NOT NULL, http INTEGER, reply BLOB);
CREATE UNIQUE INDEX IF NOT EXISTS one_open_per_element ON attempt(uid)
  WHERE state IN ('INTENT_SAVED','SENDING','CHECK_REJECT','UNKNOWN','HUMAN_REVIEW');
CREATE UNIQUE INDEX IF NOT EXISTS one_live_per_operation ON attempt(op)
  WHERE state NOT IN ('REJECTED','NOT_SIGNED','CANCELLED');
CREATE TABLE IF NOT EXISTS receipt(uid TEXT, n INTEGER, op TEXT NOT NULL UNIQUE, pfr_number TEXT, raw BLOB NOT NULL,
  synced INTEGER DEFAULT 0, PRIMARY KEY(uid, n));
CREATE TABLE IF NOT EXISTS number_log(uid TEXT, n INTEGER, kind TEXT NOT NULL, op TEXT, note TEXT, PRIMARY KEY(uid, n));
CREATE TABLE IF NOT EXISTS print(id INTEGER PRIMARY KEY, op TEXT NOT NULL, state TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, at TEXT, op TEXT, state TEXT, who TEXT, note TEXT);
CREATE TRIGGER IF NOT EXISTS history_u BEFORE UPDATE ON history BEGIN SELECT RAISE(ABORT,'append only'); END;
CREATE TRIGGER IF NOT EXISTS history_d BEFORE DELETE ON history BEGIN SELECT RAISE(ABORT,'append only'); END;
"""


class NotReady(Exception):
    """Nothing was sent. `args[0]` is the reason."""


class Busy(NotReady):
    pass


class Blocked(NotReady):
    pass


class Conflict(Exception):
    pass


class _NotConnected(Exception):
    pass


class _NoReply(Exception):
    pass


class Store:
    def __init__(self, path, durable=True):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False, timeout=0)
        self.db.row_factory = sqlite3.Row
        # Exclusive: a second issuing service on the same store must not start.
        self.db.execute("PRAGMA locking_mode=EXCLUSIVE")
        self.db.execute("PRAGMA synchronous=" + ("EXTRA" if durable else "OFF"))
        if not durable:  # only for the thousands of matrix runs: a killed program, not a killed computer
            self.db.execute("PRAGMA journal_mode=MEMORY")
        self.db.executescript(SCHEMA)
        with self.tx():  # nothing can be in flight in a program that has just started
            for row in self.db.execute("SELECT * FROM attempt WHERE state IN ('SENDING','CHECK_REJECT')").fetchall():
                self.move(row, "UNKNOWN", "restart")

    @contextmanager
    def tx(self):
        with self.lock:
            self.db.execute("BEGIN IMMEDIATE")
            try:
                yield
                self.db.execute("COMMIT")
            except BaseException:
                if self.db.in_transaction:
                    self.db.execute("ROLLBACK")
                raise

    def one(self, sql, *args):
        return self.db.execute(sql, args).fetchone()

    def all(self, sql, *args):
        return self.db.execute(sql, args).fetchall()

    def note(self, op, state, who="system", note=""):
        self.db.execute("INSERT INTO history(at,op,state,who,note) VALUES(?,?,?,?,?)",
                        (datetime.now(timezone.utc).isoformat(), op, state, who, note))

    def move(self, attempt, state, note="", who="system"):
        self.db.execute("UPDATE attempt SET state=? WHERE id=?", (state, attempt["id"]))
        self.db.execute("UPDATE operation SET state=? WHERE key=?", (state, attempt["op"]))
        self.note(attempt["op"], state, who, note)

    def close(self):
        self.db.close()


class Client:
    def __init__(self, store, url, uid, *, start=None, counter_proof=False, timeout=2.0, settle=lambda: None,
                 hook=lambda point: None, now=lambda: datetime.now(timezone.utc)):
        parts = urlsplit(url)
        if parts.scheme != "http":
            raise ValueError("this prototype speaks only plain http to a loopback mock")
        self.host, self.port = require_loopback(parts.hostname or ""), parts.port
        self.store, self.uid, self.counter_proof = store, uid, counter_proof
        self.timeout, self.settle, self.hook, self.now = timeout, settle, hook, now
        with store.tx():
            store.db.execute("INSERT OR IGNORE INTO element(uid,start) VALUES(?,?)", (uid, start))
        if self._element()["start"] is None:
            raise ValueError("a new element needs its last known number (import of history)")

    # ---- transport: one connection per call, no retry, no redirect, no proxy ----

    def _http(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection(self.host, self.port, timeout=self.timeout)
        try:
            try:
                conn.connect()
            except OSError as e:
                raise _NotConnected(str(e)) from e  # no byte of the request has left
            try:
                conn.request(method, "/api/v3/" + path, body, headers or {})
                reply = conn.getresponse()
                return reply.status, reply.read()
            except (OSError, http.client.HTTPException) as e:
                raise _NoReply(repr(e)) from e
        finally:
            conn.close()

    def _status(self):
        try:
            code, raw = self._http("GET", "status")
            status = loads(raw) if code == 200 else None
        except (_NotConnected, _NoReply, ValueError):
            return None
        return status if isinstance(status, dict) else None

    def _codes(self, status):
        return {str(c) for c in (status.get("gsc") or []) + (status.get("mssc") or [])}

    def _number(self, status):
        """Last number of OUR element ("UID-UID-n", or a bare "n"), or None when it is missing or unreadable."""
        value = status.get("lastInvoiceNumber")
        head, _, tail = ("" if value is None else str(value)).rpartition("-")
        if not re.fullmatch(r"[0-9]+", tail) or head not in ("", f"{self.uid}-{self.uid}"):
            return None
        return int(tail)

    # ---- bookkeeping ----

    def _element(self):
        return self.store.one("SELECT * FROM element WHERE uid=?", self.uid)

    def _operation(self, key):
        return self.store.one("SELECT * FROM operation WHERE key=?", key)

    def _attempt(self, key):
        return self.store.one("SELECT * FROM attempt WHERE op=? ORDER BY id DESC LIMIT 1", key)

    def state(self, key):
        op = self._operation(key)
        return op["state"] if op else None

    def known(self):
        """Highest number that the ERP can account for or has already reported."""
        top = self.store.one("SELECT max(n) m FROM number_log WHERE uid=?", self.uid)["m"]
        return max(self._element()["start"], top or 0)

    def _log(self, n, kind, op=None, note=""):
        self.store.db.execute("INSERT INTO number_log VALUES(?,?,?,?,?) ON CONFLICT(uid,n) DO UPDATE SET "
                              "kind=excluded.kind, op=excluded.op, note=note||' | '||excluded.note",
                              (self.uid, n, kind, op, note))

    def _block(self, reason):
        self.store.db.execute("UPDATE element SET blocked=? WHERE uid=?", (reason, self.uid))
        self.store.note(None, "BLOCKED", note=reason)

    def _unexplained(self, first, last, reason):
        new = [n for n in range(first, last + 1)
               if not self.store.one("SELECT 1 FROM number_log WHERE uid=? AND n=?", self.uid, n)]
        for n in new:
            self._log(n, "UNEXPLAINED", note=reason)
        if new:
            self._block(f"unexplained number: {reason}")

    # ---- issuing ----

    def plan(self, operations, till="T1"):
        """Save several operations of one task before the first is sent: [(key, document, after), ...]."""
        with self.store.tx():
            for key, doc, after in operations:
                self.store.db.execute("INSERT INTO operation VALUES(?,?,?,?,?,?)",
                                      (key, dumps(doc), after, "PLANNED", till, self.now().isoformat()))
                self.store.note(key, "PLANNED")

    def issue(self, key, doc, till="T1", rates=None):
        """Same key and content: the current state, never a second request."""
        with self.store.lock:
            op = self._operation(key)
            if op:
                if op["content"] != dumps(doc):
                    raise Conflict("this operation exists with other content")
                if op["state"] != "PLANNED":
                    return op["state"]
            return self._start(key, doc, till, rates)

    def new_attempt(self, key, doc, till="T1", rates=None):
        with self.store.lock:
            if self.state(key) not in ("REJECTED", "NOT_SIGNED", "CANCELLED"):
                raise Conflict(f"a new attempt is not allowed in state {self.state(key)}")
            return self._start(key, doc, till, rates)

    def _validate(self, doc):
        if not doc.get("items") or not doc.get("payment"):
            raise NotReady("items or payment missing")
        total = sum((i["totalAmount"] for i in doc["items"]), Decimal(0))
        change = sum((p["amount"] for p in doc["payment"]), Decimal(0)) - total
        cash = sum((p["amount"] for p in doc["payment"] if p["paymentType"] == 1), Decimal(0))
        if change < 0 or change > cash:  # the PFR does not check this
            raise NotReady("payments below the total, or change that is not cash")
        if (doc["invoiceType"] == 2 or doc["transactionType"] == 1) and not doc.get("referentDocumentNumber"):
            raise NotReady("reference missing")

    def _ready(self, doc, rates):
        """Section 9, issuing, step 2. Returns (raw baseline, effective baseline, rate group)."""
        busy = self.store.one("SELECT op,state FROM attempt WHERE uid=? AND state IN (%s)" % ",".join("?" * 5),
                              self.uid, *OPEN)
        if busy:
            raise Busy(f"{busy['op']} is {busy['state']}")
        return self._ready_now(doc, rates)

    def _ready_now(self, doc, rates):
        if self._element()["blocked"]:
            raise Blocked(self._element()["blocked"])
        status = self._status()
        if status is None:
            raise NotReady("PFR not reachable")
        bad = self._codes(status) & BLOCKING_STATUS
        if bad or status.get("isPinRequired"):
            raise NotReady("PFR not ready: " + ",".join(sorted(bad) or ["1500"]))
        if status.get("uid") != self.uid:
            raise NotReady("other security element")
        if abs(datetime.fromisoformat(status["sdcDateTime"]) - self.now()) > timedelta(minutes=2):
            raise NotReady("clock differs")
        current = status["currentTaxRates"]
        if rates is not None and rates != current["groupId"]:
            raise NotReady("rates changed: recalculate the cart")
        labels = {r["label"] for c in current["taxCategories"] for r in c["taxRates"]}
        if doc and not all(set(i["labels"]) <= labels for i in doc["items"]):
            raise NotReady("tax label not in the current rates")
        number, known = self._number(status), self.known()
        if number is None and known == 0 and status.get("lastInvoiceNumber") in (None, ""):
            number = 0  # a new card, registered with start 0
        if number is None:
            raise NotReady("last number missing or unreadable")
        if number > known:  # F-17, F-21, or a receipt signed late
            with self.store.tx():
                self._unexplained(known + 1, number, "number moved outside the lock")
            raise Blocked("unexplained number")
        if number < known and self.counter_proof:
            with self.store.tx():
                self._block("last number went back: counter proof is not valid for this product")
            raise Blocked("last number went back")
        return number, known, current["groupId"]

    def _start(self, key, doc, till, rates):
        op = self._operation(key)
        after = op["after"] if op else None
        if after and self.state(after) != "SIGNED":
            raise NotReady(f"{after} must be signed first")
        frozen = dict(doc)
        if str(doc.get("referentDocumentNumber", "")).startswith("@"):  # PFR number of an earlier operation
            source = self.store.one("SELECT pfr_number, raw FROM receipt WHERE op=?", doc["referentDocumentNumber"][1:])
            if not source:
                raise NotReady("referenced receipt is not stored")
            frozen["referentDocumentNumber"] = source["pfr_number"]
            frozen["referentDocumentDT"] = loads(source["raw"])["sdcDateTime"]  # selects the rates of that day
        frozen["invoiceNumber"] = ESIR_NUMBER
        self._validate(frozen)
        baseline, base, group = self._ready(frozen, rates)
        body = dumps(frozen).encode()
        self.hook("before_intent")
        with self.store.tx():
            db = self.store.db
            db.execute("INSERT INTO operation VALUES(?,?,NULL,'PLANNED',?,?) ON CONFLICT(key) DO UPDATE SET "
                       "content=excluded.content, till=excluded.till", (key, dumps(doc), till, self.now().isoformat()))
            cur = db.execute("INSERT INTO attempt(op,request_id,body,body_hash,uid,baseline,base,rates,state) "
                             "VALUES(?,?,?,?,?,?,?,?,'INTENT_SAVED')",
                             (key, uuid.uuid4().hex, body, hashlib.sha256(body).hexdigest(), self.uid, baseline, base, group))
            self.store.move({"id": cur.lastrowid, "op": key}, "INTENT_SAVED")
        self.hook("intent_saved")
        return self._send(self._attempt(key))

    def send(self, key):
        """Continue at INTENT_SAVED (P-2, F-01). The baseline is read again, the request stays frozen."""
        with self.store.lock:
            att = self._attempt(key)
            if att["state"] != "INTENT_SAVED":
                return att["state"]
            baseline, base, group = self._ready_now(loads(att["body"]), att["rates"])
            with self.store.tx():
                self.store.db.execute("UPDATE attempt SET baseline=?, base=? WHERE id=?", (baseline, base, att["id"]))
            return self._send(self._attempt(key))

    def cancel(self, key, who):
        with self.store.tx():
            att = self._attempt(key)
            if att is None or att["state"] != "INTENT_SAVED":
                raise Conflict("only an unsent intent can be cancelled")
            self.store.move(att, "CANCELLED", who=who)
            if self._operation(key)["after"]:  # the advance is already refunded: the final receipt is still owed
                self.store.db.execute("UPDATE operation SET state='PLANNED' WHERE key=?", (key,))

    def _post(self, att):
        return self._http("POST", "invoices", att["body"], {
            "RequestId": att["request_id"], "Content-Type": "application/json",
            "Accept": "application/json", "Accept-Language": "sr-Latn-RS"})

    def _send(self, att):
        with self.store.tx():
            self.store.move(att, "SENDING")
        self.hook("sending_saved")
        try:
            code, raw = self._post(att)
        except _NotConnected as e:
            return self._to(att, "INTENT_SAVED", f"no connection was opened: {e}")
        except _NoReply as e:
            self.hook("no_reply")
            return self._to(att, "UNKNOWN", str(e))
        self.hook("reply_received")
        with self.store.tx():
            self.store.db.execute("UPDATE attempt SET http=?, reply=? WHERE id=?", (code, raw, att["id"]))
        kind, receipt = self._classify(code, raw)
        if kind == "receipt":
            return self._accept_or_review(att, raw, receipt)
        if kind != "rejected":
            return self._to(att, "UNKNOWN", f"HTTP {code}")
        self._to(att, "CHECK_REJECT", f"HTTP {code}")
        self.hook("check_reject")
        found, raw, receipt = self._lookup(att)
        if found == "empty":
            return self._to(att, "REJECTED", "listed code, lookup empty")
        if found == "receipt" and self._mismatch(att, receipt) is None:
            return self._accept(att, raw, receipt)
        return self._to(att, "UNKNOWN", "lookup after a rejection was not empty")

    def _to(self, att, state, note="", who="system"):
        with self.store.tx():
            self.store.move(att, state, note, who)
        return state

    @staticmethod
    def _classify(code, raw):
        """'receipt', 'rejected' or 'unknown' for a reply to POST /invoices (section 7)."""
        try:
            body = loads(raw)
        except ValueError:
            body = None
        if code == 200:
            if isinstance(body, dict) and all(body.get(f) not in (None, "") for f in COMPLETE):
                return "receipt", body
            return "unknown", None
        if code == 406:
            return "rejected", None
        if not 400 <= code < 500 or code in NEVER_REJECTED_HTTP:
            return "unknown", None
        if isinstance(body, dict):
            state = body.get("modelState")
            codes = [str(c) for e in state for c in e.get("errors", [])] if isinstance(state, list) else []
        else:
            codes = re.findall(r"\d+", raw.decode("utf-8", "replace"))
        return ("rejected" if codes and all(c in REJECT_CODES for c in codes) else "unknown"), None

    def _mismatch(self, att, r):
        """None when the receipt can belong to this attempt, else the reason."""
        sent = loads(att["body"])
        total = sum((Decimal(i["totalAmount"]) for i in sent["items"]), Decimal(0))
        n = r["totalCounter"]
        mark = MARKS[sent["invoiceType"], sent["transactionType"]]
        if not r["requestedBy"] == r["signedBy"] == att["uid"]:
            return "other element"
        if not isinstance(n, int) or r["invoiceNumber"] != f"{att['uid']}-{att['uid']}-{n}":
            return "number and counter disagree"
        if Decimal(r["totalAmount"]) != total:
            return "other total"
        if r["invoiceCounterExtension"] != mark or r["invoiceCounter"] != f"{r['transactionTypeCounter']}/{n}{mark}":
            return "other type"
        reference = sent.get("referentDocumentNumber")
        if reference and reference not in r["journal"].split():  # no response field, only the journal line
            return "other reference"
        if n <= att["base"]:
            return "number is not newer than the baseline"
        return None

    def _accept_or_review(self, att, raw, receipt):
        problem = self._mismatch(att, receipt)
        if problem is None:
            return self._accept(att, raw, receipt)
        with self.store.tx():  # F-20
            self.store.move(att, "HUMAN_REVIEW", problem)
            self._block(f"reply does not belong to {att['op']}: {problem}")
        return "HUMAN_REVIEW"

    def _accept(self, att, raw, r, who="system"):
        n, op = r["totalCounter"], att["op"]
        try:
            with self.store.tx():
                db = self.store.db
                self._unexplained(att["base"] + 1, n - 1, f"gap before {op}")
                # A number that was only assumed for this operation, and proved wrong, is unexplained again.
                for row in self.store.all("SELECT n FROM number_log WHERE uid=? AND op=? AND n<>?", self.uid, op, n):
                    self._log(row["n"], "UNEXPLAINED", note=f"was assumed to be {op}")
                    self._block("unexplained number: wrong assumption")
                db.execute("INSERT INTO receipt(uid,n,op,pfr_number,raw) VALUES(?,?,?,?,?)",
                           (self.uid, n, op, r["invoiceNumber"], raw))
                self._log(n, "SIGNED", op)
                db.execute("INSERT INTO print(op,state) VALUES(?,'PENDING')", (op,))
                self.store.move(att, "SIGNED", who=who)
                if att["rates"] != r["taxGroupRevision"]:
                    self.store.note(op, "ALERT", note="rates changed between saving and signing")
                self.hook("before_commit")
            self.hook("signed_saved")
        except sqlite3.IntegrityError:
            raise
        except sqlite3.Error as e:  # F-23: the result of the commit is unclear, so read the row again
            if self.state(op) != "SIGNED":
                try:
                    self._to(att, "UNKNOWN", f"receipt not saved: {e}")
                except sqlite3.Error:
                    pass  # disk still full: the row stays at SENDING, which recovery treats as UNKNOWN
        return self.state(op)

    # ---- recovery ----

    def _lookup(self, att):
        try:
            code, raw = self._http("GET", "invoices/" + att["request_id"])
        except (_NotConnected, _NoReply):
            return "error", None, None
        if code in (204, 404) or (code == 200 and raw.strip() in (b"", b"null")):
            return "empty", None, None
        kind, receipt = self._classify(code, raw)
        return ("receipt", raw, receipt) if kind == "receipt" else ("error", None, None)

    def recover(self, key):
        """Section 9, R1 to R4. Never sends a POST."""
        with self.store.lock:
            att = self._attempt(key)
            if att is None:
                return self.state(key)
            if att["state"] in ("SENDING", "CHECK_REJECT"):
                self._to(att, "UNKNOWN", "left open")
            elif att["state"] != "UNKNOWN":
                return self.state(key)
            status = self._status()  # R1
            if status is None or status.get("isPinRequired") or not status.get("uid"):
                return "UNKNOWN"
            if status["uid"] != att["uid"]:
                return self._to(att, "HUMAN_REVIEW", "other security element")
            for last_try in (False, True):  # R2, then R3 after the settling time
                found, raw, receipt = self._lookup(att)
                self.hook("lookup_received")
                if found == "error":
                    return "UNKNOWN"
                if found == "receipt":
                    return self._accept_or_review(att, raw, receipt)
                if not last_try:
                    self.settle()
            return self._proof_by_counter(att)

    def _proof_by_counter(self, att):
        numbers = []
        for _ in range(2):
            status = self._status()
            if status is None or status.get("uid") != att["uid"]:
                return "UNKNOWN"
            numbers.append(self._number(status))
        base = att["base"]
        if None in numbers or min(numbers) < base:
            return self._to(att, "HUMAN_REVIEW", "last number missing or lower")
        moved = max(numbers) - base
        if moved == 1:  # assumed to be ours; one foreign receipt looks the same until a person has checked
            with self.store.tx():
                self._log(base + 1, "NOT_RECOVERED", att["op"], "counter moved, lookup empty")
                self.store.move(att, "SIGNED_NOT_RECOVERED")
            return "SIGNED_NOT_RECOVERED"
        if moved > 1:  # F-17: somebody else used the element
            with self.store.tx():
                self._unexplained(base + 1, base + moved, "several numbers during one attempt")
                self.store.move(att, "HUMAN_REVIEW", "several numbers")
            return "HUMAN_REVIEW"
        if self.counter_proof:
            return self._to(att, "NOT_SIGNED", f"counter still {base}")
        return self._to(att, "HUMAN_REVIEW", "no proof possible")

    # ---- decisions of a person; name and evidence are recorded ----

    def _in_state(self, key, *states):
        att = self._attempt(key)
        if att is None or att["state"] not in states:
            raise Conflict(f"{key} is {att['state'] if att else 'not started'}")
        return att

    def escalate(self, key, who, evidence):
        with self.store.lock:
            return self._to(self._in_state(key, "UNKNOWN"), "HUMAN_REVIEW", evidence, who)

    def decide_signed(self, key, raw, who):
        with self.store.lock:
            att = self._in_state(key, "HUMAN_REVIEW", "SIGNED_NOT_RECOVERED")
            receipt = loads(raw)
            problem = self._mismatch(att, receipt)
            if problem:
                raise Conflict(problem)
            return self._accept(att, raw, receipt, who)

    def decide_exists(self, key, number, who, evidence):
        with self.store.tx():
            att = self._in_state(key, "HUMAN_REVIEW")
            row = self.store.one("SELECT kind FROM number_log WHERE uid=? AND n=?", self.uid, number)
            if number <= att["base"] or (row and row["kind"] in ("SIGNED", "NOT_RECOVERED")):
                raise Conflict("this number cannot belong to the attempt")
            self._unexplained(att["base"] + 1, number - 1, f"gap before {key}")
            self._log(number, "NOT_RECOVERED", key, f"{who}: {evidence}")
            self.store.move(att, "SIGNED_NOT_RECOVERED", evidence, who)

    def decide_not_signed(self, key, who, evidence):
        with self.store.lock:
            att = self._in_state(key, "HUMAN_REVIEW")
            if self.store.one("SELECT 1 FROM number_log WHERE uid=? AND n>? AND kind='UNEXPLAINED'", self.uid, att["base"]):
                raise Conflict("explain the unknown number first: it may be this receipt")
            return self._to(att, "NOT_SIGNED", evidence, who)

    def reopen(self, key, who, evidence):
        """SIGNED_NOT_RECOVERED turned out to be somebody else's number. Needs the element to be free."""
        with self.store.tx():
            att = self._in_state(key, "SIGNED_NOT_RECOVERED")
            if self.store.one("SELECT 1 FROM attempt WHERE uid=? AND state IN (%s)" % ",".join("?" * 5), self.uid, *OPEN):
                raise Busy("another attempt is open")
            for row in self.store.all("SELECT n FROM number_log WHERE uid=? AND op=?", self.uid, key):
                self._log(row["n"], "UNEXPLAINED", note=f"not {key}: {evidence}")
            self._block("unexplained number: wrong assumption")
            self.store.move(att, "HUMAN_REVIEW", evidence, who)

    def explain(self, number, who, evidence):
        with self.store.tx():
            row = self.store.one("SELECT kind FROM number_log WHERE uid=? AND n=?", self.uid, number)
            if row is None or row["kind"] != "UNEXPLAINED":
                raise Conflict("nothing to explain")
            self._log(number, "EXPLAINED", note=f"{who}: {evidence}")

    def release(self, who, evidence):
        with self.store.tx():
            if self.store.one("SELECT 1 FROM number_log WHERE uid=? AND kind='UNEXPLAINED'", self.uid):
                raise Conflict("unexplained numbers remain")
            self.store.db.execute("UPDATE element SET blocked=NULL WHERE uid=?", (self.uid,))
            self.store.note(None, "RELEASED", who, evidence)

    def enter_pin(self, pin, manager=False):
        """Sent once per call, never stored. After two failures only a manager may go on."""
        if not re.fullmatch(r"[0-9]{4}", pin):
            raise NotReady("PIN must have four digits")
        if self._element()["pin_failures"] >= 2 and not manager:
            raise NotReady("two wrong PINs: call the manager")
        try:
            _, raw = self._http("POST", "pin", pin.encode("ascii"), {"Content-Type": "text/plain"})
        except (_NotConnected, _NoReply):
            return "NO_REPLY"
        code = raw.decode("ascii", "replace").strip()  # the HTTP status differs between products
        change = {"0100": "0", "2100": "pin_failures+1"}.get(code, "pin_failures")
        with self.store.tx():
            self.store.db.execute(f"UPDATE element SET pin_failures={change} WHERE uid=?", (self.uid,))
        return code

    # ---- printing and centre: only stored data ----

    def print_state(self, key):
        row = self.store.one("SELECT * FROM print WHERE op=? ORDER BY id DESC LIMIT 1", key)
        return row["state"] if row else None

    def print_receipt(self, key, printer):
        receipt = self.store.one("SELECT raw FROM receipt WHERE op=?", key)
        if receipt is None:
            raise Conflict("no stored receipt")
        if self.print_state(key) in ("SENT_TO_PRINTER", "CONFIRMED"):
            raise Conflict("ask the cashier first; another paper for the customer is a Copy")
        self._print_row(key, "SENT_TO_PRINTER")
        self.hook("print_saved")
        try:
            printer(loads(receipt["raw"])["journal"])
        except OSError:
            self._print_row(key, "FAILED")
        self.hook("printed")

    def answer_print(self, key, complete):
        if self.print_state(key) != "SENT_TO_PRINTER":
            raise Conflict("no doubtful print")
        self._print_row(key, "CONFIRMED" if complete else "FAILED")

    def _print_row(self, key, state):
        with self.store.tx():
            self.store.db.execute("INSERT INTO print(op,state) VALUES(?,?)", (key, state))

    def sync(self, centre):
        """`centre(pfr_number, raw)` must ignore a number that it already has."""
        for row in self.store.all("SELECT * FROM receipt WHERE uid=? AND synced=0", self.uid):
            centre(row["pfr_number"], row["raw"])
            self.hook("centre_sent")
            with self.store.tx():
                self.store.db.execute("UPDATE receipt SET synced=1 WHERE uid=? AND n=?", (self.uid, row["n"]))

    # ---- what the shop sees ----

    def open_items(self):
        items = [(r["key"], r["state"]) for r in
                 self.store.all("SELECT key,state FROM operation WHERE state NOT IN ('SIGNED','CANCELLED')")]
        items += [(r["n"], "UNEXPLAINED") for r in
                  self.store.all("SELECT n FROM number_log WHERE uid=? AND kind='UNEXPLAINED'", self.uid)]
        if self._element()["blocked"]:
            items.append((self.uid, "BLOCKED"))
        return items

    def reconcile(self):
        """Section 12, checks 1, 2, 3 and 7. Returns a list of findings; empty means clean."""
        with self.store.lock:
            status, findings = self._status(), []
            number = self._number(status) if status and status.get("uid") == self.uid else None
            if number is None:
                findings.append(("last number not available", self.uid))
            start, top = self._element()["start"], max(self.known(), number or 0)
            for n in range(start + 1, top + 1):
                row = self.store.one("SELECT kind FROM number_log WHERE uid=? AND n=?", self.uid, n)
                if row is None:
                    findings.append(("number unknown to the ERP", n))
            findings += [("open", item) for item in self.open_items()]
            seen = {}
            for row in self.store.all("SELECT r.*, o.till FROM receipt r JOIN operation o ON o.key=r.op WHERE uid=? ORDER BY n", self.uid):
                r = loads(row["raw"])
                sent = loads(self._attempt(row["op"])["body"])
                same = (row["till"], sent["invoiceType"], sent["transactionType"], dumps(sent["items"]), sent.get("buyerId"))
                at = datetime.fromisoformat(r["sdcDateTime"])
                if same in seen and at - seen[same][1] <= timedelta(minutes=15):
                    findings.append(("possible duplicate", (seen[same][0], row["op"])))
                seen[same] = (row["op"], at)
            return findings
