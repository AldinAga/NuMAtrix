"""Test rig: one mock, one store file, a client that can be killed and reopened, and the truth check."""
import os
import shutil
import tempfile
from decimal import Decimal

from mock_pfr import MockPfr
from pfr_client import Client, Conflict, NotReady, Store
from wire import dumps, loads

UID = "MOCKSE01"
EARLIER = {"referentDocumentNumber": "MOCKSE01-MOCKSE01-90", "referentDocumentDT": "2026-12-01T10:00:00.0000000+01:00"}


class Crash(BaseException):
    """The program is gone. Not an Exception, so that no handler in the client can survive it."""


def sale(amount="1200.00", label="Ђ", **more):
    amount = Decimal(amount)
    doc = {"cashier": "Test Kasir", "invoiceType": 0, "transactionType": 0,
           "payment": [{"amount": amount, "paymentType": 1}],
           "items": [{"name": "Test stolica (kom)", "quantity": Decimal("1.000"), "unitPrice": amount,
                      "totalAmount": amount, "labels": [label]}]}
    doc.update(more)
    return doc


def cash(amount):
    return [{"amount": Decimal(amount), "paymentType": 1}]


def closing(name, paid="40000.00"):
    """Advance closing: Advance-Refund, then the final Sale that refers to it. Only the rest is paid now."""
    return [(name + "/refund", sale("80000.00", invoiceType=4, transactionType=1, **EARLIER), None),
            (name + "/final", sale("120000.00", buyerId="10:000000000", payment=cash(paid),
                                   referentDocumentNumber="@" + name + "/refund"), name + "/refund")]


class Rig:
    def __init__(self, client_class=Client, mock=None, durable=False, client=None, **settings):
        self.own_mock = mock is None
        self.mock = mock or MockPfr()
        self.mock.reset(**settings)
        ram = "/dev/shm" if not durable and os.path.isdir("/dev/shm") else None  # only to keep the suite fast
        self.dir = tempfile.TemporaryDirectory(dir=ram)
        self.path = os.path.join(self.dir.name, "store.db")
        self.client_class, self.durable = client_class, durable
        self.options = {"start": 100, "settle": self.mock.finish_late, "hook": self._hook,
                        "bare_number": settings.get("number_form") == "plain", **(client or {})}
        self.armed, self.docs, self.explained = None, {}, []
        self.store = None
        self.reopen()

    def _hook(self, point):
        if point == self.armed:
            self.armed = None
            raise Crash(point)

    def reopen(self):
        if self.store:
            self.store.close()
        self.store = Store(self.path, durable=self.durable)
        self.client = self.client_class(self.store, self.mock.url, UID, **self.options)
        post = self.client._post

        def tell_the_mock(att):  # the truth check must know whose receipt it is; the protocol has no field for it
            self.mock.owner[att["request_id"]] = att["op"]
            return post(att)
        self.client._post = tell_the_mock

    def copy_store(self, back=False):
        """Back up the store, or put the last copy back (F-21). Without a copy the store is simply lost."""
        source, target = (self.path + ".bak", self.path) if back else (self.path, self.path + ".bak")
        self.store.close()
        self.store = None
        if os.path.exists(source):
            shutil.copy(source, target)
        else:
            os.remove(target)
        self.reopen()

    def close(self):
        self.store.close()
        self.dir.cleanup()
        if self.own_mock:
            self.mock.close()

    def run(self, call, *args, **kwargs):
        """Run one step. A crash restarts the program; a refusal is a normal answer."""
        try:
            return getattr(self.client, call)(*args, **kwargs)
        except Crash:
            self.reopen()
            return "CRASH"
        except (NotReady, Conflict) as e:
            return type(e).__name__

    def issue(self, key, doc=None):
        self.docs.setdefault(key, doc or sale())
        return self.run("issue", key, self.docs[key])

    def pin(self):
        return self.run("enter_pin", "0000", manager=True)

    # ---- the people ----

    def heal(self):
        """Card back, PIN entered, limit read out, no more faults."""
        self.mock.faults.clear()
        self.armed = None
        self.mock.extra_codes = []
        if self.mock.card is None or self.mock.card.uid != UID:
            self.mock.insert_card(self.card)
        self.mock.readout()
        if not self.mock.pin_ok:
            self.pin()

    @property
    def card(self):
        if self.mock.card is not None and self.mock.card.uid == UID:
            self._card = self.mock.card
        return getattr(self.mock, "taken_card", None) or self._card

    def manager(self):
        """An honest manager who sees the L-PFR journal, and nothing else, decides what is open."""
        c = self.client
        journal = {r["n"]: r for r in self.mock.journal if r["uid"] == UID}
        for n, _ in [i for i in c.open_items() if i[1] == "UNEXPLAINED" and i[0] in journal]:
            key = journal[n]["key"]  # signed although the attempt counted as not signed
            if key in self.docs and c.state(key) in ("REJECTED", "NOT_SIGNED"):
                self.run("reopen", key, "Test Manager", f"{n} is in the journal", journal[n]["rid"])
        for n, kind in c.open_items():
            if kind != "UNEXPLAINED":
                continue
            record = journal.get(n)
            key = record["key"] if record else None
            if key in self.docs and c.state(key) in ("HUMAN_REVIEW", "SIGNED_NOT_RECOVERED"):
                if self.run("decide_signed", key, record["raw"], "Test Manager") == "SIGNED":
                    continue
            self.explained.append((n, key))
            self.run("explain", n, "Test Manager", f"journal says {key}; duplicate is cancelled by refund")
        for key, state in c.open_items():
            if state not in ("HUMAN_REVIEW", "SIGNED_NOT_RECOVERED"):
                continue
            used = {r["n"] for r in self.store.all("SELECT n FROM number_log WHERE kind IN ('SIGNED','EXPLAINED')")}
            base = c._attempt(key)["base"]
            mine = [r for n, r in journal.items() if r["key"] == key and n > base and n not in used]
            if mine:
                self.run("decide_signed", key, mine[0]["raw"], "Test Manager")
            elif state == "HUMAN_REVIEW":
                source, last = "device journal", max(journal, default=self.options["start"])
                if last < base:  # the journal has lost receipts: only the card can tell
                    source, last = "card", self.mock.card.counter
                self.run("decide_not_signed", key, "Test Manager", "not in the L-PFR journal", source, last)
            else:
                self.run("reopen", key, "Test Manager", "the number is not this sale")
        if "counter proof" in (c._element()["blocked"] or ""):  # the product failed: the setting must go
            c.counter_proof = self.options["counter_proof"] = False
        self.run("release", "Test Manager", "all numbers explained")

    def deliver(self):
        """Every receipt that is waiting reaches its customer."""
        for key, state in self.client.open_items():
            if state == "SENT_TO_PRINTER":
                self.client.answer_print(key, complete=False)
            if state in ("SENT_TO_PRINTER", "PENDING", "FAILED"):
                self.client.print_receipt(key, lambda text: None)
                self.client.answer_print(key, complete=True)

    def step(self, key):
        """The next allowed step for one operation, as an operator would press it."""
        state = self.client.state(key)
        if state in (None, "PLANNED"):
            return self.issue(key)
        if state == "INTENT_SAVED":
            return self.run("send", key)
        if state in ("SENDING", "CHECK_REJECT", "UNKNOWN"):
            return self.run("recover", key)
        if state in ("REJECTED", "NOT_SIGNED", "CANCELLED"):
            return self.run("new_attempt", key, self.docs[key])
        return state

    def drain(self):
        """Everything works again: every operation must reach SIGNED."""
        for _ in range(12):
            self.heal()
            self.manager()
            self.deliver()
            todo = [k for k in self.docs if self.client.state(k) != "SIGNED"]
            if not todo and not self.client.open_items():
                return
            for key in todo:
                self.step(key)
        raise AssertionError(f"not finished: {self.client.open_items()}")


