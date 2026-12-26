"""Loopback mock of the few SEF and eOtpremnica operations needed to prove safe repetition.

Throwaway prototype (TASK-0005-008). Every behaviour carries one of two marks:

  DOC     stated in docs/integrations (API.md, VAT-RECORDS.md, SPEC.md), read there from the originals
  ASSUMED our invention, because the originals do not say; most of these are switches

Payloads are tiny invented XML/JSON, not valid UBL.
"""
import hashlib
import ipaddress
import json
import threading
import xml.etree.ElementTree as ET
from collections import deque
from datetime import datetime, timedelta, timezone
from email import policy
from email.parser import BytesParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

SEF = "/api/publicApi"                               # DOC
VAT = "/api/v2/publicApi/vat-recording/group"        # DOC
EOT = "/public/documents"                            # DOC
DAY = 86400
PAGE = 2                                             # DOC: 1000; small here so that paging is exercised

# Each default is one reading; the tests also run the other values.
SWITCHES = {
    "request_memory": None,       # seconds SEF remembers a requestId; None = for ever. Lifetime ASSUMED
    "request_scope": "company",   # or "key": the memory does not survive a key change. ASSUMED
    "other_content": "original",  # or "refuse": known requestId with other bytes. ASSUMED
    "duplicate_number": "accept",  # or "refuse". DOC names the error and demands unique numbers; enforcement ASSUMED
    "duplicate_vat": "accept",    # or "refuse": calculationNumber used in another period. ASSUMED
    "vat_answer": "camel",        # or "pascal": DOC contradicts itself (schema and example)
    "night": True,                # DOC: closed from 01:00 to 06:00 every day
    "repeat_storno": "refuse",    # or "accept": storno of an invoice already in Storno. ASSUMED
    "subscribe_header": "ApiKey",  # or "Token": DOC contradicts itself
    "search_lag": 0,              # seconds until a new object appears in searches. ASSUMED
    "zone_hours": 1,              # 0 = the authority counts days in UTC. ASSUMED
    "auto_advance": False,        # New, Sending, Sent: one step per call. Order is HYPOTHESIS in API.md
    "repeat_request": "again",    # or "ignore", "refuse": same eOtpremnica RequestId. ASSUMED
    "pending_style": "event",     # or "state": Pending stays in the feed, or is replaced. ASSUMED
    "result_id": True,            # or False: documentId missing in the result. DOC contradicts itself
    "received_state": "Delivered",  # or "DeliveryConfirmed": DOC contradicts itself
    "processing_time": 0,         # seconds a note stays Pending. DOC only that it is asynchronous
}


def require_loopback(host):
    """Only a literal loopback address; a name could resolve to anything."""
    try:
        if ipaddress.ip_address(host).is_loopback:
            return host
    except ValueError:
        pass
    raise ValueError(f"refused, not a literal loopback address: {host!r}")


class Clock:
    """Virtual time shared by mock and client, so no test sleeps. Starts 2027-01-11 18:00 UTC."""

    def __init__(self):
        self.t = datetime(2027, 1, 11, 18, tzinfo=timezone.utc).timestamp()

    def __call__(self):
        return self.t

    def advance(self, seconds):
        self.t += seconds


def error(status, code):
    return status, {"code": code}                    # error format ASSUMED


class QuietServer(ThreadingHTTPServer):
    daemon_threads = True

    def handle_error(self, request, client_address):
        pass                                         # a crashed client leaves a broken pipe


