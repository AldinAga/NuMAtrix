"""Throwaway reference client for PFR-PROTOCOL.md sections 5, 7, 9, 10 and 12. Not production code.

One `Store` per shop, held by the issuing service (section 2). One `Client` serves one security element.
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
from decimal import Decimal, InvalidOperation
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
SALE, ADVANCE, ADVANCE_REFUND = (0, 0), (4, 0), (4, 1)
IMPORTED = "null"  # content of an operation that is known only from its receipt or number
DELIVERED = ("CONFIRMED", "DELIVERED", "NOT_FOR_CUSTOMER")
COMPLETE = ("invoiceNumber", "totalCounter", "transactionTypeCounter", "invoiceCounter", "invoiceCounterExtension",
            "requestedBy", "signedBy", "sdcDateTime", "totalAmount", "taxItems",
            "taxGroupRevision", "verificationUrl", "signature", "journal")

SCHEMA = """
CREATE TABLE IF NOT EXISTS element(uid TEXT PRIMARY KEY, start INTEGER, blocked TEXT, pin_failures INTEGER DEFAULT 0,
  pin_total INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS operation(key TEXT PRIMARY KEY, content TEXT NOT NULL, after TEXT, state TEXT NOT NULL,
  till TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS attempt(id INTEGER PRIMARY KEY, op TEXT NOT NULL REFERENCES operation(key),
  request_id TEXT NOT NULL UNIQUE, body BLOB NOT NULL, body_hash TEXT NOT NULL, uid TEXT NOT NULL,
  baseline INTEGER, base INTEGER NOT NULL, rates INTEGER, device TEXT, state TEXT NOT NULL, http INTEGER, reply BLOB);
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


def total_of(doc):
    return sum((i["totalAmount"] for i in doc["items"]), Decimal(0))


def paid_of(doc, *methods):
    return sum((p["amount"] for p in doc["payment"] if not methods or p["paymentType"] in methods), Decimal(0))


def kind_of(doc):
    return doc["invoiceType"], doc["transactionType"]


def when(text):
    """Time with offset; a text without one is local time."""
    return datetime.fromisoformat(text).astimezone()


def refers(view, target):
    return bool(view["reference"]) and view["reference"] in ("@" + target["key"], target["number"])


def labels_of(group):
    return {r["label"] for c in group["taxCategories"] for r in c["taxRates"]}


class Store:
    def __init__(self, path, durable=True):
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False, timeout=0)
        try:
            self._open(durable)
        except BaseException:
            self.db.close()
            raise

    def _open(self, durable):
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
        """Inside another transaction it joins that one: all or nothing."""
        with self.lock:
            if self.db.in_transaction:
                yield
                return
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
    def __init__(self, store, url, uid, *, start=None, counter_proof=False, bare_number=False, timeout=2.0, settle=lambda: None,
                 hook=lambda point: None, now=lambda: datetime.now(timezone.utc)):
        parts = urlsplit(url)
        if parts.scheme != "http":
            raise ValueError("this prototype speaks only plain http to a loopback mock")
        self.host, self.port = require_loopback(parts.hostname or ""), parts.port
        self.store, self.uid, self.counter_proof, self.bare_number = store, uid, counter_proof, bare_number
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
        """Last number of OUR element, or None when it is missing or unreadable. "UID-UID-n"; a bare "n" only
        for a product that documents it."""
        value = status.get("lastInvoiceNumber")
        head, _, tail = ("" if value is None else str(value)).rpartition("-")
        if not re.fullmatch(r"[0-9]+", tail) or head != f"{self.uid}-{self.uid}" and not (
                self.bare_number and value in (tail, int(tail))):
            return None
        return int(tail)

    def _last_number(self):
        """Read now, from our element; None when that is not possible."""
        status = self._status()
        return self._number(status) if status and status.get("uid") == self.uid else None

    # ---- bookkeeping ----

    def _element(self):
        return self.store.one("SELECT * FROM element WHERE uid=?", self.uid)

    def _operation(self, key):
        return self.store.one("SELECT * FROM operation WHERE key=?", key)

    def _attempt(self, key):
        """The live attempt (there is at most one), otherwise the last."""
        return self.store.one("SELECT * FROM attempt WHERE op=? "
                              "ORDER BY state IN ('REJECTED','NOT_SIGNED','CANCELLED'), id DESC LIMIT 1", key)

    def _mine(self, key):
        att = self._attempt(key)
        if att and att["uid"] != self.uid:
            raise Conflict(f"{key} belongs to element {att['uid']}")
        return att

    def _in_state(self, key, *states):
        att = self._mine(key)
        if att is None or att["state"] not in states:
            raise Conflict(f"{key} is {att['state'] if att else 'not started'}")
        return att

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

    def _alert(self, op, who, text):
        """Listed by the next daily check for a second person."""
        self.store.note(op, "ALERT", who, text)

    def _free(self):
        busy = self.store.one("SELECT op,state FROM attempt WHERE uid=? AND state IN (%s)" % ",".join("?" * 5),
                              self.uid, *OPEN)
        if busy:
            raise Busy(f"{busy['op']} is {busy['state']}")

    def _unexplained(self, first, last, reason):
        new = [n for n in range(first, last + 1)
               if not self.store.one("SELECT 1 FROM number_log WHERE uid=? AND n=?", self.uid, n)]
        for n in new:
            self._log(n, "UNEXPLAINED", note=reason)
        if new:
            self._block(f"unexplained number: {reason}")

    # ---- issuing ----

    def plan(self, operations, till="T1"):
        """Save several operations of one task before the first is sent: [(key, document, after), ...].

        All documents are checked here: after a signed Advance-Refund it would be too late.
        """
        with self.store.tx():
            for key, doc, after in operations:
                if self._operation(key):
                    raise Conflict(f"{key} exists")
                self.store.db.execute("INSERT INTO operation VALUES(?,?,?,?,?,?)",
                                      (key, dumps(doc), after, "PLANNED", till, self.now().isoformat()))
                self.store.note(key, "PLANNED")
            for key, doc, after in operations:
                if after and self.state(after) != "PLANNED" and self.print_state(after) != "NOT_FOR_CUSTOMER":
                    raise Conflict(f"{after} was not sent as the first part of a closing")
                self._check(key, doc, after)

    def change(self, key, doc, who):
        """Other content for an operation that is still owed, for example card instead of cash. Recorded."""
        with self.store.tx():
            op = self._operation(key)
            if op is None or op["state"] != "PLANNED":
                raise Conflict("only a planned operation can be changed")
            if kind_of(loads(op["content"])) != kind_of(doc):
                raise Conflict("this would be another receipt")
            self.store.db.execute("UPDATE operation SET content=? WHERE key=?", (dumps(doc), key))
            self._check(key, doc, op["after"])
            self.store.note(key, "CHANGED", who, "before: " + op["content"])

    def issue(self, key, doc, till="T1", rates=None):
        """Same key and content: the current state, never a second request."""
        with self.store.lock:
            op = self._operation(key)
            if op:
                if op["content"] not in (dumps(doc), IMPORTED):
                    raise Conflict("this operation exists with other content")
                if op["state"] != "PLANNED":
                    return op["state"]
            return self._start(key, doc, till, rates)

    def new_attempt(self, key, doc, till="T1", rates=None):
        with self.store.lock:
            if self.state(key) not in ("REJECTED", "NOT_SIGNED", "CANCELLED"):
                raise Conflict(f"a new attempt is not allowed in state {self.state(key)}")
            if self.store.one("SELECT 1 FROM attempt a JOIN number_log l ON l.uid=a.uid AND l.n>a.base WHERE a.op=? AND "
                              "a.state IN ('REJECTED','NOT_SIGNED') AND l.kind='UNEXPLAINED'", key):
                raise Blocked("an unexplained number may be an earlier attempt of this operation: reopen")
            return self._start(key, doc, till, rates)

    def _views(self, where="1", *args):
        """What the store knows about operations and their receipts. The signed request counts, not a later content."""
        for row in self.store.all("SELECT o.*, r.raw, r.pfr_number, (SELECT body FROM attempt a WHERE a.op=o.key AND "
                                  "a.state='SIGNED') body FROM operation o LEFT JOIN receipt r ON r.op=o.key WHERE " + where, *args):
            doc, receipt = loads(row["body"] or "null") or loads(row["content"]), loads(row["raw"] or "null")
            number = row["pfr_number"]
            view = {"key": row["key"], "state": row["state"], "number": number, "reference": None, "kind": None}
            if doc:
                view.update(kind=kind_of(doc), total=total_of(doc), paid=paid_of(doc), buyer=doc.get("buyerId"),
                            reference=doc.get("referentDocumentNumber"))
            elif receipt:  # imported: the reference stands only in the journal
                view.update(kind=next((k for k, m in MARKS.items() if m == receipt["invoiceCounterExtension"]), None),
                            paid=None, buyer=None, reference=next((w for w in receipt["journal"].split() if w != number
                                                                   and re.fullmatch(r"\S+-\S+-\d+", w)), None))
            if receipt:
                view.update(time=receipt["sdcDateTime"], total=Decimal(receipt["totalAmount"]), tin=receipt.get("tin"))
            yield view

    def _source(self, reference):
        """The referenced receipt: "@operation" or a PFR number. Never typed amounts."""
        key = reference[1:] if reference.startswith("@") else None
        source = next(self._views("o.key=? OR r.pfr_number=?", key, reference), None)
        if key and (source is None or source["kind"] is None):
            raise NotReady("referenced receipt is not stored")
        return source

    def _finals(self, refund):
        return {v["key"] for v in self._views("o.state<>'CANCELLED'") if v["kind"] == SALE and refers(v, refund)}

    def _check_advance(self, key, doc, after, source):
        """An advance is credited once: by one final receipt, and never above the open balance of its chain."""
        kind, total = kind_of(doc), total_of(doc)
        if source["kind"] == ADVANCE_REFUND and kind == SALE:
            if after != source["key"]:
                raise NotReady("this Advance-Refund is not the closing of this order")
            if self._finals(source) - {key}:
                raise NotReady("this advance already has its final receipt")
        if kind != ADVANCE_REFUND or source["kind"] not in (ADVANCE, ADVANCE_REFUND):
            return
        if source["kind"] == ADVANCE_REFUND and self._finals(source):
            raise NotReady("a final receipt uses this Advance-Refund: it cannot be cancelled alone")
        others = [v for v in self._views("o.state NOT IN ('PLANNED','REJECTED','NOT_SIGNED','CANCELLED')")
                  if v["kind"] in (ADVANCE, ADVANCE_REFUND) and v["key"] not in (key, source["key"])]
        chain = [source]
        for member in chain:  # grows: everything linked in either direction
            chain += [v for v in others if v not in chain and (refers(v, member) or refers(member, v))]

        def cancels(view, target):
            return view["kind"] == ADVANCE_REFUND and refers(view, target) and view["buyer"] == f"10:{target.get('tin')}"
        gone = {k for v in chain for t in chain if cancels(v, t) for k in (v["key"], t["key"])}
        if doc.get("buyerId") == f"10:{source.get('tin')}":
            if source["key"] in gone or total != source["total"]:
                raise NotReady("only a whole receipt can be cancelled, and only once")
            if source["kind"] == ADVANCE_REFUND:
                return
        if any(v["reference"] and self._source(v["reference"]) is None for v in chain):
            return  # the chain begins outside the store: its balance is not known here (section 5)
        balance = sum(v["total"] if v["kind"] == ADVANCE else -v["total"] for v in chain if v["key"] not in gone)
        if total > balance:
            raise NotReady(f"higher than the open advance, {balance}")

    def _check(self, key, doc, after):
        """Section 5. Returns the document to freeze, and those that follow it in the same task."""
        reference = doc.get("referentDocumentNumber") or ""
        if after and reference != "@" + after:
            raise NotReady(f"must refer to {after}")
        source = self._source(reference)
        frozen = dict(doc)
        if source and source["number"]:  # planned in the same task, not signed yet: no number
            frozen["referentDocumentNumber"] = source["number"]
            frozen["referentDocumentDT"] = source["time"]
        self._validate(frozen, source)
        if source:
            self._check_advance(key, doc, after, source)
        following = [loads(r["content"]) for r in
                     self.store.all("SELECT content FROM operation WHERE after=? AND state='PLANNED'", key)]
        for other in following:
            self._validate(other, {"kind": kind_of(doc), "total": total_of(doc), "paid": paid_of(doc)})
        return frozen, following

    @staticmethod
    def _validate(doc, source):
        if not doc.get("items") or not doc.get("payment"):
            raise NotReady("items or payment missing")
        total, paid, refund, copy = total_of(doc), paid_of(doc), doc["transactionType"] == 1, doc["invoiceType"] == 2
        reference, at = doc.get("referentDocumentNumber"), doc.get("referentDocumentDT")
        if at and not reference or (refund or copy) and not (reference and (at or reference.startswith("@"))):
            raise NotReady("reference or its time missing")
        if min(p["amount"] for p in doc["payment"]) < 0:
            raise NotReady("negative payment")
        # The PFR checks none of the following.
        if (refund or copy) and source and source["kind"] == SALE and None is not source["paid"] < source["total"]:
            raise NotReady("payments on a refund or copy of a sale after an advance: open question")
        if refund:
            if paid != total:
                raise NotReady("payments of a refund must equal its total")
            return
        advance = source["total"] if source and source["kind"] == ADVANCE_REFUND and kind_of(doc) == SALE else Decimal(0)
        due = total - advance
        if due < 0:
            raise NotReady("the advance is higher than the sale")
        if advance and due == 0:
            raise NotReady("payment line of a fully prepaid sale: open question")
        if not 0 <= paid - due <= paid_of(doc, 1):
            raise NotReady("payments below the amount due, or change that is not cash")

    def _ready(self, docs, rates):
        """Section 9, issuing, step 2. Returns the values of the attempt: baseline, base, rates, device."""
        self._free()
        return self._ready_now(docs, rates)

    def _rates(self, status, docs, rates):
        """The first document is issued now, the others follow it. Returns the expected rate group, if known."""
        current, doc = status["currentTaxRates"], docs[0]
        labels_of(current)  # not readable: stop
        group, at = current, doc.get("referentDocumentDT")
        if at and (doc["transactionType"] == 1 or doc["invoiceType"] == 2):  # the rates of that day
            valid = [g for g in status.get("allTaxRates") or [current] if when(g["validFrom"]) <= when(at)]
            group = max(valid, key=lambda g: (when(g["validFrom"]), g["groupId"]), default=None)
        elif at and when(current["validFrom"]) > when(at):
            raise NotReady("rates changed since the referenced receipt: which ones apply is an open question")
        if group and rates is not None and rates != group["groupId"]:
            raise NotReady("rates changed: recalculate the cart")
        for d, g in zip(docs, [group] + [current] * len(docs)):  # an unlisted old group: the PFR decides (2310)
            if g and not all(set(i["labels"]) <= labels_of(g) for i in d["items"]):
                raise NotReady("tax label not in the rates")
        return group["groupId"] if group else None

    def _ready_now(self, docs, rates):
        if self._element()["blocked"]:
            raise Blocked(self._element()["blocked"])
        status = self._status()
        if status is None:
            raise NotReady("PFR not reachable")
        try:
            bad = self._codes(status) & BLOCKING_STATUS
            if bad or status.get("isPinRequired"):
                raise NotReady("PFR not ready: " + ",".join(sorted(bad) or ["1500"]))
            if status.get("uid") != self.uid:
                raise NotReady("other security element")
            if abs(datetime.fromisoformat(status["sdcDateTime"]) - self.now()) > timedelta(minutes=2):
                raise NotReady("clock differs")
            group = self._rates(status, docs, rates)
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            raise NotReady(f"status not readable: {e!r}") from e
        number, known = self._number(status), self.known()
        if number is None and known == 0 and status.get("lastInvoiceNumber") in (None, "", 0, "0"):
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
        return number, known, group, status.get("deviceSerialNumber")

    def _start(self, key, doc, till, rates):
        op = self._operation(key)
        after = op["after"] if op else None
        if after and self.state(after) != "SIGNED":
            raise NotReady(f"{after} must be signed first")
        frozen, following = self._check(key, doc, after)
        if frozen.get("referentDocumentNumber", "").startswith("@"):
            raise NotReady("referenced receipt is not stored")
        frozen["invoiceNumber"] = ESIR_NUMBER
        values = self._ready([frozen] + following, rates)
        body = dumps(frozen).encode()
        self.hook("before_intent")
        with self.store.tx():
            db = self.store.db
            db.execute("INSERT INTO operation VALUES(?,?,NULL,'PLANNED',?,?) ON CONFLICT(key) DO UPDATE SET "
                       "content=excluded.content, till=excluded.till", (key, dumps(doc), till, self.now().isoformat()))
            cur = db.execute("INSERT INTO attempt(op,request_id,body,body_hash,uid,baseline,base,rates,device,state) "
                             "VALUES(?,?,?,?,?,?,?,?,?,'INTENT_SAVED')",
                             (key, uuid.uuid4().hex, body, hashlib.sha256(body).hexdigest(), self.uid, *values))
            self.store.move({"id": cur.lastrowid, "op": key}, "INTENT_SAVED")
        self.hook("intent_saved")
        return self._send(self._attempt(key))

    def send(self, key):
        """Continue at INTENT_SAVED (P-2, F-01). The baseline is read again, the request stays frozen."""
        with self.store.lock:
            att = self._mine(key)
            if att is None or att["state"] != "INTENT_SAVED":
                return self.state(key)
            following = self.store.all("SELECT content FROM operation WHERE after=? AND state='PLANNED'", key)
            values = self._ready_now([loads(att["body"])] + [loads(r["content"]) for r in following], att["rates"])
            with self.store.tx():
                self.store.db.execute("UPDATE attempt SET baseline=?, base=?, rates=?, device=? WHERE id=?",
                                      (*values, att["id"]))
            return self._send(self._attempt(key))

    def cancel(self, key, who):
        with self.store.tx():
            att = self._in_state(key, "INTENT_SAVED")
            self.store.move(att, "CANCELLED", who=who)
            if self._operation(key)["after"]:  # the advance is already refunded: the final receipt is still owed
                self.store.db.execute("UPDATE operation SET state='PLANNED' WHERE key=?", (key,))

    def _post(self, att):
        return self._http("POST", "invoices", att["body"], {
            "RequestId": att["request_id"], "Content-Type": "application/json",
            "Accept": "application/json", "Accept-Language": "sr-Cyrl-RS"})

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
            number = self._last_number()
            if number is None or number > att["base"]:
                return self._to(att, "UNKNOWN", "listed code, but the last number moved or is not readable")
            return self._to(att, "REJECTED", "listed code, lookup empty, last number not moved")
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
            return ("receipt", body) if Client._complete(body) else ("unknown", None)
        if code == 406:
            return "rejected", None
        if not 400 <= code < 500 or code in NEVER_REJECTED_HTTP:
            return "unknown", None
        if isinstance(body, dict):
            try:
                codes = [str(c) for e in body["modelState"] for c in e["errors"]]
            except (KeyError, TypeError, AttributeError):
                codes = []  # one unreadable entry could hide a code that is not a rejection
        else:
            codes = re.findall(r"\d+", raw.decode("utf-8", "replace"))
        return ("rejected" if codes and all(c in REJECT_CODES for c in codes) else "unknown"), None

    @staticmethod
    def _complete(r):
        try:
            when(r["sdcDateTime"])
            return (all(r[f] not in (None, "") for f in COMPLETE) and type(r["totalCounter"]) is int
                    and Decimal(r["totalAmount"]).is_finite() and isinstance(r["journal"], str))
        except (KeyError, TypeError, ValueError, InvalidOperation):
            return False

    @staticmethod
    def _inconsistent(uid, r):
        n = r["totalCounter"]
        if not r["requestedBy"] == r["signedBy"] == uid:
            return "other element"
        if r["invoiceNumber"] != f"{uid}-{uid}-{n}":
            return "number and counter disagree"
        if r["invoiceCounter"] != f"{r['transactionTypeCounter']}/{n}{r['invoiceCounterExtension']}":
            return "counter and type disagree"
        return None

    def _mismatch(self, att, r, any_mark=False):
        """None when the receipt can belong to this attempt, else the reason."""
        sent, n, mark = loads(att["body"]), r["totalCounter"], r["invoiceCounterExtension"]
        problem = self._inconsistent(att["uid"], r)
        if problem or n <= att["base"]:
            return problem or "number is not newer than the baseline"
        if sent is None:  # an operation that the store did not know: nothing to compare
            return None
        if Decimal(r["totalAmount"]) != total_of(sent):
            return "other total"
        # A person may accept a mark that the table does not know, never the mark of another type.
        if mark != MARKS[kind_of(sent)] and not (any_mark and mark not in MARKS.values()):
            return "other type"
        reference = sent.get("referentDocumentNumber") or ""
        if reference.startswith("@"):  # content of a lost operation, never frozen
            reference = self._source(reference)["number"] or "the referenced receipt is not stored"
        if reference and reference not in r["journal"].split():  # no response field, only the journal line
            return "other reference"
        return None

    def _accept_or_review(self, att, raw, receipt):
        problem = self._mismatch(att, receipt)
        if problem is None:
            return self._accept(att, raw, receipt)
        with self.store.tx():  # F-20
            self.store.move(att, "HUMAN_REVIEW", problem)
            self._block(f"reply does not belong to {att['op']}: {problem}")
        return "HUMAN_REVIEW"

    def _accept(self, att, raw, r):
        try:
            self._keep(att, raw, r)
            self.hook("signed_saved")
        except sqlite3.Error as e:  # F-23: the result of the commit is unclear, so read the row again
            if self.state(att["op"]) != "SIGNED":
                try:
                    self._to(att, "UNKNOWN", f"receipt not saved: {e}")
                except sqlite3.Error:
                    pass  # disk still full: the row stays at SENDING, which recovery treats as UNKNOWN
        return self.state(att["op"])

    def _keep(self, att, raw, r, who="system", evidence=""):
        n, op = r["totalCounter"], att["op"]
        with self.store.tx():
            self._unexplained(att["base"] + 1, n - 1, f"gap before {op}")
            # A number that was only assumed for this operation, and proved wrong, is unexplained again.
            for row in self.store.all("SELECT n FROM number_log WHERE uid=? AND op=? AND n<>?", self.uid, op, n):
                self._log(row["n"], "UNEXPLAINED", note=f"was assumed to be {op}")
                self._block("unexplained number: wrong assumption")
            self.store.db.execute("INSERT INTO receipt(uid,n,op,pfr_number,raw) VALUES(?,?,?,?,?)",
                                  (self.uid, n, op, r["invoiceNumber"], raw))
            self._log(n, "SIGNED", op)
            closing = self.store.one("SELECT 1 FROM operation WHERE after=?", op)  # not given to the customer
            lost = att["baseline"] is None  # F-21: ask whether the customer has it
            self._print_row(op, "NOT_FOR_CUSTOMER" if closing else "SENT_TO_PRINTER" if lost else "PENDING")
            self.store.move(att, "SIGNED", evidence, who)
            if att["rates"] not in (None, r["taxGroupRevision"]):
                self._alert(op, who, "rates changed between saving and signing")
            if who != "system":
                self._alert(op, who, f"{self.uid} {n} attached to {op}: {evidence}")
            self.hook("before_commit")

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
            att = self._mine(key)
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
            same_device = att["device"] and status.get("deviceSerialNumber") == att["device"]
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
        if self.counter_proof and same_device:
            return self._to(att, "NOT_SIGNED", f"counter still {base}")
        return self._to(att, "HUMAN_REVIEW", "no proof possible")

    # ---- decisions of a person; name and evidence are recorded ----

    def escalate(self, key, who, evidence):
        with self.store.lock:
            return self._to(self._in_state(key, "UNKNOWN"), "HUMAN_REVIEW", evidence, who)

    def _decide(self, key, *states):
        """The attempt to decide on. An operation that the store does not know, only plans or has cancelled (F-21) gets
        one here, with the start of the register as its baseline. The element must be free for that."""
        op = self._operation(key)
        if op and op["state"] not in ("PLANNED", "CANCELLED"):
            return self._in_state(key, *states)
        self._free()
        body = (op["content"] if op else IMPORTED).encode()
        self.store.db.execute("INSERT OR IGNORE INTO operation VALUES(?,?,NULL,'PLANNED',NULL,?)",
                              (key, IMPORTED, self.now().isoformat()))
        cur = self.store.db.execute(
            "INSERT INTO attempt(op,request_id,body,body_hash,uid,base,state) VALUES(?,?,?,?,?,?,'HUMAN_REVIEW')",
            (key, uuid.uuid4().hex, body, hashlib.sha256(body).hexdigest(), self.uid, self._element()["start"]))
        self.store.move({"id": cur.lastrowid, "op": key}, "HUMAN_REVIEW", "lost by the store")
        return self._attempt(key)

    def _untaken(self, key, n):
        row = self.store.one("SELECT kind, op FROM number_log WHERE uid=? AND n=?", self.uid, n)
        if row and row["kind"] in ("SIGNED", "NOT_RECOVERED") and (row["kind"], row["op"]) != ("NOT_RECOVERED", key):
            raise Conflict(f"this number belongs to {row['op']}")

    def decide_signed(self, key, raw, who, other_mark="", evidence=""):
        """Signed, data complete. `other_mark`: evidence for a type mark that the table does not know. Nothing else can
        be overridden."""
        with self.store.tx():
            att = self._decide(key, "HUMAN_REVIEW", "SIGNED_NOT_RECOVERED")
            kind, receipt = self._classify(200, raw)
            if kind != "receipt":
                raise Conflict("the receipt is incomplete")
            problem = self._mismatch(att, receipt, any_mark=bool(other_mark))
            if problem:
                raise Conflict(problem)
            self._untaken(key, receipt["totalCounter"])
            if other_mark:
                self.store.note(key, "OTHER_MARK", who, f"{receipt['invoiceCounterExtension']}: {other_mark}")
            self._keep(att, raw, receipt, who, evidence)
        return "SIGNED"

    def decide_exists(self, key, number, who, evidence):
        """Signed, data missing."""
        with self.store.tx():
            att, last = self._decide(key, "HUMAN_REVIEW"), self._last_number()
            if last is None or not att["base"] < number <= last:
                raise Conflict("the number must lie between the baseline and the last number of the PFR")
            self._untaken(key, number)
            self._unexplained(att["base"] + 1, number - 1, f"gap before {key}")
            self._log(number, "NOT_RECOVERED", key, f"{who}: {evidence}")
            self._alert(key, who, f"{self.uid} {number} assigned to {key} without data: {evidence}")
            self.store.move(att, "SIGNED_NOT_RECOVERED", evidence, who)

    def decide_not_signed(self, key, who, evidence, source, last_number):
        """Needs the last number, read from the same card or from the journal of the device. ESF is no proof."""
        if source not in ("card", "device journal"):
            raise Conflict("absence proves nothing there")
        with self.store.lock:
            att = self._in_state(key, "HUMAN_REVIEW")
            if not att["base"] <= last_number <= max(att["base"], self._last_number() or last_number):
                raise Conflict("behind the baseline, or higher than the number that the PFR shows")
            with self.store.tx():
                self._unexplained(att["base"] + 1, last_number, f"{source}, read for {key}")
            if self._unexplained_after(att["base"]):
                raise Conflict("explain the unknown number first: it may be this receipt")
            return self._to(att, "NOT_SIGNED", f"{source}, last number {last_number}: {evidence}", who)

    def _unexplained_after(self, n):
        return self.store.one("SELECT 1 FROM number_log WHERE uid=? AND n>? AND kind='UNEXPLAINED'", self.uid, n)

    def reopen(self, key, who, evidence, request_id=None):
        """Back to HUMAN_REVIEW. Either the number assumed for this operation is somebody else's, or an unexplained
        number may be a receipt of an attempt that counted as REJECTED or NOT_SIGNED. The element must be free."""
        with self.store.tx():
            att = self._attempt(key)
            if request_id and att and att["state"] != "SIGNED_NOT_RECOVERED":  # an earlier attempt of the operation
                att = self.store.one("SELECT * FROM attempt WHERE op=? AND request_id=?", key, request_id)
            if (att is None or att["uid"] != self.uid or self.state(key) == "SIGNED"
                    or att["state"] not in ("SIGNED_NOT_RECOVERED", "REJECTED", "NOT_SIGNED")):
                raise Conflict("no attempt of this element that can be reopened")
            self._free()
            if att["state"] == "SIGNED_NOT_RECOVERED":
                for row in self.store.all("SELECT n FROM number_log WHERE uid=? AND op=?", self.uid, key):
                    self._log(row["n"], "UNEXPLAINED", note=f"not {key}: {evidence}")
                self._block("unexplained number: wrong assumption")
            elif not self._unexplained_after(att["base"]):
                raise Conflict("no unexplained number after this attempt")
            self.store.move(att, "HUMAN_REVIEW", evidence, who)

    def explain(self, number, who, evidence):
        with self.store.tx():
            row = self.store.one("SELECT kind FROM number_log WHERE uid=? AND n=?", self.uid, number)
            if row is None or row["kind"] != "UNEXPLAINED":
                raise Conflict("nothing to explain")
            self._log(number, "EXPLAINED", note=f"{who}: {evidence}")
            self._alert(None, who, f"{self.uid} {number} explained: {evidence}")

    def release(self, who, evidence):
        with self.store.tx():
            if self.store.one("SELECT 1 FROM number_log WHERE uid=? AND kind='UNEXPLAINED'", self.uid):
                raise Conflict("unexplained numbers remain")
            self.store.db.execute("UPDATE element SET blocked=NULL WHERE uid=?", (self.uid,))
            self.store.note(None, "RELEASED", who, evidence)

    def enter_pin(self, pin, manager=False):
        """Sent once per call, never stored. After two failures a manager has one attempt, then nobody."""
        if not re.fullmatch(r"[0-9]{4}", pin):
            raise NotReady("PIN must have four digits")
        with self.store.lock:
            failures = self._element()["pin_failures"]
            if failures >= (3 if manager else 2):
                raise NotReady("too many wrong PINs: " + ("use the spare card" if manager else "call the manager"))
            total = self._element()["pin_total"]
            self._pin_count(failures + 1, total + 1)  # before sending: a crash or a lost reply counts as an attempt
            try:
                _, raw = self._http("POST", "pin", pin.encode("ascii"), {"Content-Type": "text/plain"})
                code = raw.decode("ascii", "replace").strip()  # the HTTP status differs between products
            except _NotConnected:
                self._pin_count(failures, total)
                return "NO_REPLY"
            except _NoReply:
                code = "NO_REPLY"
            if code in ("0100", "1300"):  # correct, or no card that could count it
                self._pin_count(0 if code == "0100" else failures, total)
            else:  # whether a correct PIN resets the count on the card is unknown
                with self.store.tx():
                    self._alert(None, "system", f"{self.uid}: {total + 1} wrong PINs since the card was registered")
            return code

    def _pin_count(self, failures, total):
        with self.store.tx():
            self.store.db.execute("UPDATE element SET pin_failures=?, pin_total=? WHERE uid=?", (failures, total, self.uid))

    # ---- printing and centre: only stored data ----

    def print_state(self, key):
        row = self.store.one("SELECT * FROM print WHERE op=? ORDER BY id DESC LIMIT 1", key)
        return row["state"] if row else None

    def print_receipt(self, key, printer):
        receipt = self.store.one("SELECT raw FROM receipt WHERE op=?", key)
        if receipt is None:
            raise Conflict("no stored receipt")
        if self.print_state(key) not in ("PENDING", "FAILED"):
            raise Conflict("not for the customer, or ask the cashier first; another paper for the customer is a Copy")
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

    def delivered(self, key):
        """Handed over electronically, with the customer's consent."""
        if self.print_state(key) not in ("PENDING", "FAILED"):
            raise Conflict("nothing to deliver")
        self._print_row(key, "DELIVERED")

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
        items += [(r["op"], r["state"]) for r in self.store.all(
            "SELECT op,state FROM print WHERE id IN (SELECT max(id) FROM print GROUP BY op) "
            "AND state NOT IN (?,?,?)", *DELIVERED)]
        if self._element()["blocked"]:
            items.append((self.uid, "BLOCKED"))
        return items

    def reconcile(self):
        """Section 12, checks 1, 2, 3, 7, 8 and 9. Returns a list of findings; empty means clean."""
        with self.store.lock:
            number, findings = self._last_number(), []
            if number is None:
                findings.append(("last number not available", self.uid))
            elif number < self.known():
                findings.append(("last number lower than known", (number, self.known())))
            start, top = self._element()["start"], max(self.known(), number or 0)
            for n in range(start + 1, top + 1):
                row = self.store.one("SELECT kind FROM number_log WHERE uid=? AND n=?", self.uid, n)
                if row is None:
                    findings.append(("number unknown to the ERP", n))
            findings += [("open", item) for item in self.open_items()]
            views = [v for v in self._views("r.op IS NOT NULL") if v["kind"] in (SALE, ADVANCE_REFUND)]
            for refund in views:
                finals = [v["key"] for v in views if v["kind"] == SALE and refers(v, refund)]
                if len(finals) > 1:
                    findings.append(("advance used twice", (refund["key"], *finals)))
            since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
            findings += [("alert", (r["op"], r["note"])) for r in
                         self.store.all("SELECT op,note FROM history WHERE state='ALERT' AND at>=?", since)]
            return findings + self._lookalikes()

    def _lookalikes(self):
        """Check 3 over all tills and elements of the shop. After any doubt about one of the two, for a whole day."""
        seen, findings = [], []
        for row in self.store.all(
                "SELECT op, raw, (SELECT body FROM attempt a WHERE a.op=r.op AND a.state='SIGNED') body, "
                "EXISTS(SELECT 1 FROM history h WHERE h.op=r.op AND h.state IN "
                "('UNKNOWN','HUMAN_REVIEW','REJECTED','NOT_SIGNED')) doubt FROM receipt r"):
            r, sent = loads(row["raw"]), loads(row["body"] or "null")
            seen.append((when(r["sdcDateTime"]), row["op"], (r["invoiceCounterExtension"], Decimal(r["totalAmount"])),
                         sent and (sent["items"], sent.get("buyerId")), row["doubt"]))
        seen.sort(key=lambda s: s[0])
        for i, (at, op, amount, content, doubt) in enumerate(seen):
            for at2, op2, amount2, content2, doubt2 in seen[i + 1:]:
                window = timedelta(days=1) if doubt or doubt2 else timedelta(minutes=15)
                # An imported receipt has no request to compare: type and total must do.
                if at2 - at <= window and amount == amount2 and (not content or not content2 or content == content2):
                    findings.append(("possible duplicate", (op, op2)))
        return findings
