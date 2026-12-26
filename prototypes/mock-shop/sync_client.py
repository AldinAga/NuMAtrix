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
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode, urlsplit

API = "/wp-json/wc/v3/"
HOLDS = ("on-hold", "processing", "completed")            # the shop has taken the goods from its stock
WAITS = ("pending", "checkout-draft")                     # the shop holds them itself; we must not count them
ENDS = ("cancelled", "refunded", "failed", "trash")

SETTINGS = {                                              # neutral product defaults; a company overrides them
    "currency": "RSD",
    "stock_mode": "quantity",                             # or "status": only available / not available
    "safety_stock": 0,
    "create_products": False,
    "overlap_seconds": 300,
    "page_size": 100,
    "max_price_change_percent": 50,
    "max_zeroed_items": 20,
    "status_map": {"SHIPPED": "completed", "CANCELLED": "cancelled"},
}

SCHEMA = """
CREATE TABLE items(sku TEXT PRIMARY KEY COLLATE NOCASE, name TEXT, web INTEGER, regular TEXT, sale TEXT,
  on_hand INTEGER, version INTEGER DEFAULT 1, dirty INTEGER DEFAULT 1, refused_version INTEGER,
  approved_version INTEGER);
CREATE TABLE links(sku TEXT PRIMARY KEY COLLATE NOCASE, remote_id INTEGER UNIQUE, sent_price TEXT,
  sent_stock INTEGER, withdrawn INTEGER DEFAULT 0);
CREATE TABLE orders(id INTEGER PRIMARY KEY, remote_id INTEGER, order_key TEXT, erp_no INTEGER UNIQUE,
  status TEXT, modified TEXT, content TEXT, total TEXT, state TEXT, decision TEXT,
  UNIQUE(remote_id, order_key));
CREATE TABLE reserved(order_id INTEGER, sku TEXT COLLATE NOCASE, quantity INTEGER);
CREATE TABLE status_out(order_id INTEGER PRIMARY KEY, target TEXT, state TEXT DEFAULT 'OPEN');
CREATE TABLE alerts(text TEXT PRIMARY KEY);
CREATE TABLE cursor(id INTEGER PRIMARY KEY CHECK(id = 1), modified TEXT);
"""


class Unclear(Exception):
    """No usable answer. The shop may or may not have done it."""


class Refused(Exception):
    def __init__(self, status, code):
        super().__init__(f"{status} {code}")
        self.status, self.code = status, code


def differs(product, wanted):
    """Amounts are compared as numbers: 80, 80.0 and 80.00 are the same price."""
    for key, value in wanted.items():
        has = product.get(key)
        if key.endswith("_price"):
            has, value = Decimal(has or 0), Decimal(value or 0)
        if has != value:
            return True
    return False


def shift(text, seconds):
    return (datetime.fromisoformat(text) + timedelta(seconds=seconds)).isoformat()


