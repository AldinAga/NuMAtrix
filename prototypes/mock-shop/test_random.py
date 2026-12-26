"""Random days in the shop with fixed seeds. After quiet time and one comparison both sides must agree."""
import random
import unittest

from support import Crash, ShopCase

FAULTS = ("lost_request", "lost_response", "late", "garbage", 500, 503, 429)


class Random(ShopCase):
    def day(self, seed):
        dice = random.Random(seed)
        self.start([(s, 20) for s in "ABC"], page_size=dice.choice([2, 5, 100]), max_price_change_percent=1000,
                   switches={"modified_after_inclusive": dice.random() < 0.5})
        self.use_webhook()
        orders = []

        def people(*_):
            if dice.random() < 0.7 or not orders:
                orders.append(self.shop.order((dice.choice("ABC"), dice.randint(1, 3)),
                                              status=dice.choice(["pending", "on-hold", "processing"])))
            else:
                self.shop.change(dice.choice(orders), status=dice.choice(["processing", "cancelled", "on-hold"]))
        for _ in range(40):
            action = dice.randrange(8)
            if action < 3:
                people()
            elif action == 3:
                self.client.put_item(dice.choice("ABC"), on_hand=dice.randint(0, 25), regular=f"{dice.randint(50, 200)}")
            elif action == 4:
                self.shop.fail(dice.choice(FAULTS))
            elif action == 5:
                self.shop.before = people
            elif action == 6:
                self.shop.deliver_late()
            else:
                ready = self.client.rows("SELECT id FROM orders WHERE state='NEW'")
                if ready:
                    try:
                        dice.choice([self.client.ship, self.client.cancel])(dice.choice(ready)["id"])
                    except ValueError:
                        pass                               # a store has sold the goods in the meantime
            if self.hints and dice.random() < 0.5:
                self.client.hint(*dice.choice(self.hints), "hook-secret")
            self.crash_point = dice.choice([None] * 9 + ["sent", "received", "in_transaction"])
            try:
                self.client.run_once()
            except Crash:
                self.client.close()
                self.client = self.connect()
            self.crash_point = None
            self.clock.advance(dice.choice([0, 1, 30, 400]))
        self.shop.faults, self.shop.before = [], None
        self.go()
        self.shop.deliver_late()
        self.client.reconcile()
        self.go()

    def test_sixty_days(self):
        for seed in range(60):
            with self.subTest(seed):
                self.day(seed)
                self.assertSame()


if __name__ == "__main__":
    unittest.main()
