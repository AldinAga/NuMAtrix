"""Remove one rule at a time from store_sync.py and check that the tests notice it.

    python mutate.py          (about a minute)
"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
RULES = {
    "a returned right is not revived": ("if version > 1 and not seen:", "if version > 1:"),
    "damaged events are refused": ("elif mark != digest(shop, series, seq, event, text):", "elif False:"),
    "gaps are refused": ("if seq != last + 1:", "if False:"),
    "centre checks the holder": ("(holder != shop or version != body[\"version\"])", "(version != body[\"version\"])"),
    "centre checks the version": ("(holder != shop or version != body[\"version\"])", "(holder != shop)"),
    "takeover freezes old rights": ("SET frozen=1", "SET frozen=0"),
    "centre's list counts after takeover": ("self.db.execute(\"DELETE FROM held WHERE open IS NULL\")", "pass"),
    "open attempt holds the right": ("if row[3]:", "if False:"),
    "card number is checked at start": ("if card_number > self.meta(\"receipts\"):", "if False:"),
    "new node fetches what it lacks": ("for row in centre.events_of(self.name):", "for row in []:"),
    "work on an old copy is sent again": ("self._move_to_new_series(number, differs[0])", "pass"),
    "differing store is blocked": ("raise Refused(\"store differs from the centre\")", "pass"),
    "overuse raises an alert": ("self.alert(shop, f\"overused right {right}\")", "pass"),
    "balance is checked": ("if amount > balance:", "if False:"),
    "deletion waits for the oldest copy": ("WHERE series=? AND seq<=?\", (number, seq)", "WHERE series=? AND ?\", (number, 1)"),
    "check and booking are one transaction": ("self.db.execute(\"BEGIN IMMEDIATE\")\n\n    def __exit__", "pass\n\n    def __exit__"),
}


def survives(rule):
    old, new = RULES[rule]
    with tempfile.TemporaryDirectory() as folder:
        for name in ("store_sync.py", "test_store_sync.py"):
            shutil.copy(HERE / name, folder)
        path = Path(folder, "store_sync.py")
        text = path.read_text()
        assert text.count(old) >= 1, rule
        path.write_text(text.replace(old, new, 1))
        result = subprocess.run([sys.executable, "-m", "unittest", "-f", "test_store_sync"], cwd=folder, capture_output=True, text=True)
        return result.returncode == 0


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        results = dict(zip(RULES, pool.map(survives, RULES)))
    for rule, survived in results.items():
        print(f"{'NOT NOTICED' if survived else 'noticed'}: without the rule '{rule}'")
    sys.exit(any(results.values()))
