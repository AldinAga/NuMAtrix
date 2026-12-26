"""Reference client for docs/integrations/web-shop/SPEC.md. Throwaway: it proves the protocol, it is not an adapter.

The ERP side is a small SQLite store with invented items. Nothing here talks to anything but 127.0.0.1.
"""
import base64
import hashlib
import hmac
import http.client
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from urllib.parse import urlencode, urlsplit

API = "/wp-json/wc/v3/"
HOLDS = ("on-hold", "processing", "completed")            # the shop has taken the goods from its stock
WAITS = ("pending", "checkout-draft")                     # the shop holds them itself; we must not count them
ENDS = ("cancelled", "refunded", "failed", "trash")

SETTINGS = {                                              # neutral product defaults; a company overrides them
    "currency": "RSD",
    "orders_from": None,                                  # None: orders are not connected
    "stock_mode": "status",                               # or "quantity", which needs connected orders
    "safety_stock": 0,
    "create_products": False,
    "shop_adds_vat": False,                               # whether the shop reports VAT in the order
    "shipping_item": None,                                # service item for delivery; None: a person decides
    "overlap_seconds": 300,
    "page_size": 100,
    "max_price_change_percent": 50,
    "max_zeroed_items": 20,
    "status_map": {"SHIPPED": "completed", "CANCELLED": "cancelled"},
}

SCHEMA = """
CREATE TABLE items(sku TEXT PRIMARY KEY COLLATE NOCASE, name TEXT, web INTEGER DEFAULT 1, regular TEXT, sale TEXT,
  sale_from TEXT, sale_to TEXT, vat TEXT DEFAULT '20', on_hand INTEGER DEFAULT 0, held_elsewhere INTEGER DEFAULT 0,
  version INTEGER DEFAULT 1, dirty INTEGER DEFAULT 1, refused_version INTEGER, approved_price TEXT, held_price TEXT);
CREATE TABLE links(sku TEXT PRIMARY KEY COLLATE NOCASE, remote_id INTEGER UNIQUE);
CREATE TABLE prices(sku TEXT COLLATE NOCASE, price TEXT, since TEXT);
CREATE TABLE orders(id INTEGER PRIMARY KEY, remote_id INTEGER, order_key TEXT, erp_no INTEGER UNIQUE,
  status TEXT, modified TEXT, content TEXT, total TEXT, paid TEXT, state TEXT, decision TEXT,
  taken_content TEXT, settled_content TEXT, attention INTEGER DEFAULT 0, UNIQUE(remote_id, order_key));
CREATE TABLE reserved(order_id INTEGER, sku TEXT COLLATE NOCASE, quantity INTEGER);
CREATE TABLE events(order_id INTEGER, kind TEXT, detail TEXT, UNIQUE(order_id, kind, detail));
CREATE TABLE status_out(order_id INTEGER PRIMARY KEY, target TEXT, state TEXT DEFAULT 'OPEN');
CREATE TABLE alerts(text TEXT, about TEXT, UNIQUE(text, about));
CREATE TABLE cursor(id INTEGER PRIMARY KEY CHECK(id = 1), modified TEXT);
"""


class Unclear(Exception):
    """No usable answer. The shop may or may not have done it."""


class Refused(Exception):
    def __init__(self, status, code):
        super().__init__(f"{status} {code}")
        self.status, self.code = status, code


def shift(text, seconds):
    return (datetime.fromisoformat(text) + timedelta(seconds=seconds)).isoformat()


def number(value):
    """A shop or ERP amount. Empty means zero; anything unreadable is a ValueError."""
    try:
        return Decimal(str(value or 0))
    except InvalidOperation as error:
        raise ValueError(f"{value!r} is not an amount") from error


def money(value):
    """Two decimals, half away from zero, the one named rounding of this prototype (ADR-0010)."""
    return number(value).quantize(Decimal("0.01"), ROUND_HALF_UP)


def differs(product, wanted):
    """Amounts are compared as numbers: 80, 80.0 and 80.00 are the same price."""
    for key, value in wanted.items():
        has = product.get(key)
        if key.endswith("_price"):
            has, value = number(has), number(value)
        if (has or None) != (value or None):
            return True
    return False


