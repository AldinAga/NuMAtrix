"""A local stand-in for the part of a WooCommerce shop that the ERP touches. Loopback only, invented data.

Marks: DOC = stated by the official WooCommerce documentation; SEEN = answered so by a local WooCommerce 11.4.1;
ASSUMED = our guess. contract_probe.py asks the same questions of this mock and of a real local WooCommerce.
"""
import base64
import hashlib
import hmac
import json
import threading
from datetime import datetime, timedelta
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

EPOCH = datetime(2026, 1, 1)
API = "/wp-json/wc/v3/"
REDUCES = ("on-hold", "processing", "completed")          # DOC: stock is reduced in these states
RESTORES = ("cancelled", "pending", "failed")             # DOC for cancelled, SEEN for the others
STATUSES = ("pending", "processing", "on-hold", "completed", "cancelled", "refunded", "failed", "trash")
SWITCHES = {
    "modified_after_inclusive": False,                    # SEEN: it does not find the same second
    "webhook_failures_allowed": 5,                        # DOC is contradictory; the code of 11.4.1: the seventh
}


class Clock:
    def __init__(self):
        self.now = 0

    def advance(self, seconds):
        self.now += seconds


def iso(seconds):
    return (EPOCH + timedelta(seconds=seconds)).isoformat()


def seconds(text):
    return int((datetime.fromisoformat(text.rstrip("Z")) - EPOCH).total_seconds())


def money(value):
    return f"{Decimal(value):.2f}"


class Refusal(Exception):
    def __init__(self, status, code, message=""):
        self.status, self.body = status, {"code": code, "message": message or code, "data": {"status": status}}


