"""Acceptance of PFR-PROTOCOL.md section 13, and random fault sequences with fixed seeds."""
import itertools
import random
import unittest

from mock_pfr import Card, MockPfr
from pfr_client import Client, _NoReply, _NotConnected
from support import Rig, closing, problems, sale

LOOKUPS = ("keeps", "lost_at_restart", "always_empty")
REPEATS = ("signs_again", "returns_first", "rejects")
NOT_FOUND = ("204", "null", "empty", "404")
# Faults after which an honest look into the journal gives the right answer.
SOUND_FAULTS = [None, "before_read", "before_sign", "late_sign", "power_before_sign", "card_out_before_sign",
                "after_sign", "power_after_sign", "card_out_after_sign", "half_reply", "cut_json", "incomplete",
                "other_receipt", "older_receipt", ("code", "2310"), ("code", "1999"), ("code_signed", "2820"), ("code_signed", "1300"),
                ("http", 500), ("http", 302), ("http_signed", 503), ("http_signed", 404)]
# Products that misbehave: the card signed, but the journal or the code says that it did not.
UNSOUND_FAULTS = ["power_before_store", ("code_signed", "2804"), ("http_signed", 406)]
NO_REPLY = ["before_read", "before_sign", "late_sign", "power_before_sign", "after_sign", "power_after_sign", "half_reply"]
CRASHES = [None, "before_intent", "intent_saved", "sending_saved", "no_reply", "reply_received", "check_reject",
           "before_commit", "signed_saved", "lookup_received"]


class Matrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mock = MockPfr(threads=False)

    @classmethod
    def tearDownClass(cls):
        cls.mock.close()

    def setUp(self):
        self.fired = 0

    def scenario(self, fault, crash, client=None, **settings):
        rig = Rig(mock=self.mock, client=client, **settings)
        try:
            for (key, doc, _) in closing("K1"):
                rig.docs[key] = doc
            rig.client.plan(closing("K1"))
            self.mock.faults.append(fault)
            rig.armed = crash
            rig.step("K1/refund")
            if crash and crash != "lookup_received":  # that one comes with the recovery, if there is one
                self.fired += rig.armed is None
            self.assertEqual(problems(rig), [])
            if self.mock.pin_ok is False and self.mock.card:
                rig.pin()
            rig.step("K1/refund")
            self.assertEqual(problems(rig), [])
            rig.drain()
            self.mock.finish_late()  # nothing may still be waiting inside the PFR
            self.assertEqual(problems(rig), [])
            self.assertEqual([len(self.mock.signed_for(k)) for k in rig.docs], [1, 1])
            rids = [r[2] for r in self.mock.posts()]
            self.assertEqual(len(rids), len(set(rids)), "a RequestId was sent twice")
        finally:
            rig.close()

    def test_every_setting_and_fault(self):
        """Lookup x fault. The client reads all forms of "not found" alike and never repeats a RequestId, so these
        two settings rotate; every form of "not found" meets every fault when the lookup is always empty."""
        repeats = itertools.cycle(REPEATS)
        for lookup, missing, (i, fault) in itertools.product(LOOKUPS, NOT_FOUND, enumerate(SOUND_FAULTS)):
            if lookup != "always_empty" and missing != NOT_FOUND[(LOOKUPS.index(lookup) + i) % len(NOT_FOUND)]:
                continue
            repeat = next(repeats)
            with self.subTest(repeat=repeat, lookup=lookup, not_found=missing, fault=fault):
                self.scenario(fault, None, repeat=repeat, lookup=lookup, not_found=missing)

    def test_every_crash_moment_and_fault(self):
        for lookup, crash, fault in itertools.product(LOOKUPS, CRASHES[1:], SOUND_FAULTS):
            if (crash == "no_reply" and fault not in NO_REPLY or crash == "reply_received" and fault in NO_REPLY
                    or crash == "check_reject" and fault != ("code", "2310")):
                continue  # this moment does not exist for this fault
            if crash in ("before_intent", "intent_saved") and lookup != "keeps":
                continue  # nothing was sent yet: what follows is the same run as in the test above
            with self.subTest(lookup=lookup, crash=crash, fault=fault):
                self.scenario(fault, crash, lookup=lookup)

        self.assertGreater(self.fired, 150, "the crashes did not happen")

    def test_every_last_number_variant(self):
        forms = itertools.cycle(("full", "plain"))
        for number, lookup, fault in itertools.product(("storage", "delayed"), LOOKUPS, SOUND_FAULTS):
            form = next(forms)
            with self.subTest(last_number=number, form=form, lookup=lookup, fault=fault):
                self.scenario(fault, None, last_number=number, number_form=form, lookup=lookup)

    def test_counter_proof_with_a_product_that_deserves_it(self):
        for lookup, crash, fault in itertools.product(LOOKUPS, (None, "no_reply", "lookup_received"), SOUND_FAULTS):
            if crash == "no_reply" and fault not in NO_REPLY:
                continue
            with self.subTest(lookup=lookup, crash=crash, fault=fault):
                self.scenario(fault, crash, client={"counter_proof": True}, lookup=lookup)


