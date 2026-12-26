"""Throwaway model of a shop that keeps working without the centre. Not production code.

Rules under test (docs/architecture/STORE-OFFLINE.md):
  - the shop writes every event to its own journal first, numbered without gaps inside a series;
  - the centre says how far it got, the shop sends what follows, so a restored centre is refilled;
  - an event may leave the shop only when every copy that may still be restored contains it;
  - each right (an advance chain, the refund of a receipt) has one holder at a time, and a right with an
    open fiscal attempt cannot be used again or passed on;
  - a store started from a copy opens a new series, and its old rights stay frozen until the centre has
    everything and every receipt number of the card is accounted for.
"""
import hashlib
import json
import sqlite3
import uuid
from decimal import Decimal


class Refused(Exception):
    """The operation is not allowed now; nothing was written."""


class LinkDown(Exception):
    pass


def digest(shop, series, seq, event, body):
    return hashlib.sha256(json.dumps([shop, series, seq, event, body]).encode()).hexdigest()


def connect(path):
    con = sqlite3.connect(path, isolation_level=None, timeout=5)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=OFF")  # crashes are simulated; the real store needs FULL
    return con


class transaction:
    def __init__(self, db):
        self.db = db

    def __enter__(self):
        self.db.execute("BEGIN IMMEDIATE")

    def __exit__(self, kind, *_):
        self.db.execute("ROLLBACK" if kind else "COMMIT")


