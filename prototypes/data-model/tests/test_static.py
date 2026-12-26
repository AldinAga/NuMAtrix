"""Checks that need no database engine."""
import csv
import json
import re
import sys
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from common import Refused, open_target  # noqa: E402
from migrate import unique_codes  # noqa: E402

RULES = {"same", "text", "flag", "not_flag", "ref", "custom", ""}
DISPOSITIONS = {"mapped", "read", "compared", "derived", "technical", "opening", "later", "open", "drop_candidate", "not_carried"}


def schema():
    tables = {}
    for name in ("core", "import"):
        sql = re.sub(r"--[^\n]*", "", (HERE / "schema" / f"{name}.sql").read_text(encoding="utf-8"))
        for table, body in re.findall(r"CREATE TABLE (\w+) \((.*?)\n\);", sql, re.S):
            tables[table] = set(re.findall(r"^    ([a-z]\w*)\s", body, re.M))
    return tables


class Static(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(HERE / "mapping" / "acis-to-nexoris.csv", newline="", encoding="utf-8") as file:
            cls.rows = list(csv.DictReader(file))

    def test_every_mapped_column_has_an_existing_target(self):
        tables = schema()
        for row in self.rows:
            self.assertIn(row["disposition"], DISPOSITIONS, row)
            self.assertIn(row["rule"], RULES, row)
            if row["disposition"] in ("mapped", "opening") and row["target"]:
                table, _, column = row["target"].partition(".")
                self.assertIn(table, tables, row)
                if table != "item_attribute" or column.islower():
                    self.assertIn(column or next(iter(tables[table])), tables[table], row)

    def test_a_column_is_listed_once_and_explained(self):
        names = [(r["source_table"], r["source_column"]) for r in self.rows]
        self.assertEqual(len(names), len(set(names)))
        self.assertFalse([r for r in self.rows if r["disposition"] not in ("mapped",) and not r["note"]])

    def test_portable_files_use_no_engine_words(self):
        for name in ("core", "import"):
            sql = re.sub(r"--[^\n]*", "", (HERE / "schema" / f"{name}.sql").read_text(encoding="utf-8")).upper()
            for word in ("JSONB", " TEXT", "SERIAL", "TIMESTAMPTZ", "CREATE SCHEMA", "DEFERRABLE", "ON CONFLICT", "GENERATOR"):
                self.assertNotIn(word, sql)

    def test_target_must_be_a_throwaway_database(self):
        for name in ("postgres", "numatrix", "production"):
            with self.assertRaises(Refused):
                open_target(1, name)

    def test_the_environment_cannot_move_the_target_to_another_computer(self):
        with mock.patch.dict(sys.modules, psycopg=mock.MagicMock()) as modules:
            open_target(1, "nxr_bench_x")
            connect = modules["psycopg"].connect
        self.assertEqual((connect.call_args.kwargs["host"], connect.call_args.kwargs["hostaddr"]), ("127.0.0.1",) * 2)

    def test_repeated_codes_stay_unique_and_short_enough(self):
        rows = [{"ID": i, "C": c} for i, c in ((1, "X" * 10), (2, "X" * 10), (3, None), (4, " "), (5, "ACIS~3"), (6, "A"))]
        codes = unique_codes(rows, "C", 10)
        self.assertEqual(len(set(codes.values())), len(rows))
        self.assertLessEqual(max(map(len, codes.values())), 10)
        self.assertEqual((codes[5], codes[6]), ("ACIS~3", "A"))

    def test_crosswalk_is_complete_in_itself(self):
        walk = json.loads((HERE / "mapping" / "crosswalk.sample.json").read_text(encoding="utf-8"))
        codes = [k["code"] for part in ("document_kinds", "order_kinds") for k in walk[part].values()]
        self.assertEqual(len(codes), len(set(codes)))
        self.assertLessEqual({walk["company"]["base_currency"], walk["foreign_price_list_currency"],
                              *walk["valuta"].values()}, set(walk["currencies"]))
        self.assertFalse(set(walk["document_kinds"]) & set(walk["order_kinds"]))


if __name__ == "__main__":
    unittest.main()