class SyncClient:
    def __init__(self, path, url, key, secret, clock, hook=lambda point: None, **settings):
        parts = urlsplit(url)
        if parts.scheme != "http" or parts.hostname != "127.0.0.1" or parts.username:
            raise ValueError("this prototype talks to 127.0.0.1 only")
        self.host, self.port = parts.hostname, parts.port
        self.auth = "Basic " + base64.b64encode(f"{key}:{secret}".encode()).decode()
        self.clock, self.hook = clock, hook
        self.set = {**SETTINGS, **settings}
        if self.set["stock_mode"] == "quantity" and not self.set["orders_from"]:
            raise ValueError("quantities without orders would undo what the shop has sold")
        self.paused_until = 0
        self.zeroing_approved = False                      # set by a person, for one run
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        if not self.rows("SELECT 1 FROM sqlite_master"):
            self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        with self.db:
            yield

    def rows(self, sql, *values):
        return self.db.execute(sql, values).fetchall()

    def one(self, sql, *values):
        return self.db.execute(sql, values).fetchone()

    def alert(self, text, about=""):
        """The same text about the same version is said once; a new event is said again."""
        self.db.execute("INSERT OR IGNORE INTO alerts VALUES(?, ?)", (text, str(about)))

    def alerts(self):
        return [r["text"] for r in self.rows("SELECT text FROM alerts")]

    # --- the ERP itself ---------------------------------------------------------------------------------------

    def put_item(self, sku, **values):
        with self.transaction():
            self.db.execute("INSERT OR IGNORE INTO items(sku, name) VALUES(?, ?)", (sku, sku))
            for name, value in values.items():
                if name not in ("name", "web", "regular", "sale", "sale_from", "sale_to", "vat", "on_hand",
                                "held_elsewhere"):
                    raise KeyError(name)
                self.db.execute(f"UPDATE items SET {name}=? WHERE sku=?", (value, sku))
            self.touch(sku)

    def touch(self, sku):
        self.db.execute("UPDATE items SET dirty=1, version=version+1 WHERE sku=?", (sku,))

    def approve_price(self, sku):
        """A person looked at an unusual price and confirmed exactly that price."""
        with self.transaction():
            self.db.execute("UPDATE items SET approved_price=held_price WHERE sku=?", (sku,))
            self.touch(sku)

    def free(self, sku):
        """On hand minus every reservation: those of the stores and those of web orders, each once."""
        item = self.one("SELECT on_hand, held_elsewhere FROM items WHERE sku=?", sku)
        web = self.one("SELECT COALESCE(SUM(quantity), 0) q FROM reserved WHERE sku=?", sku)["q"]
        return item["on_hand"] - item["held_elsewhere"] - web

    def ship(self, order_id):
        self._decide(order_id, "SHIPPED")

    def cancel(self, order_id):
        self._decide(order_id, "CANCELLED")

    def _decide(self, order_id, decision):
        self.check_shortage()
        with self.transaction():
            order = self.one("SELECT * FROM orders WHERE id=?", order_id)
            allowed = ("NEW",) if decision == "SHIPPED" else ("NEW", "MANUAL")
            if order["state"] not in allowed:
                raise ValueError(f"order {order_id} is {order['state']}")
            for line in self.rows("SELECT * FROM reserved WHERE order_id=?", order_id):
                if decision == "SHIPPED":
                    self.db.execute("UPDATE items SET on_hand=on_hand-? WHERE sku=?", (line["quantity"], line["sku"]))
                self.touch(line["sku"])
            self.db.execute("DELETE FROM reserved WHERE order_id=?", (order_id,))
            self.db.execute("UPDATE orders SET state=?, decision=? WHERE id=?", (decision, decision, order_id))
            self.db.execute("INSERT INTO status_out(order_id, target) VALUES(?, ?)",
                            (order_id, self.set["status_map"][decision]))
            if decision == "CANCELLED" and order["paid"]:
                self.alert(f"order {order['remote_id']}: we cancelled a paid order; return the money", order["paid"])

    def settle_order(self, order_id, lines):
        """A person has solved it and says what is really delivered: {code: quantity}."""
        with self.transaction():
            order = self.one("SELECT * FROM orders WHERE id=? AND state='MANUAL'", order_id)
            self.db.execute("DELETE FROM reserved WHERE order_id=?", (order_id,))
            for sku, quantity in lines.items():
                self.db.execute("INSERT INTO reserved VALUES(?, ?, ?)", (order_id, sku, quantity))
            self.db.execute("UPDATE orders SET state='NEW', attention=0, settled_content=content WHERE id=?",
                            (order["id"],))
            for sku in {line[0] for line in json.loads(order["content"])[3]} | set(lines):
                self.touch(sku)

    def check_shortage(self):
        """Also a sale in a store can take goods that a web order was counting on."""
        with self.transaction():
            for row in self.rows("SELECT DISTINCT r.sku FROM reserved r JOIN items i ON i.sku=r.sku"):
                if self.free(row["sku"]) >= 0:
                    continue
                for order in self.rows("SELECT DISTINCT o.* FROM orders o JOIN reserved r ON r.order_id=o.id "
                                       "WHERE r.sku=? AND o.state='NEW'", row["sku"]):
                    self.alert(f"order {order['remote_id']}: not enough {row['sku']}", order["modified"])
                    self.db.execute("UPDATE orders SET state='MANUAL', attention=1 WHERE id=?", (order["id"],))

    # --- transport --------------------------------------------------------------------------------------------

    def call(self, method, path, body=None, **query):
        if self.clock.now < self.paused_until:
            raise Unclear("paused")
        self.hook("before_send")
        link = http.client.HTTPConnection(self.host, self.port, timeout=5)
        try:
            link.request(method, API + path + ("?" + urlencode(query) if query else ""),
                         json.dumps(body) if body is not None else None,
                         {"Authorization": self.auth, "Content-Type": "application/json"})
            self.hook("sent")
            answer = link.getresponse()
            raw = answer.read()
        except (OSError, http.client.HTTPException) as error:
            raise Unclear(type(error).__name__) from error
        finally:
            link.close()
        self.hook("received")
        if answer.status in (429, 503):
            wait = answer.headers.get("Retry-After") or ""
            self.paused_until = self.clock.now + (int(wait) if wait.isdigit() else 60)
        if answer.status == 429 or answer.status >= 500:
            raise Unclear(f"HTTP {answer.status}")
        try:
            data = json.loads(raw)
        except ValueError as error:
            raise Unclear("not JSON") from error
        if answer.status >= 300:
            if answer.status in (401, 403):
                self.alert("the shop refuses our key")
            raise Refused(answer.status, data.get("code", "") if isinstance(data, dict) else "")
        return data

    def run_once(self):
        """Orders first: stock must not be published before the orders that already took some of it."""
        for step in (self.pull_orders, self.check_shortage, self.push_statuses, self.push_items):
            try:
                step()
            except Unclear:
                return False
            except Exception as error:                     # never stop in silence
                self.alert(f"{step.__name__}: {type(error).__name__} {error}")
                return False
        return True

    # --- orders, shop to ERP ----------------------------------------------------------------------------------

    def pull_orders(self):
        """Walk by change time. Page numbers are used only inside one second, because a changed order moves to
        the end of the list and pulls an unread one onto a page that we have already read."""
        if not self.set["orders_from"]:
            return
        row = self.one("SELECT modified FROM cursor")
        since = shift(row["modified"], -self.set["overlap_seconds"]) if row else self.set["orders_from"]
        page = 1
        while True:
            batch = self.call("GET", "orders", modified_after=since, dates_are_gmt="true", orderby="modified",
                              order="asc", per_page=self.set["page_size"], page=page, dp=6)
            for order in batch:
                self.apply(order)
            if batch:
                last = batch[-1]["date_modified_gmt"]
                self.db.execute("INSERT INTO cursor VALUES(1, ?) ON CONFLICT(id) DO UPDATE SET "
                                "modified=MAX(modified, excluded.modified)", (last,))
            if len(batch) < self.set["page_size"]:
                return
            following = shift(last, -1)                    # read the last second again: it may hold more orders
            since, page = (following, 1) if following > since else (since, page + 1)

    def hint(self, body, signature, secret):
        """A webhook. It only says where to look; its content is never used and the cursor does not move."""
        wanted = base64.b64encode(hmac.new(secret.encode(), body, hashlib.sha256).digest()).decode()
        if not hmac.compare_digest(wanted, signature):
            return False
        try:
            self.apply(self.call("GET", f"orders/{int(json.loads(body)['id'])}", dp=6))
        except (Unclear, Refused, ValueError, KeyError, TypeError):
            pass                                           # the next pull brings it
        return True

    @staticmethod
    def content(order):
        """What we compare and keep. No customer data."""
        def lines(name):
            return [[str(money(l["total"])), str(money(l.get("total_tax")))] for l in order.get(name, [])]
        return json.dumps([order["currency"], str(money(order["total"])), str(money(order.get("shipping_total"))),
                           [[l["sku"], l["quantity"], str(money(l["total"])), str(money(l["total_tax"]))]
                            for l in order["line_items"]],
                           lines("fee_lines"), [[r["id"], str(money(r["total"]))] for r in order.get("refunds", [])]])

    def published_prices(self, sku, moment):
        """The prices the customer may have seen: the one valid then, and those changed around that time."""
        margin = self.set["overlap_seconds"]
        early, late = shift(moment, -margin), shift(moment, margin)
        log = self.rows("SELECT * FROM prices WHERE sku=? ORDER BY since, rowid", sku)
        before = [r for r in log if r["since"] <= early][-1:] or log[:1]
        return {number(r["price"]) for r in before + [r for r in log if early < r["since"] <= late]}

    def problems(self, order):
        """What a person must see. The shop's VAT and price are checked, not trusted."""
        found = []
        if order["currency"] != self.set["currency"]:
            found.append(f"currency {order['currency']}")
        if order["status"] not in HOLDS + WAITS + ENDS:
            found.append(f"unknown status {order['status']}")
        if order.get("refunds"):
            found.append("part of the money was returned")
        parts = []
        for line in order["line_items"]:
            net, vat = number(line["total"]), number(line["total_tax"])
            parts += [net, vat]
            item = self.one("SELECT * FROM items WHERE sku=?", line["sku"] or "")
            if not item:
                found.append(f"unknown item {line['sku'] or line['name']!r}")
                continue
            if not isinstance(line["quantity"], int) or line["quantity"] <= 0:
                found.append(f"quantity {line['quantity']}")
                continue
            expected = net * number(item["vat"]) / 100 if self.set["shop_adds_vat"] else 0
            if abs(vat - expected) > Decimal("0.01"):
                found.append(f"VAT {money(vat)} on {line['sku']}")
            seen = self.published_prices(line["sku"], order["date_created_gmt"])
            if not any(abs(net + vat - p * line["quantity"]) <= Decimal("0.01") * line["quantity"] for p in seen):
                found.append(f"{line['sku']} was not offered at this price")
        for fee in order.get("fee_lines", []):
            parts += [number(fee["total"]), number(fee["total_tax"])]
            found.append("a fee or discount line")
        delivery = [number(order.get("shipping_total")), number(order.get("shipping_tax"))]
        parts += delivery
        if any(delivery) and not self.set["shipping_item"]:
            found.append("delivery without a service item")
        if money(sum(parts)) != money(order["total"]):
            found.append(f"parts do not add up to {money(order['total'])}")
        return found

    def apply(self, order, restored=False):
        """Any number of times, in any order: the same shop order gives one ERP order with its latest content."""
        try:
            with self.transaction():
                self._apply(order, restored)
                self.hook("in_transaction")
        except (KeyError, TypeError, ValueError) as error:
            self.alert(f"order {order.get('id') if isinstance(order, dict) else '?'}: cannot be read ({error})")

    def _apply(self, order, restored):
        name, status, changed_at = f"order {order['id']}", order["status"], order["date_modified_gmt"]
        content = self.content(order)
        paid = f"{order.get('payment_method', '')} {order['date_paid_gmt']}" if order.get("date_paid_gmt") else None
        row = self.one("SELECT * FROM orders WHERE remote_id=? AND order_key=?", order["id"], order["order_key"])
        if row and not restored and changed_at < row["modified"]:
            return                                         # an older answer that came late
        if row and (content, status, paid) == (row["content"], row["status"], row["paid"]):
            return
        old_content = row and row["content"]
        reused = not row and self.one("SELECT 1 FROM orders WHERE remote_id=?", order["id"])
        if not row:
            self.db.execute("INSERT INTO orders(remote_id, order_key, state) VALUES(?, ?, 'WAITING')",
                            (order["id"], order["order_key"]))
            row = self.one("SELECT * FROM orders WHERE remote_id=? AND order_key=?", order["id"], order["order_key"])
        self.db.execute("UPDATE orders SET status=?, modified=?, content=?, total=?, paid=? WHERE id=?",
                        (status, changed_at, content, str(money(order["total"])), paid, row["id"]))
        for line in json.loads(content)[3] + (json.loads(old_content)[3] if old_content else []):
            self.touch(line[0])                            # the shop moved its own stock; publish ours again

        def say(text):
            self.alert(f"{name}: {text}", f"{changed_at} {content}")

        self._money_events(row, order, paid, status, say)
        if order["date_created_gmt"] < self.set["orders_from"]:
            self.db.execute("UPDATE orders SET state='OLD' WHERE id=?", (row["id"],))
            if status in ("on-hold", "processing"):
                say("open since before the connection; a person takes it over")
            return
        if restored:
            say("the shop went back to an older state; was it restored from a backup?")
        if row["decision"]:
            told = self.one("SELECT state FROM status_out WHERE order_id=?", row["id"])["state"] != "OPEN"
            target = self.set["status_map"][row["decision"]]
            if content != old_content or status != target and (told or status in ENDS + ("completed",)):
                say(f"{status} in the shop after we decided {row['decision']}")
            return
        self._undecided(row, order, content, status, reused, restored, say)

    def _money_events(self, row, order, paid, status, say):
        """For the fiscal step, which has its own deadlines. An order that ends early still leaves them."""
        events = [("PAID", paid)] if paid else []
        events += [("REFUND", f"{r['id']} {r['total']}") for r in order.get("refunds", [])]
        for event in events:
            self.db.execute("INSERT OR IGNORE INTO events VALUES(?, ?, ?)", (row["id"], *event))
        if status in ENDS and (paid or status == "refunded"):
            say(f"{status}, but money had been paid; check the return and the receipts")

    def _undecided(self, row, order, content, status, reused, restored, say):
        had_goods = row["state"] in ("NEW", "MANUAL")
        if status in WAITS + ENDS:
            self.db.execute("DELETE FROM reserved WHERE order_id=?", (row["id"],))
            self.db.execute("UPDATE orders SET state=?, attention=MAX(attention, ?) WHERE id=?",
                            ("WAITING" if status in WAITS else "CLOSED", int(restored), row["id"]))
            if had_goods:
                say(f"{status} in the shop, the reservation is released")
            return
        settled = content == row["settled_content"] and had_goods
        problems = [] if settled else self.problems(order)
        if reused:
            problems.append("the shop used this number for another order; was it restored from a backup?")
        if restored:
            problems.append("restored")
        if status == "completed":
            problems.append("completed in the shop without our decision")
        if not row["erp_no"]:
            self.db.execute("UPDATE orders SET erp_no=(SELECT COALESCE(MAX(erp_no), 0) + 1 FROM orders), "
                            "taken_content=? WHERE id=?", (content, row["id"]))
        elif not settled:
            if content != row["taken_content"]:
                problems.append("changed in the shop after we took it over")
            if not had_goods:
                problems.append("came back after its reservation was released")
        if not settled:
            self.db.execute("DELETE FROM reserved WHERE order_id=?", (row["id"],))
            for line in order["line_items"]:
                if isinstance(line["quantity"], int) and line["quantity"] > 0:
                    self.db.execute("INSERT INTO reserved VALUES(?, ?, ?)", (row["id"], line["sku"], line["quantity"]))
        for text in problems:
            say(text)
        attention = int(bool(problems) or row["attention"])
        self.db.execute("UPDATE orders SET state=?, attention=? WHERE id=?",
                        ("MANUAL" if attention else "NEW", attention, row["id"]))

    # --- order status, ERP to shop ----------------------------------------------------------------------------

    def push_statuses(self):
        """Read before writing: a repeat after a lost answer then sends no second mail to the customer."""
        for out in self.rows("SELECT s.*, o.remote_id, o.order_key FROM status_out s JOIN orders o ON o.id=s.order_id "
                             "WHERE s.state='OPEN'"):
            try:
                order = self.call("GET", f"orders/{out['remote_id']}")
                if order["order_key"] != out["order_key"]:
                    state = "CONFLICT"
                elif order["status"] == out["target"]:
                    state = "DONE"
                elif order["status"] in ENDS + ("completed",):
                    state = "CONFLICT"
                else:
                    order = self.call("PUT", f"orders/{out['remote_id']}", {"status": out["target"]})
                    state = "DONE" if order["status"] == out["target"] else "CONFLICT"
            except Refused as refusal:
                if refusal.status in (401, 403):
                    raise
                state = "CONFLICT"
            with self.transaction():
                if state == "CONFLICT":
                    self.alert(f"order {out['remote_id']}: could not set {out['target']} in the shop")
                else:                                      # so that a later return to the old status is noticed
                    self.db.execute("UPDATE orders SET status=?, modified=MAX(modified, ?) WHERE id=?",
                                    (out["target"], order["date_modified_gmt"], out["order_id"]))
                self.db.execute("UPDATE status_out SET state=? WHERE order_id=?", (state, out["order_id"]))
                for line in json.loads(self.one("SELECT content FROM orders WHERE id=?", out["order_id"])[0])[3]:
                    self.touch(line[0])                    # a cancellation returned goods to the shop's own stock

    # --- items, ERP to shop -----------------------------------------------------------------------------------

    def stock_body(self, item):
        """Absolute values. Never a difference such as 'one less'."""
        stock = max(0, self.free(item["sku"]) - self.set["safety_stock"])
        if self.set["stock_mode"] == "quantity":
            return {"manage_stock": True, "stock_quantity": stock, "backorders": "no"}
        return {"manage_stock": False, "stock_status": "instock" if stock else "outofstock"}

    @staticmethod
    def price_body(item):
        """Rounded first, checked afterwards."""
        regular, sale = money(item["regular"]), money(item["sale"]) if item["sale"] else None
        if regular <= 0 or sale is not None and not 0 < sale < regular:
            raise ValueError("no valid price")
        return {"regular_price": str(regular), "sale_price": "" if sale is None else str(sale),
                "date_on_sale_from_gmt": item["sale_from"] if sale else None,
                "date_on_sale_to_gmt": item["sale_to"] if sale else None}

    def allowed_price(self, item, product):
        """The price to publish, or None when a person must look first. Both amounts are watched."""
        try:
            body = self.price_body(item)
        except ValueError as error:
            self._hold_price(item, None, str(error))
            return None
        name = f"{body['regular_price']}|{body['sale_price']}"
        if name != item["approved_price"]:
            pairs = [(product.get("regular_price"), body["regular_price"]),
                     (product.get("sale_price") or product.get("regular_price"),
                      body["sale_price"] or body["regular_price"])]
            for old, new in pairs:
                old, new = number(old), number(new)
                if old > 0 and abs(new - old) * 100 / old > self.set["max_price_change_percent"]:
                    self._hold_price(item, name, f"price {old} -> {new} needs a person")
                    return None
        self.db.execute("UPDATE items SET held_price=NULL WHERE sku=?", (item["sku"],))
        return body

    def _hold_price(self, item, name, text):
        self.alert(f"item {item['sku']}: {text}", name)
        self.db.execute("UPDATE items SET held_price=? WHERE sku=?", (name or "none", item["sku"]))

    def find(self, item):
        """Find by code first. After a lost answer to a create, this finds the product instead of making another."""
        found = self.call("GET", "products", sku=item["sku"], per_page=100)
        found = [p for p in found if p["sku"].lower() == item["sku"].lower()]
        if len(found) > 1:
            return self._refuse(item, f"the shop has it {len(found)} times")
        if not found:
            if not self.set["create_products"]:
                return self._refuse(item, "not in the shop")
            try:
                body = {**self.price_body(item), **self.stock_body(item)}
                found = [self.call("POST", "products", {"sku": item["sku"], "name": item["name"], "status": "draft",
                                                        **body})]
            except (ValueError, Refused) as error:
                if isinstance(error, Refused) and error.status in (401, 403):
                    raise
                return self._refuse(item, str(error))
        other = self.one("SELECT sku FROM links WHERE remote_id=?", found[0]["id"])
        if other:                                          # the shop, not our memory, knows whose number this is
            self.drop_link(other["sku"], "its product is gone or has another code")
        self.db.execute("INSERT INTO links VALUES(?, ?)", (item["sku"], found[0]["id"]))
        return True

    def _refuse(self, item, text):
        """Not again until something about the item changes, or the nightly comparison asks."""
        with self.transaction():
            self.alert(f"item {item['sku']}: {text}")
            self.db.execute("UPDATE items SET refused_version=? WHERE sku=?", (item["version"], item["sku"]))
        return False

    def drop_link(self, sku, text):
        with self.transaction():
            self.alert(f"item {sku}: {text}")
            self.db.execute("DELETE FROM links WHERE sku=?", (sku,))
            self.touch(sku)                                # the next cycle searches by code again

    def wanted(self, item, product):
        """Everything the shop should have for this item, as far as it may be published."""
        if not item["web"]:
            return {"status": "private"} if product["status"] == "publish" else {}
        if product["status"] != "publish":
            self.alert(f"item {item['sku']}: for the web, but {product['status']} in the shop")
        return {**(self.allowed_price(item, product) or {}), **self.stock_body(item)}

    def push_items(self):
        for item in self.rows("SELECT * FROM items WHERE dirty=1 AND web=1 AND version IS NOT refused_version "
                              "AND sku NOT IN (SELECT sku FROM links)"):
            self.find(item)
        items = self.rows("SELECT i.*, l.remote_id FROM items i JOIN links l ON l.sku=i.sku WHERE i.dirty=1 "
                          "AND i.version IS NOT i.refused_version ORDER BY i.sku")
        ready, vanishing = [], 0
        for part in (items[n:n + 100] for n in range(0, len(items), 100)):
            ids = ",".join(str(i["remote_id"]) for i in part)
            real = {p["id"]: p for p in self.call("GET", "products", include=ids, per_page=100)}
            for item in part:                              # an ID can belong to another product after a restore
                product = real.get(item["remote_id"])
                if not product or product["sku"].lower() != item["sku"].lower():
                    self.drop_link(item["sku"], "its product is gone or has another code")
                    continue
                body = self.wanted(item, product)
                vanishing += product["status"] == "publish" and product["stock_status"] == "instock" and (
                    body.get("status") == "private" or body.get("stock_quantity") == 0
                    or body.get("stock_status") == "outofstock")
                ready.append((item, product, body))
        if vanishing > self.set["max_zeroed_items"] and not self.zeroing_approved:
            self.alert(f"{vanishing} items would disappear at once; nothing was published")
            return
        for start in range(0, len(ready), 100):
            self._send(ready[start:start + 100])
        self.zeroing_approved = False

    def _same(self, item, product, body):
        return not differs(product, body)

    def _send(self, part):
        change = [entry for entry in part if not self._same(*entry)]
        for item, product, body in part:
            self._log_price(item, product)
        for item, product, body in change:                 # before sending: an unclear answer may still have worked
            self._log_price(item, {**product, **body})
        results = {}
        if change:
            answer = self.call("POST", "products/batch", {"update": [{"id": p["id"], **b} for _, p, b in change]})
            results = {r["id"]: r for r in answer.get("update", [])}
        changed = {entry[0]["sku"] for entry in change}
        for item, product, body in part:
            if item["sku"] in changed:
                result = results.get(product["id"])
                if result is None:
                    continue                               # no word about it: it stays marked
                if "error" in result:
                    self._refuse(item, result["error"]["code"])
                    continue
                if differs(result, body):
                    self.alert(f"item {item['sku']}: the shop stored something else than we sent", item["version"])
            self.db.execute("UPDATE items SET dirty=0 WHERE sku=? AND version=?", (item["sku"], item["version"]))

    def _log_price(self, item, product):
        """Both amounts can be seen by a customer when a sale begins or ends in between."""
        now = (datetime(2026, 1, 1) + timedelta(seconds=self.clock.now)).isoformat()
        last = {r["price"] for r in self.rows("SELECT price FROM prices WHERE sku=? AND since=(SELECT MAX(since) "
                                              "FROM prices WHERE sku=?)", item["sku"], item["sku"])}
        price = {str(money(product.get(k))) for k in ("regular_price", "sale_price") if number(product.get(k)) > 0}
        if product.get("sale_price") and not product.get("date_on_sale_from_gmt") and not product.get(
                "date_on_sale_to_gmt"):
            price = {str(money(product["sale_price"]))}
        if price and price != last:
            self.db.executemany("INSERT INTO prices VALUES(?, ?, ?)", [(item["sku"], p, now) for p in price])

    # --- comparison, at night and after an outage or a restore ------------------------------------------------

    def pages(self, path, **query):
        page = 1
        while batch := self.call("GET", path, orderby="id", order="asc", per_page=self.set["page_size"], page=page,
                                 **query):
            yield from batch
            page += 1

    def reconcile(self):
        """Compare everything with what the shop really has, not with what we remember sending."""
        if self.set["orders_from"]:
            self._reconcile_orders()
        for item in self.rows("SELECT sku FROM items WHERE web=1 AND sku NOT IN (SELECT sku FROM links)"):
            self.touch(item["sku"])                        # someone may have added it to the shop meanwhile
        remote, differences = {p["id"]: p for p in self.pages("products")}, 0
        for item in self.rows("SELECT i.*, l.remote_id FROM items i JOIN links l ON l.sku=i.sku"):
            product = remote.get(item["remote_id"])
            if not product or product["sku"].lower() != item["sku"].lower():
                self.drop_link(item["sku"], "its product is gone or has another code")
            elif differs(product, self.wanted(item, product)):
                differences += 1
                self.alert(f"item {item['sku']}: the shop had other values, they are published again", item["version"])
                self.touch(item["sku"])
        known = {r["sku"].lower() for r in self.rows("SELECT sku FROM items")}
        for product in remote.values():
            if product["sku"].lower() not in known:
                self.alert(f"product {product['id']}: code {product['sku']!r} is unknown to the ERP")
        return differences

    def _reconcile_orders(self):
        seen = set()
        for order in self.pages("orders", after=shift(self.set["orders_from"], -1), dates_are_gmt="true", dp=6):
            seen.add((order["id"], order["order_key"]))
            row = self.one("SELECT * FROM orders WHERE remote_id=? AND order_key=?", order["id"], order["order_key"])
            if row and order["date_modified_gmt"] < row["modified"]:
                order = self.call("GET", f"orders/{order['id']}", dp=6)       # not just an old page?
                if order["order_key"] == row["order_key"] and order["date_modified_gmt"] < row["modified"]:
                    self.apply(order, restored=True)
                    continue
            self.apply(order)
        for row in self.rows("SELECT * FROM orders WHERE state<>'OLD'"):
            if (row["remote_id"], row["order_key"]) not in seen:
                self.alert(f"order {row['remote_id']}: we have it, the shop does not")