class SyncClient:
    def __init__(self, path, url, key, secret, clock, hook=lambda point: None, **settings):
        parts = urlsplit(url)
        if parts.scheme != "http" or parts.hostname != "127.0.0.1" or parts.username:
            raise ValueError("this prototype talks to 127.0.0.1 only")
        self.host, self.port = parts.hostname, parts.port
        self.auth = "Basic " + base64.b64encode(f"{key}:{secret}".encode()).decode()
        self.clock, self.hook = clock, hook
        self.set = {**SETTINGS, **settings}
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

    def alert(self, text):
        self.db.execute("INSERT OR IGNORE INTO alerts VALUES(?)", (text,))

    def alerts(self):
        return [r["text"] for r in self.rows("SELECT text FROM alerts")]

    # --- the ERP itself ---------------------------------------------------------------------------------------

    def put_item(self, sku, **values):
        with self.transaction():
            self.db.execute("INSERT OR IGNORE INTO items(sku, name, web, on_hand) VALUES(?, ?, 1, 0)", (sku, sku))
            for name, value in values.items():
                if name not in ("name", "web", "regular", "sale", "on_hand"):
                    raise KeyError(name)
                self.db.execute(f"UPDATE items SET {name}=? WHERE sku=?", (value, sku))
            self.touch(sku)

    def touch(self, sku):
        self.db.execute("UPDATE items SET dirty=1, version=version+1 WHERE sku=?", (sku,))

    def approve_price(self, sku):
        """A person looked at an unusual price and confirmed it."""
        with self.transaction():
            self.touch(sku)
            self.db.execute("UPDATE items SET approved_version=version WHERE sku=?", (sku,))

    def free(self, sku):
        item = self.one("SELECT on_hand FROM items WHERE sku=?", sku)
        held = self.one("SELECT COALESCE(SUM(quantity), 0) q FROM reserved WHERE sku=?", sku)["q"]
        return item["on_hand"] - held

    def ship(self, order_id):
        self._decide(order_id, "SHIPPED")

    def cancel(self, order_id):
        self._decide(order_id, "CANCELLED")

    def _decide(self, order_id, decision):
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
            self.paused_until = self.clock.now + int(answer.headers.get("Retry-After") or 60)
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
        for step in (self.pull_orders, self.push_statuses, self.push_items):
            try:
                step()
            except Unclear:
                return False
            except Refused as refusal:
                self.alert(f"{step.__name__}: {refusal}")
                return False
        return True

    # --- orders, shop to ERP ----------------------------------------------------------------------------------

    def pull_orders(self):
        """Walk by change time. Page numbers are used only inside one second, because a changed order moves to
        the end of the list and pulls an unread one onto a page that we have already read."""
        row = self.one("SELECT modified FROM cursor")
        since = shift(row["modified"], -self.set["overlap_seconds"]) if row else "2000-01-01T00:00:00"
        page = 1
        while True:
            batch = self.call("GET", "orders", modified_after=since, dates_are_gmt="true", orderby="modified",
                              order="asc", per_page=self.set["page_size"], page=page)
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
            self.apply(self.call("GET", f"orders/{int(json.loads(body)['id'])}"))
        except (Unclear, Refused):
            pass                                           # the next pull brings it
        return True

    @staticmethod
    def content(order):
        return json.dumps([order["currency"], order["total"], order.get("shipping_total"),
                           [[l["sku"], l["quantity"], l["total"]] for l in order["line_items"]],
                           [[r["id"], r["total"]] for r in order.get("refunds", [])]])

    def problems(self, order):
        found = []
        if order["currency"] != self.set["currency"]:
            found.append(f"currency {order['currency']}")
        if order["status"] not in HOLDS + WAITS + ENDS:
            found.append(f"unknown status {order['status']}")
        for line in order["line_items"]:
            if not self.one("SELECT 1 FROM items WHERE sku=?", line["sku"] or ""):
                found.append(f"unknown item {line['sku'] or line['name']!r}")
            if not isinstance(line["quantity"], int) or line["quantity"] <= 0:
                found.append(f"quantity {line['quantity']}")
        parts = [l["total"] for l in order["line_items"]] + [l["total_tax"] for l in order["line_items"]]
        parts += [f["total"] for f in order.get("fee_lines", [])] + [f["total_tax"] for f in order.get("fee_lines", [])]
        parts += [order["shipping_total"], order.get("shipping_tax", "0")]
        try:
            if sum(map(Decimal, parts)) != Decimal(order["total"]):
                found.append(f"parts do not add up to {order['total']}")
        except InvalidOperation:
            found.append("an amount is not a number")
        return found

    def apply(self, order):
        """Any number of times, in any order: the same shop order gives one ERP order with its latest content."""
        with self.transaction():
            row = self.one("SELECT * FROM orders WHERE remote_id=? AND order_key=?", order["id"], order["order_key"])
            content, status = self.content(order), order["status"]
            if row and (order["date_modified_gmt"] < row["modified"]
                        or (content, status) == (row["content"], row["status"])):
                return
            name = f"order {order['id']}"
            problems = self.problems(order)
            if not row:
                if self.one("SELECT 1 FROM orders WHERE remote_id=?", order["id"]):
                    problems.append("the shop used this number for another order")
                    self.alert(f"{name}: the shop used this number for another order; was it restored from a backup?")
                self.db.execute("INSERT INTO orders(remote_id, order_key, state) VALUES(?, ?, 'WAITING')",
                                (order["id"], order["order_key"]))
                row = self.one("SELECT * FROM orders WHERE remote_id=? AND order_key=?", order["id"],
                               order["order_key"])
            self.db.execute("UPDATE orders SET status=?, modified=?, content=?, total=? WHERE id=?",
                            (status, order["date_modified_gmt"], content, order["total"], row["id"]))
            changed = row["content"] is not None and row["content"] != content
            skus = {l["sku"] for l in order["line_items"]} | {
                r["sku"] for r in self.rows("SELECT sku FROM reserved WHERE order_id=?", row["id"])}
            for sku in skus:
                self.touch(sku)                            # the shop moved its own stock; publish ours again
            if row["decision"]:
                target = self.set["status_map"][row["decision"]]
                told = self.one("SELECT state FROM status_out WHERE order_id=?", row["id"])["state"] != "OPEN"
                if changed or status != target and (told or status in ENDS + ("completed",)):
                    self.alert(f"{name}: {status} in the shop after we decided {row['decision']}")
                return
            self.db.execute("DELETE FROM reserved WHERE order_id=?", (row["id"],))
            if status in WAITS:
                state = "WAITING"
            elif status in ENDS:
                state = "CLOSED"
                if row["erp_no"]:
                    self.alert(f"{name}: {status} in the shop, the reservation is released")
            else:
                if not row["erp_no"]:
                    self.db.execute("UPDATE orders SET erp_no=(SELECT COALESCE(MAX(erp_no), 0) + 1 FROM orders) "
                                    "WHERE id=?", (row["id"],))
                elif changed:
                    problems.append("changed in the shop after we took it over")
                for line in order["line_items"]:
                    if isinstance(line["quantity"], int) and line["quantity"] > 0:
                        self.db.execute("INSERT INTO reserved VALUES(?, ?, ?)",
                                        (row["id"], line["sku"], line["quantity"]))
                for sku in {l["sku"] for l in order["line_items"]}:
                    if self.one("SELECT 1 FROM items WHERE sku=?", sku) and self.free(sku) < 0:
                        problems.append(f"not enough {sku}")
                state = "MANUAL" if problems or row["state"] == "MANUAL" else "NEW"
            for text in problems:
                self.alert(f"{name}: {text}")
            self.db.execute("UPDATE orders SET state=? WHERE id=?", (state, row["id"]))
            self.hook("in_transaction")

    def settle_order(self, order_id):
        """A person has solved it."""
        self.db.execute("UPDATE orders SET state='NEW' WHERE id=? AND state='MANUAL'", (order_id,))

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

    def desired(self, item):
        """The whole wanted state, in absolute values. Never a difference such as 'one less'."""
        regular = Decimal(item["regular"] or 0)
        sale = Decimal(item["sale"]) if item["sale"] else None
        if regular <= 0 or sale is not None and not 0 < sale < regular:
            raise ValueError("no valid price")
        stock = max(0, self.free(item["sku"]) - self.set["safety_stock"])
        body = {"regular_price": f"{regular:.2f}", "sale_price": f"{sale:.2f}" if sale is not None else ""}
        if self.set["stock_mode"] == "quantity":
            body |= {"manage_stock": True, "stock_quantity": stock}
        else:
            body |= {"manage_stock": False, "stock_status": "instock" if stock else "outofstock"}
        return body, stock

    def link(self, item):
        """Find by code first. After a lost answer to a create, this finds the product instead of making another."""
        found = self.call("GET", "products", sku=item["sku"], per_page=100)
        found = [p for p in found if p["sku"].lower() == item["sku"].lower()]
        if len(found) > 1:
            self.alert(f"item {item['sku']}: the shop has it {len(found)} times")
            return None
        if not found:
            if not self.set["create_products"]:
                self.alert(f"item {item['sku']}: not in the shop")
                return None
            body, _ = self.desired(item)
            found = [self.call("POST", "products", {"sku": item["sku"], "name": item["name"], "status": "draft", **body})]
        self.db.execute("INSERT INTO links(sku, remote_id, sent_price) VALUES(?, ?, ?)",
                        (item["sku"], found[0]["id"], found[0]["sale_price"] or found[0]["regular_price"] or None))
        return found[0]["id"]

    def push_items(self):
        ready = []
        for item in self.rows("SELECT * FROM items WHERE dirty=1 AND version IS NOT refused_version ORDER BY sku"):
            link = self.one("SELECT * FROM links WHERE sku=?", item["sku"])
            if not item["web"]:
                if link and not link["withdrawn"]:
                    ready.append((item, link["remote_id"], {"status": "private"}, None, None))
                continue
            try:
                body, stock = self.desired(item)
                if not link:
                    if not self.link(item):
                        self._refuse(item, None)
                        continue
                    link = self.one("SELECT * FROM links WHERE sku=?", item["sku"])
            except ValueError as error:
                self._refuse(item, f"item {item['sku']}: {error}")
                continue
            except Refused as refusal:
                self._refuse(item, f"item {item['sku']}: {refusal}")
                continue
            price = body["sale_price"] or body["regular_price"]
            if link["sent_price"] and item["approved_version"] != item["version"]:
                step = abs(Decimal(price) - Decimal(link["sent_price"])) * 100 / Decimal(link["sent_price"])
                if step > self.set["max_price_change_percent"]:
                    self._refuse(item, f"item {item['sku']}: price {link['sent_price']} -> {price} needs a person")
                    continue
            if link["withdrawn"]:
                self.alert(f"item {item['sku']}: back on the web, a person publishes it in the shop")
            ready.append((item, link["remote_id"], body, price, stock))
        zeroed = sum(1 for item, _, _, _, stock in ready if stock == 0 and (
            self.one("SELECT sent_stock s FROM links WHERE sku=?", item["sku"])["s"] or 0) > 0)
        if zeroed > self.set["max_zeroed_items"] and not self.zeroing_approved:
            self.alert(f"{zeroed} items would drop to zero at once; nothing was published")
            return
        for start in range(0, len(ready), 100):
            self._send(ready[start:start + 100])
        self.zeroing_approved = False

    def _refuse(self, item, text):
        with self.transaction():
            if text:
                self.alert(text)
            self.db.execute("UPDATE items SET refused_version=? WHERE sku=?", (item["version"], item["sku"]))

    def _send(self, part):
        answer = self.call("POST", "products/batch", {"update": [{"id": rid, **body} for _, rid, body, _, _ in part]})
        results = {r["id"]: r for r in answer.get("update", [])}
        for item, remote_id, body, price, stock in part:
            result = results.get(remote_id)
            if result is None:
                continue                                   # no word about it: it stays dirty
            if "error" in result:
                self._refuse(item, f"item {item['sku']}: {result['error']['code']}")
                continue
            if differs(result, body):
                self.alert(f"item {item['sku']}: the shop stored something else than we sent")
            with self.transaction():
                self.db.execute("UPDATE links SET sent_price=COALESCE(?, sent_price), sent_stock=?, withdrawn=? "
                                "WHERE sku=?", (price, stock, int(not item["web"]), item["sku"]))
                self.db.execute("UPDATE items SET dirty=0 WHERE sku=? AND version=?", (item["sku"], item["version"]))

    # --- comparison, at night and after an outage or a restore ------------------------------------------------

    def pages(self, path):
        page = 1
        while batch := self.call("GET", path, orderby="id", order="asc", per_page=self.set["page_size"], page=page):
            yield from batch
            page += 1

    def reconcile(self):
        """Compare everything with what the shop really has, not with what we remember sending."""
        seen = set()
        for order in self.pages("orders"):
            seen.add((order["id"], order["order_key"]))
            self.apply(order)
        for row in self.rows("SELECT * FROM orders"):
            if (row["remote_id"], row["order_key"]) not in seen:
                self.alert(f"order {row['remote_id']}: we have it, the shop does not")
        for item in self.rows("SELECT sku FROM items WHERE web=1 AND sku NOT IN (SELECT sku FROM links)"):
            self.touch(item["sku"])                        # someone may have added it to the shop meanwhile
        remote, differences = {}, 0
        for product in self.pages("products"):
            remote[product["id"]] = product
        for item in self.rows("SELECT i.*, l.remote_id FROM items i JOIN links l ON l.sku=i.sku WHERE i.web=1"):
            product = remote.get(item["remote_id"])
            if not product or product["sku"].lower() != item["sku"].lower():
                self.alert(f"item {item['sku']}: its product is gone or has another code")
                continue
            try:
                body, _ = self.desired(item)
            except ValueError:
                continue
            if differs(product, body):
                differences += 1
                self.touch(item["sku"])
        known = {r["sku"].lower() for r in self.rows("SELECT sku FROM items")}
        for product in remote.values():
            if product["sku"].lower() not in known:
                self.alert(f"product {product['id']}: code {product['sku']!r} is unknown to the ERP")
        return differences
