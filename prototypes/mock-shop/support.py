"""Shared test helpers: simulated crashes, clients that are broken on purpose, and the final comparison."""
import os
import tempfile
import time
import unittest
import uuid
from collections import Counter

from mock_shop import REDUCES, Clock, MockShop, Webhook
from sync_client import SyncClient, differs

SECRET = "hook-secret"


class Crash(BaseException):
    """Power loss. Not an Exception, so no handler in the client can swallow it."""


class PageNumbers(SyncClient):
    """Broken on purpose: walks the change list by page number."""

    def pull_orders(self):
        row, page = self.one("SELECT modified FROM cursor"), 1
        since = row["modified"] if row else "2000-01-01T00:00:00"
        while batch := self.call("GET", "orders", modified_after=since, dates_are_gmt="true", orderby="modified",
                                 order="asc", per_page=self.set["page_size"], page=page):
            for order in batch:
                self.apply(order)
            self.db.execute("INSERT OR REPLACE INTO cursor VALUES(1, ?)", (batch[-1]["date_modified_gmt"],))
            page += 1


class RemembersOnly(SyncClient):
    """Broken on purpose: skips a stock value when it equals the last one sent, whatever happened in between."""

    sent = {}

    def _same(self, item, product, body):
        key = (id(self), item["sku"])
        old, self.sent[key] = self.sent.get(key), dict(body)
        return old == body


class StockFirst(SyncClient):
    """Broken on purpose: publishes stock before reading orders, and does not publish again after an order."""

    def apply(self, order, restored=False):
        dirty = {r["sku"] for r in self.rows("SELECT sku FROM items WHERE dirty=1")}
        super().apply(order, restored)
        for row in self.rows("SELECT sku FROM items WHERE dirty=1"):
            if row["sku"] not in dirty:
                self.db.execute("UPDATE items SET dirty=0 WHERE sku=?", (row["sku"],))


class ShopCase(unittest.TestCase):
    client_class = SyncClient

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.start()

    def start(self, items=(("A", 5), ("B", 5)), switches=None, client_class=None, **settings):
        if hasattr(self, "shop"):
            self.stop()
        self.clock = Clock()
        self.shop = MockShop(self.clock, **(switches or {}))
        self.path = os.path.join(self.folder.name, f"{uuid.uuid4()}.db")
        self.crash_point = None
        self.settings = {"stock_mode": "quantity", "orders_from": "2026-01-01T00:00:00", **settings}
        self.client_class = client_class or type(self).client_class
        self.client = self.connect()
        for sku, stock in items:
            self.shop.product(sku, regular_price="100.00")
            self.client.put_item(sku, regular="100.00", on_hand=stock)
        self.go()

    def stop(self):
        self.client.close()
        self.shop.close()

    def tearDown(self):
        self.stop()

    def connect(self):
        client = self.client_class(self.path, self.shop.url, "ck_test", "cs_test", self.clock, self.hook,
                                   **self.settings)
        client.db.execute("PRAGMA synchronous=OFF")        # a dead process is simulated, not a dead disk
        return client

    def hook(self, point):
        if point == "before_send":
            self.arrived = len(self.shop.calls)
        if point == self.crash_point:
            self.crash_point = None
            if point == "sent":                            # let the request arrive before we "die"
                limit = time.monotonic() + 1
                while len(self.shop.calls) == self.arrived and time.monotonic() < limit:
                    time.sleep(0.001)
                with self.shop.lock:
                    pass
            raise Crash(point)

    def crash(self, point, action=None):
        self.crash_point = point
        with self.assertRaises(Crash):
            (action or self.client.run_once)()
        self.client.close()
        self.client = self.connect()

    def go(self, times=3, step=200):
        for _ in range(times):
            self.client.run_once()
            self.clock.advance(step)

    def use_webhook(self):
        self.shop.webhook = Webhook(self.shop, SECRET, self.receive)
        self.hints = []

    def receive(self, topic, body, signature):
        self.hints.append((body, signature))               # answer first, work later
        return True

    def product(self, sku):
        return next(p for p in self.shop.products.values() if p["sku"] == sku)

    def stock(self, sku):
        return self.product(sku)["stock_quantity"]

    def order(self, shop_order):
        return self.client.one("SELECT * FROM orders WHERE remote_id=? AND order_key=?", shop_order["id"],
                               shop_order["order_key"])

    def requests(self, method, start):
        return sum(1 for m, p in self.shop.calls if m == method and p.startswith(start))

    def violations(self):
        """Compare the shop with the ERP. Empty means: nothing lost, nothing double, same stock and price."""
        bad, c = [], self.client
        ours = Counter((r["remote_id"], r["order_key"]) for r in c.rows("SELECT * FROM orders"))
        bad += [f"order {key} taken {n} times" for key, n in ours.items() if n > 1]
        alerts = "\n".join(c.alerts())
        for order in self.shop.orders.values():
            row = self.order(order)
            if not row:
                bad.append(f"order {order['id']} is lost")
                continue
            if order["status"] in REDUCES and not row["erp_no"]:
                bad.append(f"order {order['id']} has no ERP number")
            if order["status"] in REDUCES and not row["decision"]:
                held = Counter()
                for line in order["line_items"]:
                    held[line["sku"]] += line["quantity"]
                ours = {r["sku"]: r["quantity"] for r in c.rows("SELECT sku, SUM(quantity) quantity FROM reserved "
                                                                "WHERE order_id=? GROUP BY sku", row["id"])}
                if ours != dict(held) and not row["settled_content"]:
                    bad.append(f"order {order['id']} holds {ours}, not {dict(held)}")
            if row["status"] != order["status"] or row["total"] != order["total"]:
                bad.append(f"order {order['id']} is out of date")
            if row["decision"] and order["status"] != c.set["status_map"][row["decision"]] and \
                    f"order {order['id']}:" not in alerts:
                bad.append(f"order {order['id']}: {row['decision']} here, {order['status']} there, and nobody knows")
            if row["state"] == "MANUAL" and f"order {order['id']}:" not in alerts:
                bad.append(f"order {order['id']} waits for a person who was not told")
        for item in c.rows("SELECT * FROM items WHERE web=1"):
            product = self.product(item["sku"])
            if item["version"] == item["refused_version"]:
                if f"item {item['sku']}:" not in alerts:
                    bad.append(f"{item['sku']} silently refused")
                continue
            wanted = c.stock_body(item)
            if item["held_price"]:
                if not any(a.startswith(f"item {item['sku']}:") and "price" in a for a in c.alerts()):
                    bad.append(f"{item['sku']} price silently held")
            else:
                wanted |= c.price_body(item)
            bad += [f"{item['sku']} {k}: shop {product[k]}, ERP {v}" for k, v in wanted.items()
                    if differs(product, {k: v})]
        hidden = {r["sku"] for r in c.rows("SELECT sku FROM items WHERE web=0")}
        bad += [f"{p['sku']} is not for the web, but public" for p in self.shop.products.values()
                if p["sku"] in hidden and p["status"] == "publish"]
        return bad

    def assertSame(self):
        self.assertEqual(self.violations(), [])
