"""The portable part of the schema on Firebird 5: it loads, and it refuses the same wrong rows.

NXR_FB5 is the folder of an unpacked official Firebird 5 for Linux. Without it the test is skipped.
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
FB5 = os.environ.get("NXR_FB5")
ROWS = """
INSERT INTO currency VALUES ('RSD', 'Dinar');
INSERT INTO unit (id, code, name) VALUES (1, 'KOM', 'piece');
INSERT INTO company (id, name, base_currency) VALUES (1, 'INVENTED', 'RSD');
INSERT INTO site (id, company_id, code, name, kind) VALUES (1, 1, '1', 'A', 'RETAIL');
INSERT INTO site (id, company_id, code, name, kind) VALUES (2, 1, '2', 'B', 'WAREHOUSE');
INSERT INTO item (id, code, name, kind, unit_id) VALUES (1, 'A1', 'ČŠĐŽĆ', 'GOODS', 1);
INSERT INTO item (id, code, name, kind, unit_id) VALUES (2, 'A2', 'Second', 'GOODS', 1);
INSERT INTO document_kind (id, code, name, flow, stock_effect) VALUES (1, 'SALE', 'Sale', 'SALE', 'QUANTITY');
INSERT INTO document (id, document_kind_id, site_id, status, origin, display_number, document_date, currency_code)
 VALUES (1, 1, 1, 'POSTED', 'MIGRATED', '1', DATE '2026-01-01', 'RSD');
INSERT INTO document (id, document_kind_id, site_id, status, origin, display_number, document_date, currency_code)
 VALUES (2, 1, 1, 'POSTED', 'MIGRATED', '1', DATE '2026-01-01', 'RSD');
INSERT INTO document_line (id, document_id, line_no, item_id, direction, quantity, list_price_net, list_price_gross,
 net_amount, vat_amount, gross_amount, unit_cost, cost_amount, retail_price_gross, retail_amount)
 VALUES (1, 1, 1, 1, 'OUT', 1, 100, 120, 100, 20, 120, 50, 50, 120, 120);
"""
MOVE = ("INSERT INTO stock_movement (document_id, document_line_id, site_id, item_id, movement_date, kind, quantity, "
        "cost_amount, retail_amount) VALUES ({}, 1, {}, {}, DATE '2026-01-01', '{}', {}, 0, 0);")
WRONG = [
    MOVE.format(1, 2, 1, "QUANTITY", -1),   # site of another document
    MOVE.format(1, 1, 2, "QUANTITY", -1),   # item of another line
    MOVE.format(2, 1, 1, "QUANTITY", -1),   # line of another document
    MOVE.format(1, 1, 1, "QUANTITY", 0),
    MOVE.format(1, 1, 1, "VALUE", 5),
    "UPDATE document SET counter_site_id = 1 WHERE id = 1;",
    "UPDATE document SET exchange_rate = 0;",
    "UPDATE document SET origin = 'NATIVE' WHERE id = 1;",
    "UPDATE document SET series_number = 5 WHERE id = 1;",
    "UPDATE item SET code = 'A1' WHERE id = 2;",
    "DELETE FROM item WHERE id = 1;",
]


@unittest.skipUnless(FB5, "NXR_FB5 is not set")
class Firebird(unittest.TestCase):
    def test_portable_schema(self):
        with tempfile.TemporaryDirectory(prefix="nxr-fb5-") as folder:
            files = [(HERE / "schema" / f"{n}.sql").read_text(encoding="utf-8") for n in ("core", "import")]
            create = f"CREATE DATABASE '{folder}/new.fdb' USER 'SYSDBA' PAGE_SIZE 8192 DEFAULT CHARACTER SET UTF8;\n"
            good = MOVE.format(1, 1, 1, "QUANTITY", -1) + "\nCOMMIT;\n"
            self.assertEqual(self.isql(folder, "SET NAMES UTF8;\n" + create + "\n".join(files) + ROWS + good), "")
            for sql in WRONG:
                with self.subTest(sql):
                    output = self.isql(folder, f"CONNECT '{folder}/new.fdb' USER 'SYSDBA';\n{sql}\nROLLBACK;\n")
                    self.assertRegex(output, r"violation of|violates|Operation violates")

    def isql(self, folder, script):
        path = Path(folder, "script.sql")
        path.write_text(script, encoding="utf-8")
        done = subprocess.run([f"{FB5}/bin/isql", "-q", "-i", str(path)], capture_output=True, text=True,
                              env={**os.environ, "FIREBIRD": FB5, "LD_LIBRARY_PATH": f"{FB5}/lib"})
        return done.stdout + done.stderr


if __name__ == "__main__":
    unittest.main()
