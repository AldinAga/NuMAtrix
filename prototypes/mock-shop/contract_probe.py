"""Ask a shop how it really behaves, through the REST API only.

  python contract_probe.py                                    the mock
  python contract_probe.py http://127.0.0.1:8080 KEY SECRET   a disposable local WooCommerce

It creates and changes products and orders, so it accepts 127.0.0.1 only. Never point it at a real shop.
"""
import sys
import time
import uuid

from mock_shop import Clock, MockShop
from sync_client import Refused, SyncClient


class Probe:
    def __init__(self, url, key, secret, wait):
        self.api = SyncClient(":memory:", url, key, secret, Clock())
        self.wait, self.run = wait, uuid.uuid4().hex[:6]
        self.count = 0

    def ask(self, method, path, body=None, **query):
        try:
            return self.api.call(method, path, body, **query)
        except Refused as refusal:
            return f"{refusal.status} {refusal.code}"

    def product(self, **values):
        self.count += 1
        return self.ask("POST", "products", {"name": "Probe", "sku": f"P{self.run}-{self.count}",
                                             "regular_price": "100.00", "manage_stock": True, "stock_quantity": 10,
                                             **values})

    def stock(self, product):
        return self.ask("GET", f"products/{product['id']}")["stock_quantity"]

    def order(self, product, status, quantity=2):
        return self.ask("POST", "orders", {"status": status,
                                           "line_items": [{"product_id": product["id"], "quantity": quantity}]})

    def answers(self):
        p = self.product()
        yield "second product with the same code", self.product(sku=p["sku"])
        yield "same code in other letters", self.product(sku=p["sku"].lower())
        yield "search by code in other letters", len(self.ask("GET", "products", sku=p["sku"].lower()))
        put = self.ask("PUT", f"products/{p['id']}", {"regular_price": "100.00", "sale_price": "80.50"})
        yield "prices come back as", (put["regular_price"], put["sale_price"])
        put = self.ask("PUT", f"products/{p['id']}", {"sale_price": "100.00"})
        yield "sale price equal to the regular one", put if isinstance(put, str) else put["sale_price"]
        put = self.ask("PUT", f"products/{p['id']}", {"manage_stock": False, "stock_status": "outofstock"})
        yield "without stock management", (put["stock_quantity"], put["stock_status"])
        yield "batch of 101", self.ask("POST", "products/batch", {"update": [{"id": p["id"]}] * 101})
        answer = self.ask("POST", "products/batch", {"update": [{"id": 999999999, "regular_price": "1"},
                                                                {"id": p["id"], "regular_price": "101"}]})["update"]
        yield "batch with one unknown product", [r.get("error", {}).get("code", "saved") for r in answer]
        yield "the failed entry carries the id", answer[0].get("id")
        yield "page of 101", self.ask("GET", "orders", per_page=101)

        for status in ("pending", "on-hold", "processing", "completed", "failed", "cancelled"):
            item = self.product()
            self.order(item, status)
            yield f"stock 10 after a new order of 2, {status}", self.stock(item)
        item = self.product()
        order = self.order(item, "processing")
        for status in ("on-hold", "completed", "cancelled", "processing", "failed", "processing", "refunded",
                       "processing", "pending"):
            self.ask("PUT", f"orders/{order['id']}", {"status": status})
            yield f"  then {status}", self.stock(item)

        item = self.product()
        order = self.order(item, "processing")
        line = order["line_items"][0]
        yield "types of quantity and line total", (type(line["quantity"]).__name__, type(line["total"]).__name__)
        yield "order has a key", bool(order.get("order_key"))
        self.ask("PUT", f"orders/{order['id']}", {"line_items": [{"id": line["id"], "quantity": 3}]})
        yield "stock after 2 becomes 3 through the API", self.stock(item)
        before = self.ask("GET", f"orders/{order['id']}")
        self.wait()
        same = self.ask("PUT", f"orders/{order['id']}", {"status": "processing"})
        yield "same status again moves the change time", same["date_modified_gmt"] != before["date_modified_gmt"]
        self.wait()
        refund = self.ask("POST", f"orders/{order['id']}/refunds", {"amount": "50.00", "api_refund": False})
        after = self.ask("GET", f"orders/{order['id']}")
        if isinstance(refund, str):
            yield "partial refund", refund
        else:
            yield "partial refund: status", after["status"]
            yield "partial refund: total changes", after["total"] != same["total"]
            yield "partial refund: listed", len(after["refunds"])
            yield "partial refund: moves the change time", after["date_modified_gmt"] != same["date_modified_gmt"]

        moment = after["date_modified_gmt"]
        query = {"dates_are_gmt": "true", "orderby": "modified", "order": "asc", "per_page": 100}
        found = self.ask("GET", "orders", modified_after=moment, **query)
        yield "modified_after finds the same second", found if isinstance(found, str) else any(
            o["id"] == order["id"] for o in found)
        old = self.order(item, "processing", 1)
        self.wait()
        new = self.order(item, "processing", 1)
        self.wait()
        self.ask("PUT", f"orders/{old['id']}", {"status": "on-hold"})
        listed = self.ask("GET", "orders", modified_after="2000-01-01T00:00:00", **query)
        yield "a changed order moves to the end", listed if isinstance(listed, str) else [
            o["id"] for o in listed][-2:] == [new["id"], old["id"]]
        self.wait()
        self.ask("DELETE", f"orders/{old['id']}")
        listed = self.ask("GET", "orders", modified_after="2000-01-01T00:00:00", **query)
        yield "an order in the bin is still listed", old["id"] in [o["id"] for o in listed]
        yield "an order in the bin can be read", self._status(self.ask("GET", f"orders/{old['id']}"))
        yield "a status that does not exist", self._status(self.ask("PUT", f"orders/{new['id']}", {"status": "nothing"}))
        item = self.product(stock_quantity=1)
        self.order(item, "processing", 3)
        yield "stock 1 after an order of 3", self.stock(item)

    @staticmethod
    def _status(answer):
        return answer if isinstance(answer, str) else answer["status"]


def main(arguments):
    if arguments:
        probe, shop = Probe(*arguments, wait=lambda: time.sleep(1.1)), None
    else:
        clock = Clock()
        shop = MockShop(clock)
        probe = Probe(shop.url, "ck_test", "cs_test", wait=lambda: clock.advance(2))
    for question, answer in probe.answers():
        text = answer.get("status", "created") if isinstance(answer, dict) else answer
        print(f"{question:<48} {text}")
    if shop:
        shop.close()


if __name__ == "__main__":
    main(sys.argv[1:])
