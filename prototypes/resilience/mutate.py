"""Remove one rule at a time from store_sync.py and check that the tests notice it.

    python mutate.py          (about half a minute)
"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
RULES = {
    "rights only after a complete upload": ("if complete:\n", "if True:\n"),
    "restored centre waits for every shop": ("SELECT count(*) FROM waiting\").fetchone()[0]", "SELECT 0\").fetchone()[0]"),
    "unexplained number stops issuing": ("if self.meta(\"receipts\") < self.meta(\"card\"):", "if False:"),
    "open attempt stops the card": ("if self.db.execute(\"SELECT 1 FROM held WHERE open IS NOT NULL\").fetchone():", "if False:"),
    "centre is asked before an attempt is settled": ("if frozen and self.meta(\"behind\"):", "if False:"),
    "attempt settled by the former node is closed": ("UPDATE held SET open=NULL WHERE attempt=?", "UPDATE held SET open=open WHERE attempt=?"),
    "no rights arrive during a takeover": ("if not self.meta(\"takeover\") and", "if"),
    "store behind the centre is blocked": ("if max(known, default=0) > self.meta(\"seq\") or", "if"),
    "damaged events are refused": ("elif mark != digest(shop, series, seq, event, text):", "elif False:"),
    "gaps are refused": ("if seq != last + 1:", "if False:"),
    "centre checks the holder": ("body[\"version\"] == version and holder != shop", "False"),
    "centre checks the version": ("body[\"version\"] > version or", "False or"),
    "receiver proves a forgotten transfer by holding it": ("self._adopt(shop, right, version)", "pass"),
    "receiver proves a forgotten transfer by using it": ("self._adopt(shop, right, body[\"version\"])", "pass"),
    "proof is kept until the sale is found": ("FROM proof WHERE right_id=?", "FROM proof WHERE 0 AND right_id=?"),
    "blocked store starts no attempt": ("if self.meta(\"blocked\"):\n            raise Refused(\"this store is an old copy; a person must take over first\")\n        if self.meta(\"receipts\")", "if self.meta(\"receipts\")"),
    "takeover freezes old rights": ("SET frozen=1", "SET frozen=0"),
    "centre's list counts after takeover": ("self.db.execute(\"DELETE FROM held\")", "self.db.execute(\"UPDATE held SET frozen=0\")"),
    "open attempt holds the right": ("if row[3]:", "if False:"),
    "card number is checked at start": ("if card_number > self.meta(\"receipts\"):", "if False:"),
    "new node fetches what it lacks": ("for row in centre.events_of(self.name):", "for row in []:"),
    "work on an old copy is sent again": ("self._move_to_new_series(number, differs[0])", "pass"),
    "differing store is blocked": ("raise Refused(\"store differs from the centre\")", "pass"),
    "overuse raises an alert": ("self.alert(shop, f\"overused right {right}\")", "pass"),
    "balance is checked": ("if amount > balance:", "if False:"),
    "deletion waits for the oldest copy": ("WHERE series=? AND seq<=?\", (number, seq)", "WHERE series=? AND ?\", (number, 1)"),
    "check and booking are one transaction": (
        "self.db.execute(\"BEGIN IMMEDIATE\")\n\n    def __exit__(self, kind, *_):\n        self.db.execute(\"ROLLBACK\" if kind else \"COMMIT\")",
        "pass\n\n    def __exit__(self, kind, *_):\n        pass"),
}


def first_failure(rule):
    """The test that failed and how, or None when the tests passed without the rule."""
    old, new = RULES[rule]
    with tempfile.TemporaryDirectory() as folder:
        for name in ("store_sync.py", "test_store_sync.py"):
            shutil.copy(HERE / name, folder)
        path = Path(folder, "store_sync.py")
        text = path.read_text()
        assert text.count(old) >= 1, rule
        path.write_text(text.replace(old, new, 1))
        result = subprocess.run([sys.executable, "-m", "unittest", "-f", "test_store_sync"], cwd=folder, capture_output=True, text=True)
        if result.returncode == 0:
            return None
        lines = result.stderr.splitlines()
        test = next(line.split(" (")[0].split(": ")[1] for line in lines if line.startswith(("FAIL:", "ERROR:")))
        reason = next(line for line in lines if line.startswith(("AssertionError", "sqlite3.", "store_sync.", "TypeError")))
        return f"{test}: {reason[:70]}"


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        results = dict(zip(RULES, pool.map(first_failure, RULES)))
    for rule, failure in results.items():
        print(f"without the rule '{rule}': {'noticed by ' + failure if failure else 'NOT NOTICED'}")
    sys.exit(None in results.values())