class MockShop:
    def __init__(self, clock, key="ck_test", secret="cs_test", **switches):
        unknown = set(switches) - set(SWITCHES)
        if unknown:
            raise ValueError(unknown)
        self.switches = {**SWITCHES, **switches}
        self.clock, self.lock = clock, threading.RLock()
        self.auth = "Basic " + base64.b64encode(f"{key}:{secret}".encode()).decode()
        self.products, self.orders, self.next_id = {}, {}, 10
        self.calls, self.faults, self.late = [], [], []
        self.down = False
        self.before = None                                # called before each request: something happens in between
        self.webhook = None
        shop = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *args):
                pass

            def handle_any(self):
                body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
                shop.serve(self, body)

            do_GET = do_POST = do_PUT = do_DELETE = handle_any

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.server.handle_error = lambda *args: None      # a caller that dies in mid-request is part of the test
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True).start()

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    # --- transport and faults -------------------------------------------------------------------------------

    def fail(self, kind, method="", path="", times=1):
        """kind: lost_request, lost_response, late, garbage, or an HTTP status."""
        self.faults += [(kind, method, path)] * times

    def _fault(self, method, path):
        for n, (kind, m, p) in enumerate(self.faults):
            if method.startswith(m) and path.startswith(p):
                del self.faults[n]
                return kind
        return None

    def serve(self, handler, raw):
        with self.lock:
            parts = urlsplit(handler.path)
            method, path = handler.command, parts.path.removeprefix(API)
            query = {k: v[0] for k, v in parse_qs(parts.query).items()}
            if self.before:
                hook, self.before = self.before, None
                hook = hook(method, path) or None
                self.before = self.before or hook
            self.calls.append((method, path))
            fault = "lost_request" if self.down else self._fault(method, path)
            if fault == "late":
                self.late.append((method, path, query, raw))
            if fault in ("lost_request", "late"):
                return self._drop(handler)
            if isinstance(fault, int):
                return self._answer(handler, fault, {"code": "error", "message": "invented", "data": {}},
                                    {"Retry-After": "120"} if fault in (429, 503) else {})
            if fault == "garbage":
                return self._answer(handler, 200, "<html>maintenance</html>", {})
            status, body, headers = self._run(method, path, query, raw, handler.headers.get("Authorization"))
            if fault == "lost_response":
                return self._drop(handler)
            self._answer(handler, status, body, headers)

    @staticmethod
    def _drop(handler):
        handler.close_connection = True
        handler.connection.shutdown(2)

    @staticmethod
    def _answer(handler, status, body, headers):
        data = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        try:
            handler.send_response(status)
            for name, value in {"Content-Type": "application/json", "Content-Length": len(data), **headers}.items():
                handler.send_header(name, str(value))
            handler.end_headers()
            handler.wfile.write(data)
        except OSError:
            handler.close_connection = True                # the caller died; what we did stays done

    def deliver_late(self):
        """Requests that the caller has long given up on are processed now."""
        with self.lock:
            waiting, self.late = self.late, []
            for method, path, query, raw in waiting:
                self._run(method, path, query, raw, self.auth)

    def _run(self, method, path, query, raw, auth):
        try:
            if not hmac.compare_digest(auth or "", self.auth):
                raise Refusal(401, "woocommerce_rest_cannot_view")
            body = json.loads(raw) if raw else {}
            return self._route(method, path.strip("/").split("/"), query, body)
        except Refusal as refusal:
            return refusal.status, refusal.body, {}

    def _route(self, method, path, query, body):
        kind = path[0]
        if kind not in ("products", "orders"):
            raise Refusal(404, "rest_no_route")
        store = self.products if kind == "products" else self.orders
        save = self._save_product if kind == "products" else self._save_order
        if path[1:] == ["batch"] and method == "POST":
            return 200, self._batch(store, save, body), {}
        if len(path) == 1 and method == "GET":
            return self._list(kind, store, query)
        if len(path) == 1 and method == "POST":
            return 201, save(None, body), {}
        if len(path) == 2 and path[1].isdigit():
            row = store.get(int(path[1]))
            if not row:
                raise Refusal(404, f"woocommerce_rest_{kind[:-1]}_invalid_id")
            if method in ("PUT", "POST"):
                row = save(row, body)
            elif method == "DELETE" and kind == "orders":  # SEEN: to the bin; no longer listed, still readable
                row["status"] = "trash"
            return 200, row, {}
        if kind == "orders" and path[2:] == ["refunds"] and method == "POST" and int(path[1]) in store:
            return 201, self.refund(store[int(path[1])], body["amount"])["refunds"][-1], {}
        raise Refusal(404, "rest_no_route")

    def _batch(self, store, save, body):
        if sum(len(body.get(k, [])) for k in ("create", "update", "delete")) > 100:            # DOC
            raise Refusal(413, "woocommerce_rest_request_entity_too_large")
        answer = {}
        for action in ("create", "update"):
            for entry in body.get(action, []):
                try:
                    row = store.get(entry.get("id")) if action == "update" else None
                    if action == "update" and not row:
                        raise Refusal(400, "woocommerce_rest_product_invalid_id")
                    result = save(row, {k: v for k, v in entry.items() if k != "id"})
                except Refusal as refusal:                 # one bad entry does not stop the others
                    result = {"id": entry.get("id", 0), "error": refusal.body}
                answer.setdefault(action, []).append(result)
        return json.loads(json.dumps(answer))

    def _list(self, kind, store, query):
        rows = [r for r in store.values() if r["status"] != "trash"]
        if "sku" in query:
            wanted = [s.strip().lower() for s in query["sku"].split(",")]
            rows = [r for r in rows if r["sku"].lower() in wanted]
        if "include" in query:
            rows = [r for r in rows if str(r["id"]) in query["include"].split(",")]
        if "after" in query:
            rows = [r for r in rows if r["date_created_gmt"] > query["after"]]
        if "before" in query:
            rows = [r for r in rows if r["date_created_gmt"] < query["before"]]
        if "modified_after" in query:
            limit = seconds(query["modified_after"]) - self.switches["modified_after_inclusive"]
            rows = [r for r in rows if seconds(r["date_modified_gmt"]) > limit]
        key = (lambda r: (r["date_modified_gmt"], r["id"])) if query.get("orderby") == "modified" else (
            lambda r: r["id"])
        rows.sort(key=key, reverse=query.get("order", "desc") == "desc")
        size, page = int(query.get("per_page", 10)), int(query.get("page", 1))
        if size > 100:
            raise Refusal(400, "rest_invalid_param")
        pages = -(-len(rows) // size)
        return 200, rows[(page - 1) * size:page * size], {"X-WP-Total": len(rows), "X-WP-TotalPages": pages}

    # --- products -------------------------------------------------------------------------------------------

    def _save_product(self, row, body):
        sku = body.get("sku", row["sku"] if row else "")
        if sku and any(p["sku"].lower() == sku.lower() and p is not row for p in self.products.values()):
            raise Refusal(400, "product_invalid_sku")
        new = dict(row or {"id": self._id(), "name": "", "sku": "", "status": "publish", "regular_price": "",
                           "sale_price": "", "date_on_sale_from_gmt": None, "date_on_sale_to_gmt": None,
                           "backorders": "no", "manage_stock": False, "stock_quantity": None,
                           "stock_status": "instock"})
        new.update(body)
        if new["sale_price"] and Decimal(new["sale_price"]) >= Decimal(new["regular_price"] or 0):
            new["sale_price"] = ""                         # SEEN: silently dropped, no error
        if new["manage_stock"]:
            new["stock_quantity"] = int(new["stock_quantity"] or 0)
            new["stock_status"] = "instock" if new["stock_quantity"] > 0 else "outofstock"
        else:
            new["stock_quantity"] = None
        new["date_modified_gmt"] = iso(self.clock.now)
        row = row if row is not None else {}
        row.clear()
        row.update(new)
        self.products[row["id"]] = row
        return row

    def _id(self):
        self.next_id += 1
        return self.next_id

    def _move_stock(self, order, sign):
        for line in order["line_items"]:
            product = self.products.get(line["product_id"])
            if product and product["manage_stock"]:
                product["stock_quantity"] += sign * line["quantity"]
                product["stock_status"] = "instock" if product["stock_quantity"] > 0 else "outofstock"

    # --- orders ---------------------------------------------------------------------------------------------

    def _save_order(self, row, body):
        if body.get("status", "pending") not in STATUSES and not body["status"].startswith("custom-"):
            raise Refusal(400, "rest_invalid_param")
        topic = "order.updated" if row else "order.created"
        if row is None:
            number = self._id()
            row = {"id": number, "number": str(number), "order_key": f"wc_order_{number}_{self.clock.now}",
                   "status": "pending", "currency": "RSD", "date_created_gmt": iso(self.clock.now),
                   "shipping_total": "0.00", "shipping_tax": "0.00", "total_tax": "0.00", "fee_lines": [],
                   "payment_method": "bacs", "date_paid_gmt": None, "billing": {}, "line_items": [], "refunds": [],
                   "total": "0.00", "_reduced": False}
            self.orders[number] = row
        for name in ("status", "currency", "billing", "shipping_total", "shipping_tax", "fee_lines", "payment_method",
                     "date_paid_gmt"):
            row[name] = body.get(name, row[name])
        if "line_items" in body:
            if row["_reduced"]:
                self._move_stock(row, +1)
            old = {line["id"]: line for line in row["line_items"]}
            row["line_items"] = [self._line({**old.get(line.get("id"), {}), **line}) for line in body["line_items"]]
            if row["_reduced"]:
                self._move_stock(row, -1)
        row["total"] = money(sum(Decimal(l["total"]) + Decimal(l["total_tax"])
                                 for l in row["line_items"] + row["fee_lines"])
                             + Decimal(row["shipping_total"]) + Decimal(row["shipping_tax"]))
        reduce = row["status"] in REDUCES or row["_reduced"] and row["status"] not in RESTORES
        if reduce != row["_reduced"]:
            self._move_stock(row, -1 if reduce else +1)
            row["_reduced"] = reduce
        row["date_modified_gmt"] = iso(self.clock.now)
        if self.webhook:
            self.webhook.fire(topic, row)
        return row

    def refund(self, order, amount):
        """Part of the money back: neither the status nor the total of the order changes."""
        with self.lock:
            self.orders[order["id"]]["refunds"].append({"id": self._id(), "total": f"-{money(amount)}"})
            return self._save_order(self.orders[order["id"]], {})

    def _line(self, line):
        product = self.products.get(line.get("product_id")) or {"id": 0, "sku": "", "name": line.get("name", "")}
        price = product.get("sale_price") or product.get("regular_price") or "0"
        return {"id": self._id(), "product_id": product["id"], "sku": product["sku"], "name": product["name"],
                "quantity": line["quantity"], "total_tax": money(line.get("total_tax", 0)),
                "total": money(line.get("total", Decimal(price) * line["quantity"]))}

    # What people do in the shop, without the network.

    def product(self, sku, **values):
        with self.lock:
            return self._save_product(None, {"sku": sku, "name": sku, **values})

    def order(self, *lines, status="processing", **values):
        """lines: (sku, quantity) or (sku, quantity, total)"""
        with self.lock:
            by_sku = {p["sku"]: p["id"] for p in self.products.values()}
            items = [{"product_id": by_sku.get(l[0], 0), "name": l[0], "quantity": l[1],
                      **({"total": l[2]} if len(l) > 2 else {})} for l in lines]
            return self._save_order(None, {"status": status, "line_items": items, **values})

    def change(self, order, **values):
        with self.lock:
            return self._save_order(self.orders[order["id"]], values)


class Webhook:
    """DOC: signed body, disabled after consecutive failures. DOC is silent on repeats; none are made here."""

    def __init__(self, shop, secret, receive):
        self.shop, self.secret, self.receive = shop, secret, receive
        self.failures, self.active = 0, True

    def fire(self, topic, row):
        if not self.active:
            return
        body = json.dumps(row).encode()
        signature = base64.b64encode(hmac.new(self.secret.encode(), body, hashlib.sha256).digest()).decode()
        if self.receive(topic, body, signature):
            self.failures = 0
            return
        if self.failures > self.shop.switches["webhook_failures_allowed"]:
            self.active = False
        self.failures += 1