class Shop:
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS journal(series INT, seq INT, event_id TEXT UNIQUE, body TEXT, hash TEXT, PRIMARY KEY(series, seq));
    CREATE TABLE IF NOT EXISTS held(right_id TEXT PRIMARY KEY, version INT, balance TEXT, frozen INT DEFAULT 0, open TEXT);
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v INT);
    INSERT OR IGNORE INTO meta VALUES('series', 1), ('seq', 0), ('blocked', 0), ('receipts', 0);
    """

    def __init__(self, name, path):
        self.name, self.path = name, path
        self.db = connect(path)
        self.db.executescript(self.SCHEMA)

    def meta(self, key):
        return self.db.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()[0]

    def _set(self, key, value):
        self.db.execute("UPDATE meta SET v=? WHERE k=?", (value, key))

    # --- work in the shop; every public method is one local transaction ---

    def _append(self, body, event=None, receipt=True):
        if self.meta("blocked"):
            raise Refused("this store is an old copy; a person must take over first")
        series, seq, event = self.meta("series"), self.meta("seq") + 1, event or str(uuid.uuid4())
        text = json.dumps(body, sort_keys=True)
        self._set("seq", seq)
        if receipt:
            self._set("receipts", self.meta("receipts") + 1)
        self.db.execute("INSERT INTO journal VALUES(?,?,?,?,?)", (series, seq, event, text, digest(self.name, series, seq, event, text)))
        return event

    def _right(self, right_id):
        row = self.db.execute("SELECT version, balance, frozen, open FROM held WHERE right_id=?", (right_id,)).fetchone()
        if row is None:
            raise Refused("right is held elsewhere")
        if row[2]:
            raise Refused("right is frozen until the takeover is finished")
        if row[3]:
            raise Refused("right has an open fiscal attempt")
        return row[0], Decimal(row[1])

    def new_right(self, kind, amount):
        """A sale (its refund right) or an advance (its closing right). Works offline."""
        right_id = str(uuid.uuid4())
        with transaction(self.db):
            self.db.execute("INSERT INTO held(right_id, version, balance) VALUES(?,1,?)", (right_id, str(amount)))
            return right_id, self._append({"kind": kind, "right": right_id, "version": 1, "amount": str(amount)})

    def start_use(self, right_id, amount):
        """Before the request goes to the fiscal device: reserve the right."""
        with transaction(self.db):
            _, balance = self._right(right_id)
            if amount > balance:
                raise Refused("more than the open balance")
            self.db.execute("UPDATE held SET open=? WHERE right_id=?", (str(amount), right_id))

    def finish_use(self, right_id, signed):
        """After the device answered, or after recovery has settled an unknown outcome."""
        with transaction(self.db):
            version, balance, amount = self.db.execute("SELECT version, balance, open FROM held WHERE right_id=?", (right_id,)).fetchone()
            left = Decimal(balance) - Decimal(amount) if signed else Decimal(balance)
            self.db.execute("UPDATE held SET open=NULL, balance=? WHERE right_id=?", (str(left), right_id))
            if signed:
                return self._append({"kind": "use", "right": right_id, "version": version, "amount": amount})

    def use_right(self, right_id, amount):
        self.start_use(right_id, amount)
        return self.finish_use(right_id, signed=True)

    def release(self, right_id, to):
        with transaction(self.db):
            version, balance = self._right(right_id)
            self.db.execute("DELETE FROM held WHERE right_id=?", (right_id,))
            self._append({"kind": "release", "right": right_id, "version": version, "to": to, "balance": str(balance)}, receipt=False)

    # --- failure of the node ---

    def start_check(self, card_number):
        """The last number on the fiscal card is higher than this store knows: the store is an old copy."""
        if card_number > self.meta("receipts"):
            self._set("blocked", 1)

    def take_over(self, series):
        """A person confirmed that the former node is off. `series` was never used before by this shop."""
        with transaction(self.db):
            self.db.execute("UPDATE held SET frozen=1")
            self._set("series", series)
            self._set("seq", 0)
            self._set("blocked", 0)

    def enter_missing(self, event, body):
        """A receipt found on the card or at the Tax Administration, but in no store."""
        with transaction(self.db):
            return self._append({**body, "recovered": True}, event)

    def unfreeze(self, centre):
        """Only after a complete sync and with every receipt number explained: the centre's list counts."""
        with transaction(self.db):
            self.db.execute("DELETE FROM held WHERE open IS NULL")
            self.db.execute("UPDATE held SET frozen=0")
            for right_id, version, balance in centre.rights_of(self.name):
                self.db.execute("INSERT OR IGNORE INTO held(right_id, version, balance) VALUES(?,?,?)", (right_id, version, balance))

    # --- contact with the centre ---

    def sync(self, centre, fail=None):
        """One contact. `fail` cuts the link: before_apply, after_apply (the reply is lost)."""
        series = self.meta("series")
        theirs = centre.known(self.name)
        for (number,) in self.db.execute("SELECT DISTINCT series FROM journal ORDER BY series").fetchall():
            mine = dict(self.db.execute("SELECT seq, hash FROM journal WHERE series=?", (number,)))
            known = theirs.get(number, {})
            differs = sorted(seq for seq in mine if seq in known and known[seq] != mine[seq])
            if number == series:
                continue
            if differs:
                self._move_to_new_series(number, differs[0])
        mine = dict(self.db.execute("SELECT seq, hash FROM journal WHERE series=?", (series,)))
        known = theirs.get(series, {})
        if max(known, default=0) > self.meta("seq") or any(known[seq] != mine[seq] for seq in mine if seq in known):
            self._set("blocked", 1)
            centre.alert(self.name, "store differs from the centre")
            raise Refused("store differs from the centre")
        rows = [r for r in self.db.execute("SELECT series, seq, event_id, body, hash FROM journal ORDER BY series, seq")
                if r[1] > max(theirs.get(r[0], {}), default=0)]
        if fail == "before_apply":
            raise LinkDown
        complete = centre.receive(self.name, rows)
        if fail == "after_apply":
            raise LinkDown
        for right_id, version, balance in centre.rights_of(self.name):
            # After the centre was restored it may offer a right that was already used or passed on here.
            seen = self.db.execute("SELECT 1 FROM journal WHERE json_extract(body,'$.right')=? AND "
                                   "json_extract(body,'$.version')>=?", (right_id, version)).fetchone()
            if version > 1 and not seen:
                self.db.execute("INSERT OR IGNORE INTO held(right_id, version, balance) VALUES(?,?,?)", (right_id, version, balance))
        # A node started from an old copy lacks events that only the centre has. It fetches them, because the
        # centre itself may be restored to an older copy before they are safe.
        for row in centre.events_of(self.name):
            self.db.execute("INSERT OR IGNORE INTO journal VALUES(?,?,?,?,?)", row)
        for number, seq in centre.safe_for(self.name):
            self.db.execute("DELETE FROM journal WHERE series=? AND seq<=?", (number, seq))
        return complete

    def _move_to_new_series(self, number, first):
        """Work done on an old copy before anybody noticed: it happened, so it is sent under the new series."""
        with transaction(self.db):
            rows = self.db.execute("SELECT event_id, body FROM journal WHERE series=? AND seq>=? ORDER BY seq", (number, first)).fetchall()
            self.db.execute("DELETE FROM journal WHERE series=? AND seq>=?", (number, first))
            for event, text in rows:
                self._append({**json.loads(text), "recovered": True}, event, receipt=False)


