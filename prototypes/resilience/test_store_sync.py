import json
import os
import random
import shutil
import tempfile
import threading
import time
import unittest
import uuid
from collections import Counter
from decimal import Decimal
from pathlib import Path
from unittest import mock

import store_sync
from store_sync import Centre, LinkDown, Refused, Shop

D = Decimal
KEEP = 3  # copies of the centre that may still be restored


class Rig:
    """Shops and a centre, plus the truth: the receipts that the cards really signed."""

    def __init__(self, shops="AB", safe_after_newest=False):
        self.dir = tempfile.TemporaryDirectory()
        self.centre = Centre(self.path("centre"))
        self.shops = {n: Shop(n, self.path(n)) for n in shops}
        self.safe_after_newest = safe_after_newest
        self.truth = {}  # event id: (shop, body)
        self.amount, self.used, self.copies, self.count, self.old, self.found = {}, Counter(), [], 0, [], 0

    def path(self, name):
        return str(Path(self.dir.name, name + ".db"))

    def next(self):
        self.count += 1
        return self.count + 1

    def card(self, shop):
        return sum(1 for s, _ in self.truth.values() if s == shop)

    # work
    def new(self, shop, amount, kind="sale"):
        right, event = self.shops[shop].new_right(kind, D(amount))
        self.truth[event] = (shop, {"kind": kind, "right": right, "version": 1, "amount": str(amount)})
        self.amount[right] = D(amount)
        return right

    def use(self, shop, right, amount):
        event = self.shops[shop].use_right(right, D(amount))
        self.truth[event] = (shop, {"kind": "use", "right": right, "version": 0, "amount": str(amount)})
        self.used[right] += D(amount)

    # copies of the centre
    def backup(self):
        path = self.path(f"copy{self.next()}")
        self.centre.copy_to(path)
        self.copies = (self.copies + [path])[-KEEP:]
        self.centre.mark_safe(self.copies[-1 if self.safe_after_newest else 0])

    def restore_centre(self, which=-1):
        self.centre.db.close()
        for suffix in ("-wal", "-shm"):
            Path(self.centre.path + suffix).unlink(missing_ok=True)
        shutil.copy(self.copies[which], self.centre.path)
        self.copies = self.copies[:which % len(self.copies) + 1]
        self.centre = Centre(self.centre.path)
        self.centre.restored(self.shops)

    # copies of a shop
    def mirror(self, shop):
        target = store_sync.sqlite3.connect(self.path("mirror" + shop))
        self.shops[shop].db.backup(target)
        target.close()

    def node_dies(self, shop, check=True):
        """The spare starts with the last mirror, which may be old."""
        self.old.append(self.shops[shop])
        path = self.path(f"node{self.next()}")
        shutil.copy(self.path("mirror" + shop), path)
        self.shops[shop] = Shop(shop, path)
        if check:
            self.shops[shop].start_check(self.card(shop))

    def finish_takeover(self, shop):
        """What people do: new series, contact, look up each number that no store has, then release the rights."""
        node = self.shops[shop]
        node.take_over(self.next())
        self.settle()
        self.enter_missing(shop)
        node.unfreeze(self.centre)

    def enter_missing(self, shop):
        """People find the receipts at the Tax Administration. Here they always find the right sale."""
        for event in sorted(self.lost(), key=list(self.truth).index):
            owner, body = self.truth[event]
            if owner == shop:
                self.shops[shop].enter_missing(event, body)
                self.found += 1
        self.settle()

    def settle(self, rounds=5):
        for _ in range(rounds):
            for shop in self.shops.values():
                shop.sync(self.centre)

    # judgement
    def lost(self):
        return set(self.truth) - {e for (e,) in self.centre.db.execute("SELECT event_id FROM inbox")}

    def overused(self):
        return [r for r, amount in self.amount.items() if self.used[r] > amount]

    def sound(self):
        rights = {r: D(b) for r, b in self.centre.db.execute("SELECT right_id, balance FROM rights")}
        return not self.lost() and not self.overused() and rights == {r: a - self.used[r] for r, a in self.amount.items()}

    def close(self):
        self.centre.db.close()
        for shop in [*self.shops.values(), *self.old]:
            shop.db.close()
        self.dir.cleanup()


