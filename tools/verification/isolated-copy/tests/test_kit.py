"""The whole kit on a Firebird 3 database with invented data: once to the end, then every refusal."""
import contextlib
import io
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]

import benchmark  # noqa: E402
import guard  # noqa: E402
import kit  # noqa: E402
import privacy  # noqa: E402
import rehearsal  # noqa: E402
import stock  # noqa: E402
from engine import Engine, QueryError  # noqa: E402

SECRETS = ("Petar", "0101990710006", "tajna", "lozinka", "0601234567", "123456789", "nepoznato'", "dugim nazivom",
           "1010499", "6555.00")


def kit_run(home, *arguments, answer="DA"):
    """Return the exit code and what the administrator sees."""
    screen = io.StringIO()
    with contextlib.redirect_stdout(screen), mock.patch("builtins.input", return_value=answer):
        code = rehearsal.isolated(kit.main, list(arguments), home)
    return code, screen.getvalue()


class KitTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        cls.home = rehearsal.new_home(Path(temporary.name))
        rehearsal.build_backup(cls.home, "MAIN", rehearsal.fixture_script(True))
        rehearsal.build_backup(cls.home, "SUF", rehearsal.fixture_script(False))  # The same data without defects.
        cls.prepared = kit_run(cls.home, "pripremi")
        cls.engine = Engine(cls.home)
        cls.databases = {n: cls.engine.databases / f"{n}.fdb" for n in ("MAIN", "SUF")}
        cls.before = {n: kit.sha256(p) for n, p in cls.databases.items()} if cls.prepared[0] == 0 else {}
        with mock.patch.object(benchmark, "START_DELAY_S", 4):
            cls.finished = kit_run(cls.home, "pokreni", "--najduze", "5")
        cls.out = cls.home / "rezultati" / "ZA-PREDAJU"

    def rows(self, name):
        return [tuple(r.values()) for r in privacy.read_csv(self.out / f"{name}.csv")]

    def test_everything_ran_and_the_copy_did_not_change(self):
        self.assertEqual((self.prepared[0], self.finished[0]), (0, 0), self.prepared[1] + self.finished[1])
        self.assertEqual({r[1] for r in self.rows("pregled")}, {"urađeno"})
        self.assertEqual(self.before, {n: kit.sha256(p) for n, p in self.databases.items()})
        self.assertEqual(sorted(p.name for p in self.engine.databases.iterdir()), ["MAIN.fdb", "SUF.fdb", "kopija.json"])

    def test_the_archive_holds_no_secret(self):
        with zipfile.ZipFile(self.home / "rezultati" / "REZULTATI-ZA-PREDAJU.zip") as archive:
            names = archive.namelist()
            text = "\n".join(archive.read(n).decode("utf-8-sig") for n in names)
        self.assertIn("podesavanja/PARAMETAR.csv", names)
        for secret in SECRETS:
            self.assertNotIn(secret, text)
        self.assertIn("Petar", (self.home / "rezultati/NE-IZNOSITI/podesavanja/KONTO.csv").read_text("utf-8-sig"))

    def test_planted_stock_defects_are_found_and_nothing_else(self):
        found = sorted((r[4], r[5], r[6]) for r in self.rows("zalihe-razlike") if "nije poređeno" not in r[5])
        self.assertEqual(found, sorted([
            ("količina", "razlika", "-1"), ("prosek NAB_CENA_BEZ_P", "zaokruživanje", "-0.0001"),
            ("red stanja", "nema reda, a ima prometa", "10"), ("red stanja", "nema reda, a ima prometa", "0"),
            ("red stanja", "prazno stanje bez stavki", "0")]))

    def test_the_documented_stock_examples_give_no_difference(self):
        context = kit.Context(self.home, self.engine, {"MAIN": self.databases["SUF"]})
        context.pseudonyms = privacy.Pseudonyms(self.home / "rezultati" / "NE-IZNOSITI")
        counts, _, _, value, exact = stock.compare_set(context, "RM_", {str(i): "2" for i in range(1, 5)}, True)
        # BR-INV-001: pieces are divided in the quantity but not in the value, so one item has a negative average.
        negative = sum(n for (_, _, label), n in counts.items() if label.startswith("nije poređeno: negativan prosek"))
        self.assertEqual((negative, sum(n for (_, _, label), n in counts.items() if label == "jednako")), (6, 94), counts)
        self.assertEqual((value, exact), (0, True))
        self.assertEqual(sum(counts.values()), 10 * len(rehearsal.BALANCES))

    def test_view_that_never_ends_is_stopped_and_replacements_count(self):
        views = {r[0]: r for r in self.rows("err-pogledi")}
        self.assertEqual(views["ERR_NEZATVORENI_NALOZI"][5:], ("prekinuto posle 5 s", "nije izmereno"))
        replaced = {r[0]: r[2] for r in self.rows("err-zamene")}
        expected = {"PROKNJIZEN_BEZ_REDOVA_RM": "1", "NALOG_PRAZAN_RM": "1", "NEGATIVNA_KOLICINA_RM": "1", "DUPLE_SIFRE": "2",
                    "ARTIKAL_BEZ_BARKODA": "11", "INTERNI_BEZ_PARA": "2"}
        self.assertEqual({k: replaced[k] for k in expected}, expected)
        self.assertIn(("RM_ZAGLAVLJE", "1", "1", "2"), self.rows("dupli-brojevi"))

    def test_environment_is_read_whole(self):
        self.assertIn(("MAIN", "veličina stranice", "16384"), self.rows("okolina"))

    def test_measurements(self):
        self.assertEqual(len(self.rows("brzina-zbir")), 6)
        for clients, attempts, saved, *_ in self.rows("brzina-numeracija"):
            self.assertEqual(int(attempts), int(clients) * benchmark.DOCUMENTS_PER_CLIENT)
            self.assertEqual(saved, attempts)

    def test_a_second_run_skips_finished_steps(self):
        code, screen = kit_run(self.home, "pokreni")
        self.assertEqual((code, screen.count("već urađeno")), (0, len(kit.STAGES)), screen)

    # Refusals ---------------------------------------------------------------------------------------

    def refused(self, home, *arguments, text=""):
        code, screen = kit_run(home, *arguments)
        self.assertEqual(code, 2, screen)
        self.assertIn("ZAUSTAVLJENO", screen)
        self.assertIn(text, screen)

    def copy_of_home(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = Path(temporary.name).resolve() / "ACIS-KOPIJA"
        shutil.copytree(self.home, home, symlinks=True)
        Engine(home).write_config()
        return home

    def test_a_network_stops_both_commands(self):
        for command in ("pripremi", "pokreni"):
            screen = io.StringIO()
            with contextlib.redirect_stdout(screen), mock.patch.object(guard, "network_addresses", return_value=["10.0.0.5"]):
                self.assertEqual(kit.main([command], self.home), 2)
            self.assertIn("povezan na mrežu", screen.getvalue())

    def test_a_writable_database_is_refused(self):
        home = self.copy_of_home()
        engine = Engine(home)
        engine.tool("gfix", "-mode", "read_write", str(engine.databases / "MAIN.fdb"))
        self.refused(home, "pokreni", text="nije kopija")

    def test_another_database_is_refused(self):
        home = self.copy_of_home()
        shutil.copyfile(home / "baze" / "SUF.fdb", home / "baze" / "MAIN.fdb")  # The marker of another copy.
        self.refused(home, "pokreni", text="nije kopija")

    def test_a_changed_configuration_is_refused(self):
        home = self.copy_of_home()
        with open(home / "firebird" / "firebird.conf", "a", encoding="ascii") as handle:
            handle.write("Providers = Remote,Engine12\n")
        self.refused(home, "pokreni", text="Podešavanje Firebirda")

    def test_an_unprepared_folder_and_a_second_preparation_are_refused(self):
        home = self.copy_of_home()
        self.refused(home, "pripremi", text="već pripremljena")
        (home / "baze" / "kopija.json").unlink()
        self.refused(home, "pokreni", text="nije pripremljena")
        self.refused(home, "pripremi", text="već postoji")

    def test_the_engine_itself_refuses_servers_other_folders_and_writes(self):
        outside = self.home.parent / "drugo.fdb"
        shutil.copyfile(self.databases["SUF"], outside)
        for target in ("localhost:employee", "inet://localhost/employee", str(outside)):
            process = self.engine.popen([self.engine.program("gbak"), "-b", "-user", "SYSDBA", target,
                                         str(self.home / "tmp" / "x.fbk")], stdout=-3, stderr=-3)
            self.assertNotEqual(process.wait(timeout=60), 0, target)
        with self.assertRaises(QueryError):
            self.engine.script(self.databases["MAIN"], "DELETE FROM ARTIKAL_BARKOD;\nCOMMIT;\n")

    def test_a_suspicious_result_stops_the_archive(self):
        home = self.copy_of_home()
        privacy.write_csv(home / "rezultati" / "ZA-PREDAJU" / "novo.csv", ["x"], [["ana@primer.rs"]])
        self.refused(home, "pokreni", text="Arhiva nije napravljena")
        self.assertFalse((home / "rezultati" / "REZULTATI-ZA-PREDAJU.zip").exists())

    def test_deleting_asks_first_and_keeps_the_results(self):
        home = self.copy_of_home()
        self.assertEqual(kit_run(home, "obrisi", answer="ne")[0], 2)
        self.assertTrue((home / "baze" / "MAIN.fdb").exists())
        self.assertEqual(kit_run(home, "obrisi")[0], 0)
        self.assertFalse((home / "baze").exists())
        self.assertTrue((home / "rezultati" / "REZULTATI-ZA-PREDAJU.zip").exists())


class BrokenDataTest(unittest.TestCase):
    def test_data_that_break_a_rule_lead_to_the_second_command(self):
        """Firebird 3 no longer lets us make such data, so only the message of gbak is imitated."""
        def failing_restore(engine, name, *arguments, message=""):
            raise QueryError("gbak, kod 1", 'gbak: ERROR:validation error for column "A"."B", value "*** null ***"')

        with tempfile.TemporaryDirectory() as folder:
            home = rehearsal.new_home(Path(folder))
            rehearsal.build_backup(home, "MAIN", rehearsal.fixture_script(False))
            with mock.patch.object(Engine, "tool", failing_restore):
                code, screen = kit_run(home, "pripremi")
            self.assertEqual(code, 2, screen)
            self.assertIn("1B-PRIPREMI-BEZ-PROVERE", screen)
            code, screen = kit_run(home, "pripremi", "--bez-provere-podataka")
            self.assertEqual(code, 0, screen)
            self.assertIn('"validity_checked": false', (home / "baze" / "kopija.json").read_text("ascii"))


if __name__ == "__main__":
    unittest.main()
