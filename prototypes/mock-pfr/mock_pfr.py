"""Mock L-PFR on loopback. OUR READING of PFR-PROTOCOL.md, not the authority's system.

Nothing here is a fiscal document: every signature, number and JID is a labelled dummy.
`ledger` is what the card really signed. It is the truth for the tests; no client can read it.
`journal` is what the PFR stored, which is what a manager can look at.
"""
import socket
import threading
from collections import Counter, deque
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer, ThreadingHTTPServer

from wire import dumps, loads, require_loopback

NOT_FISCAL = "OVO NIJE FISKALNI RACUN - MOCK"
# Two-letter receipt marks of the official help article on receipt types, by (invoiceType, transactionType).
MARKS = {(0, 0): "ПП", (0, 1): "ПР", (1, 0): "РП", (1, 1): "РР", (2, 0): "КП", (2, 1): "КР",
         (3, 0): "ОП", (3, 1): "ОР", (4, 0): "АП", (4, 1): "АР"}
RATES = {1: {"Ђ": Decimal("20"), "Е": Decimal("10")}, 2: {"Ђ": Decimal("21"), "Е": Decimal("10")}}


class Card:
    def __init__(self, uid="MOCKSE01", counter=100, limit=Decimal("100000000")):
        self.uid, self.counter, self.limit = uid, counter, limit
        self.by_type = Counter()
        self.pin, self.pin_failures, self.locked, self.spent = "0000", 0, False, Decimal(0)


