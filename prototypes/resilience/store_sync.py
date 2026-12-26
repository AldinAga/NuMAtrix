"""Throwaway model of a shop that keeps working without the centre. Not production code.

Rules under test (docs/architecture/STORE-OFFLINE.md):
  - the shop writes every event to its own journal first, numbered without gaps;
  - the centre says how far it got, the shop sends what follows, so a restored centre is refilled;
  - an event may leave the shop only when it is in a checked copy outside the central server;
  - each right (an advance chain, the refund of a receipt) has one holder at a time.
The switches exist to show what goes wrong without a rule.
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


def digest(shop, epoch, seq, body):
    return hashlib.sha256(f"{shop}|{epoch}|{seq}|{body}".encode()).hexdigest()


def connect(path):
    con = sqlite3.connect(path, isolation_level=None)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=OFF")  # crashes are simulated; the real store needs FULL
    return con


class Shop:
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS journal(epoch INT, seq INT, event_id TEXT UNIQUE, body TEXT, hash TEXT, PRIMARY KEY(epoch, seq));
    CREATE TABLE IF NOT EXISTS held(right_id TEXT PRIMARY KEY, version INT, balance TEXT);
    CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v INT);
    INSERT OR IGNORE INTO meta VALUES('epoch', 1), ('seq', 0), ('number', 0), ('blocked', 0);
    """

    def __init__(self, name, path, purge_on_ack=False, ignore_rights=False):
        self.name, self.path = name, path
        self.purge_on_ack, self.ignore_rights = purge_on_ack, ignore_rights
        self.db = connect(path)
        self.db.executescript(self.SCHEMA)

    def meta(self, key):
        return self.db.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()[0]

    def _write(self, body, right=None):
        """One local transaction: check the right, take the next number, append to the journal."""
        if self.meta("blocked"):
            raise Refused("store copy is older than what the centre knows")
        self.db.execute("BEGIN IMMEDIATE")
        try:
            if right:
                right(self.db)
            epoch, seq = self.meta("epoch"), self.meta("seq") + 1
            self.db.execute("UPDATE meta SET v=? WHERE k='seq'", (seq,))
            if body["kind"] != "release":
                number = self.meta("number") + 1
                self.db.execute("UPDATE meta SET v=? WHERE k='number'", (number,))
                body["number"] = f"{self.name}-{epoch}-{number}"
            text = json.dumps(body, sort_keys=True)
            event = str(uuid.uuid4())
            self.db.execute("INSERT INTO journal VALUES(?,?,?,?,?)",
                            (epoch, seq, event, text, digest(self.name, epoch, seq, text)))
            self.db.execute("COMMIT")
            return event, body
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def _balance(self, right_id):
        row = self.db.execute("SELECT version, balance FROM held WHERE right_id=?", (right_id,)).fetchone()
        return (row[0], Decimal(row[1])) if row else (None, Decimal(0))

    def new_right(self, kind, amount):
        """A sale (its refund right) or an advance (its closing right). Works offline."""
        right_id = str(uuid.uuid4())

        def grant(db):
            db.execute("INSERT INTO held VALUES(?,1,?)", (right_id, str(amount)))
        event, _ = self._write({"kind": kind, "right": right_id, "version": 1, "amount": str(amount)}, grant)
        return right_id, event

    def use_right(self, right_id, amount, known_balance=None):
        """Refund a part of a receipt, or use an advance. Refused unless this shop holds the right."""
        version, balance = self._balance(right_id)
        if self.ignore_rights and version is None:
            version, balance = 1, known_balance
        if version is None:
            raise Refused("right is held elsewhere")
        if amount > balance:
            raise Refused("more than the open balance")

        def spend(db):
            db.execute("UPDATE held SET balance=? WHERE right_id=?", (str(balance - amount), right_id))
        return self._write({"kind": "use", "right": right_id, "version": version, "amount": str(amount)}, spend)[0]

    def release(self, right_id, to):
        version, balance = self._balance(right_id)
        if version is None:
            raise Refused("right is held elsewhere")

        def drop(db):
            db.execute("DELETE FROM held WHERE right_id=?", (right_id,))
        self._write({"kind": "release", "right": right_id, "version": version, "to": to, "balance": str(balance)}, drop)

    def sync(self, centre, fail=None):
        """One contact. `fail` cuts the link: before_apply, after_apply (the reply is lost)."""
        known_epoch, known_seq, known_hash = centre.position(self.name)
        epoch, seq = self.meta("epoch"), self.meta("seq")
        mine = self.db.execute("SELECT hash FROM journal WHERE epoch=? AND seq=?", (known_epoch, known_seq)).fetchone()
        ahead = (known_epoch, known_seq) > (epoch, seq)
        differs = mine is not None and known_hash is not None and mine[0] != known_hash
        if ahead or differs:
            self.db.execute("UPDATE meta SET v=1 WHERE k='blocked'")
            centre.alert(self.name, "store copy differs from the centre")
            raise Refused("store copy differs from the centre")
        rows = self.db.execute("SELECT epoch, seq, event_id, body, hash FROM journal WHERE (epoch, seq) > (?,?) "
                               "ORDER BY epoch, seq", (known_epoch, known_seq)).fetchall()
        if fail == "before_apply":
            raise LinkDown
        safe = centre.receive(self.name, rows)
        if fail == "after_apply":
            raise LinkDown
        for right_id, version, balance in centre.grants_for(self.name):
            # A right already used or passed on here must not be revived by a repeated grant.
            seen = self.db.execute("SELECT 1 FROM journal WHERE json_extract(body,'$.right')=? AND "
                                   "json_extract(body,'$.version')>=?", (right_id, version)).fetchone()
            if not seen:
                self.db.execute("INSERT OR IGNORE INTO held VALUES(?,?,?)", (right_id, version, balance))
        limit = centre.position(self.name)[:2] if self.purge_on_ack else safe
        self.db.execute("DELETE FROM journal WHERE (epoch, seq) <= (?,?)", limit)

    def adopt_new_epoch(self, centre):
        """A person confirmed that this store was restored: continue under a new epoch, never reuse numbers."""
        epoch = max(centre.position(self.name)[0], self.meta("epoch")) + 1
        self.db.execute("DELETE FROM held")
        self.db.execute("UPDATE meta SET v=? WHERE k='epoch'", (epoch,))
        self.db.execute("UPDATE meta SET v=0 WHERE k IN ('seq', 'number', 'blocked')")


