"""Items, prices and stock, ERP to shop."""
import unittest

from support import RemembersOnly, ShopCase, StockFirst

UNCLEAR = ("lost_request", "lost_response", "garbage", 500, 503, 429)


class Items(ShopCase):
    def order_arrives_before_publishing(self):
        def wait(method, path):
            if method != "POST":
                return wait
            self.shop.order(("A", 1))
        self.shop.before = wait

    def test_first_run_links_by_code_and_publishes(self):
        self.assertEqual((self.stock("A"), self.product("A")["regular_price"]), (5, "100.00"))
        self.assertSame()

    def test_nothing_changed_sends_nothing(self):
        before = self.requests("POST", "products")
        self.go()
        self.assertEqual(self.requests("POST", "products"), before)

    def test_every_unclear_answer_is_repeated_without_harm(self):
        for kind in UNCLEAR:
            with self.subTest(kind):
                self.start()
                self.client.put_item("A", on_hand=9, sale="80.00")
                self.shop.fail(kind, "POST", "products/batch", times=2)
                self.go(5)
                self.assertEqual((self.stock("A"), self.product("A")["sale_price"]), (9, "80.00"))
                self.assertSame()

    def test_pause_after_429_is_respected(self):
        self.client.put_item("A", on_hand=9)
        self.shop.fail(429, "POST", "products/batch")
        self.client.run_once()
        calls = len(self.shop.calls)
        self.client.run_once()
        self.assertEqual(len(self.shop.calls), calls)

    def test_crash_at_every_point(self):
        for point in ("before_send", "sent", "received"):
            with self.subTest(point):
                self.start()
                self.client.put_item("A", on_hand=2)
                self.crash(point, self.client.push_items)
                self.go()
                self.assertSame()

    def test_order_between_reading_orders_and_publishing_stock(self):
        """The shop sells one after we have read the orders, and our older number overwrites its stock."""
        self.client.put_item("A", on_hand=6)
        self.order_arrives_before_publishing()
        self.client.run_once()
        self.assertEqual(self.stock("A"), 6)               # wrong for one cycle: this is the known window
        self.go()
        self.assertEqual(self.stock("A"), 5)
        self.assertSame()

    def test_same_number_after_an_order_is_still_published(self):
        """One sold and one received: our number is the old one, the shop's is not."""
        for broken in (None, RemembersOnly):
            with self.subTest(broken=broken):
                self.start(client_class=broken)
                self.shop.order(("A", 1))
                self.client.put_item("A", on_hand=6)
                self.go()
                self.assertEqual(self.violations() == [], broken is None)
                self.assertEqual(self.stock("A"), 5 if broken is None else 4)

    def test_late_request_overwrites_and_the_comparison_repairs(self):
        self.client.put_item("A", on_hand=9)
        self.shop.fail("late", "POST", "products/batch")
        self.client.run_once()
        self.client.put_item("A", on_hand=1)
        self.go()
        self.shop.deliver_late()
        self.go()
        self.assertEqual(self.stock("A"), 9)               # normal cycles cannot know
        self.assertEqual(self.client.reconcile(), 1)
        self.go()
        self.assertSame()

    def test_someone_edits_the_shop(self):
        self.product("A").update(regular_price="1.00", stock_quantity=99)
        self.assertEqual(self.client.reconcile(), 1)
        self.go()
        self.assertSame()

    def test_shop_down_only_the_last_state_is_sent(self):
        self.shop.down = True
        for stock in range(20, 0, -1):
            self.client.put_item("A", on_hand=stock)
            self.client.run_once()
            self.clock.advance(60)
        self.shop.down = False
        before = self.requests("POST", "products")
        self.go()
        self.assertEqual(self.requests("POST", "products") - before, 1)
        self.assertEqual(self.stock("A"), 1)

    def test_one_bad_item_does_not_stop_the_others(self):
        self.shop.products.pop(self.product("A")["id"])
        self.client.put_item("A", on_hand=1)
        self.client.put_item("B", on_hand=1)
        self.go()
        self.assertEqual(self.stock("B"), 1)
        self.assertTrue(any(a.startswith("item A:") for a in self.client.alerts()))

    def test_no_price_is_never_published(self):
        """ACIS price selection ends with 0 when it finds nothing (BR-PRC-001)."""
        for values in ({"regular": "0"}, {"regular": None}, {"sale": "100.00"}, {"sale": "120.00"}):
            with self.subTest(values):
                self.start()
                self.client.put_item("A", **values)
                self.go()
                self.assertEqual((self.product("A")["regular_price"], self.product("A")["sale_price"]), ("100.00", ""))
                self.assertIn("item A: no valid price", self.client.alerts())

    def test_unusual_price_waits_for_a_person(self):
        self.client.put_item("A", regular="10.00")
        self.go()
        self.assertEqual(self.product("A")["regular_price"], "100.00")
        self.client.approve_price("A")
        self.go()
        self.assertEqual(self.product("A")["regular_price"], "10.00")

    def test_many_items_to_zero_wait_for_a_person(self):
        self.start([(f"S{n}", 3) for n in range(30)])
        for n in range(30):
            self.client.put_item(f"S{n}", on_hand=0)
        self.go()
        self.assertEqual(self.stock("S1"), 3)
        self.client.zeroing_approved = True
        self.go()
        self.assertEqual(self.stock("S1"), 0)

    def test_more_than_one_batch(self):
        self.start([(f"S{n}", 3) for n in range(130)])
        self.assertSame()

    def test_safety_stock_and_never_below_zero(self):
        self.start([("A", 3), ("B", 1)], safety_stock=2)
        self.assertEqual((self.stock("A"), self.stock("B")), (1, 0))

    def test_status_mode_publishes_no_quantity(self):
        self.start([("A", 3), ("B", 0)], stock_mode="status")
        self.assertEqual([(self.product(s)["stock_status"], self.stock(s)) for s in "AB"],
                         [("instock", None), ("outofstock", None)])

    def test_create_with_lost_answer_makes_one_draft(self):
        self.start(create_products=True)
        self.client.put_item("NEW", regular="50.00", on_hand=1)
        self.shop.fail("lost_response", "POST", "products")
        self.go()
        made = [p for p in self.shop.products.values() if p["sku"] == "NEW"]
        self.assertEqual([p["status"] for p in made], ["draft"])
        self.assertSame()

    def test_unknown_item_is_not_created_by_default(self):
        self.client.put_item("NEW", regular="50.00")
        self.go()
        self.assertIn("item NEW: not in the shop", self.client.alerts())
        self.shop.product("NEW", regular_price="50.00")    # a person adds it, the comparison picks it up
        self.client.reconcile()
        self.go()
        self.assertSame()

    def test_withdrawn_item_is_hidden_not_deleted(self):
        self.client.put_item("A", web=0)
        self.go()
        self.assertEqual(self.product("A")["status"], "private")
        self.client.put_item("A", web=1)
        self.go()
        self.assertEqual(self.product("A")["status"], "private")
        self.assertIn("item A: back on the web, a person publishes it in the shop", self.client.alerts())

    def test_broken_client_that_does_not_publish_after_an_order_is_caught(self):
        self.start(client_class=StockFirst)
        self.client.put_item("A", on_hand=6)
        self.order_arrives_before_publishing()
        self.go()
        self.assertNotEqual(self.violations(), [])


if __name__ == "__main__":
    unittest.main()