class Case(unittest.TestCase):
    def rig(self, *args, **kw):
        rig = Rig(*args, **kw)
        self.addCleanup(rig.close)
        return rig


class Link(Case):
    def test_lost_reply_does_not_double_anything(self):
        rig = self.rig()
        for _ in range(5):
            rig.new("A", 100)
        for fault in ("before_apply", "after_apply", "after_apply"):
            with self.assertRaises(LinkDown):
                rig.shops["A"].sync(rig.centre, fault)
        rig.settle()
        self.assertTrue(rig.sound())
        self.assertEqual(rig.centre.db.execute("SELECT count(*) FROM inbox").fetchone()[0], 5)

    def test_gap_and_damage_stop_the_upload(self):
        rig = self.rig()
        for _ in range(3):
            rig.new("A", 100)
        rows = rig.shops["A"].db.execute("SELECT series, seq, event_id, body, hash FROM journal ORDER BY seq").fetchall()
        rig.centre.receive("A", [rows[0], rows[2]])
        self.assertEqual((len(rig.lost()), len(rig.centre.alerts("gap"))), (2, 1))
        bad = (*rows[1][:3], rows[1][3].replace("100", "900"), rows[1][4])
        rig.centre.receive("A", [bad])
        self.assertEqual((len(rig.lost()), len(rig.centre.alerts("damaged"))), (2, 1))
        rig.settle()
        self.assertTrue(rig.sound())


