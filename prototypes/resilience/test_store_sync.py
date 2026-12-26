import json
import random
import shutil
import tempfile
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path

from store_sync import Centre, LinkDown, Outbox, Refused, Shop

D = Decimal


class Rig:
    """Two or three shops and a centre, plus the truth: what the customers really paid and got back."""

    def __init__(self, shops=("A", "B"), **switches):
        self.dir = tempfile.TemporaryDirectory()
        rights = {k: v for k, v in switches.items() if k == "ignore_rights"}
        self.centre = Centre(self.path("centre"), **rights)
        self.shops = {n: Shop(n, self.path(n), **switches) for n in shops}
        self.truth, self.amount, self.used, self.rights = {}, {}, Counter(), rights

    def path(self, name):
        return str(Path(self.dir.name, name + ".db"))

    def new(self, shop, amount, kind="sale"):
        right, event = self.shops[shop].new_right(kind, D(amount))
        self.truth[event], self.amount[right] = shop, D(amount)
        return right

    def use(self, shop, right, amount):
        event = self.shops[shop].use_right(right, D(amount), known_balance=self.amount[right])
        self.truth[event] = shop
        self.used[right] += D(amount)

    def restore_centre(self):
        self.centre.db.close()
        for suffix in ("-wal", "-shm"):
            Path(self.centre.path + suffix).unlink(missing_ok=True)
        shutil.copy(self.path("copy"), self.centre.path)
        self.centre = Centre(self.centre.path, **self.rights)

    def settle(self, rounds=4):
        for _ in range(rounds):
            for shop in self.shops.values():
                shop.sync(self.centre)

    def lost(self):
        arrived = {e for (e,) in self.centre.db.execute("SELECT event_id FROM inbox")}
        return set(self.truth) - arrived

    def overused(self):
        return [r for r, amount in self.amount.items() if self.used[r] > amount]

    def close(self):
        self.centre.db.close()
        for shop in self.shops.values():
            shop.db.close()
        self.dir.cleanup()


