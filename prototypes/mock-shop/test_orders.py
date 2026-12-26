"""Orders and their status, shop to ERP and back."""
import base64
import hashlib
import hmac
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
        self.shop.order(("B", 1))
        self.go()
        orders = [self.shop.order(("A", 1)) for _ in range(3)]
        self.clock.advance(172800)
        self.go()
        self.assertEqual([self.order(o)["erp_no"] for o in orders], [2, 3, 4])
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

    def test_a_store_sells_what_a_web_order_holds(self):
        order = self.shop.order(("A", 2))
        self.go()
        self.client.put_item("A", on_hand=1)
        with self.assertRaises(ValueError):
            self.client.ship(self.order(order)["id"])
        self.assertEqual(self.order(order)["state"], "MANUAL")
        self.alerted("not enough A")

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
        self.assertEqual((self.order(order)["total"], self.order(order)["state"]), ("70.00", "MANUAL"))
        self.alerted("was not offered at this price")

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
                self.assertFalse([a for a in self.client.alerts() if "could not set" in a])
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

    # --- found by the independent review ---

    def shop_backup(self):
        return json.loads(json.dumps(list(self.shop.orders.values())))

    def shop_restore(self, backup):
        self.shop.orders = {o["id"]: o for o in backup}

    def test_restored_shop_brings_back_a_cancelled_order(self):
        order = self.shop.order(("A", 2))
        self.go()
        backup = self.shop_backup()
        self.shop.change(order, status="cancelled")
        self.go()
        self.shop_restore(backup)
        self.go()
        self.client.reconcile()
        self.go()
        self.assertEqual((self.order(order)["state"], self.client.free("A")), ("MANUAL", 3))
        self.alerted("went back to an older state")
        self.assertSame()

    def test_restored_shop_forgets_a_shipped_order(self):
        order = self.shop.order(("A", 2))
        self.go()
        backup = self.shop_backup()
        self.client.ship(self.order(order)["id"])
        self.go()
        self.shop_restore(backup)
        self.client.reconcile()
        self.alerted("processing in the shop after we decided SHIPPED")
        self.assertSame()

    def test_erp_restored_without_its_decision(self):
        order = self.shop.order(("A", 2))
        self.go()
        with open(self.path, "rb") as file:
            backup = file.read()
        self.client.ship(self.order(order)["id"])
        self.go()
        self.client.close()
        with open(self.path, "wb") as file:
            file.write(backup)
        self.client = self.connect()
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")
        self.alerted("completed in the shop without our decision")

    def test_change_hidden_behind_pending_or_cancelled(self):
        for between in ("pending", "cancelled"):
            with self.subTest(between):
                self.start()
                order = self.shop.order(("A", 1))
                self.go()
                self.shop.change(order, status=between)
                self.go()
                self.alerted("the reservation is released")
                self.shop.change(order, line_items=[{"product_id": self.product("B")["id"], "quantity": 4}])
                self.go()
                self.shop.change(order, status="processing")
                self.go()
                self.assertEqual((self.order(order)["state"], self.order(order)["erp_no"]), ("MANUAL", 1))
                self.alerted("changed in the shop after we took it over")
                self.assertSame()

    def test_orders_from_before_the_connection(self):
        """The goods of a finished one left long ago; an open one still holds them, whether it changes or not."""
        self.start(orders_from="2026-01-02T00:00:00")
        done = self.shop.order(("A", 3), status="completed")
        still_open = self.shop.order(("A", 1))
        self.clock.advance(100000)
        self.client.db.execute("DELETE FROM cursor")       # the connection starts only now
        self.shop.change(done, status="completed")
        self.go()
        self.assertEqual((self.order(done)["state"], self.order(still_open)["state"]), ("OLD", "MANUAL"))
        self.assertEqual((self.client.free("A"), self.stock("A")), (4, 4))
        self.alerted(f"order {still_open['id']}: open since before the connection")

    def test_refund_before_the_first_reading(self):
        order = self.shop.order(("A", 2))
        self.shop.refund(order, "100")
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")
        self.client.settle_order(self.order(order)["id"], {"A": 1})
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("NEW", 4))
        self.client.ship(self.order(order)["id"])
        self.go()
        self.assertEqual((self.client.free("A"), self.stock("A")), (4, 4))

    def test_every_refund_is_said(self):
        order = self.shop.order(("A", 2))
        self.go()
        self.client.ship(self.order(order)["id"])
        self.go()
        for amount in ("20", "180"):
            before = len(self.client.alerts())
            self.shop.refund(order, amount)
            self.go()
            self.assertGreater(len(self.client.alerts()), before)
        self.assertEqual(len(self.client.rows("SELECT * FROM events WHERE kind='REFUND'")), 2)

    def test_paid_and_refunded_between_two_readings(self):
        self.shop.order(("A", 1), status="refunded", date_paid_gmt="2026-01-01T00:05:00")
        self.go()
        self.alerted("money had been paid")
        self.assertEqual([r["kind"] for r in self.client.rows("SELECT * FROM events")], ["PAID"])

    def test_payment_that_arrives_later(self):
        order = self.shop.order(("A", 1), status="on-hold")
        self.go()
        self.shop.change(order, status="processing", date_paid_gmt="2026-01-02T00:00:00")
        self.go()
        self.assertEqual(self.client.one("SELECT detail FROM events")["detail"], "bacs 2026-01-02T00:00:00")
        self.client.cancel(self.order(order)["id"])
        self.alerted("return the money")

    def test_vat_is_checked(self):
        """An order of 120.00 with VAT; the line amount is without it."""
        for vat, state in (("20.00", "NEW"), ("0.00", "MANUAL"), ("10.00", "MANUAL")):
            with self.subTest(vat):
                self.start([], shop_adds_vat=True)
                product = self.shop.product("A", regular_price="120.00")
                self.client.put_item("A", regular="120.00", on_hand=5)
                self.go()
                order = self.shop._save_order(None, {"status": "processing", "line_items": [
                    {"product_id": product["id"], "quantity": 1, "total": "100.00", "total_tax": vat}]})
                self.go()
                self.assertEqual(self.order(order)["state"], state)

    def test_delivery_needs_a_service_item(self):
        for item, state in ((None, "MANUAL"), ("DELIVERY", "NEW")):
            with self.subTest(item):
                self.start(shipping_item=item)
                order = self.shop.order(("A", 1), shipping_total="30.00")
                self.go()
                self.assertEqual(self.order(order)["state"], state)

    def test_discount_line_needs_a_person(self):
        order = self.shop.order(("A", 1), fee_lines=[{"total": "-10.00", "total_tax": "0.00"}])
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")

    def test_price_changed_just_before_the_order(self):
        """The customer had the page open; both prices were offered around that time."""
        self.client.put_item("A", regular="110.00")
        self.go(1)
        order = self.shop.order(("A", 1, "100.00"))
        self.go()
        self.assertEqual(self.order(order)["state"], "NEW")

    def test_older_answer_that_comes_late(self):
        order = self.shop.order(("A", 1), status="on-hold")
        old = json.loads(json.dumps(order))
        self.clock.advance(10)
        self.shop.change(order, status="processing")
        self.go()
        self.client.apply(old)
        self.assertEqual(self.order(order)["status"], "processing")

    def test_order_that_becomes_visible_late(self):
        """Its change time lies before the last one we read; the overlap finds it."""
        late = self.shop.order(("A", 1))
        self.clock.advance(60)
        self.shop.order(("B", 1))
        hidden = self.shop.orders.pop(late["id"])
        self.go(1, 1)
        self.shop.orders[late["id"]] = hidden
        self.go(1, 1)
        self.assertIsNotNone(self.order(late))

    def test_state_is_never_written_to_another_order(self):
        order = self.shop.order(("A", 1))
        self.go()
        self.client.ship(self.order(order)["id"])
        self.shop.orders[order["id"]] = {**order, "order_key": "another"}
        self.client.push_statuses()
        self.assertEqual(self.shop.orders[order["id"]]["status"], "processing")
        self.alerted("could not set")

    def test_comparison_finds_an_order_that_reading_missed(self):
        order = self.shop.order(("A", 1))
        self.client.db.execute("INSERT OR REPLACE INTO cursor VALUES(1, '2026-06-01T00:00:00')")
        self.go()
        self.assertIsNone(self.order(order))
        self.client.reconcile()
        self.assertIsNotNone(self.order(order))

    def test_order_that_cannot_be_read(self):
        bad = self.shop.order(("A", 1))
        bad["total"] = "abc"
        good = self.shop.order(("B", 1))
        self.go()
        self.alerted(f"order {bad['id']}: cannot be read")
        self.assertIsNotNone(self.order(good))

    def test_signed_nonsense(self):
        sign = base64.b64encode(hmac.new(SECRET.encode(), b"webhook_id=1", hashlib.sha256).digest()).decode()
        self.assertTrue(self.client.hint(b"webhook_id=1", sign, SECRET))

    def test_crash_while_the_state_is_sent(self):
        for point in ("sent", "received"):
            with self.subTest(point):
                self.start()
                order = self.shop.order(("A", 1))
                self.go()
                self.client.ship(self.order(order)["id"])
                self.crash(point, self.client.push_statuses)
                self.go()
                self.assertEqual(order["status"], "completed")
                self.assertSame()

    # --- found by the second review ---

    def count(self, text):
        return sum(text in a for a in self.client.alerts())

    def test_payment_after_we_cancelled(self):
        order = self.shop.order(("A", 1), status="on-hold")
        self.go()
        self.client.cancel(self.order(order)["id"])
        self.shop.change(order, status="processing", date_paid_gmt="2026-01-02T00:00:00")
        self.go()
        self.assertEqual(order["status"], "cancelled")
        self.alerted("the payment arrived after we had cancelled")

    def test_second_shortage_is_said_again(self):
        order = self.shop.order(("A", 5))
        self.client.put_item("A", on_hand=1)
        self.go()
        self.client.put_item("A", on_hand=10)
        self.client.settle_order(self.order(order)["id"], {"A": 5})
        self.go()
        self.assertEqual(self.order(order)["state"], "NEW")
        before = self.count("not enough A")
        self.client.put_item("A", on_hand=2)
        self.go()
        self.assertEqual((self.order(order)["state"], self.count("not enough A")), ("MANUAL", before + 1))

    def test_refused_key_is_said_again(self):
        good = self.shop.auth
        for times in (1, 2):
            self.shop.auth = "changed"
            self.go()
            self.shop.auth = good
            self.go()
            self.assertEqual(self.count("refuses our key"), times)

    def test_a_person_cannot_settle_with_nonsense(self):
        order = self.shop.order(("A", 1), ("XYZ", 1))
        self.go()
        number = self.order(order)["id"]
        for lines in ({"XYZ": 1}, {"AA": 1}, {"A": -1}, {"A": 1.5}, {"A": 2}, {"B": 1}):
            with self.subTest(lines), self.assertRaises(ValueError):
                self.client.settle_order(number, lines)
        self.client.settle_order(number, {"A": 1, "B": 1}, more_than_ordered=True)
        self.client.ship(number)
        self.assertEqual((self.client.free("A"), self.client.free("B")), (4, 4))

    def test_price_typed_in_the_shop_is_not_our_offer(self):
        for typed in ("10.00", "90.00"):
            with self.subTest(typed):
                self.start()
                self.clock.advance(4000)
                self.product("A")["regular_price"] = typed
                orders = [self.shop.order(("A", 1))]
                self.go()
                self.product("A")["regular_price"] = typed
                orders.append(self.shop.order(("A", 1)))
                self.go()
                self.assertEqual([self.order(o)["state"] for o in orders], ["MANUAL"] * 2)
                self.assertEqual(self.product("A")["regular_price"], "100.00")
                self.assertEqual(self.count("the shop had another price"), 2)

    def test_both_prices_of_a_dated_sale(self):
        self.client.put_item("A", sale="80", sale_from="2026-01-02T00:00:00", sale_to="2026-01-03T00:00:00")
        self.go()
        for hour, price, state in ((2, "100", "NEW"), (2, "80", "MANUAL"), (30, "80", "NEW"), (30, "100", "MANUAL"),
                                   (72, "80", "MANUAL"), (72, "100", "NEW")):
            with self.subTest(hour=hour, price=price):
                self.clock.now = hour * 3600
                order = self.shop.order(("B", 1), ("A", 1, price))
                self.client.put_item("A", on_hand=50)
                self.client.put_item("B", on_hand=50)
                self.go(1, 0)
                self.assertEqual(self.order(order)["state"], state)

    def test_old_price_counts_until_the_new_one_arrived(self):
        self.client.put_item("A", regular="110")
        self.shop.fail("lost_request", "POST", "products/batch")
        self.client.run_once()
        self.clock.advance(5000)
        old = self.shop.order(("A", 1))
        self.clock.advance(1)
        self.go()
        self.assertEqual((self.order(old)["total"], self.order(old)["state"]), ("100.00", "NEW"))
        self.assertEqual(self.product("A")["regular_price"], "110.00")

    def test_price_whose_answer_was_lost_counts(self):
        self.client.put_item("A", regular="110")
        self.shop.fail("lost_response", "POST", "products/batch")
        self.client.run_once()
        self.clock.advance(5000)
        order = self.shop.order(("A", 1))
        self.go()
        self.assertEqual((self.order(order)["total"], self.order(order)["state"]), ("110.00", "NEW"))

    def test_reused_number_that_starts_as_pending(self):
        old = self.shop.order(("A", 1))
        self.go()
        del self.shop.orders[old["id"]]
        self.shop.next_id = old["id"] - 1
        new = self.shop.order(("B", 1), status="pending")
        self.go()
        self.shop.change(new, status="processing")
        self.go()
        self.assertEqual(self.order(new)["state"], "MANUAL")

    def test_cancelled_and_back_with_the_same_content(self):
        order = self.shop.order(("A", 1))
        self.go()
        self.shop.change(order, status="cancelled")
        self.go()
        self.shop.change(order, status="processing")
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")
        self.alerted("came back after its reservation was released")
        self.shop.change(order, status="on-hold")          # still a matter for the person
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")

    def test_negative_quantity_never_adds_stock(self):
        order = self.shop.order(("A", 1), ("B", -3, "-300.00"))
        self.go()
        self.assertEqual((self.order(order)["state"], self.client.free("B")), ("MANUAL", 5))

    def test_vat_on_delivery(self):
        for vat, state in (("6.00", "NEW"), ("0.00", "MANUAL"), ("600.00", "MANUAL")):
            with self.subTest(vat):
                self.start([], shop_adds_vat=True, shipping_item="DELIVERY")
                product = self.shop.product("A", regular_price="120.00")
                self.client.put_item("A", regular="120.00", on_hand=5)
                self.go()
                order = self.shop._save_order(None, {
                    "status": "processing", "shipping_total": "30.00", "shipping_tax": vat, "line_items": [
                        {"product_id": product["id"], "quantity": 1, "total": "100.00", "total_tax": "20.00"}]})
                self.go()
                self.assertEqual(self.order(order)["state"], state)

    # --- found by the third review ---

    def test_an_edit_ends_what_a_person_settled(self):
        """Also when the order later looks again as it did then: other goods must not stay reserved."""
        order = self.shop.order(("A", 1), ("XYZ", 1))
        lines = order["line_items"]
        self.go()
        self.client.settle_order(self.order(order)["id"], {"A": 1})
        self.go()
        self.shop.change(order, line_items=[{"product_id": self.product("B")["id"], "quantity": 2}])
        self.go()
        self.assertEqual((self.client.free("A"), self.client.free("B")), (5, 3))
        self.shop.change(order, line_items=lines)
        self.go()
        self.assertEqual((self.client.free("A"), self.client.free("B")), (4, 5))
        self.assertEqual((self.order(order)["state"], self.stock("B")), ("MANUAL", 5))

    def test_back_to_the_first_content_after_a_settlement(self):
        order = self.shop.order(("A", 1), ("B", 1))
        first = order["line_items"]
        self.go()
        self.shop.change(order, line_items=[{"product_id": self.product("A")["id"], "quantity": 2}])
        self.go()
        self.client.settle_order(self.order(order)["id"], {"A": 1})
        self.go()
        self.shop.change(order, line_items=first)
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")
        self.alerted("changed in the shop after a person settled it")

    def test_settled_goods_that_were_not_ordered_are_published_again(self):
        for end in ("cancelled", "refund", "other settlement"):
            with self.subTest(end):
                self.start()
                order = self.shop.order(("A", 2), ("XYZ", 1))
                self.go()
                number = self.order(order)["id"]
                self.client.settle_order(number, {"A": 1, "B": 2}, more_than_ordered=True)
                self.go()
                self.assertEqual(self.stock("B"), 3)
                if end == "cancelled":
                    self.shop.change(order, status="cancelled")
                elif end == "refund":
                    self.shop.refund(order, "1.00")
                self.go()
                if end == "other settlement":
                    self.shop.change(order, status="on-hold")
                    self.client.db.execute("UPDATE orders SET state='MANUAL'")
                    self.client.settle_order(number, {"A": 1})
                    self.go()
                self.assertEqual(self.stock("B"), 5)

    def old_open_order(self):
        self.start(orders_from="2026-01-05T00:00:00")
        order = self.shop.order(("A", 2))
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("MANUAL", 3))
        return order

    def test_comparison_sees_old_open_orders(self):
        order = self.old_open_order()
        self.client.reconcile()
        self.assertEqual(self.count("the shop does not"), 0)
        del self.shop.orders[order["id"]]
        self.client.reconcile()
        self.assertEqual(self.count("the shop does not"), 1)

    def test_old_open_order_after_a_restore_of_the_shop(self):
        order = self.old_open_order()
        before = dict(order)
        self.clock.advance(100)
        self.shop.change(order, status="cancelled")
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("CLOSED", 5))
        order.update(before)
        self.client.reconcile()
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("MANUAL", 3))
        self.alerted("the shop went back to an older state")

    def test_order_between_the_first_run_and_the_moment_of_connection(self):
        self.start(orders_from="2026-01-05T00:00:00")
        self.go()
        order = self.shop.order(("A", 2))
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("MANUAL", 3))

    def test_order_paid_during_a_long_first_reading(self):
        self.start(orders_from="2026-01-05T00:00:00", page_size=1)
        self.client.db.execute("DELETE FROM cursor")
        orders = [self.shop.order(("A", 2), status="pending") for _ in range(3)]
        reads = []

        def slow(method, path):
            if path == "orders":
                reads.append(path)
                if len(reads) == 3:
                    self.shop.change(orders[0], status="processing")
                    self.clock.advance(1000)
            return slow if len(reads) < 3 else None
        self.shop.before = slow
        self.go()
        self.assertEqual((self.order(orders[0])["state"], self.stock("A")), ("MANUAL", 3))

    def test_order_put_in_the_bin(self):
        """The list no longer shows it, but it can still be read by its number."""
        order = self.shop.order(("A", 2))
        self.go()
        self.client.call("DELETE", f"orders/{order['id']}")
        self.go()
        self.assertEqual(self.order(order)["state"], "NEW")
        self.client.reconcile()
        self.go()
        self.assertEqual((self.order(order)["state"], self.stock("A")), ("CLOSED", 5))
        self.alerted("trash in the shop, the reservation is released")

    def test_line_without_a_code_can_be_settled(self):
        order = self.shop.order(("A", 1), ("XYZ", 1))
        order["line_items"][1]["sku"] = None
        self.go()
        self.client.settle_order(self.order(order)["id"], {"A": 1})
        self.assertEqual((self.order(order)["state"], self.client.free("A")), ("NEW", 4))

    def test_one_code_written_in_two_ways(self):
        order = self.shop.order(("A", 1), ("XYZ", 1))
        self.go()
        with self.assertRaises(ValueError):
            self.client.settle_order(self.order(order)["id"], {"A": 1, "a": 1})

    def test_unreadable_order_is_said_again(self):
        order = self.shop.order(("A", 1))
        for times in (1, 2):
            self.shop.change(order, status="on-hold")
            order["line_items"][0]["total"] = "abc"
            self.go()
            order["line_items"][0]["total"] = "100.00"
            self.shop.change(order, status="processing")
            self.go()
            self.assertEqual(self.count("cannot be read"), times)

    def test_forty_pieces_a_cent_cheaper(self):
        self.client.put_item("A", on_hand=50)
        self.go()
        order = self.shop.order(("A", 40, "3999.60"))
        self.go()
        self.assertEqual(self.order(order)["state"], "MANUAL")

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
