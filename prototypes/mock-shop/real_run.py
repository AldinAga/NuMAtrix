"""The ERP side against a disposable local WooCommerce: random days with lost requests and lost answers.

  python real_run.py http://127.0.0.1:8099 KEY SECRET [seed]

It creates products and orders. 127.0.0.1 only; never point it at a real shop.
"""
import random
import sys
import time
import uuid
from collections import Counter

from mock_shop import EPOCH, REDUCES
from sync_client import Refused, SyncClient, Unclear


class RealClock:
    @property
    def now(self):
        return int(time.time() - (EPOCH.toordinal() - 719163) * 86400)


class Run:
    def __init__(self, url, key, secret, seed=1):
        self.dice, self.fault, self.name = random.Random(seed), None, uuid.uuid4().hex[:5]
        self.people = SyncClient(":memory:", url, key, secret, RealClock())        # what people do in the shop
        self.skus = [f"R{self.name}-{c}" for c in "abc"]
        self.ids = {s: self.people.call("POST", "products", {"name": s, "sku": s, "regular_price": "100.00"})["id"]
                    for s in self.skus}
        self.erp = SyncClient(":memory:", url, key, secret, RealClock(), self.hook, stock_mode="quantity",
                              orders_from=self.people.now(), max_price_change_percent=1000)
        for sku in self.skus:
            self.erp.put_item(sku, regular="100.00", on_hand=20)
        self.erp.run_once()
        self.orders, self.lost = [], 0

    def hook(self, point):
        if point == self.fault:
            self.fault, self.lost = None, self.lost + 1
            raise Unclear(point)                           # "sent" and "received": the shop has done it, we do not know

    def lines(self):
        return [{"product_id": self.ids[s], "quantity": self.dice.randint(1, 3)}
                for s in self.dice.sample(self.skus, self.dice.randint(1, 2))]

    def step(self):
        d = self.dice
        action = d.choice(["order", "order", "status", "refund", "stock", "price", "decide", "settle"])
        shop_order = d.choice(self.orders) if self.orders else None
        if action == "order" or not shop_order:
            self.orders.append(self.people.call("POST", "orders", {
                "status": d.choice(["pending", "on-hold", "processing"]), "line_items": self.lines()})["id"])
        elif action == "status":
            self.people.call("PUT", f"orders/{shop_order}", {"status": d.choice(
                ["processing", "on-hold", "cancelled", "failed", "pending"])})
        elif action == "refund":
            try:
                self.people.call("POST", f"orders/{shop_order}/refunds", {"amount": "10.00", "api_refund": False})
            except Refused:
                pass                                       # more than was paid
        elif action == "stock":
            self.erp.put_item(d.choice(self.skus), on_hand=d.randint(0, 25))
        elif action == "price":
            self.erp.put_item(d.choice(self.skus), regular=f"{d.randint(50, 200)}")
        else:
            state = "NEW" if action == "decide" else "MANUAL"
            waiting = self.erp.rows("SELECT id FROM orders WHERE state=?", state)
            if waiting:
                number = d.choice(waiting)["id"]
                try:
                    if action == "decide":
                        d.choice([self.erp.ship, self.erp.cancel])(number)
                    else:
                        self.erp.settle_order(number, {self.skus[0]: 1}, more_than_ordered=True)
                except ValueError:
                    pass                                   # not enough goods
        self.fault = d.choice([None, None, None, "before_send", "sent", "received"])
        self.erp.run_once()

    def differences(self):
        self.fault = None
        for action in (self.erp.run_once, self.erp.reconcile, self.erp.run_once, self.erp.run_once):
            action()
        found, alerts = [], "\n".join(self.erp.alerts())
        for sku, product_id in self.ids.items():
            shop = self.people.call("GET", f"products/{product_id}")
            item = self.erp.one("SELECT * FROM items WHERE sku=?", sku)
            want = (max(0, self.erp.free(sku)), float(item["regular"]))
            if (shop["stock_quantity"], float(shop["regular_price"])) != want:
                found.append(f"{sku}: shop {shop['stock_quantity']}, {shop['regular_price']}; ERP {want}")
        taken = Counter(r["remote_id"] for r in self.erp.rows("SELECT remote_id FROM orders"))
        for number in self.orders:
            order = self.people.call("GET", f"orders/{number}")
            row = self.erp.one("SELECT * FROM orders WHERE remote_id=?", number)
            if taken[number] != 1 or order["status"] in REDUCES and not row["erp_no"]:
                found.append(f"order {number}: taken {taken[number]} times, {order['status']}")
            elif row["status"] != order["status"]:
                found.append(f"order {number}: shop {order['status']}, ERP {row['status']}")
            elif row["state"] == "MANUAL" and f"order {number}:" not in alerts:
                found.append(f"order {number}: waits, and nobody was told")
        return found


def main(arguments):
    run = Run(*arguments[:3], seed=int(arguments[3]) if arguments[3:] else 1)
    end, steps = time.time() + 45, 0
    while time.time() < end and steps < 60:
        run.step()
        steps += 1
    found = run.differences()
    states = dict(Counter(r["state"] for r in run.erp.rows("SELECT state FROM orders")))
    print(f"{steps} steps, {len(run.orders)} orders {states}, {run.lost} lost messages, {len(found)} differences")
    print("\n".join(found))
    return bool(found)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
