"""The harness on a small invented schema. Skipped where Firebird 3 is not installed."""
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import parity  # noqa: E402
from harness import bench, store  # noqa: E402

# CI sets PARITY_NEEDS_FIREBIRD, so a missing engine fails there instead of skipping silently.
READY = os.environ.get("PARITY_NEEDS_FIREBIRD") or importlib.util.find_spec("fdb") and shutil.which("isql-fb") and shutil.which("gbak")
SCHEMA = Path(__file__).with_name("schema.sql")
SCHEMA_SHA256 = hashlib.sha256(SCHEMA.read_bytes()).hexdigest()
FIXTURE = {"document_defaults": {}, "kind_defaults": {}, "steps": [],
           "line_tables": {"~DNEVNIK": {"TABELA_VRSTA_ID": 3, "types": [2]}}}


def case(steps, **rest):
    return {"id": "X-001", "title": "t", "rules": [], "theme": "x", "steps": steps, **rest}


DOCUMENT = [["doc", "d", {"type": 2}], ["line", "l", "d", {"ARTIKAL_ID": 1, "IZLAZ": "2", "CENA": "1.50"}]]


@unittest.skipUnless(READY, "needs Firebird 3 and the fdb driver")
class Bench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory()
        cls.folder = Path(cls.temporary.name)
        cls.bench = cls.folder / "bench.fdb"
        bench.build_from_ddl(SCHEMA, cls.bench, sha256=SCHEMA_SHA256)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def run_case(self, steps, path=None, fixture=FIXTURE, **rest):
        recordings, failures, _ = store.run_cases(path or self.bench, {"X-001": case(steps, **rest)}, fixture, workers=1)
        return recordings["X-001"], failures

    def test_side_effects_and_keys_are_named_the_same_in_both_sets(self):
        recording, failures = self.run_case([*DOCUMENT, ["call", "P_KNJIZI", ["@d", "$rm"]],
                                             ["check", {"count ~KNJIGA[]": 1}]])
        self.assertEqual(failures, {})
        self.assertEqual(recording["initial"], store.SAME)
        line = recording["final"][2]["changes"]
        self.assertEqual(line, [{"table": "~DNEVNIK", "row": "l", "op": "insert", "set": {
            "ID": "l", "ZAGLAVLJE_ID": "d", "ARTIKAL_ID": 1, "IZLAZ": "2", "CENA": "1.5", "VREDNOST": "3"}}])
        self.assertEqual(recording["final"][3]["changes"], [{"table": "~KNJIGA", "row": "~KNJIGA#1", "op": "insert",
                         "set": {"ID": "~KNJIGA#1", "OPIS": "red ~KNJIGA#1", "IZNOS": "3"}}])

    def test_a_wrong_card_value_and_an_unexpected_error_fail_the_case(self):
        for steps, text in (([*DOCUMENT, ["check", {"l.VREDNOST": "3.01"}]], "card says 3.01, ACIS gives 3"),
                            ([*DOCUMENT, ["update", "l", {"IZLAZ": -1}]], "NEGATIVNO"),
                            ([["fails", DOCUMENT[0]]], "accepted a step"),
                            ([["update", "nobody", {"A": 1}]], "unknown row")):
            _, failures = self.run_case(steps)
            self.assertEqual(sorted(failures), ["X-001 final", "X-001 initial"], text)
            self.assertIn(text.lower(), failures["X-001 final"].lower())

    def test_a_refused_step_is_recorded_and_leaves_no_change(self):
        recording, failures = self.run_case([*DOCUMENT, ["fails", ["update", "l", {"IZLAZ": -1}]], ["delete", "l"]])
        self.assertEqual(failures, {})
        self.assertEqual(recording["final"][3]["changes"], [])
        self.assertEqual(recording["final"][3]["error"]["exception"], "NEGATIVNO")
        self.assertEqual(recording["final"][4]["changes"], [{"table": "~DNEVNIK", "row": "l", "op": "delete"}])

    def test_rows_without_a_key_are_kept_apart(self):
        rows = [["insert", None, "BEZ_KLJUCA", {"ID": n, "IZNOS": v}] for n, v in ((7, 1), (7, 2), (None, 3))]
        recording, failures = self.run_case(rows)
        self.assertEqual(failures, {})
        self.assertEqual([len(s["changes"]) for s in recording["final"][1:]], [1, 1, 1])

    def test_company_parameters_are_used_unless_the_case_sets_them(self):
        fixture = {**FIXTURE, "settings": {"parameters": {"1": {"VREDNOST": 5, "NUM_VREDNOST": 70}, "2": {"VREDNOST": 6}}}}
        steps = [["read", "PARAMETAR", {"ID": 1}], ["read", "PARAMETAR", {"ID": 2}]]
        recording, _ = self.run_case(steps, fixture=fixture, parameters={"2": 9})
        self.assertEqual([s["result"][0]["VREDNOST"] for s in recording["final"][1:]], [5, 9])

    def test_a_bench_is_never_overwritten_and_strangers_are_refused(self):
        with self.assertRaises(bench.Refused):
            bench.build_from_ddl(SCHEMA, self.bench, sha256=SCHEMA_SHA256)
        for marker, read_only in ((False, False), (False, True), (True, False)):
            stranger = self.copy_database(f"stranger{marker}{read_only}.fdb", marker, read_only)
            before = stranger.read_bytes()
            with self.assertRaises(bench.Refused):
                bench.build_from_copy(stranger, self.folder / "never.fdb")
            self.assertEqual(stranger.read_bytes(), before)

    def test_the_rows_a_case_starts_from_are_step_zero(self):
        recording, _ = self.run_case([["delete", "l"]], setup=DOCUMENT)
        self.assertIn("l", [c["row"] for c in recording["final"][0]["changes"]])
        self.assertEqual(recording["final"][1]["changes"], [{"table": "~DNEVNIK", "row": "l", "op": "delete"}])

    def test_the_company_copy_is_not_recorded_into_the_repository(self):
        source = self.folder / "company.fdb"
        bench.build_from_copy(self.copy_database("company-copy.fdb"), source)
        with self.assertRaises(SystemExit):
            parity.main(["record", "--bench", str(source)])

    def copy_database(self, name, marker=True, read_only=True):
        path = bench.working_copy(self.bench, self.folder / name)
        connection = bench.connect(path)
        cursor = connection.cursor()
        cursor.execute(f"DROP TABLE {bench.BENCH_MARKER}")
        if marker:
            cursor.execute(f"CREATE TABLE {bench.COPY_MARKER} (A INTEGER)")
        connection.commit()
        cursor.execute("INSERT INTO PARAMETAR VALUES (1, 4, 40)")
        connection.commit()
        connection.close()
        if read_only:
            subprocess.run(["gfix", "-user", bench.USER, "-mode", "read_only", str(path)], check=True)
        return path

    def test_a_copy_gives_structure_without_rows_and_stays_as_it_was(self):
        with self.assertRaises(bench.Refused):
            bench.build_from_copy(self.copy_database("writable.fdb", read_only=False), self.folder / "no.fdb")
        copy, target = self.copy_database("copy.fdb"), self.folder / "from-copy.fdb"
        before = copy.read_bytes()
        bench.build_from_copy(copy, target)
        self.assertEqual(bench.read_settings(copy), {"parameters": {"1": {"VREDNOST": 4, "NUM_VREDNOST": 40}}})
        self.assertEqual(copy.read_bytes(), before)
        connection = bench.open_bench(target)
        self.assertEqual(bench.tables_with_rows(connection), [bench.BENCH_MARKER])
        connection.close()
        self.assertEqual(self.run_case(DOCUMENT, path=target), self.run_case(DOCUMENT))


if __name__ == "__main__":
    unittest.main()
