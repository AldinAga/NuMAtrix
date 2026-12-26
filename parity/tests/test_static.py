"""Checks that need no database: cases, recordings, register and coverage belong together."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import parity  # noqa: E402
from harness import bench, compare, coverage, runner, store  # noqa: E402

FIXTURE, CASES = store.load_fixture(), store.load_cases()
RECORDINGS, DEFAULTS, MANIFEST = store.read_recordings(store.RECORDED)


class Repository(unittest.TestCase):
    def test_every_case_has_a_current_recording(self):
        self.assertEqual(sorted(CASES), sorted(RECORDINGS))
        self.assertEqual(MANIFEST["fingerprints"], {n: store.fingerprint(c, FIXTURE) for n, c in sorted(CASES.items())})
        for number, case in CASES.items():
            self.assertTrue((store.RECORDED / case["theme"] / f"{number}.json").is_file(), number)
            self.assertEqual(set(RECORDINGS[number]) - {"id"}, set(case.get("sets", runner.SETS)), number)

    def test_every_document_type_is_covered(self):
        covered = set().union(*map(coverage.types_of, CASES.values()))
        self.assertEqual(set(coverage.document_types()) - covered, set())

    def test_cases_name_existing_rule_cards(self):
        cards = coverage.rule_cards()
        for number, case in CASES.items():
            self.assertTrue(case["rules"], number)
            self.assertEqual(set(case["rules"]) - set(cards), set(), number)

    def test_coverage_document_is_current(self):
        self.assertEqual(parity.COVERAGE.read_text(encoding="utf-8"), coverage.render(CASES, RECORDINGS))

    def test_recordings_hold_no_clock_and_no_generated_number(self):
        for path in store.RECORDED.glob("*/*.json"):
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\b1\d{9}\b|\b1000000\d\d\b", text), path)

    def test_register_and_scope(self):
        scope = compare.load_scope()
        compare.load_register(compare.DIFFERENCES, scope)
        self.assertLessEqual(set(scope["financial"]) - {"result"}, set(scope["tables"]))


def step(number, *changes, **rest):
    return {"step": number, "changes": [dict(zip(("table", "row", "op", "set"), c)) for c in changes], **rest}


SCOPE = {"tables": ["~KIR", "~LOG"], "financial": ["~KIR"], "technical_columns": ["ID"], "null_equals_zero": True}


def side(*steps, defaults=None):
    return {"X-001": {"id": "X-001", "final": list(steps)}}, {"final": defaults or {}, "initial": {}}


class Compare(unittest.TestCase):
    def differences(self, left, right, scope=SCOPE):
        return [(d["step"], d["table"], d["column"], d["left"], d["right"]) for d in compare.compare(left, right, scope)]

    def test_equal_numbers_technical_columns_and_other_tables_are_no_difference(self):
        left = side(step(1, ("~KIR", "k", "insert", {"ID": 1, "PDV": "20"}), ("~OTHER", "o", "insert", {"A": 1})))
        right = side(step(1, ("~KIR", "k", "insert", {"ID": 9, "PDV": "20.0000", "OSN": "0"})))
        self.assertEqual(self.differences(left, right), [])
        self.assertTrue(self.differences(left, right, None))

    def test_one_cent_is_a_difference_and_is_reported_once(self):
        left = side(step(1, ("~KIR", "k", "insert", {"PDV": "20.00"})), step(2))
        right = side(step(1, ("~KIR", "k", "insert", {"PDV": "20.01"})), step(2))
        self.assertEqual(self.differences(left, right), [(1, "~KIR", "PDV", "20.00", "20.01")])

    def test_defaults_fill_what_the_recording_leaves_out(self):
        left = side(step(1, ("~KIR", "k", "insert", {})), defaults={"~KIR": {"STOPA": "20"}})
        right = side(step(1, ("~KIR", "k", "insert", {"STOPA": "20"})))
        self.assertEqual(self.differences(left, right), [])

    def test_full_state_may_replace_changes(self):
        left = side(step(1, ("~KIR", "k", "insert", {"PDV": "5"})), step(2, ("~KIR", "k", "delete")))
        right = side({"step": 1, "state": [{"table": "~KIR", "row": "k", "set": {"PDV": 5}}]}, {"step": 2, "state": []})
        self.assertEqual(self.differences(left, right), [])

    def test_missing_rows_steps_results_cases_and_refusals(self):
        row = step(1, ("~KIR", "k", "insert", {"PDV": "5"}))
        self.assertEqual(self.differences(side(row), side(step(1))), [(1, "~KIR", "", "row", compare.MISSING)])
        self.assertEqual(self.differences(side(row, step(2)), side(row)), [(2, "", "", "step", "no step")])
        self.assertEqual(self.differences(side(step(1, result=[{"A": "1"}])), side(step(1, result=[{"A": "2"}]))),
                         [(1, "result", "A", "1", "2")])
        self.assertEqual(self.differences(side(step(1, error={"sqlcode": -1})), side(step(1))),
                         [(1, "", "refused", True, False)])
        self.assertEqual(self.differences(side(row), ({}, {"final": {}, "initial": {}})),
                         [(0, "", "", "recorded", "not recorded")])

    ENTRY = {"id": "D-1", "cases": ["X-001"], "table": "~KIR", "column": "PDV", "values": [["5", "6"]],
             "reason": "r", "approved_by": "owner", "approved_on": "2030-01-01", "accountant": "a"}

    def register(self, *entries):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "d.json")
            path.write_text(json.dumps(entries))
            return compare.load_register(path, SCOPE)

    def test_only_the_approved_value_is_explained(self):
        register = self.register(self.ENTRY)
        for value, expected in (("6.00", (1, 0, [])), ("7", (0, 1, ["D-1"]))):
            found = compare.compare(side(step(1, ("~KIR", "k", "insert", {"PDV": "5"}))),
                                    side(step(1, ("~KIR", "k", "insert", {"PDV": value}))), SCOPE)
            explained, still_open, unused = compare.explain(found, register)
            self.assertEqual((len(explained), len(still_open), unused), expected)

    def test_register_refuses_unapproved_and_blanket_entries(self):
        for change in ({"approved_by": ""}, {"reason": ""}, {"values": []}, {"accountant": ""}, {"cases": "*"}):
            with self.assertRaises(compare.BadRegister, msg=change):
                self.register({**self.ENTRY, **change})
        with self.assertRaises(compare.BadRegister):
            self.register(self.ENTRY, self.ENTRY)


class Limits(unittest.TestCase):
    def test_only_local_files_are_opened(self):
        for name in ("server:/data/x.fdb", "inet://host/x.fdb", "//host/x.fdb", "\\\\host\\x.fdb",
                     "server/3050:C:\\x.fdb", "localhost:x"):
            with self.assertRaises(bench.Refused, msg=name):
                bench.local_path(name)
        bench.local_path("C:\\copies\\x.fdb")

    def test_company_settings_stay_outside_the_repository(self):
        with self.assertRaises(SystemExit):
            parity.refuse_repository(store.HERE / "settings.json")


if __name__ == "__main__":
    unittest.main()
