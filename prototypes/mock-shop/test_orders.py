"""Orders and their status, shop to ERP and back."""
import json
import unittest

from support import SECRET, PageNumbers, ShopCase


class Orders(ShopCase):
    def alerted(self, text):
        self.assertTrue(any(text in a for a in self.client.alerts()), self.client.alerts())

    def test_order_is_taken_once_and_holds_goods(self):
        order = self.shop.order(("A", 2))
        self.go(5)
        self.assertEqual((self.order(order)["erp_no"], self.order(order)["state"]), (1, "NEW"))
        self.assertEqual((self.client.free("A"), self.stock("A")), (3, 3))
        self.assertSame()

    def test_unpaid_order_is_not_counted_twice(self):
        """The shop itself holds goods of a pending order and has not reduced the number we publish."""
        order = self.shop.order(("A", 2), status="pending")
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("WAITING", 5))
        self.shop.change(order, status="on-hold")
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("NEW", 3))
        self.assertSame()

    def test_webhook_twice_reordered_forged_and_lost(self):
        self.use_webhook()
        order = self.shop.order(("A", 1))
        self.shop.change(order, status="on-hold")
        for body, signature in reversed(self.hints * 2):
            self.assertTrue(self.client.hint(body, signature, SECRET))
        self.assertFalse(self.client.hint(self.hints[0][0], "forged", SECRET))
        self.assertEqual(len(self.client.rows("SELECT * FROM orders")), 1)
        self.shop.order(("B", 1))                          # its webhook never arrives
        self.go()
        self.assertSame()

    def test_webhook_does_not_move_the_cursor(self):
        """Otherwise an older order whose webhook was lost would never be read."""
        self.use_webhook()
        lost = self.shop.order(("A", 1))
        self.clock.advance(4000)
        self.shop.order(("B", 1))
        self.client.hint(*self.hints[-1], SECRET)
        self.go()
        self.assertIsNotNone(self.order(lost))

    def test_disabled_webhook_changes_nothing(self):
        self.use_webhook()
        self.shop.webhook.receive = lambda *args: False
        for n in range(9):
            self.shop.order(("A", 1), status="pending")
        self.assertFalse(self.shop.webhook.active)
        self.go()
        self.assertSame()

    def test_order_changed_while_pages_are_read(self):
        for broken in (None, PageNumbers):
            with self.subTest(broken=broken):
                self.start([("A", 50)], client_class=broken, page_size=3)
                orders = []
                for _ in range(9):
                    orders.append(self.shop.order(("A", 1)))
                    self.clock.advance(1000)
                self.pages = 0

                def touch(method, path):
                    self.pages += path == "orders"
                    if self.pages < 2:
                        return touch
                    self.shop.change(orders[0], status="on-hold")
                self.shop.before = touch
                self.client.run_once()
                missing = [o["id"] for o in orders if not self.order(o)]
                self.assertEqual(missing == [], broken is None, missing)

    def test_many_orders_in_one_second(self):
        for inclusive in (False, True):
            with self.subTest(inclusive=inclusive):
                self.start([("A", 50)], switches={"modified_after_inclusive": inclusive}, page_size=3)
                for _ in range(10):
                    self.shop.order(("A", 1))
                self.go()
                self.assertSame()

    def test_erp_down_for_two_days(self):
        orders = [self.shop.order(("A", 1)) for _ in range(3)]
        self.clock.advance(172800)
        self.go()
        self.assertEqual([self.order(o)["erp_no"] for o in orders], [1, 2, 3])
        self.assertSame()

    def test_more_sold_than_we_have(self):
        """The shop sold the last pieces, and so did a store."""
        order = self.shop.order(("A", 5))
        self.client.put_item("A", on_hand=1)
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("MANUAL", 0))
        self.alerted("not enough A")
        with self.assertRaises(ValueError):
            self.client.ship(self.order(order)["id"])

    def test_crash_while_an_order_is_taken(self):
        for point in ("sent", "received", "in_transaction"):
            with self.subTest(point):
                self.start()
                self.shop.order(("A", 1))
                self.crash(point, self.client.pull_orders)
                self.go()
                self.assertEqual(len(self.client.rows("SELECT * FROM reserved")), 1)
                self.assertSame()

    def test_orders_that_need_a_person(self):
        cases = {"unknown item": {"lines": [("XYZ", 1)]}, "currency": {"currency": "EUR"},
                 "unknown status": {"status": "custom-paid"}}
        for text, values in cases.items():
            with self.subTest(text):
                self.start()
                values = dict(values)
                order = self.shop.order(*values.pop("lines", [("A", 1)]), **values)
                self.go()
                self.assertEqual(self.order(order)["state"], "MANUAL")
                self.alerted(text)

    def test_total_that_does_not_add_up(self):
        order = self.shop.order(("A", 1))
        order["total"] = "99.99"
        self.go()
        self.alerted("do not add up")

    def test_price_from_the_order_is_kept(self):
        order = self.shop.order(("A", 1, "70.00"))
        self.go()
        self.assertEqual(self.order(order)["total"], "70.00")

    def test_customer_cancels_before_shipping(self):
        order = self.shop.order(("A", 2))
        self.go()
        self.shop.change(order, status="cancelled")
        self.go()
        self.assertEqual((self.order(order)["state"], self.client.free("A"), self.stock("A")), ("CLOSED", 5, 5))
        self.assertSame()

    def test_customer_cancels_after_shipping(self):
        order = self.shop.order(("A", 2))
        self.go()
        self.client.ship(self.order(order)["id"])
        self.shop.change(order, status="cancelled")
        self.go()
        self.assertEqual((order["status"], self.stock("A")), ("cancelled", 3))
        self.alerted("after we decided SHIPPED")
        self.assertSame()

    def test_changed_after_we_took_it(self):
        order = self.shop.order(("A", 1))
        self.go()
        product = self.product("B")["id"]
        self.shop.change(order, line_items=[{"product_id": product, "quantity": 2}])
        self.go()
        self.assertEqual((self.order(order)["state"], self.client.free("A"), self.client.free("B")), ("MANUAL", 5, 3))
        self.assertSame()

    def test_partial_refund_is_noticed(self):
        """Status and total stay the same, so only the refund list shows it."""
        order = self.shop.order(("A", 2))
        self.go()
        self.shop.refund(order, "50")
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")

    def test_shipped_becomes_completed_once(self):
        for kind in ("lost_request", "lost_response", 500, "garbage"):
            with self.subTest(kind):
                self.start()
                order = self.shop.order(("A", 2))
                self.go()
                self.client.ship(self.order(order)["id"])
                self.shop.fail(kind, "PUT", "orders")
                writes = self.requests("PUT", "orders")
                self.go(5)
                self.assertEqual((order["status"], self.stock("A")), ("completed", 3))
                self.assertEqual(self.requests("PUT", "orders") - writes, 1 if kind == "lost_response" else 2)
                self.assertSame()

    def test_we_cancel(self):
        order = self.shop.order(("A", 2))
        self.go()
        self.client.cancel(self.order(order)["id"])
        self.go()
        self.assertEqual((order["status"], self.stock("A")), ("cancelled", 5))
        self.assertSame()

    def test_someone_reopens_an_order_we_have_shipped(self):
        order = self.shop.order(("A", 2))
        self.go()
        self.client.ship(self.order(order)["id"])
        self.go()
        self.shop.change(order, status="processing")
        self.go()
        self.assertEqual(order["status"], "processing")    # we report it and do not fight over it
        self.alerted("after we decided SHIPPED")
        self.assertSame()

    def test_refused_key_loses_nothing(self):
        order = self.shop.order(("A", 1))
        self.go()
        self.client.ship(self.order(order)["id"])
        good, self.shop.auth = self.shop.auth, "changed"
        self.go()
        self.alerted("refuses our key")
        self.shop.auth = good
        self.go()
        self.assertEqual(order["status"], "completed")
        self.assertSame()

    def test_shop_restored_from_a_backup_reuses_numbers(self):
        old = dict(self.shop.order(("A", 1)))
        self.go()
        del self.shop.orders[old["id"]]
        self.shop.next_id = old["id"] - 1
        self.clock.advance(10)
        new = self.shop.order(("B", 1))
        self.assertEqual(new["id"], old["id"])
        self.go()
        self.assertEqual((self.order(old)["state"], self.order(new)["state"]), ("NEW", "MANUAL"))
        self.client.reconcile()
        self.alerted("we have it, the shop does not")
        self.alerted("restored from a backup")

    def test_erp_restored_from_a_backup(self):
        """Yesterday's ERP: the new order comes again, the old publication is repaired by the comparison."""
        with open(self.path, "rb") as file:
            backup = file.read()
        self.client.put_item("B", on_hand=1)
        self.shop.order(("A", 1))
        self.go()
        self.client.close()
        with open(self.path, "wb") as file:
            file.write(backup)
        self.client = self.connect()
        self.go()
        self.assertEqual(self.stock("B"), 1)
        self.client.reconcile()
        self.go()
        self.assertEqual(self.stock("B"), 5)
        self.assertSame()

    def test_only_loopback(self):
        for url in ("https://127.0.0.1:1", "http://localhost:1", "http://example.com", "http://u@127.0.0.1:1"):
            with self.subTest(url), self.assertRaises(ValueError):
                type(self.client)(":memory:", url, "k", "s", self.clock)

    def test_content_ignores_customer_data(self):
        """What we compare and keep for comparison holds no name, address or mail."""
        order = self.shop.order(("A", 1), billing={"first_name": "Invented", "email": "a@example.invalid"})
        self.go()
        self.assertNotIn("nvented", json.dumps([tuple(r) for r in self.client.rows("SELECT * FROM orders")]))
        self.shop.change(order, billing={"first_name": "Other"})
        self.go()
        self.assertEqual(self.order(order)["state"], "NEW")


if __name__ == "__main__":
    unittest.main()