class RestoredCentre(Case):
    def history(self, **kw):
        rig = self.rig(**kw)
        for _ in range(4):
            rig.new("A", 100)
            rig.settle()
            rig.backup()
            rig.settle()
        rig.new("A", 100)
        rig.settle()
        return rig

    def test_every_kept_copy_can_be_restored(self):
        for which in range(-KEEP, 0):
            rig = self.history()
            rig.restore_centre(which)
            self.assertGreater(len(rig.lost()), 0)
            rig.settle()
            self.assertTrue(rig.sound(), which)

    def test_deleting_after_the_newest_copy_loses_events_with_an_older_one(self):
        rig = self.history(safe_after_newest=True)
        rig.restore_centre(-KEEP)
        rig.settle()
        self.assertGreater(len(rig.lost()), 0)

    def test_event_of_the_new_holder_may_arrive_before_the_transfer(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.settle()
        rig.backup()
        rig.shops["A"].release(sale, "B")
        rig.settle()
        rig.use("B", sale, 100)
        rig.settle()
        rig.restore_centre()
        rig.shops["B"].sync(rig.centre)
        self.assertEqual((len(rig.lost()), len(rig.centre.alerts("known only from the receiver"))), (0, 1))
        rig.settle()  # the transfer of the old holder arrives late and changes nothing
        with self.assertRaises(Refused):
            rig.use("A", sale, 1)
        self.assertTrue(rig.sound())

    def test_right_already_passed_on_is_not_revived(self):
        rig = self.rig("ABC")
        x, y = rig.new("A", 100), rig.new("A", 100)
        rig.shops["A"].release(x, "B")
        rig.settle()
        rig.backup()
        rig.shops["A"].release(y, "B")
        rig.settle()
        rig.use("B", y, 10)
        rig.shops["B"].release(x, "C")
        rig.settle()
        rig.use("C", x, 100)
        rig.settle()
        rig.restore_centre()
        rig.shops["B"].sync(rig.centre)
        with self.assertRaises(Refused):
            rig.use("B", x, 100)
        rig.settle()
        self.assertTrue(rig.sound())

    def test_nothing_is_taken_back_while_the_upload_is_incomplete(self):
        rig = self.rig("ABC")
        sale = rig.new("A", 100)
        rig.shops["A"].release(sale, "B")
        rig.settle()
        shop = rig.shops["B"]
        rig.new("B", 5)
        shop.db.execute("UPDATE journal SET body=replace(body,'5','9') WHERE seq=1")
        shop.release(sale, "C")  # the centre does not learn this, and still names B as the holder
        self.assertFalse(shop.sync(rig.centre))
        with self.assertRaises(Refused):
            rig.use("B", sale, 1)


class Rights(Case):
    def test_only_the_holder_can_use_it(self):
        rig = self.rig()
        advance = rig.new("A", 100, "advance")
        rig.settle()
        with self.assertRaises(Refused):
            rig.use("B", advance, 100)
        rig.use("A", advance, 100)
        with self.assertRaises(Refused):
            rig.use("A", advance, 1)

    def test_move_to_another_shop(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.use("A", sale, 30)
        rig.shops["A"].release(sale, "B")
        for shop in "AB":
            with self.assertRaises(Refused):
                rig.use(shop, sale, 10)
        rig.settle()
        with self.assertRaises(Refused):
            rig.use("B", sale, 71)
        rig.use("B", sale, 70)
        rig.settle()
        self.assertTrue(rig.sound())

    def test_centre_checks_holder_and_version_too(self):
        for change in ({"version": 7}, {}):
            rig = self.rig()
            sale = rig.new("A", 100)
            rig.settle()
            sender = "A" if change else "B"
            body = json.dumps({"kind": "use", "right": sale, "version": 1, "amount": "5", **change})
            seq = rig.shops[sender].meta("seq") + 1
            rig.centre.receive(sender, [(1, seq, "x", body, store_sync.digest(sender, 1, seq, "x", body))])
            self.assertEqual(len(rig.centre.alerts("waiting")), 1)

    def test_two_tills_cannot_spend_it_twice(self):
        rig = self.rig()
        advance = rig.new("A", 100, "advance")
        results = []

        class SlowTill(Shop):
            def _right(self, right_id):  # every till has read the balance before the first one writes
                found = super()._right(right_id)
                time.sleep(0.05)
                return found

        def till():
            shop = SlowTill("A", rig.path("A"))
            try:
                shop.start_use(advance, D(100))
                results.append("used")
            except Refused:
                results.append("refused")
            shop.db.close()
        threads = [threading.Thread(target=till) for _ in range(6)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        self.assertEqual(sorted(results), ["refused"] * 5 + ["used"])

    def test_open_fiscal_attempt_holds_the_right(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        other = rig.new("A", 100)
        shop = rig.shops["A"]
        shop.start_use(sale, D(60))
        for action in (lambda: shop.release(sale, "B"), lambda: shop.start_use(sale, D(10)), lambda: shop.start_use(other, D(10))):
            with self.assertRaises(Refused):
                action()
        shop.finish_use(sale, signed=False)
        rig.use("A", sale, 100)


class NodeFails(Case):
    def test_old_spare_is_stopped_by_the_card_number(self):
        rig = self.rig()
        rig.new("A", 100)
        rig.mirror("A")
        lost = rig.new("A", 200)  # never uploaded, not in the mirror
        rig.node_dies("A")
        with self.assertRaises(Refused):
            rig.new("A", 1)
        rig.shops["A"].take_over(rig.next())
        for _ in range(2):  # the sale could be typed again and signed twice, so nothing is issued yet
            with self.assertRaises(Refused):
                rig.new("A", 200)
            with self.assertRaises(Refused):
                rig.shops["A"].unfreeze(rig.centre)
        rig.enter_missing("A")
        rig.shops["A"].unfreeze(rig.centre)
        rig.new("A", 300)
        rig.use("A", lost, 200)
        rig.settle()
        self.assertTrue(rig.sound())

    def test_new_sales_during_takeover_but_old_rights_are_frozen(self):
        rig = self.rig()
        own = rig.new("A", 100, "advance")
        rig.mirror("A")
        rig.node_dies("A")
        rig.shops["A"].take_over(rig.next())
        fresh = rig.new("A", 50)
        rig.use("A", fresh, 50)
        with self.assertRaises(Refused):
            rig.use("A", own, 100)
        rig.settle()
        rig.shops["A"].unfreeze(rig.centre)
        rig.use("A", own, 100)
        rig.settle()
        self.assertTrue(rig.sound())

    def test_old_spare_cannot_use_a_right_that_was_passed_on(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.settle()
        rig.mirror("A")
        rig.shops["A"].release(sale, "B")
        rig.settle()
        rig.use("B", sale, 100)
        rig.node_dies("A")  # no receipt is missing, so the card shows nothing
        rig.shops["A"].take_over(rig.next())
        with self.assertRaises(Refused):
            rig.use("A", sale, 100)
        rig.settle()
        rig.shops["A"].unfreeze(rig.centre)
        with self.assertRaises(Refused):
            rig.use("A", sale, 100)
        self.assertTrue(rig.sound())

    def test_received_right_used_just_before_the_failure(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.shops["A"].release(sale, "B")
        rig.settle()
        rig.mirror("B")
        rig.use("B", sale, 100)  # neither uploaded nor mirrored
        rig.node_dies("B")
        rig.finish_takeover("B")
        with self.assertRaises(Refused):
            rig.use("B", sale, 1)
        self.assertTrue(rig.sound())

    def attempt_in_the_mirror(self, amount):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.settle()
        rig.shops["A"].start_use(sale, D(amount))
        rig.mirror("A")
        return rig, sale

    def test_open_attempt_stops_everything_until_it_is_settled(self):
        rig, sale = self.attempt_in_the_mirror(60)
        rig.node_dies("A")
        spare = rig.shops["A"]
        spare.take_over(rig.next())
        with self.assertRaises(Refused):
            spare.finish_use(sale, signed=False)  # the centre was not asked yet
        rig.settle()
        for action in (lambda: rig.new("A", 1), lambda: spare.unfreeze(rig.centre)):
            with self.assertRaises(Refused):
                action()
        event = spare.finish_use(sale, signed=True)
        rig.truth[event] = ("A", {})
        rig.used[sale] += D(60)
        spare.unfreeze(rig.centre)
        with self.assertRaises(Refused):
            rig.use("A", sale, 41)
        rig.use("A", sale, 40)
        rig.settle()
        self.assertTrue(rig.sound())

    def test_attempt_that_the_former_node_settled_and_passed_on(self):
        rig, sale = self.attempt_in_the_mirror(100)
        rig.shops["A"].finish_use(sale, signed=False)
        rig.shops["A"].release(sale, "B")
        rig.settle()
        rig.use("B", sale, 100)
        rig.settle()
        rig.node_dies("A")
        spare = rig.shops["A"]
        spare.take_over(rig.next())
        rig.settle()
        spare.finish_use(sale, signed=False)
        spare.unfreeze(rig.centre)
        with self.assertRaises(Refused):
            rig.use("A", sale, 100)
        self.assertTrue(rig.sound())

    def test_attempt_that_the_former_node_finished_and_uploaded(self):
        rig, sale = self.attempt_in_the_mirror(100)
        event = rig.shops["A"].finish_use(sale, signed=True)
        rig.truth[event] = ("A", {})
        rig.used[sale] += D(100)
        rig.settle()
        rig.node_dies("A")
        rig.finish_takeover("A")
        self.assertTrue(rig.sound())
        rig.new("A", 1)

    def test_right_received_after_the_mirror_waits_for_the_missing_receipts(self):
        rig = self.rig()
        sale = rig.new("B", 100)
        rig.mirror("A")
        rig.shops["B"].release(sale, "A")
        rig.settle()
        rig.use("A", sale, 100)  # neither uploaded nor mirrored
        rig.node_dies("A")
        rig.shops["A"].take_over(rig.next())
        rig.settle()
        self.assertEqual(rig.shops["A"].db.execute("SELECT count(*) FROM held").fetchone()[0], 0)
        rig.enter_missing("A")
        rig.shops["A"].unfreeze(rig.centre)
        with self.assertRaises(Refused):
            rig.use("A", sale, 1)
        self.assertTrue(rig.sound())

    def test_shop_and_centre_fail_together(self):
        """The transfer is in no copy. The receiver knows it, whether it has used the right or not."""
        for used in (0, 60):
            rig = self.rig()
            sale = rig.new("A", 100)
            rig.settle()
            rig.mirror("A")
            rig.backup()
            rig.shops["A"].release(sale, "B")
            rig.settle()
            if used:
                rig.use("B", sale, used)
            rig.restore_centre()
            rig.node_dies("A")
            spare = rig.shops["A"]
            spare.take_over(rig.next())
            spare.sync(rig.centre)
            with self.assertRaises(Refused):
                spare.unfreeze(rig.centre)  # B has not reported
            rig.settle()
            spare.unfreeze(rig.centre)
            with self.assertRaises(Refused):
                rig.use("A", sale, 1)
            rig.use("B", sale, 100 - used)
            rig.settle()
            self.assertTrue(rig.sound())
            self.assertEqual(len(rig.centre.alerts("known only from the receiver")), 1)

    def test_shop_and_centre_fail_together_and_the_sale_itself_is_missing(self):
        """The receiver reports a right of a sale that nobody knows yet. The proof must wait for the sale."""
        rig = self.rig()
        rig.mirror("A")
        rig.backup()
        sale = rig.new("A", 100)
        rig.shops["A"].release(sale, "B")
        rig.settle()
        rig.restore_centre()
        rig.node_dies("A")
        rig.finish_takeover("A")
        with self.assertRaises(Refused):
            rig.use("A", sale, 1)
        rig.use("B", sale, 100)
        rig.settle()
        self.assertTrue(rig.sound())

    def test_blocked_store_starts_no_fiscal_attempt(self):
        rig = self.rig()
        sale = rig.new("A", 100)
        rig.settle()
        rig.mirror("A")
        rig.shops["A"].release(sale, "B")
        rig.settle()
        rig.use("B", sale, 100)
        rig.node_dies("A")  # the card shows nothing, and nobody starts the takeover
        with self.assertRaises(Refused):
            rig.shops["A"].sync(rig.centre)
        with self.assertRaises(Refused):
            rig.shops["A"].start_use(sale, D(100))

    def test_idle_old_spare_is_stopped_at_contact(self):
        rig = self.rig()
        rig.mirror("A")
        rig.new("A", 100)
        rig.settle()
        rig.node_dies("A", check=False)
        with self.assertRaises(Refused):
            rig.shops["A"].sync(rig.centre)

    def test_without_the_card_check_a_lost_receipt_goes_unnoticed(self):
        """Why the check is needed: nothing else shows the first use, which was never uploaded."""
        rig = self.rig()
        advance = rig.new("A", 100, "advance")
        rig.settle()
        rig.mirror("A")
        rig.use("A", advance, 100)
        rig.node_dies("A", check=False)
        rig.use("A", advance, 100)
        rig.settle()
        self.assertEqual((len(rig.lost()), len(rig.overused()), rig.centre.alerts()), (1, 1, []))
        rig.shops["A"].start_check(rig.card("A"))
        with self.assertRaises(Refused):
            rig.new("A", 1)

    def test_skipped_takeover_is_noticed_at_contact_and_the_sales_still_arrive(self):
        """Somebody starts an old copy without the check. The damage is limited and visible, not prevented."""
        rig = self.rig()
        advance = rig.new("A", 100, "advance")
        rig.settle()
        rig.mirror("A")
        rig.use("A", advance, 100)
        rig.settle()
        rig.node_dies("A", check=False)
        rig.use("A", advance, 100)
        rig.new("A", 300)
        with self.assertRaises(Refused):
            rig.shops["A"].sync(rig.centre)
        rig.finish_takeover("A")
        self.assertEqual(rig.lost(), set())
        self.assertEqual(len(rig.centre.alerts("overused")), 1)
        marks = rig.centre.db.execute("SELECT count(*), count(DISTINCT shop||series||'/'||seq) FROM inbox").fetchone()
        self.assertEqual(marks[0], marks[1])


class RandomRuns(Case):
    def test_all_rules(self):
        first = int(os.environ.get("FIRST", 0))  # other seeds: FIRST=1000 python -m unittest ...
        results = [random_run(seed) for seed in range(first, first + 150)]
        self.assertEqual([n for n, (ok, _) in enumerate(results, first) if not ok], [])
        total = sum((c for _, c in results), Counter())
        for what in ("centre restored", "node replaced", "right moved", "used after a move", "died with unsent work", "receipts looked up",
                     "shop and centre together"):
            self.assertGreater(total[what], 50, total)
        print("\nrandom runs:", dict(total))


def random_run(seed, **switches):
    """100 random steps in three shops, then everything is settled. A shop and the centre may fail together; the next disaster waits for the recovery."""
    rng, done, moved = random.Random(seed), Counter(), set()
    rig = Rig("ABC", **switches)
    ids = mock.patch.object(store_sync, "new_id", lambda: str(uuid.UUID(int=rng.getrandbits(128))))
    ids.start()
    try:
        rig.backup()
        for shop in "ABC":
            rig.mirror(shop)
        for _ in range(100):
            shop, step = rng.choice("ABC"), rng.random()
            mine = [r for (r,) in rig.shops[shop].db.execute("SELECT right_id FROM held ORDER BY right_id")]
            try:
                if step < 0.2:
                    rig.new(shop, rng.randint(1, 500), rng.choice(["sale", "advance"]))
                elif step < 0.38 and mine:
                    right = rng.choice(mine)
                    rig.use(shop, right, rng.randint(1, max(1, int(rig.amount[right]) // 3)))
                    done["used after a move"] += right in moved
                elif step < 0.42 and rig.amount:
                    rig.use(shop, rng.choice(list(rig.amount)), 1)  # usually not the holder
                elif step < 0.55 and mine:
                    right = rng.choice(mine)
                    rig.shops[shop].release(right, rng.choice("ABC".replace(shop, "")))
                    moved.add(right)
                    done["right moved"] += 1
                elif step < 0.8:
                    rig.shops[shop].sync(rig.centre, rng.choice([None, None, "before_apply", "after_apply"]))
                elif step < 0.87:
                    rig.mirror(shop)
                elif step < 0.92:
                    rig.backup()
                elif step < 0.96:
                    rig.restore_centre(rng.randrange(len(rig.copies)))
                    done["centre restored"] += 1
                    shop = rng.choice("ABC")
                    rig.shops[shop].sync(rig.centre)
                    if rng.random() < 0.5 and rig.amount:
                        try:
                            rig.use(shop, rng.choice(list(rig.amount)), 1)
                        except Refused:
                            pass
                    rig.settle()
                else:
                    rig.mirror(shop) if rng.random() < 0.3 else None
                    if rng.random() < 0.3:
                        rig.restore_centre(rng.randrange(len(rig.copies)))
                        done["shop and centre together"] += 1
                    done["died with unsent work"] += any(owner == shop and event in rig.lost() for event, (owner, _) in rig.truth.items())
                    rig.node_dies(shop)
                    rig.finish_takeover(shop)
                    rig.mirror(shop)
                    done["node replaced"] += 1
            except (Refused, LinkDown):
                pass
        rig.settle()
        done["receipts looked up"] = rig.found
        return rig.sound(), done
    finally:
        ids.stop()
        rig.close()


if __name__ == "__main__":
    unittest.main()