class Centre:
    SCHEMA = """
    CREATE TABLE IF NOT EXISTS inbox(shop TEXT, epoch INT, seq INT, event_id TEXT UNIQUE, body TEXT, hash TEXT,
                                     PRIMARY KEY(shop, epoch, seq));
    CREATE TABLE IF NOT EXISTS rights(right_id TEXT PRIMARY KEY, holder TEXT, version INT, balance TEXT);
    CREATE TABLE IF NOT EXISTS safe(shop TEXT PRIMARY KEY, epoch INT, seq INT);
    CREATE TABLE IF NOT EXISTS alerts(shop TEXT, text TEXT);
    """

    def __init__(self, path, ignore_rights=False):
        self.path, self.ignore_rights = path, ignore_rights
        self.db = connect(path)
        self.db.executescript(self.SCHEMA)

    def alert(self, shop, text):
        self.db.execute("INSERT INTO alerts VALUES(?,?)", (shop, text))

    def position(self, shop):
        row = self.db.execute("SELECT epoch, seq, hash FROM inbox WHERE shop=? ORDER BY epoch DESC, seq DESC LIMIT 1",
                              (shop,)).fetchone()
        return row or (0, 0, None)

    def receive(self, shop, rows):
        for epoch, seq, event, text, mark in rows:
            last_epoch, last_seq, _ = self.position(shop)
            if not ((epoch == last_epoch and seq == last_seq + 1) or (epoch > last_epoch and seq == 1)):
                self.alert(shop, f"gap before {epoch}/{seq}")
                break
            if mark != digest(shop, epoch, seq, text):
                self.alert(shop, f"damaged event {epoch}/{seq}")
                break
            self.db.execute("BEGIN IMMEDIATE")
            if not self._apply(shop, json.loads(text)):
                self.db.execute("ROLLBACK")
                self.alert(shop, f"waiting at {epoch}/{seq}: right not yet passed on here")
                break
            self.db.execute("INSERT INTO inbox VALUES(?,?,?,?,?,?)", (shop, epoch, seq, event, text, mark))
            self.db.execute("COMMIT")
        return self.db.execute("SELECT epoch, seq FROM safe WHERE shop=?", (shop,)).fetchone() or (0, 0)

    def _apply(self, shop, body):
        right = body["right"]
        row = self.db.execute("SELECT holder, version, balance FROM rights WHERE right_id=?", (right,)).fetchone()
        if body["kind"] in ("sale", "advance"):
            self.db.execute("INSERT INTO rights VALUES(?,?,1,?)", (right, shop, body["amount"]))
            return True
        if row is None:
            return False
        holder, version, balance = row
        if not self.ignore_rights and (holder != shop or version != body["version"]):
            return False
        if body["kind"] == "use":
            self.db.execute("UPDATE rights SET balance=? WHERE right_id=?",
                            (str(Decimal(balance) - Decimal(body["amount"])), right))
        else:
            self.db.execute("UPDATE rights SET holder=?, version=version+1 WHERE right_id=?", (body["to"], right))
        return True

    def grants_for(self, shop):
        return self.db.execute("SELECT right_id, version, balance FROM rights WHERE holder=? AND version>1", (shop,)).fetchall()

    def backup(self, path):
        """A checked copy elsewhere. Only now may the shops drop what it contains."""
        target = sqlite3.connect(path)
        self.db.backup(target)
        target.close()
        for (shop,) in self.db.execute("SELECT DISTINCT shop FROM inbox").fetchall():
            self.db.execute("INSERT OR REPLACE INTO safe VALUES(?,?,?)", (shop, *self.position(shop)[:2]))


class Outbox:
    """Sending to an outside service such as SEF, seen from a centre that is restored to an earlier moment."""

    def __init__(self, recovery_mode):
        self.recovery_mode = recovery_mode
        self.items, self.outside, self.for_person = {}, [], []

    def send_all(self):
        for key, state in self.items.items():
            if state == "waiting":
                self.outside.append(key)
                self.items[key] = "sent"

    def restore(self, old_items, search_finds):
        self.items = dict(old_items)
        if not self.recovery_mode:
            return
        for key, state in self.items.items():
            if state == "waiting":  # it may have left after the copy was made
                if search_finds(key):
                    self.items[key] = "sent"
                else:
                    self.items[key] = "person"  # an empty search proves nothing
                    self.for_person.append(key)
