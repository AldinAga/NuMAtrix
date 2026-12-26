"""Items, prices and stock, ERP to shop."""
import unittest

from mock_shop import Refusal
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
        self.assertIn("item A: for the web, but private in the shop", self.client.alerts())

    # --- found by the independent review ---

    def alerted(self, text):
        self.assertTrue(any(text in a for a in self.client.alerts()), self.client.alerts())

    def test_reservations_of_the_stores_count(self):
        self.client.put_item("A", on_hand=10, held_elsewhere=3)
        self.go()
        self.assertEqual(self.stock("A"), 7)

    def test_held_price_does_not_hold_the_stock(self):
        self.client.put_item("A", regular="200.00")
        self.go()
        self.client.put_item("A", on_hand=0)
        self.go()
        self.assertEqual((self.stock("A"), self.product("A")["regular_price"]), (0, "100.00"))
        self.assertSame()

    def test_approval_belongs_to_the_price(self):
        self.client.put_item("A", regular="200.00")
        self.go()
        self.client.approve_price("A")
        self.shop.order(("A", 1))
        self.go()
        self.assertEqual(self.product("A")["regular_price"], "200.00")
        self.client.put_item("A", regular="900.00")
        self.go()
        self.assertEqual(self.product("A")["regular_price"], "200.00")

    def test_struck_through_price_is_watched_too(self):
        self.client.put_item("A", sale="80")
        self.go()
        self.client.put_item("A", regular="1000")
        self.go()
        self.assertEqual(self.product("A")["regular_price"], "100.00")
        self.alerted("needs a person")

    def test_rounding_comes_before_the_check(self):
        self.client.put_item("A", regular="120.125")
        self.client.put_item("B", regular="0.004")
        self.go()
        self.assertEqual((self.product("A")["regular_price"], self.product("B")["regular_price"]), ("120.13", "100.00"))
        self.alerted("item B: no valid price")

    def test_sale_dates_go_to_the_shop(self):
        """Then a sale ends on time also when the ERP is down."""
        self.client.put_item("A", sale="80", sale_to="2026-02-01T00:00:00")
        self.go()
        self.assertEqual(self.product("A")["date_on_sale_to_gmt"], "2026-02-01T00:00:00")
        self.product("A")["date_on_sale_to_gmt"] = None
        self.assertEqual(self.client.reconcile(), 1)

    def test_strange_values_do_not_stop_the_others(self):
        self.shop.product("Z", regular_price="0")
        self.client.put_item("Z", regular="50", on_hand=1)
        self.client.put_item("A", regular="abc")
        self.client.put_item("B", on_hand=1)
        self.go()
        self.assertEqual((self.stock("B"), self.product("Z")["regular_price"]), (1, "50.00"))
        self.alerted("item A:")

    def test_comparison_sees_price_alone(self):
        self.product("A")["regular_price"] = "90.00"
        self.assertEqual(self.client.reconcile(), 1)
        self.alerted("the shop had other values")

    def test_hidden_item_made_public_again(self):
        self.client.put_item("A", web=0)
        self.go()
        self.product("A")["status"] = "publish"
        self.client.reconcile()
        self.go()
        self.assertEqual(self.product("A")["status"], "private")

    def test_product_number_reused_after_a_restore(self):
        a = self.product("A")
        del self.shop.products[a["id"]]
        self.shop.next_id, following = a["id"] - 1, self.shop.next_id
        other = self.shop.product("X", regular_price="900.00")
        self.shop.next_id = following
        self.assertEqual(other["id"], a["id"])
        self.client.put_item("X", regular="900.00", on_hand=2)
        self.client.put_item("A", on_hand=4)
        self.go()
        self.assertEqual((other["regular_price"], other["stock_quantity"]), ("900.00", 2))
        self.shop.product("A", regular_price="100.00")     # made again by a person
        self.client.reconcile()
        self.go()
        self.assertEqual(self.stock("A"), 4)
        self.assertSame()

    def test_first_connection_with_an_empty_erp(self):
        self.start([])
        for n in range(30):
            self.shop.product(f"S{n}", regular_price="100.00", manage_stock=True, stock_quantity=3)
            self.client.put_item(f"S{n}", regular="100.00", on_hand=0)
        self.go()
        self.assertEqual(self.stock("S1"), 3)
        self.alerted("would disappear at once")

    def test_mass_withdrawal_is_stopped(self):
        self.start([(f"S{n}", 3) for n in range(30)])
        for n in range(30):
            self.client.put_item(f"S{n}", web=0)
        self.go()
        self.assertEqual(self.product("S1")["status"], "publish")

    def test_code_twice_in_the_shop(self):
        first = self.shop.product("NEW", regular_price="50.00")
        self.shop.products[999] = {**first, "id": 999}     # an import can do this
        self.client.put_item("NEW", regular="50.00")
        self.go()
        self.alerted("item NEW: the shop has it 2 times")

    def test_change_while_the_answer_is_on_its_way(self):
        self.client.put_item("A", on_hand=4)
        hook = self.client.hook

        def change(point):
            hook(point)
            if point == "received" and self.shop.calls[-1][0] == "POST" and not changed:
                changed.append(1)
                self.client.put_item("A", on_hand=2)
        changed, self.client.hook = [], change
        self.go()
        self.assertEqual(self.stock("A"), 2)

    def test_quantity_needs_orders(self):
        with self.assertRaises(ValueError):
            self.start(orders_from=None)
        self.settings["orders_from"] = "2026-01-01T00:00:00"

    # --- found by the second review ---

    def count(self, text):
        return sum(text in a for a in self.client.alerts())

    def test_a_problem_that_returns_is_said_again(self):
        for times in (1, 2):
            self.client.put_item("A", regular="0")
            self.go()
            self.client.put_item("A", regular="100")
            self.go()
            self.client.put_item("A", regular="200")
            self.go()
            self.client.put_item("A", regular="100")
            self.go()
            self.assertEqual((self.count("no valid price"), self.count("needs a person")), (times, times))

    def test_the_brake_speaks_every_time(self):
        self.start([(f"S{n}", 3) for n in range(30)])
        for times in (1, 2):
            for stock in (0, 3):
                for n in range(30):
                    self.client.put_item(f"S{n}", on_hand=stock)
                self.go()
            self.assertEqual(self.count("would disappear at once"), times)

    def test_public_but_not_for_the_web(self):
        product = self.shop.product("W", regular_price="1.00")
        self.client.put_item("W", web=0)
        self.go()
        self.client.reconcile()
        self.go()
        self.assertEqual(product["status"], "private")
        self.assertSame()

    def test_second_product_with_a_linked_code(self):
        self.shop.products[999] = {**self.product("A"), "id": 999}
        self.client.reconcile()
        self.alerted("item A: the shop has it 2 times")

    def test_an_approval_is_not_for_later(self):
        self.client.put_item("A", regular="40")
        self.go()
        self.client.approve_price("A")
        self.go()
        for price in ("55", "80", "100"):
            self.client.put_item("A", regular=price)
            self.go()
        self.client.put_item("A", regular="40")
        self.go()
        self.assertEqual(self.product("A")["regular_price"], "100.00")

    def test_a_sale_that_is_over_is_not_sent_again(self):
        self.client.put_item("A", sale="80", sale_to="2026-01-02T00:00:00")
        self.go()
        self.clock.advance(200000)
        self.product("A").update(sale_price="", date_on_sale_to_gmt=None)
        self.assertEqual(self.client.reconcile(), 0)

    def test_unreadable_price_in_the_shop(self):
        self.product("A")["regular_price"] = "abc"
        self.client.put_item("A", on_hand=1)
        self.client.put_item("B", on_hand=1)
        self.go()
        self.assertEqual((self.product("A")["regular_price"], self.stock("B")), ("100.00", 1))

    def test_shop_that_stores_something_else(self):
        save = self.shop._save_product
        self.shop._save_product = lambda row, body: save(row, {**body, "regular_price": "99.00"})
        self.client.put_item("A", on_hand=1)
        self.go(1)
        self.alerted("item A: the shop stored something else")

    def test_product_the_erp_does_not_know(self):
        self.shop.product("GHOST", regular_price="5.00")
        self.client.reconcile()
        self.alerted("code 'ghost' is unknown to the ERP")

    def test_selling_below_zero_is_switched_off(self):
        self.product("A")["backorders"] = "yes"
        self.assertEqual(self.client.reconcile(), 1)
        self.go()
        self.assertEqual(self.product("A")["backorders"], "no")

    # --- found by the third review ---

    def test_refusal_that_returns_is_said_again(self):
        save = self.shop._save_product

        def refuse(row, body):
            raise Refusal(400, "invalid")
        for times in (1, 2):
            self.shop._save_product = refuse
            self.client.put_item("A", on_hand=4)
            self.go()
            self.shop._save_product = save
            self.client.put_item("A", on_hand=3)
            self.go()
            self.assertEqual((self.stock("A"), self.count("invalid")), (3, times))

    def test_price_typed_in_the_shop_while_ours_changes(self):
        """The change is measured from our last price, not from the typed one."""
        for typed, ours, shown, waits in (("10.00", "110", "110.00", 0), ("90.00", "110", "110.00", 0),
                                          ("1000.00", "1000", "100.00", 1), ("90.00", "0", "100.00", 0)):
            with self.subTest(typed=typed, ours=ours):
                self.start()
                self.product("A")["regular_price"] = typed
                self.client.put_item("A", regular=ours)
                self.go()
                self.assertEqual(self.product("A")["regular_price"], shown)
                self.assertEqual((self.count("the shop had another price"), self.count("needs a person")), (1, waits))

    def test_our_own_change_of_a_sale_date_is_no_change_in_the_shop(self):
        self.client.put_item("A", sale="80", sale_to="2026-01-05T00:00:00")
        self.go()
        self.client.put_item("A", sale_to="2026-01-09T00:00:00")
        self.go()
        self.assertEqual(self.product("A")["date_on_sale_to_gmt"], "2026-01-09T00:00:00")
        self.assertEqual(self.count("the shop had another price"), 0)

    def test_end_of_an_approved_sale(self):
        """The shop may keep the old sale fields or clear them. Neither needs a person."""
        for clears in (False, True):
            with self.subTest(clears):
                self.start()
                self.client.put_item("A", sale="40", sale_from="2026-01-02T00:00:00", sale_to="2026-01-03T00:00:00")
                self.go()
                self.client.approve_price("A")
                self.go()
                self.assertEqual(self.product("A")["sale_price"], "40.00")
                before = len(self.client.alerts())
                self.clock.advance(100000)                 # the sale has started
                if clears:
                    self.product("A")["date_on_sale_from_gmt"] = None
                self.client.put_item("A", on_hand=4)
                self.go()
                self.assertEqual(self.product("A")["sale_price"], "40.00")
                self.clock.advance(100000)                 # and ended
                if clears:
                    self.product("A").update(sale_price="", date_on_sale_to_gmt=None)
                self.client.put_item("A", on_hand=3)
                self.go()
                self.assertEqual((self.client.reconcile(), self.client.alerts()[before:]), (0, []))

    def test_broken_client_that_does_not_publish_after_an_order_is_caught(self):
        self.start(client_class=StockFirst)
        self.client.put_item("A", on_hand=6)
        self.order_arrives_before_publishing()
        self.go()
        self.assertNotEqual(self.violations(), [])


if __name__ == "__main__":
    unittest.main()