class RandomSequences(unittest.TestCase):
    STRICT, HOSTILE = 120, 120

    @classmethod
    def setUpClass(cls):
        cls.mock = MockPfr(threads=False)

    @classmethod
    def tearDownClass(cls):
        cls.mock.close()

    def sequence(self, seed, hostile, client_class=Client):
        rnd = random.Random(seed)
        number = rnd.choice(("correct", "storage", "delayed"))
        proof = rnd.random() < 0.5 and (hostile or number == "correct")
        options = {"counter_proof": proof}
        rig = Rig(client_class, mock=self.mock, client=options, last_number=number, lookup=rnd.choice(LOOKUPS),
                  repeat=rnd.choice(REPEATS), not_found=rnd.choice(NOT_FOUND), keep=rnd.choice((1, 5)),
                  number_form=rnd.choice(("full", "plain")), wrong_pin=rnd.choice(("423", "200")))
        if hostile:  # the settling time is too short: work inside the PFR may be signed much later
            rig.client.settle = rig.options["settle"] = lambda: None
        faults = SOUND_FAULTS[1:] + (UNSOUND_FAULTS if hostile else [])
        trail, count = [], 0
        try:
            for _ in range(rnd.randint(6, 14)):
                action = rnd.choices(("sale", "closing", "step", "manager", "restart", "card", "swap", "late",
                                      "limit", "cancel"), (5, 2, 9, 3, 1, 1, 1, 2, 1, 1))[0]
                if rnd.random() < 0.6:  # mostly a working till, otherwise few requests reach the fault
                    rig.heal()
                if action in ("sale", "closing", "step") and rnd.random() < 0.7:
                    self.mock.faults.append(rnd.choice(faults))
                if rnd.random() < 0.3:
                    rig.armed = rnd.choice(CRASHES[1:])
                if action == "sale":
                    count += 1
                    rig.issue(f"S{count}")
                elif action == "closing":
                    count += 1
                    for key, doc, _ in closing(f"K{count}"):
                        rig.docs[key] = doc
                    rig.client.plan(closing(f"K{count}"))
                    rig.step(f"K{count}/refund")
                elif action == "step" and rig.docs:
                    rig.step(rnd.choice(list(rig.docs)))
                elif action == "manager":
                    rig.heal()
                    rig.manager()
                elif action == "restart":
                    self.mock.restart()
                    rig.reopen()
                elif action == "card" and self.mock.card and self.mock.card.uid == "MOCKSE01":
                    rig._card = self.mock.taken_card = self.mock.remove_card()
                elif action == "swap" and self.mock.card and self.mock.card.uid == "MOCKSE01":
                    rig._card = self.mock.taken_card = self.mock.remove_card()
                    self.mock.insert_card(Card("MOCKSE02", 500))
                    self.mock.pin_ok = True
                elif action == "late" and hostile:
                    self.mock.finish_late()
                elif action == "limit" and self.mock.card:
                    self.mock.card.spent = self.mock.card.limit
                elif action == "cancel" and rig.docs:
                    rig.run("cancel", rnd.choice(list(rig.docs)), "Test Kasir")
                trail.append((action, rig.armed, list(self.mock.faults)))
                if not hostile:
                    self.assertEqual(problems(rig), [], trail)
            self.mock.finish_late() if hostile else None
            rig.drain()
            rig.issue("LAST")  # the next receipt exposes every number that the ERP does not know
            rig.drain()
            self.assertEqual(problems(rig, strict=not hostile), [], trail)
            for key in rig.docs:
                self.assertGreaterEqual(len(self.mock.signed_for(key)), 1, (key, trail))
            extra = sum(len(self.mock.signed_for(k)) - 1 for k in rig.docs)
            reported = len(set(rig.explained))
            self.assertGreaterEqual(reported, extra, trail)
            return extra, len(rig.docs)
        finally:
            rig.close()

    def test_1_sound_product(self):
        """At most one signature per operation, checked after every single step."""
        operations = 0
        for seed in range(self.STRICT):
            with self.subTest(seed=seed):
                operations += self.sequence(seed, hostile=False)[1]
        self.assertGreater(operations, 3 * self.STRICT // 2)
        self.assertEqual([f for f in SOUND_FAULTS if not self.mock.hits[f]], [], "faults that never took effect")

    def test_2_hostile_product(self):
        """Late signing, false codes, lost journal, wrong counter proof: a duplicate may happen, never unseen."""
        duplicates = 0
        for seed in range(self.HOSTILE):
            with self.subTest(seed=seed):
                duplicates += self.sequence(10_000 + seed, hostile=True)[0]
        self.assertGreater(duplicates, 0, "the sequences are too tame to prove anything")


# ---- clients that are broken on purpose: the checks above must notice each of them ----

class BlindResend(Client):
    """Repeats the same POST after a lost reply."""

    def _post(self, att):
        try:
            return super()._post(att)
        except _NoReply:
            return super()._post(att)


class EmptyMeansNotSigned(Client):
    """Takes an empty lookup as proof."""

    def _proof_by_counter(self, att):
        return self._to(att, "NOT_SIGNED", "broken on purpose")


class LostReplyIsNotSent(Client):
    """Treats a timeout like a refused connection."""

    def _post(self, att):
        try:
            return super()._post(att)
        except _NoReply as e:
            raise _NotConnected("broken on purpose") from e


class IgnoresGaps(Client):
    """Does not look at numbers that it cannot explain."""

    def _unexplained(self, first, last, reason):
        pass


class DropsUnknown(Client):
    """Hides operations that need attention."""

    def open_items(self):
        return [i for i in super().open_items() if i[1] != "UNKNOWN"]


class BrokenClientsAreCaught(RandomSequences):
    test_1_sound_product = test_2_hostile_product = None

    def caught(self, broken, hostile):
        # The correct client passes these same seeds in the class above, so a failure here is the defect.
        for seed in range(40):
            try:
                self.sequence((10_000 if hostile else 0) + seed, hostile, broken)
            except AssertionError:
                return True
        return False

    def test_mutants(self):
        for broken, hostile in ((BlindResend, False), (EmptyMeansNotSigned, False), (LostReplyIsNotSent, False),
                                (DropsUnknown, False), (IgnoresGaps, True)):
            with self.subTest(broken=broken.__name__):
                self.assertTrue(self.caught(broken, hostile), "the tests did not notice this defect")


if __name__ == "__main__":
    unittest.main()
