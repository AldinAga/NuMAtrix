"""Loopback guard, and random fault sequences with a fixed seed."""
import pathlib
import random
import re
import unittest

from mock_server import Clock, MockAuthority
from reference_client import Client, NotNow, Unclear
from support import BlindClient, Crash, MockCase

FAULTS = ("drop_before", "drop_after", "late", "error_before", "error_after", "garbage", "limit",
          "status_404", "status_408", "status_409")
POINTS = ("before_send", "sent", "answered", "before_store", "mid_sync")


class LoopbackTests(unittest.TestCase):
    HOSTS = ("0.0.0.0", "10.0.0.1", "192.0.2.1", "::", "localhost", "authority.example.invalid",
             "127.0.0.1.example.invalid", "")

    def test_mock_binds_to_loopback_only(self):
        for host in self.HOSTS:
            with self.subTest(host=host), self.assertRaises(ValueError):
                MockAuthority(Clock(), host=host)

    def test_client_calls_loopback_only(self):
        urls = [f"http://{'[' + h + ']' if ':' in h else h}:80" for h in self.HOSTS]
        for url in urls + ["https://127.0.0.1:1", "http://127.0.0.1@example.invalid", "http://a@127.0.0.1:1"]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                Client(":memory:", url, "k", "k", Clock())

    def test_no_official_host_in_this_folder(self):
        for path in pathlib.Path(__file__).parent.glob("*.*"):
            self.assertIsNone(re.search(r"gov[.]rs", path.read_text(encoding="utf-8")), path.name)


class RandomFaultTests(MockCase):
    SEEDS = range(60)

    def scenario(self, seed):
        rng = random.Random(seed)
        self.start(request_memory=rng.choice((None, 0)), request_scope=rng.choice(("company", "key")),
                   other_content=rng.choice(("original", "refuse")),
                   duplicate_number=rng.choice(("accept", "refuse")), duplicate_vat=rng.choice(("accept", "refuse")),
                   repeat_storno=rng.choice(("accept", "refuse")), search_lag=rng.choice((0, 100)),
                   zone_hours=rng.choice((0, 1)), auto_advance=rng.random() < 0.5,
                   repeat_request=rng.choice(("again", "ignore", "refuse")),
                   pending_style=rng.choice(("event", "state")), processing_time=rng.choice((0, 90)),
                   result_id=rng.choice((True, False)), vat_answer=rng.choice(("camel", "pascal")))
        documents = [lambda n=n: self.client.prepare_invoice(f"I-{n}") for n in range(3)]
        documents += [lambda p=p: self.client.prepare_vat(2026, p, f"V-{p}", baseAmount20=1000 + p, baseAmount10=None)
                      for p in (11, 12)]
        documents += [lambda n=n: self.client.prepare_note(f"D-{n}") for n in range(2)]
        rng.shuffle(documents)
        for _ in range(30):                          # up to ten hours, past midnight
            if documents and rng.random() < 0.5:
                documents.pop()()
            if rng.random() < 0.6:
                self.mock.fault(rng.choice(FAULTS), method=rng.choice(("POST", "POST", "")),
                                seconds=rng.choice((5, 60, 150)))
            self.mock.closed = rng.random() < 0.1
            self.crash_point = rng.choice(POINTS) if rng.random() < 0.3 else None
            if rng.random() < 0.05:                  # key replaced; the operator enters the new one
                self.mock.sef_key = self.keys[0] = f"sef-key-{rng.random()}"
                self.client.replace_key("SEF", self.keys[0])
            try:
                self.client.run_once()
                if rng.random() < 0.2:
                    self.client.sync_changes()
            except Crash:
                self.reopen()
            except (Unclear, NotNow):
                pass
            self.clock.advance(rng.choice((1, 30, 200, 400, 1200)))
        for prepare in documents:
            prepare()
        self.mock.closed, self.crash_point = False, None
        self.mock.faults.clear()
        while self.mock.is_night():
            self.clock.advance(1200)
        self.settle(25)

    def test_nothing_doubled_and_nothing_lost(self):
        for seed in self.SEEDS:
            with self.subTest(seed=seed):
                self.scenario(seed)
                self.assertSafe()
                # Stronger than safe: with the faults gone, no document needs a person.
                states = {r[0] for r in self.client.rows("SELECT state FROM outbox UNION SELECT state FROM notes")}
                self.assertEqual(states, {"ACKNOWLEDGED", "REGISTERED"})
                self.assertEqual((len(self.mock.invoices), len(self.mock.vat), len(self.mock.notes)), (3, 2, 2))

    def test_the_checks_catch_a_blind_client(self):
        self.client_class = BlindClient
        doubled, stuck = 0, 0
        for seed in list(self.SEEDS)[:30]:
            self.scenario(seed)
            doubled += any(" invoices for " in v for v in self.violations())
            stuck += len(self.client.rows("SELECT 1 FROM outbox WHERE kind='VAT' AND state='MANUAL'"))
            # One collective record per period is the authority's own check, even against this client.
            self.assertFalse(any(" VAT records for " in v for v in self.violations()))
        self.assertGreater(min(doubled, stuck), 0)


if __name__ == "__main__":
    unittest.main()
