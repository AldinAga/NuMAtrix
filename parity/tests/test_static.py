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
        self.assertTrue(MANIFEST["structure"].startswith("ddl sha256 "), "the public set comes from the export")
        self.assertFalse(MANIFEST["company_settings"])
        for number, case in CASES.items():
            self.assertTrue((store.RECORDED / case["theme"] / f"{number}.json").is_file(), number)
            self.assertEqual(set(RECORDINGS[number]) - {"id"}, set(case.get("sets", runner.SETS)), number)

    def test_recordings_were_not_edited_by_hand(self):
        self.assertEqual(MANIFEST["contents"], {n: store.content_hash(r) for n, r in sorted(RECORDINGS.items())})
        self.assertEqual(MANIFEST["defaults"], store.content_hash(DEFAULTS))

    def test_every_document_type_is_covered(self):
        covered = set().union(*map(coverage.types_of, CASES.values()))
        self.assertEqual(set(coverage.document_types()) - covered, set())

    def test_cases_name_existing_rule_cards(self):
        cards = coverage.rule_cards()
        for number, case in CASES.items():
            self.assertTrue(case["rules"] or (store.HERE.parent / case["source"]).is_file(), number)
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

    def test_a_change_of_a_row_nobody_recorded_is_not_taken_for_zero(self):
        left = side(step(1, ("~KIR", "k", "update", {"PDV": "0"})), step(2, ("~KIR", "z", "delete")))
        right = side(step(1, ("~KIR", "k", "update", {})), step(2))
        self.assertEqual(self.differences(left, right), [(1, "~KIR", "PDV", "0", compare.UNKNOWN),
                                                         (2, "~KIR", "", "row", compare.MISSING)])

    def test_the_other_set_counts_and_skipped_tables_are_named(self):
        left = side(step(1, ("other~KIR", "k", "insert", {"PDV": "1"}), ("~OTHER", "o", "insert", {"A": 1})))
        right = side(step(1, ("other~KIR", "k", "insert", {"PDV": "2"})))
        self.assertEqual(self.differences(left, right), [(1, "other~KIR", "PDV", "1", "2")])
        self.assertEqual(compare.skipped_tables(left, right, SCOPE), ["~OTHER"])

    def test_codes_are_compared_as_text(self):
        for a, b, expected in (("0012", "12", False), ("1e2", "100", False), ("1.50", "1.5", True), (-2, "-2.0", True)):
            self.assertEqual(runner.same(a, b), expected, (a, b))

    def test_a_text_column_keeps_codes_apart_on_either_side(self):
        left, right = (side(step(1, ("other~KIR", "k", "insert", {"KOD": code, "PDV": tax})))
                       for code, tax in (("3.1", "5"), ("3.10", "5.0")))
        self.assertEqual(self.differences(left, right), [])
        for known in (left, right):
            known[1]["text"] = {"~KIR": ["KOD"]}
            self.assertEqual(self.differences(left, right), [(1, "other~KIR", "KOD", "3.1", "3.10")])
            found = compare.compare(left, right, SCOPE)
            entry = {**self.ENTRY, "table": "other~KIR", "column": "KOD", "values": [["3.10", "3.10"]]}
            self.assertEqual(len(compare.explain(found, [entry])[1]), 1)
            del known[1]["text"]
        self.assertIn("OBRAZAC_POPDV_RED_KPR", DEFAULTS["text"]["~ZAGLAVLJE"])

    def test_a_row_or_step_given_twice_is_refused(self):
        row = {"table": "~KIR", "row": "k", "set": {}}
        for bad in (side({"step": 1, "state": [row, row]}), side(step(1), step(1)),
                    side(step(1, ("~KIR", "k", "insert", {}), ("~KIR", "k", "insert", {})))):
            with self.assertRaises(compare.BadRecording):
                compare.compare(bad, bad, SCOPE)

    ENTRY = {"id": "D-1", "cases": ["X-001"], "table": "~KIR", "row": "k", "column": "PDV", "values": [["5", "6"]],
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
        for change in ({"approved_by": ""}, {"reason": ""}, {"values": []}, {"accountant": ""}, {"cases": "*"},
                       {"row": ""}, {"cases": "X-001"}, {"values": ["56"]}, {"reason": " "},
                       {"approved_by": " "}, {"approved_on": "x"}, {"accountant": " "}, {"set": "both"}, {"sets": "final"},
                       {"approved_on": "20300101"}, {"values": [[{}, []]]}, {"table": "other~KIR", "accountant": ""}):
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

    def test_a_script_that_leaves_its_database_is_refused(self):
        good = "CREATE DATABASE 'x'; CREATE TABLE \"A (2)\" (A VARCHAR(20) DEFAULT '; CONNECT '); -- it's\n"
        bench.check_script(good)
        for bad in ("COMMIT; CONNECT 'y';", "\nCREATE DATABASE 'y';", "SHELL ls;", "INPUT 'y';", "INP 'y';", "OUTP 'y';",
                    "SET TERM ! ;", "SET TERMINATOR ! ;", "SET TERM ^ ; COMMIT^ CONNECT 'y'^", "CREATE SHADOW 1 'y';",
                    "CREATE TABLE \"A'B\" (A INTEGER); CONNECT 'y'; CREATE TABLE \"C'D\" (A INTEGER);",
                    "CREATE DOMAIN D AS CHAR(9) DEFAULT q'{it's}'; CONNECT 'y';", "CREATE TABLE E EXTERNAL FILE 'y' (A CHAR(1));",
                    "ALTER DATABASE ADD FILE 'y';", "CREATE USER U PASSWORD 'p';", "CREATE GLOBAL MAPPING M USING ANY PLUGIN;",
                    "EXECUTE BLOCK AS BEGIN END;", "BLOBDUMP 0:0 'y';", "COPY A B 'y';", "INSERT INTO T VALUES (1);", "COMMITS;",
                    "CREATE PROCEDURE P AS BEGIN EXECUTE STATEMENT 'x' ON EXTERNAL 'y'; END;", "CREATE TABLE T (A INTEGER)",
                    "COMMIT; CONNECT 'y", "\nSET TERM^ ;\nCOMMIT; SHELL ls;^", "\nSET TERM\xa0^ ;\n", "SET\x85TERM ^ ;",
                    "\nSET  TERM ^ ;\n", "CREATE TRIGGER T ON CONNECT AS BEGIN EXECUTE STATEMENT 'x'; END;",
                    "CREATE TRIGGER T AFTER CREATE TABLE AS BEGIN END;"):
            with self.assertRaises(bench.Refused, msg=bad):
                bench.check_script(good + bad)
        with self.assertRaises(bench.Refused):
            bench.check_script("CREATE DATABASE 'x' FILE 'y' STARTING AT PAGE 2000;")

    def test_only_the_known_export_is_run(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaisesRegex(bench.Refused, "not the known export"):
            bench.build_from_ddl(Path(__file__).with_name("schema.sql"), Path(folder, "x.fdb"))

    def test_output_never_replaces_a_foreign_folder(self):
        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder, "out")
            self.assertEqual(store.check_folder(place), [])
            recorded = {"X-001": {"id": "X-001", "final": []}}, {}, {"X-001": {"theme": "t", "steps": []}}, {}, "e", "s"
            store.write_recordings(place, *recorded)
            store.write_recordings(place, *recorded)
            self.assertEqual(len(store.check_folder(place)), 3)
            foreign = place / "t" / "mine.json"
            foreign.write_text("{}")
            with self.assertRaises(store.UnsafeFolder):
                store.write_recordings(place, *recorded)
            self.assertTrue(foreign.is_file())
            foreign.unlink()
            twin = place / "u" / "X-001.json"
            twin.parent.mkdir()
            twin.write_text("mine")
            with self.assertRaises(store.UnsafeFolder):
                store.write_recordings(place, *recorded)
            twin.unlink()
            twin.parent.rmdir()
            (place / "t").rename(Path(folder, "elsewhere"))
            (place / "t").symlink_to(Path(folder, "elsewhere"), target_is_directory=True)
            with self.assertRaises(store.UnsafeFolder):
                store.write_recordings(place, *recorded)
            for manifest in ("{}", '{"name": "foreign"}', "[]", "not json"):
                Path(place, "MANIFEST.json").write_text(manifest)
                with self.assertRaises(store.UnsafeFolder, msg=manifest):
                    store.check_folder(place)
        for ancestor in (store.HERE, store.HERE.parent):
            with self.assertRaises(store.UnsafeFolder):
                store.check_folder(ancestor)

    def test_a_folder_that_contradicts_itself_is_not_compared(self):
        with tempfile.TemporaryDirectory() as folder:
            place = Path(folder, "out")
            for number, theme, text in (("X-001", "u", '{"id": "X-001"}'), ("X-002", "t", '{"id": "X-009"}')):
                store.write_recordings(place, {"X-001": {"id": "X-001", "final": []}}, {},
                                       {"X-001": {"theme": "t", "steps": []}}, {}, "e", "s")
                extra = place / theme / f"{number}.json"
                extra.parent.mkdir(exist_ok=True)
                extra.write_text(text)
                with self.assertRaises(store.BadRecording, msg=number):
                    store.read_recordings(place)
                extra.unlink()

    def test_a_recording_without_a_fingerprint_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            store.write_recordings(Path(folder), {"BOK-001": RECORDINGS["BOK-001"]}, DEFAULTS, CASES, FIXTURE, "e", "s")
            command = ["compare", str(store.RECORDED), folder, "--only", "BOK-001"]
            self.assertEqual(parity.main(command), 0)
            path = Path(folder, "MANIFEST.json")
            path.write_text(json.dumps({**json.loads(path.read_text()), "fingerprints": {}}))
            self.assertEqual(parity.main(command), 2)

    def test_company_settings_stay_outside_the_repository(self):
        with self.assertRaises(SystemExit):
            parity.refuse_repository(store.HERE / "settings.json")


if __name__ == "__main__":
    unittest.main()