class Cases(unittest.TestCase):
    def rig(self, *args, **kw):
        rig = Rig(*args, **kw)
        self.addCleanup(rig.close)
        return rig

    def test_offline_sales_arrive_once_after_lost_reply(self):
        rig = self.rig()
        for _ in range(5):
            rig.new("A", 100)
        for fault in ("before_apply", "after_apply", "after_apply"):
            with self.assertRaises(LinkDown):
                rig.shops["A"].sync(rig.centre, fault)
        rig.settle()
        self.assertEqual(rig.lost(), set())
        self.assertEqual(rig.centre.db.execute("SELECT count(*) FROM inbox").fetchone()[0], 5)

    def test_restored_centre_is_refilled_by_the_shops(self):
        rig = self.rig()
        rig.new("A", 100)
        rig.settle()
        rig.centre.backup(rig.path("copy"))
        for _ in range(3):
            rig.new("A", 50)
        rig.settle()
        rig.restore_centre()
        self.assertEqual(len(rig.lost()), 3)
        rig.settle()
        self.assertEqual(rig.lost(), set())

    def test_dropping_on_receipt_loses_events_when_the_centre_is_restored(self):
        rig = self.rig(purge_on_ack=True)
        rig.new("A", 100)
        rig.settle()
        rig.centre.backup(rig.path("copy"))
        rig.new("A", 50)
        rig.settle()
        rig.restore_centre()
        rig.settle()
        self.assertEqual(len(rig.lost()), 1)

    def test_advance_cannot_be_used_in_two_shops(self):
        rig = self.rig()
        advance = rig.new("A", 100, "advance")
        rig.settle()
        with self.assertRaises(Refused):
            rig.use("B", advance, 100)
        rig.use("A", advance, 100)
        self.assertEqual(rig.overused(), [])

    def test_without_a_holder_the_advance_is_used_twice(self):
        rig = self.rig(ignore_rights=True)
        advance = rig.new("A", 100, "advance")
        rig.settle()
        rig.use("A", advance, 100)
        rig.use("B", advance, 100)
        self.assertEqual(rig.overused(), [advance])

    def test_right_moves_to_another_shop_only_through_the_centre(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.use("A", sale, 30)
        rig.shops["A"].release(sale, "B")
        with self.assertRaises(Refused):
            rig.use("A", sale, 10)
        with self.assertRaises(Refused):
            rig.use("B", sale, 10)
        rig.settle()
        with self.assertRaises(Refused):
            rig.use("B", sale, 71)
        rig.use("B", sale, 70)
        rig.settle()
        self.assertEqual((rig.lost(), rig.overused()), (set(), []))

    def test_right_used_in_new_shop_then_centre_restored_to_before_the_move(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.settle()
        rig.centre.backup(rig.path("copy"))
        rig.shops["A"].release(sale, "B")
        rig.settle()
        rig.use("B", sale, 100)
        rig.settle()
        rig.restore_centre()
        rig.shops["B"].sync(rig.centre)  # B comes back first: its event must wait, not be refused for good
        self.assertEqual(len(rig.lost()), 1)
        rig.settle()
        self.assertEqual((rig.lost(), rig.overused()), (set(), []))
        with self.assertRaises(Refused):
            rig.use("B", sale, 1)

    def test_shop_restored_from_old_copy_is_blocked_and_never_reuses_a_number(self):
        rig = self.rig()
        rig.new("A", 100)
        rig.settle()
        shop = rig.shops["A"]
        shop.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        shutil.copy(shop.path, rig.path("old"))
        rig.new("A", 200)
        rig.settle()
        old = Shop("A", rig.path("old"))
        self.addCleanup(old.db.close)
        with self.assertRaises(Refused):
            old.sync(rig.centre)
        with self.assertRaises(Refused):
            old.new_right("sale", D(1))
        old.adopt_new_epoch(rig.centre)
        old.new_right("sale", D(300))
        old.sync(rig.centre)
        numbers = [json.loads(b)["number"] for (b,) in rig.centre.db.execute("SELECT body FROM inbox")]
        self.assertEqual(len(numbers), len(set(numbers)))
        self.assertEqual(len(numbers), 3)

    def test_old_copy_that_sold_offline_is_noticed_not_merged(self):
        rig = self.rig()
        rig.new("A", 100)
        rig.settle()
        shop = rig.shops["A"]
        shop.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        shutil.copy(shop.path, rig.path("old"))
        rig.new("A", 200)
        rig.settle()
        old = Shop("A", rig.path("old"))
        self.addCleanup(old.db.close)
        old.new_right("sale", D(300))  # offline, so nobody can warn it: same number as the lost sale
        with self.assertRaises(Refused):
            old.sync(rig.centre)
        self.assertEqual(rig.centre.db.execute("SELECT count(*) FROM alerts").fetchone()[0], 1)

    def test_outbox_after_restore(self):
        for recovery in (False, True):
            box = Outbox(recovery)
            box.items = {"inv-1": "waiting", "inv-2": "waiting", "inv-3": "waiting"}
            old = dict(box.items)
            box.send_all()
            box.restore(old, search_finds=lambda key: key == "inv-1")
            box.send_all()
            twice = [k for k, n in Counter(box.outside).items() if n > 1]
            self.assertEqual(len(twice), 0 if recovery else 3)
            self.assertEqual(box.for_person, ["inv-2", "inv-3"] if recovery else [])

    def test_random_sequences(self):
        results = [random_run(seed) for seed in range(150)]
        self.assertEqual([seed for seed, (ok, _) in enumerate(results) if not ok], [])
        self.assertGreater(sum(restores for _, restores in results), 100)

    def test_random_sequences_notice_a_missing_rule(self):
        for switch in ("purge_on_ack", "ignore_rights"):
            broken = [seed for seed in range(30) if not random_run(seed, **{switch: True})[0]]
            self.assertGreater(len(broken), 0, switch)


def random_run(seed, **switches):
    """80 random steps in three shops. True when nothing is lost, doubled or overused at the end."""
    rng, restores = random.Random(seed), 0
    rig = Rig(("A", "B", "C"), **switches)
    try:
        rig.centre.backup(rig.path("copy"))
        for _ in range(80):
            shop = rng.choice("ABC")
            step = rng.random()
            try:
                if step < 0.3:
                    rig.new(shop, rng.randint(1, 500), rng.choice(["sale", "advance"]))
                elif step < 0.5 and rig.amount:
                    right = rng.choice(list(rig.amount))
                    rig.use(shop, right, rng.randint(1, int(rig.amount[right])))
                elif step < 0.6 and rig.amount:
                    rig.shops[shop].release(rng.choice(list(rig.amount)), rng.choice("ABC".replace(shop, "")))
                elif step < 0.9:
                    rig.shops[shop].sync(rig.centre, rng.choice([None, None, "before_apply", "after_apply"]))
                elif step < 0.95:
                    rig.centre.backup(rig.path("copy"))
                else:
                    rig.restore_centre()
                    restores += 1
            except (Refused, LinkDown):
                pass
        rig.settle(6)
        balances = rig.centre.db.execute("SELECT right_id, balance FROM rights").fetchall()
        ok = not rig.lost() and not rig.overused() and len(balances) == len(rig.amount) and all(
            D(balance) == rig.amount[right] - rig.used[right] for right, balance in balances)
        return ok, restores
    finally:
        rig.close()


if __name__ == "__main__":
    unittest.main()