class MockAuthority:
    def __init__(self, clock, host="127.0.0.1", sef_key="sef-key-1", eot_key="eot-key-1", **switches):
        require_loopback(host)
        unknown = set(switches) - set(SWITCHES)
        if unknown:
            raise TypeError(f"unknown switches: {unknown}")
        self.sw = {**SWITCHES, **switches}
        self.clock, self.sef_key, self.eot_key = clock, sef_key, eot_key
        self.time = clock                            # replaced while background work runs
        self.lock = threading.RLock()
        self.closed = False                          # outage of both systems
        self.faults, self.late = [], []
        self.calls = []                              # (method, path) of every request that arrived
        self.invoices, self.events, self.memory = {}, [], {}
        self.vat, self.subscribed, self.callbacks = {}, set(), deque()
        self.requests, self.feed, self.notes, self.supplier_feed = [], [], {}, []
        self.storno_applied = 0
        self.next_id = 1000
        self.http = QuietServer((host, 0), self._handler())
        self.url = f"http://{host}:{self.http.server_port}"
        threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval": 0.002}, daemon=True).start()

    def close(self):
        self.http.shutdown()
        self.http.server_close()

    # --- faults ---------------------------------------------------------------------------------
    def fault(self, name, path="", method="", seconds=60):
        """One-shot fault for the next matching call.

        drop_before, error_before, limit: not processed. drop_after, error_after, garbage: processed,
        answer lost or useless. status_404, status_408 and so on: processed, but something on the way
        answers with that code and no body. late: the caller sees a broken connection, processing happens
        `seconds` later.
        """
        self.faults.append((name, path, method, seconds))

    def _pick(self, method, path):
        for f in self.faults:
            if f[1] in path and f[2] in method:
                self.faults.remove(f)
                return f
        return (None, "", "", 0)

    def _handler(mock):
        class Handler(BaseHTTPRequestHandler):
            wbufsize = -1                            # one packet per answer, no delayed-ACK pause

            def log_message(self, *args):
                pass

            def serve(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                with mock.lock:
                    answer = mock.receive(self.command, self.path, self.headers, body)
                if answer is None:                   # connection closed without an answer
                    return
                status, data, extra = answer
                self.send_response(status)
                for k, v in extra.items():
                    self.send_header(k, v)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            do_GET = do_POST = serve
        return Handler

    def receive(self, method, target, headers, body):
        parts = urlsplit(target)
        path, query = parts.path, {k: v[0] for k, v in parse_qs(parts.query).items()}
        self.tick()
        self.calls.append((method, path))
        if self.closed or path.startswith("/api/") and self.is_night():
            return 503, b"", {}                      # status code ASSUMED
        name, _, _, seconds = self._pick(method, path)
        if name == "drop_before":
            return None
        if name == "error_before":
            return 500, b"", {}
        if name == "limit":
            return 429, b"", {"Retry-After": "120"}  # ASSUMED code and header
        if name == "late":
            self.late.append((self.clock() + seconds, method, path, query, headers, body))
            return None
        status, data = self.dispatch(method, path, query, headers, body)
        if not isinstance(data, bytes):
            data = json.dumps(data).encode()
        if name == "drop_after":
            return None
        if name == "error_after":
            return 500, b"", {}
        if name and name.startswith("status_"):
            return int(name[7:]), b"", {}
        if name == "garbage":
            return 200, b"<html>proxy page", {}
        return status, data, {}

    # --- time -----------------------------------------------------------------------------------
    def day(self, t=None):
        t = self.time() if t is None else t
        return datetime.fromtimestamp(t + self.sw["zone_hours"] * 3600, timezone.utc).date()

    def serbian_day(self):
        return datetime.fromtimestamp(self.time() + 3600, timezone.utc).date()  # winter dates only

    def is_night(self):
        hour = datetime.fromtimestamp(self.time() + 3600, timezone.utc).hour
        return self.sw["night"] and 1 <= hour < 6

    def tick(self):
        now = self.clock()
        due = [j for j in self.late if j[0] <= now]
        self.late = [j for j in self.late if j[0] > now]
        for job in sorted(due, key=lambda j: j[0]):
            self._at(job[0], self.dispatch, *job[1:])
        if self.sw["auto_advance"]:
            for inv in self.invoices.values():
                step = {"New": "Sending", "Sending": "Sent"}.get(inv["Status"])
                if step:
                    self.set_status(inv["InvoiceId"], step)
        for inv in self.invoices.values():           # DOC: three hours in Sending end in a send error
            if inv["Status"] == "Sending" and now >= inv["since"] + 3 * 3600:
                self._at(inv["since"] + 3 * 3600, self.set_status, inv["InvoiceId"], "Mistake")
        for req in self.requests:
            ready = req["at"] + self.sw["processing_time"]
            if not req["done"] and now >= ready:
                self._at(ready, self._register, req)
        for note in self.notes.values():
            self._deadlines(note, now)

    def _at(self, moment, action, *args):
        """Background work happens at its own time, not when the next request happens to arrive."""
        self.time = lambda: moment
        try:
            action(*args)
        finally:
            self.time = self.clock

    def new_id(self):
        self.next_id += 1
        return self.next_id

    # --- routing --------------------------------------------------------------------------------
    def dispatch(self, method, path, q, headers, body):
        if path.startswith("/public/"):
            if headers.get("Api-key") != self.eot_key:            # header DOC, 401 ASSUMED
                return error(401, "Unauthorized")
            return self._eot(method, path, q, headers, body)
        name = self.sw["subscribe_header"] if path == SEF + "/subscribe" else "ApiKey"
        if headers.get(name) != self.sef_key:                     # header DOC, 401 ASSUMED
            return error(401, "Unauthorized")
        route = (method, path)
        if route == ("POST", SEF + "/sales-invoice/ubl"):
            return self._upload(q, body)
        if route == ("GET", SEF + "/sales-invoice"):
            inv = self.invoices.get(int(q["invoiceId"]))
            # DOC: status and ID, but neither number, buyer nor total.
            return (200, {k: inv[k] for k in ("InvoiceId", "Status")}) if inv else error(404, "NotFound")
        if route == ("GET", SEF + "/sales-invoice/xml"):          # DOC: the UBL as a file
            inv = self.invoices.get(int(q["invoiceId"]))
            return (200, inv["xml"]) if inv else error(404, "NotFound")
        if route == ("POST", SEF + "/sales-invoice/ids"):         # DOC: status and dates, IDs only
            return 200, {"SalesInvoiceIds": [
                i["InvoiceId"] for i in self.invoices.values()
                if i["Status"] == q["status"] and self._visible(i) and self._between(i["created"], q)]}
        if route == ("POST", SEF + "/sales-invoice/changes"):
            if q["date"] >= str(self.day()):                      # DOC: only a past date
                return error(400, "SearchDateBiggerThanYesterday")
            if q["date"] < str(self.day() - timedelta(days=31)):
                return 200, []                                    # DOC: history kept one month; empty answer ASSUMED
            return 200, [{"EventId": e["EventId"], "SalesInvoiceId": e["SalesInvoiceId"],
                          "NewInvoiceStatus": e["NewInvoiceStatus"]}
                         for e in self.events if str(self.day(e["at"])) == q["date"]]
        if route == ("POST", SEF + "/sales-invoice/cancel"):
            return self._change(json.loads(body), "cancelComments", ("Draft", "New", "Mistake"), "Cancelled")
        if route == ("POST", SEF + "/sales-invoice/storno"):
            return self._change(json.loads(body), "stornoComment", ("Sent", "Approved", "Rejected"), "Storno")
        if route == ("POST", SEF + "/subscribe"):                 # DOC: covers the next day only
            self.subscribed.add(self.serbian_day() + timedelta(days=1))
            return 200, "00000000-0000-4000-8000-000000000001"    # DOC: an identifier
        if route == ("POST", VAT):
            return self._vat_create(json.loads(body))
        if route == ("GET", VAT):                                 # DOC: filter by change date, not tax period
            if not (q.get("dateFrom") and q.get("dateTo")):       # DOC: both mandatory
                return error(400, "MissingField")
            return 200, [self._vat_answer(r) for r in self.vat.values()
                         if self.time() >= r["at"] + self.sw["search_lag"] and self._between(r["at"], q)]
        return error(404, "NoSuchOperation")

    def _between(self, t, q):
        return q.get("dateFrom", "") <= str(self.day(t)) <= q.get("dateTo", "9999")

    def _visible(self, inv):
        return self.time() >= inv["created"] + self.sw["search_lag"]

    # --- SEF ------------------------------------------------------------------------------------
    def _upload(self, q, body):
        rid = q.get("requestId")
        if not rid:
            return error(400, "RequestIdMissing")                 # DOC: mandatory
        key = (rid, self.sef_key if self.sw["request_scope"] == "key" else "")
        known, keep = self.memory.get(key), self.sw["request_memory"]
        if known and (keep is None or self.time() - known["at"] < keep):
            if known["hash"] != hashlib.sha256(body).digest() and self.sw["other_content"] == "refuse":
                return error(400, "RequestIdUsed")
            return 200, known["answer"]                           # DOC: a repeat returns the original answer
        try:
            doc = ET.fromstring(body)
            number, buyer, total = (doc.findtext(t) for t in ("ID", "Buyer", "Total"))
            valid = number and buyer and float(total) >= 0
        except (ET.ParseError, TypeError, ValueError):
            valid = False
        if not valid:
            return error(400, "InvalidDocument")
        if self.sw["duplicate_number"] == "refuse" and any(i["Number"] == number for i in self.invoices.values()):
            return error(400, "InvoiceNumberNotUnique")        # DOC: name of the code
        inv = self.add_invoice(number, buyer, total, body, rid)
        purchase = self.new_id()                                  # DOC: InvoiceId is the purchase ID, a trap
        answer = json.dumps({"InvoiceId": purchase, "PurchaseInvoiceId": purchase,
                             "SalesInvoiceId": inv["InvoiceId"]}).encode()
        self.memory[key] = {"at": self.time(), "hash": hashlib.sha256(body).digest(), "answer": answer}
        return 200, answer

    def add_invoice(self, number, buyer, total, xml=b"", rid=None):
        xml = xml or f"<Invoice><ID>{number}</ID><Buyer>{buyer}</Buyer><Total>{total}</Total></Invoice>".encode()
        inv = {"InvoiceId": self.new_id(), "Number": number, "Buyer": buyer, "Total": total,
               "Status": "New", "created": self.time(), "since": self.time(), "xml": xml, "rid": rid}
        self.invoices[inv["InvoiceId"]] = inv
        return inv

    def set_status(self, invoice_id, status):
        self.invoices[invoice_id].update(Status=status, since=self.time())
        event = {"EventId": self.new_id(), "SalesInvoiceId": invoice_id, "NewInvoiceStatus": status,
                 "at": self.time()}
        self.events.append(event)
        if self.serbian_day() in self.subscribed:                 # payload and delivery ASSUMED
            self.callbacks.append({"SalesInvoiceId": invoice_id, "NewInvoiceStatus": status})

    def _change(self, data, comment, allowed, target):
        inv = self.invoices.get(data.get("invoiceId"))
        if not inv or not data.get(comment):                      # DOC: both mandatory
            return error(400, "MissingField")
        repeat = target == "Storno" == inv["Status"] and self.sw["repeat_storno"] == "accept"
        if inv["Status"] not in allowed and not repeat:           # DOC: allowed states; error ASSUMED
            return error(400, "InvoiceCannotBeStornoCancelled" if target == "Storno"
                         else "InvoiceForCancellationNotInSpecificStatus")
        if target == "Storno":
            self.storno_applied += 1
        self.set_status(inv["InvoiceId"], target)
        return 200, {}

    def _vat_create(self, data):                                  # DOC: no requestId on this operation
        year, period = data["year"], data["vatPeriod"]            # months only, quarters are not built
        today = self.serbian_day()
        if (year, period) > (today.year, today.month):            # DOC, all three checks and their codes
            return error(400, "GroupVatRecordCannotSelectFutureTaxPeriod")
        if (year, period) == (today.year, today.month):
            return error(400, "GroupVatRecordCannotSelectCurrentTaxPeriod")
        if any((r["year"], r["vatPeriod"], r["vatRecordingStatus"]) == (year, period, 10) for r in self.vat.values()):
            return error(400, "GroupVatRecordAlreadyExistsForTaxPeriod")
        if len(data["calculationNumber"]) < 2:                    # DOC; code ASSUMED
            return error(400, "CalculationNumberTooShort")
        if self.sw["duplicate_vat"] == "refuse" and any(
                r["calculationNumber"] == data["calculationNumber"] for r in self.vat.values()):
            return error(400, "DuplicateCalculationNumber")
        return 200, self._vat_answer(self.add_vat(data))

    def _vat_answer(self, rec):
        pascal = self.sw["vat_answer"] == "pascal"
        return {k[0].upper() + k[1:] if pascal else k: v for k, v in rec.items() if k != "at"}

    def add_vat(self, data):
        # DOC: 10 = Recorded. That a new record starts there and not as Draft is ASSUMED.
        rec = {**data, "groupVatId": self.new_id(), "vatRecordingStatus": 10, "at": self.time()}
        self.vat[rec["groupVatId"]] = rec
        return rec

    # --- eOtpremnica ----------------------------------------------------------------------------
    def _eot(self, method, path, q, headers, body):
        if (method, path) == ("POST", EOT + "/requests"):
            msg = BytesParser(policy=policy.HTTP).parsebytes(
                b"Content-Type: " + headers["Content-Type"].encode() + b"\r\n\r\n" + body)
            form = {p.get_param("name", header="content-disposition"): p.get_payload(decode=True)
                    for p in msg.iter_parts()}
            rid = form["RequestId"].decode()
            if any(r["rid"] == rid for r in self.requests):
                if self.sw["repeat_request"] == "ignore":
                    return 200, b""
                if self.sw["repeat_request"] == "refuse":
                    return error(400, "RequestIdUsed")
            req = {"rid": rid, "xml": form["File"], "at": self.time(), "done": False}
            self.requests.append(req)
            self._publish(req, "Pending")
            return 200, b""                                       # DOC: taken for processing only
        if (method, path) == ("GET", EOT + "/requests/changes"):
            return 200, self._page(self.feed, q)
        if (method, path) == ("GET", EOT + "/suppliers/changes"):
            return 200, self._page(self.supplier_feed, q)
        prefix = EOT + "/suppliers/despatch-advices/"
        if method == "GET" and path.startswith(prefix):           # DOC: neither number nor receipt advice inside
            note_id, _, download = path[len(prefix):].partition("/")
            note = self.notes.get(note_id)
            if note and download == "xml/download":                # DOC; the real file also has an envelope
                return 200, note["xml"]
            return (200, {"id": note["Id"], "status": note["State"], "cancelReason": note["reason"]}) \
                if note else error(404, "NotFound")
        return error(404, "NoSuchOperation")

    def _page(self, feed, q):
        """DOC: newest first, pages from 0, optional requestId."""
        rows = [{k: e[k] for k in ("id", "type", "requestId", "data")} for e in reversed(feed)
                if q.get("requestId") in (None, e["requestId"]) and str(self.day(e["at"])) == q["date"]]
        page = int(q.get("page", 0))
        return {"items": rows[page * PAGE:(page + 1) * PAGE], "totalCount": len(rows), "pageIndex": page}

    def _supplier(self, kind, note, rid=None, **data):
        self.supplier_feed.append({
            "id": self.new_id(), "type": "DespatchSupplier." + kind, "at": self.time(), "requestId": rid,
            "data": {**data, "despatchAdvice": {"id": note["Id"], "documentNumber": note["Number"]}}})

    def _publish(self, req, result, **data):
        if self.sw["pending_style"] == "state" and result != "Pending":
            self.feed = [e for e in self.feed if e["req"] != id(req)]
        self.feed.append({"id": self.new_id(), "requestId": req["rid"], "type": "DocumentRequest." + result,
                          "at": self.time(), "req": id(req), "data": data})

    def _register(self, req):
        req["done"] = True
        doc = ET.fromstring(req["xml"])
        number, issue = doc.findtext("ID"), doc.findtext("IssueDate")
        code = None
        if any(n["Number"] == number for n in self.notes.values()):
            code = "DocumentNumberAlreadyExists"                  # DOC
        elif issue != str(self.serbian_day()):
            code = "IssueDateDoesNotMatchCurrentCalendarDate"     # DOC
        elif not doc.findtext("Customer"):
            code = "XmlInvalid"                                   # DOC
        if code:
            self._publish(req, "Failed", businessMessages=[{"code": code, "severity": "Error"}])
            return
        note = self.add_note(number, doc.get("public") == "1", req["xml"], req["rid"])
        self._publish(req, "Succeeded", status="Success", **({"documentId": note["Id"]} if self.sw["result_id"] else {}))

    def add_note(self, number, public=False, xml=b"", rid=None):
        note = {"Id": f"doc-{self.new_id()}", "Number": number, "State": "Sent", "advice": None, "reason": None,
                "public": public, "sent": self.time(), "received": None, "xml": xml}
        self.notes[note["Id"]] = note
        self._supplier("DespatchAdviceCreated", note, rid)
        return note

    def physical_receipt(self, note_id):
        self.notes[note_id].update(State=self.sw["received_state"], received=self.time())

    def _deadlines(self, note, now):
        # DOC: 8 days after physical receipt the system creates a receipt advice, once: public everything
        # accepted, private accepted = 0. It waits for the sender's answer. The quantity is only in its XML.
        if note["received"] and not note["advice"] and now > note["received"] + 8 * DAY:
            note["advice"] = {"accepted": "all" if note["public"] else 0}
            self._at(note["received"] + 8 * DAY, self._system_event, note, "ReceiptAdviceCreated", "receiptAdvice",
                     {"id": f"adv-{self.new_id()}", "status": "Received", "isAutogenerated": True})
        # DOC: 30 days from the start without physical receipt: cancelled by the system. Counted here from
        # sending, because the start of the trip is not built.
        if note["State"] == "Sent" and now > note["sent"] + 30 * DAY:
            note.update(State="Cancelled", reason="automatic")
            self._at(note["sent"] + 30 * DAY, self._system_event, note, "DespatchAdviceCancelled", "applicationResponse",
                     {"responseTypeCode": "1", "isAutogenerated": True})

    def _system_event(self, note, kind, name, data):
        self._supplier(kind, note, **{name: data})