def asked(rig, key):
    """What must have reached the PFR for this operation, built from the test's own document."""
    doc = dict(rig.docs[key], invoiceNumber="000/0.0-MOCK")
    reference = doc.get("referentDocumentNumber", "")
    if reference.startswith("@"):
        source = loads(rig.store.one("SELECT raw FROM receipt WHERE op=?", reference[1:])["raw"])
        doc.update(referentDocumentNumber=source["invoiceNumber"], referentDocumentDT=source["sdcDateTime"])
    return loads(dumps(doc))


def problems(rig, strict=True):
    """Compare the card's own list with the ERP. Empty = nothing lost and nothing silent.

    strict: also no second signature at all. Otherwise a second one must be reported by number.
    """
    found, client = [], rig.client
    log = {r["n"]: r for r in rig.store.all("SELECT * FROM number_log WHERE uid=?", UID)}
    shown = {k for k, _ in client.open_items()}
    for record in rig.mock.ledger:
        if record["key"] in rig.docs and record["body"] != asked(rig, record["key"]):
            found.append(("signed with other content than ordered", record["n"], record["key"]))
        if record["uid"] != UID:
            found.append(("signed by an unexpected element", record["key"]))
            continue
        row = log.get(record["n"])
        if row is None:
            state = client.state(record["key"])
            if state in (None, "SIGNED", "REJECTED", "NOT_SIGNED", "INTENT_SAVED", "PLANNED", "CANCELLED"):
                found.append(("silent receipt", record["n"], record["key"], state))
        elif row["kind"] == "SIGNED" and row["op"] != record["key"]:
            found.append(("receipt stored for another operation", record["n"], record["key"], row["op"]))
        elif row["kind"] == "NOT_RECOVERED" and (strict or row["op"] not in shown) and row["op"] != record["key"]:
            found.append(("number assumed for another operation", record["n"], record["key"]))
    for key in rig.docs:
        signed, state = rig.mock.signed_for(key), client.state(key)
        if strict and len(signed) > 1:
            found.append(("signed more than once", key, len(signed)))
        if state == "SIGNED":
            stored = rig.store.one("SELECT raw FROM receipt WHERE op=?", key)
            if stored is None or bytes(stored["raw"]) not in [r["raw"] for r in signed]:
                found.append(("SIGNED without the real receipt", key))
        elif state is not None and state != "CANCELLED" and key not in shown:
            found.append(("open operation is not shown", key, state))
    for row in rig.store.all("SELECT op, count(*) c FROM attempt WHERE state IN ('SIGNED','SIGNED_NOT_RECOVERED') GROUP BY op"):
        if row["c"] > 1:
            found.append(("two signed attempts", row["op"]))
    return found