class MockPfr:
    """Settings follow the table in PFR-PROTOCOL.md section 13.

    repeat       signs_again | returns_first | rejects
    lookup       keeps | lost_at_restart | always_empty      (keeps the last `keep`)
    not_found    204 | null | empty | 404
    last_number  correct | storage (what the PFR stored) | delayed (by `delay` reads) | missing
    number_form  full (UID-UID-n) | plain (n)     (the client must be told that the product uses it)
    new_card     absent | null | empty | 0        (last number before the first receipt)
    wrong_pin    423 | 200
    """

    DEFAULTS = dict(repeat="signs_again", lookup="keeps", keep=5, not_found="204",
                    last_number="correct", delay=3, number_form="full", new_card="absent", wrong_pin="423")

    def __init__(self, host="127.0.0.1", threads=True, **settings):
        require_loopback(host)
        self.lock = threading.RLock()
        self.release_replies = threading.Event()
        self.hits = Counter()  # faults that really took effect; survives reset()
        self.reset(**settings)
        mock = self

        class Server(ThreadingHTTPServer if threads else HTTPServer):
            daemon_threads = True

            def server_bind(self):  # the base class would do a reverse DNS lookup
                socket.socket.bind(self.socket, self.server_address)
                self.server_address = self.socket.getsockname()
                self.server_name, self.server_port = self.server_address[:2]

            def handle_error(self, request, client_address):
                pass  # a client that hung up is an expected event here

        class Handler(BaseHTTPRequestHandler):
            wbufsize = -1  # one packet per reply

            def log_message(self, *args):
                pass

            def do_GET(self):
                mock._get(self)

            def do_POST(self):
                mock._post(self)

        self.server = Server((host, 0), Handler)
        self.url = "http://%s:%d" % self.server.server_address[:2]
        self.thread = threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True)
        self.thread.start()

    def reset(self, **settings):
        unknown = set(settings) - set(self.DEFAULTS)
        if unknown:
            raise ValueError(f"unknown setting {unknown}")
        self.__dict__.update(self.DEFAULTS, **settings)
        self.card, self.pin_ok, self.serial = Card(), True, "MOCK-DEVICE-1"
        self.ledger, self.journal, self.recent = [], [], []
        self.faults, self.pending, self.requests = deque(), [], []
        self.extra_codes, self.mssc_codes, self.clock_offset = [], [], timedelta(0)
        now = datetime.now(timezone.utc)
        self.valid_from = {1: datetime(2022, 5, 1, tzinfo=timezone.utc), 2: now + timedelta(days=365)}
        self.visible, self.reads_left = {}, 0
        self.owner = {}  # RequestId -> operation, told by the test rig: no field of a real receipt says it

    def close(self):
        self.release_replies.set()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    # ---- what a test, or a person at the till, can do ----

    def restart(self):
        """Power loss of the L-PFR: the PIN is gone, unsigned work is gone, the card keeps its counter."""
        with self.lock:
            self.pin_ok, self.pending = False, []
            if self.lookup == "lost_at_restart":
                self.recent = []

    def switch_rates(self):
        """The second rate group becomes valid now."""
        self.valid_from[2] = self._now()

    def _group(self, body=None):
        """Rate group valid now, or at the time of the referenced receipt."""
        at = (body or {}).get("referentDocumentDT")
        at = datetime.fromisoformat(at).astimezone() if at else self._now()
        return max((g for g, start in self.valid_from.items() if start <= at), default=1)

    def remove_card(self):
        with self.lock:
            card, self.card, self.pin_ok, self.pending = self.card, None, False, []
            return card

    def insert_card(self, card):
        with self.lock:
            self.card, self.pin_ok = card, False

    def readout(self):
        with self.lock:
            self.card.spent = Decimal(0)

    def finish_late(self):
        """Work that was still inside the PFR when the client lost the connection is signed now."""
        with self.lock:
            pending, self.pending = self.pending, []
            for body, rid in pending:
                if self.card and self.pin_ok:
                    self._sign(body, rid)

    def signed_for(self, operation_key):
        return [r for r in self.ledger if r["key"] == operation_key]

    def posts(self):
        return [r for r in self.requests if r[0] == "POST" and r[1].endswith("/invoices")]

    # ---- signing ----

    def _sign(self, body, rid, store=True):
        card = self.card
        self.visible.setdefault(card.uid, card.counter)
        self.visible[card.uid] = max(self.visible[card.uid], card.counter)
        card.counter += 1
        self.reads_left = self.delay
        n, group = card.counter, self._group(body)
        rates = RATES[group]
        total, taxes = Decimal(0), {}
        for item in body["items"]:
            amount = Decimal(item["totalAmount"])
            total += amount
            for label in item["labels"]:
                taxes[label] = taxes.get(label, Decimal(0)) + amount * rates[label] / (100 + rates[label])
        card.spent += total
        four = Decimal("0.0001")
        mark = MARKS[body["invoiceType"], body["transactionType"]]
        card.by_type[mark] += 1
        of_type = card.by_type[mark]
        reference = body.get("referentDocumentNumber", "")
        receipt = {
            "requestedBy": card.uid, "signedBy": card.uid,
            "sdcDateTime": self._time(), "invoiceNumber": f"{card.uid}-{card.uid}-{n}",
            "invoiceCounter": f"{of_type}/{n}{mark}", "invoiceCounterExtension": mark,
            "totalCounter": n, "transactionTypeCounter": of_type, "totalAmount": total,
            "taxItems": [{"label": k, "categoryName": "MOCK", "categoryType": 0, "rate": rates[k],
                          "amount": v.quantize(four, ROUND_HALF_UP)} for k, v in sorted(taxes.items())],
            "taxGroupRevision": group,
            "verificationUrl": f"https://mock.invalid/not-a-receipt/{n}",
            "verificationQRCode": "MOCK-NO-QR",
            "journal": f"{NOT_FISCAL}\nРеф. број: {reference}\nMOCK-TOTAL {total}\n{NOT_FISCAL}",
            "encryptedInternalData": "MOCK-NOT-ENCRYPTED-DATA",
            "signature": f"MOCK-SIGNATURE-NOT-VALID-{n}",
            "businessName": "MOCK - NOT A TAXPAYER", "tin": "000000000", "locationName": "MOCK",
            "address": "MOCK", "district": "MOCK", "mrc": "MOCK-MRC", "messages": NOT_FISCAL,
        }
        raw = dumps(receipt).encode()
        self.ledger.append({"key": self.owner.get(rid), "uid": card.uid, "n": n, "rid": rid,
                            "raw": raw, "body": body})
        if store:
            self.journal.append(self.ledger[-1])
            self.recent = (self.recent + [(rid, raw)])[-self.keep:]
        return raw

    def _state_code(self):
        if self.card is None:
            return "1300"
        if self.card.locked:
            return "2110"
        if not self.pin_ok:
            return "1500"
        if self.card.spent >= self.card.limit:
            return "2210"
        return None

    def _errors(self, body):
        errors = [(f, "2800") for f in ("invoiceType", "transactionType", "payment", "items") if f not in body]
        errors += [(f, "2807") for f in ("payment", "items") if body.get(f) == []]
        if body.get("buyerId") == "":
            errors.append(("buyerId", "2805"))
        for i, item in enumerate(body.get("items", [])):
            if not item.get("labels"):
                errors.append((f"items[{i}].labels", "2807"))
            elif any(label not in RATES[self._group(body)] for label in item["labels"]):
                errors.append((f"items[{i}].labels", "2310"))
        return errors

    def _time(self):
        return self._now().isoformat()

    def _now(self):
        return datetime.now(timezone.utc) + self.clock_offset

    def _rate_group(self, g):
        return {"groupId": g, "validFrom": self.valid_from[g].isoformat(), "taxCategories": [
            {"name": "MOCK", "categoryType": 0, "orderId": 1,
             "taxRates": [{"label": k, "rate": v} for k, v in RATES[g].items()]}]}

    # ---- HTTP ----

    @staticmethod
    def _drop(h):
        h.close_connection = True
        try:
            h.wfile.flush()
            h.connection.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    @staticmethod
    def _reply(h, status, body=b"", kind="application/json", length=None):
        h.send_response(status)
        if status == 302:
            h.send_header("Location", "/api/v3/invoices")
        h.send_header("Content-Type", kind)
        if length != "none":
            h.send_header("Content-Length", str(len(body) if length is None else length))
        h.end_headers()
        h.wfile.write(body)

    def _code(self, h, code, status=400):
        self._reply(h, status, code.encode(), "text/plain; charset=utf-8")

    def _get(self, h):
        path = h.path.removeprefix("/api/v3/")
        with self.lock:
            self.requests.append(("GET", h.path, None))
            if path == "attention":
                return self._reply(h, 200)
            if path == "status":
                return self._reply(h, 200, dumps(self._status()).encode())
            if path == "environment-parameters":
                if self.card is None:
                    return self._code(h, "1300")
                return self._reply(h, 200, dumps({"organizationName": "MOCK", "supportedLanguages": ["sr-Cyrl-RS"]}).encode())
            if path.startswith("invoices/"):
                if self.card is None:
                    return self._code(h, "1300")
                rid = path.removeprefix("invoices/")
                if self.lookup != "always_empty":
                    for known, raw in reversed(self.recent):
                        if known == rid:
                            return self._reply(h, 200, raw)
                return {"204": lambda: self._reply(h, 204), "null": lambda: self._reply(h, 200, b"null"),
                        "empty": lambda: self._reply(h, 200), "404": lambda: self._reply(h, 404)}[self.not_found]()
        self._reply(h, 404)

    def _status(self):
        card, codes = self.card, list(self.extra_codes)
        state = self._state_code()
        if state:
            codes.append(state)
        elif card.spent >= card.limit * 75 / 100:
            codes.append("1400")
        if not state:
            codes.append("0100")
        if "0220" not in codes:
            codes.append("0210")
        status = {"isPinRequired": not self.pin_ok, "auditRequired": "1400" in codes or "2210" in codes,
                  "sdcDateTime": self._time(), "gsc": codes, "mssc": self.mssc_codes,
                  "currentTaxRates": self._rate_group(self._group()),
                  "allTaxRates": [self._rate_group(g) for g in RATES], "protocolVersion": "MOCK",
                  "deviceSerialNumber": self.serial, "make": "MOCK", "model": "MOCK"}
        if card:
            status["uid"] = card.uid
            n = card.counter
            if self.last_number == "storage" and self.ledger:
                stored = [r["n"] for r in self.journal if r["uid"] == card.uid]
                first = [r["n"] for r in self.ledger if r["uid"] == card.uid]
                n = max(stored) if stored else (min(first) - 1 if first else n)
            elif self.last_number == "delayed" and self.reads_left > 0:
                self.reads_left -= 1
                n = self.visible.get(card.uid, n)
            if n == 0 and self.last_number != "missing":
                status.update({"absent": {}, "null": {"lastInvoiceNumber": None}, "empty": {"lastInvoiceNumber": ""},
                               "0": {"lastInvoiceNumber": "0"}}[self.new_card])
            elif self.last_number != "missing":
                status["lastInvoiceNumber"] = f"{card.uid}-{card.uid}-{n}" if self.number_form == "full" else str(n)
        return status

    def _pin(self, h, raw):
        card = self.card
        if card is None:
            return self._code(h, "1300", 200)  # official test instruction, TEST5
        if card.locked:
            return self._code(h, "2110", 423)
        if raw.decode("ascii", "replace") == card.pin:
            self.pin_ok = True
            return self._code(h, "0100", 200)
        card.pin_failures += 1
        card.locked = card.pin_failures >= 5
        self.pin_ok = False
        return self._code(h, "2100", int(self.wrong_pin))

    def _post(self, h):
        is_invoice = h.path == "/api/v3/invoices"
        rid = h.headers.get("RequestId")
        with self.lock:
            fault = self.faults.popleft() if is_invoice and self.faults else None
            self.requests.append(("POST", h.path, rid))
        kind, arg = fault if isinstance(fault, tuple) else (fault, None)
        if kind == "before_read":
            self.hits[fault] += 1
            return self._drop(h)
        raw = h.rfile.read(int(h.headers.get("Content-Length", 0)))
        if kind == "late_reply":
            with self.lock:
                reply = self._sign(loads(raw), rid)
            self.release_replies.wait(0.9)  # outside the lock: lookups must keep working
            return self._reply(h, 200, reply)
        with self.lock:
            if h.path == "/api/v3/pin":
                return self._pin(h, raw)
            if not is_invoice:
                return self._reply(h, 404)
            self._invoice(h, raw, rid, kind, arg)

    def _invoice(self, h, raw, rid, kind, arg):
        try:
            body = loads(raw)
        except ValueError:
            return self._code(h, "2300")
        state = self._state_code()
        if state:
            return self._code(h, state, 423 if state == "2110" else 400)
        errors = self._errors(body)
        if errors:
            return self._reply(h, 400, dumps({"message": "Bad Request", "modelState": [
                {"property": p, "errors": [c]} for p, c in errors]}).encode())
        first = next((r for r in self.ledger if rid and r["rid"] == rid), None)
        if first and self.repeat == "rejects":
            return self._code(h, "2899")
        if first and self.repeat == "returns_first":
            return self._reply(h, 200, first["raw"])

        self.hits[(kind, arg) if arg else kind] += 1
        # faults without a signature
        if kind == "before_sign":
            return self._drop(h)
        if kind == "power_before_sign":
            self.restart()
            return self._drop(h)
        if kind == "late_sign":
            self.pending.append((body, rid))
            return self._drop(h)
        if kind == "card_out_before_sign":
            self.taken_card = self.remove_card()
            return self._code(h, "1300")
        if kind == "code":
            return self._code(h, arg)
        if kind == "http":
            return self._reply(h, arg)
        if kind == "rates_switch":
            self.switch_rates()

        # from here on the card has signed
        reply = self._sign(body, rid, store=kind != "power_before_store")
        if kind == "after_sign":
            return self._drop(h)
        if kind in ("power_after_sign", "power_before_store"):
            self.restart()
            return self._drop(h)
        if kind == "card_out_after_sign":
            self.taken_card = self.remove_card()
            return self._code(h, "2220")
        if kind == "code_signed":
            return self._code(h, arg)
        if kind == "http_signed":
            return self._reply(h, arg)
        if kind == "half_reply":
            self._reply(h, 200, reply[: len(reply) // 2], length=len(reply))
            return self._drop(h)
        if kind == "cut_json":
            return self._reply(h, 200, reply[: len(reply) // 2], length="none")
        if kind == "incomplete":
            partial = loads(reply)
            del partial["totalCounter"]
            return self._reply(h, 200, dumps(partial).encode())
        if kind == "older_receipt" and len(self.ledger) > 1:  # genuine, same total perhaps, but not ours
            return self._reply(h, 200, self.ledger[-2]["raw"])
        if kind in ("other_receipt", "older_receipt"):
            other = loads(reply)
            other.update(totalCounter=1, invoiceNumber=f"{other['signedBy']}-{other['signedBy']}-1", invoiceCounter=f"1/1{other['invoiceCounterExtension']}",
                         transactionTypeCounter=1, totalAmount=Decimal("7.77"))
            return self._reply(h, 200, dumps(other).encode())
        if kind not in (None, "rates_switch"):
            raise ValueError(f"unknown fault {kind}")
        self._reply(h, 200, reply)