class Centre:
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS inbox(shop TEXT, series INT, seq INT, event_id TEXT UNIQUE, body TEXT, hash TEXT,
                                     PRIMARY KEY(shop, series, seq));
    CREATE TABLE IF NOT EXISTS rights(right_id TEXT PRIMARY KEY, holder TEXT, version INT, balance TEXT);
    CREATE TABLE IF NOT EXISTS safe(shop TEXT, series INT, seq INT, PRIMARY KEY(shop, series));
    CREATE TABLE IF NOT EXISTS alerts(shop TEXT, text TEXT);
    """

    def __init__(self, path):
        self.path = path
        self.db = connect(path)
        self.db.executescript(self.SCHEMA)

    def alert(self, shop, text):
        self.db.execute("INSERT INTO alerts VALUES(?,?)", (shop, text))

    def alerts(self, part=""):
        return [t for (t,) in self.db.execute("SELECT text FROM alerts") if part in t]

    def known(self, shop):
        result = {}
        for series, seq, mark in self.db.execute("SELECT series, seq, hash FROM inbox WHERE shop=?", (shop,)):
            result.setdefault(series, {})[seq] = mark
        return result

    def receive(self, shop, rows):
        """Apply in order. Stops at the first event that cannot be applied; the rest waits in the shop."""
        for series, seq, event, text, mark in rows:
            last = self.db.execute("SELECT max(seq) FROM inbox WHERE shop=? AND series=?", (shop, series)).fetchone()[0] or 0
            problem = None
            if seq != last + 1:
                problem = "gap"
            elif mark != digest(shop, series, seq, event, text):
                problem = "damaged event"
            else:
                self.db.execute("BEGIN IMMEDIATE")
                if self._apply(shop, json.loads(text)):
                    self.db.execute("INSERT INTO inbox VALUES(?,?,?,?,?,?)", (shop, series, seq, event, text, mark))
                    self.db.execute("COMMIT")
                else:
                    self.db.execute("ROLLBACK")
                    problem = "waiting for a right"
            if problem:
                self.alert(shop, f"{problem} at {series}/{seq}")
                return False
        return True

    def _apply(self, shop, body):
        right = body["right"]
        row = self.db.execute("SELECT holder, version, balance FROM rights WHERE right_id=?", (right,)).fetchone()
        if body["kind"] in ("sale", "advance"):
            self.db.execute("INSERT INTO rights VALUES(?,?,1,?)", (right, shop, body["amount"]))
            return True
        if row is None:
            return False
        holder, version, balance = row
        recovered = body.get("recovered")
        if not recovered and (holder != shop or version != body["version"]):
            return False
        if body["kind"] == "use":
            left = Decimal(balance) - Decimal(body["amount"])
            if left < 0:  # it has happened, so it is stored, but a person must see it
                self.alert(shop, f"overused right {right}")
            self.db.execute("UPDATE rights SET balance=? WHERE right_id=?", (str(left), right))
        elif holder == shop and version == body["version"]:
            self.db.execute("UPDATE rights SET holder=?, version=version+1 WHERE right_id=?", (body["to"], right))
        return True

    def events_of(self, shop):
        return self.db.execute("SELECT series, seq, event_id, body, hash FROM inbox WHERE shop=?", (shop,)).fetchall()

    def rights_of(self, shop):
        return self.db.execute("SELECT right_id, version, balance FROM rights WHERE holder=?", (shop,)).fetchall()

    def safe_for(self, shop):
        return self.db.execute("SELECT series, seq FROM safe WHERE shop=?", (shop,)).fetchall()

    def copy_to(self, path):
        target = sqlite3.connect(path)
        self.db.backup(target)
        target.close()

    def mark_safe(self, oldest_copy):
        """What the OLDEST copy that may still be restored contains; not the newest one."""
        old = sqlite3.connect(oldest_copy)
        for shop, series, seq in old.execute("SELECT shop, series, max(seq) FROM inbox GROUP BY shop, series"):
            self.db.execute("INSERT OR REPLACE INTO safe VALUES(?,?,?)", (shop, series, seq))
        old.close()
