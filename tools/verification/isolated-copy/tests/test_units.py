"""Tests that need no Firebird."""
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import guard  # noqa: E402
import privacy  # noqa: E402
import schema_check  # noqa: E402
from engine import QueryError, check_output, parse_rows  # noqa: E402


class GuardTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()

    def test_a_connected_machine_is_refused_and_the_address_is_not_shown(self):
        with mock.patch.object(guard, "network_addresses", return_value=["10.1.2.3"]):
            with self.assertRaises(guard.Refused) as caught:
                guard.check_machine()
        self.assertNotIn("10.1.2.3", str(caught.exception))

    def test_a_running_database_server_is_refused(self):
        with socket.socket() as server:
            server.bind(("127.0.0.1", 0))
            server.listen()
            self.assertTrue(guard.port_in_use(server.getsockname()[1]))
        with mock.patch.object(guard, "network_addresses", return_value=[]), \
                mock.patch.object(guard, "port_in_use", return_value=True), self.assertRaises(guard.Refused):
            guard.check_machine()

    def test_local_addresses(self):
        for address in ("127.0.0.1", "169.254.7.1", "::1", "fe80::1%4"):
            self.assertTrue(guard.is_local_only(address), address)
        for address in ("10.0.0.5", "192.168.1.4", "100.64.0.1", "2a00::1", "fd00::1"):
            self.assertFalse(guard.is_local_only(address), address)

    def test_network_and_unusual_paths_are_refused(self):
        self.assertTrue(guard.is_remote_path(Path("//server/share/kit")))
        for folder in ("/tmp/kopija šest", "/tmp/a'b", "/tmp/$(x)"):
            with self.assertRaises(guard.Refused):
                guard.check_folder(Path(folder))

    def test_only_a_gbak_file_is_accepted(self):
        backup = self.folder / "MAIN.fbk"
        with self.assertRaises(guard.Refused):
            guard.check_backup(backup)
        # A database page header, a ZIP archive, an empty file.
        for head in (b"\x01\x00\x39\x30", b"PK\x03\x04", b""):
            backup.write_bytes(head + bytes(20) if head else b"")
            with self.assertRaises(guard.Refused):
                guard.check_backup(backup)
        backup.write_bytes(b"\x00\x02\x04\x0a" + bytes(20))
        guard.check_backup(backup)

    def test_a_database_outside_the_folder_or_with_a_second_name_is_refused(self):
        inside, outside = self.folder / "baze", self.folder / "drugo"
        inside.mkdir(), outside.mkdir()
        (outside / "MAIN.fdb").write_bytes(b"x")
        with self.assertRaises(guard.Refused):
            guard.check_copy_path(outside / "MAIN.fdb", inside)
        (inside / "MAIN.fdb").hardlink_to(outside / "MAIN.fdb")
        with self.assertRaises(guard.Refused):
            guard.check_copy_path(inside / "MAIN.fdb", inside)
        (inside / "MAIN.fdb").unlink()
        try:
            (inside / "MAIN.fdb").symlink_to(outside / "MAIN.fdb")
        except OSError:
            self.skipTest("no right to make a symbolic link")
        with self.assertRaises(guard.Refused):
            guard.check_copy_path(inside / "MAIN.fdb", inside)


class PrivacyTest(unittest.TestCase):
    SUSPICIOUS = ("ana@primer.rs", "0101990710006", "160-0000000000001-23", "server 10.20.30.40", "https://primer.rs",
                  r"D:\podaci\x", r"\\server\deo", "lozinka: abc", "zvati 061 234 5678", "+381 61 2345678", "PIB 123456789")

    def test_suspicious_texts_are_hidden_whole(self):
        for text in self.SUSPICIOUS:
            self.assertEqual(privacy.scrub(text), f"<sakriveno, dužina {len(text)}>")
        for text in ("Kupci u zemlji", "Kurs 1.2", "Rabat 10-20%", "20401", ""):
            self.assertEqual(privacy.scrub(text), text)

    def test_the_last_scan_names_the_place_but_not_the_value(self):
        with tempfile.TemporaryDirectory() as folder:
            privacy.write_csv(Path(folder) / "a" / "x.csv", ["k"], [["u redu"], ["ana@primer.rs"]])
            self.assertEqual(privacy.scan(Path(folder)), ["a/x.csv, red 3: e-adresa"])

    def test_pseudonyms_are_stable_on_one_machine_only(self):
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            first, again = privacy.Pseudonyms(Path(a)), privacy.Pseudonyms(Path(a))
            self.assertEqual(first.label("ART", "7"), again.label("ART", "7"))
            self.assertNotEqual(first.label("ART", "7"), first.label("OBJ", "7"))
            self.assertNotEqual(first.label("ART", "7"), privacy.Pseudonyms(Path(b)).label("ART", "7"))


class OutputTest(unittest.TestCase):
    def test_rows_with_line_breaks_and_null(self):
        text = "\n".join(["C0".ljust(32) + "prvi", "@ nije kraj", "C1".ljust(32) + "<null>", "@".ljust(32) + "@@ROW", ""])
        self.assertEqual(parse_rows(text, ["C0", "C1"]), [{"C0": "prvi\n@ nije kraj", "C1": None}])
        with self.assertRaises(QueryError):
            parse_rows("C0".ljust(32) + "prekinuto", ["C0", "C1"])

    def test_an_error_exports_only_its_code(self):
        with self.assertRaises(QueryError) as caught:
            check_output("Statement failed, SQLSTATE = 22018\nconversion error from string \"tajna\"", 1)
        self.assertEqual(str(caught.exception), "SQLSTATE 22018")
        self.assertIn("tajna", caught.exception.detail)


class SchemaTest(unittest.TestCase):
    def test_trigger_types_match_firebird(self):
        for event, value in (("BEFORE INSERT", 1), ("AFTER INSERT", 2), ("BEFORE UPDATE", 3), ("AFTER DELETE", 6),
                             ("BEFORE INSERT OR UPDATE", 17), ("AFTER INSERT OR UPDATE OR DELETE", 114)):
            self.assertEqual(schema_check.trigger_type(event), value, event)

    def test_layout_is_ignored_and_code_is_not(self):
        base = schema_check.source_hash("AS\nbegin\n  a = 1;\nend")
        self.assertEqual(base, schema_check.source_hash("begin a = 1; end^"))
        self.assertNotEqual(base, schema_check.source_hash("begin a = 2; end"))

    def test_differences(self):
        expected = [dict(type="VIEW", name=n, table="", detail="", hash="1") for n in ("A", "B")]
        summary, differences = schema_check.compare(expected, {("VIEW", "A"): ("", "", "2"), ("VIEW", "C"): ("", "", "1")})
        self.assertEqual(differences, [["VIEW", "A", "", "drugi sadržaj"], ["VIEW", "B", "", "nema u kopiji"],
                                       ["VIEW", "C", "", "nema u izvozu"]])
        self.assertEqual(summary, [["VIEW", 2, 2, 3]])


if __name__ == "__main__":
    unittest.main()
