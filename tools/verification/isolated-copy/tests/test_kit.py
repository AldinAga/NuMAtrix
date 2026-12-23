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
import schema_check  # noqa: E402
import stock  # noqa: E402
from engine import Engine, QueryError  # noqa: E402

SECRETS = ("Petar", "0101990710006", "tajna", "lozinka", "0601234567", "123456789", "nepoznato'", "dugim nazivom",
           "1010499", "6555.00")

SUF_SCRIPT = "CREATE DATABASE '@DB@' DEFAULT CHARACTER SET WIN1250;\nCREATE TABLE A (ID INTEGER);\nCOMMIT;\n"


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
        cls.home, clean = (rehearsal.new_home(Path(temporary.name) / name) for name in ("a", "b"))
        rehearsal.build_backup(cls.home, "MAIN", rehearsal.fixture_script(True))
        rehearsal.build_backup(cls.home, "SUF", SUF_SCRIPT)
        rehearsal.build_backup(clean, "MAIN", rehearsal.fixture_script(False))  # The same data without defects.
        kit_run(clean, "pripremi")
        cls.clean = Engine(clean)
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
        # The invented database has only a few of the views, so that stage cannot be complete.
        self.assertEqual({r[0]: r[1] for r in self.rows("pregled")},
                         {k: kit.PARTLY if k == "kontrole" else kit.DONE for k in kit.STAGES})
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
        found = sorted((r[4], r[5], r[6]) for r in self.rows("zalihe-razlike"))
        self.assertEqual(found, sorted([
            ("količina", "razlika", "-1"), ("prosek NAB_CENA_BEZ_P", "razlika do 0,01", "-0.0001 %"),
            ("red stanja", "nema reda, a ima prometa", "10"), ("red stanja", "nema reda, a ima prometa", "0"),
            ("red stanja", "stanje bez ijedne stavke", "0")]))
        self.assertIn(("RM_ZAGLAVLJE", "1", "1", "2"), self.rows("dupli-brojevi"))

    def test_the_documented_stock_examples_give_no_difference(self):
        context = kit.Context(self.clean.home, self.clean, {"MAIN": self.clean.databases / "MAIN.fdb"})
        kinds = {"1": "2", "2": "1", "3": "2", "4": "2"}
        result = stock.compare_set(context, "RM_", kinds, True)
        self.assertEqual({label for _, _, label in result.counts}, {"jednako"}, result.counts)
        self.assertEqual((result.table_value - result.line_value, result.exact, result.uncounted), (0, True, 0))
        self.assertEqual(sum(result.counts.values()), 10 * len(rehearsal.BALANCES))

    def test_view_that_never_ends_is_stopped_and_replacements_count(self):
        views = {r[0]: r for r in self.rows("err-pogledi")}
        self.assertEqual(views["ERR_NEZATVORENI_NALOZI"][5:], ("prekinuto posle 5 s", "nije izmereno"))
        replaced = {r[0]: r[2] for r in self.rows("err-zamene")}
        expected = {"PROKNJIZEN_BEZ_REDOVA_RM": "1", "NALOG_PRAZAN_RM": "1", "NEGATIVNA_KOLICINA_RM": "1", "DUPLE_SIFRE": "2",
                    "ARTIKAL_BEZ_BARKODA": "11", "INTERNI_BEZ_PARA": "2"}
        self.assertEqual({k: replaced[k] for k in expected}, expected)

    def test_environment_is_read_whole(self):
        self.assertIn(("MAIN", "veličina stranice", "16384"), self.rows("okolina"))

    def test_measurements(self):
        self.assertEqual(len(self.rows("brzina-zbir")), 6)
        self.assertEqual(len(self.rows("brzina-planovi")), 2)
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
        shutil.copyfile(self.clean.databases / "MAIN.fdb", home / "baze" / "MAIN.fdb")  # The marker of another copy.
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
        (home / "baze" / "SUF.fdb").unlink()
        self.refused(home, "pripremi", text="već postoji MAIN.fdb")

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
        privacy.write_csv(home / "rezultati" / "ZA-PREDAJU" / "podesavanja" / "KONTO.csv", ["x"], [["ana@primer.rs"]])
        self.refused(home, "pokreni", text="Arhiva nije napravljena")
        self.assertFalse((home / "rezultati" / "REZULTATI-ZA-PREDAJU.zip").exists())

    def test_deleting_asks_first_and_keeps_the_results(self):
        home = self.copy_of_home()
        self.assertEqual(kit_run(home, "obrisi", answer="ne")[0], 2)
        self.assertTrue((home / "baze" / "MAIN.fdb").exists())
        self.assertEqual(kit_run(home, "obrisi")[0], 0)
        self.assertFalse((home / "baze").exists())
        self.assertTrue((home / "rezultati" / "REZULTATI-ZA-PREDAJU.zip").exists())
        self.assertFalse((home / "rezultati" / "NE-IZNOSITI" / "podesavanja").exists())

    # Trouble on site --------------------------------------------------------------------------------

    def test_results_of_another_copy_are_set_aside(self):
        home = self.copy_of_home()
        self.assertEqual(kit_run(home, "obrisi")[0], 0)
        self.assertEqual(kit_run(home, "pripremi")[0], 0)
        code, screen = kit_run(home, "pokreni", "--samo", "sema")
        self.assertIn("sklonjeni u STARO-", screen)
        self.assertEqual([p.name for p in (home / "rezultati" / "ZA-PREDAJU").glob("tabele-*")], [])
        self.assertEqual(code, 1, "the other stages still wait")

    def test_a_failed_stage_does_not_stop_the_others(self):
        home = self.copy_of_home()
        (home / "rezultati" / "NE-IZNOSITI" / "stanje.json").write_text('{"kopije": {"MA', encoding="utf-8")

        def broken(context):
            raise MemoryError("tajna")

        stages = {"sema": ("Struktura", broken), "tabele": kit.STAGES["tabele"]}
        with mock.patch.object(kit, "STAGES", stages):
            code, screen = kit_run(home, "pokreni")
        self.assertEqual(code, 1, screen)
        self.assertIn("greška: MemoryError", screen)
        self.assertIn("Arhiva za predaju", screen)
        self.assertNotIn("tajna", screen)

    def test_an_interrupted_measurement_leaves_no_obstacle(self):
        home = self.copy_of_home()
        (home / "baze" / "MERENJE.fdb").write_bytes(b"x" * 1000)
        with mock.patch.object(benchmark, "CLIENTS", ()), mock.patch.object(benchmark, "SAMPLES", 3):
            code, screen = kit_run(home, "pokreni", "--samo", "brzina")
        self.assertIn("merenja 3 od 3", screen)
        self.assertFalse((home / "baze" / "MERENJE.fdb").exists())


class BackupTest(unittest.TestCase):
    """Backups as they can come from an old server or a USB disk."""

    EXTRA = """CREATE TABLE OZNAKA (KOD VARCHAR(12) NOT NULL, CONSTRAINT PK_OZNAKA PRIMARY KEY (KOD));
COMMIT;
INSERT INTO OZNAKA VALUES ('KLJUC-QWERT');
INSERT INTO OZNAKA VALUES ('KLJUC-QWERZ');
SET TERM ^;
CREATE PROCEDURE P_STARA AS BEGIN /* STAROSLOVO */ EXIT; END^
SET TERM ;^
COMMIT;
"""

    @classmethod
    def setUpClass(cls):
        temporary = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporary.cleanup)
        home = rehearsal.new_home(Path(temporary.name))
        rehearsal.build_backup(home, "MAIN", rehearsal.fixture_script(False) + cls.EXTRA)
        rehearsal.build_backup(home, "SUF", SUF_SCRIPT)
        cls.main, cls.suf = ((home / "backup" / f"{n}.fbk").read_bytes() for n in ("MAIN", "SUF"))

    def home_with(self, **backups):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        home = rehearsal.new_home(Path(temporary.name))
        for name, content in backups.items():
            (home / "backup" / f"{name}.fbk").write_bytes(content)
        return home

    def options(self, home):
        return kit.read_json(kit.manifest_path(home))["MAIN"]["restore_options"]

    def patched(self, old, new):
        self.assertEqual(self.main.count(old), 1)
        return self.main.replace(old, new)

    def test_old_letters_in_the_code_are_repaired_without_help(self):
        home = self.home_with(MAIN=self.patched(b"STAROSLOVO", b"STARO\xe8LOVO"), SUF=self.suf)
        code, screen = kit_run(home, "pripremi")
        self.assertEqual((code, self.options(home)), (0, ["-fix_fss_metadata", "WIN1250"]), screen)

    def test_duplicate_keys_are_restored_without_indexes_and_speed_is_skipped(self):
        home = self.home_with(MAIN=self.patched(b"KLJUC-QWERZ", b"KLJUC-QWERT"), SUF=self.suf)
        code, screen = kit_run(home, "pripremi")
        self.assertEqual((code, self.options(home)), (0, ["-n", "-i"]), screen)
        code, screen = kit_run(home, "pokreni", "--samo", "brzina")
        self.assertIn("urađeno delimično: preskočeno: kopija je vraćena bez indeksa", screen)

    def test_a_restore_without_checks_does_not_look_like_a_changed_structure(self):
        home = self.home_with(MAIN=self.main, SUF=self.suf)
        engine = Engine(home)
        engine.write_config()
        live = {}
        for options in ((), ("-n",)):
            database = engine.databases / f"X{len(options)}.fdb"
            engine.tool("gbak", "-c", *options, str(home / "backup" / "MAIN.fbk"), str(database))
            live[options] = schema_check.live_objects(engine, database)
        expected = [dict(type=k, name=n, table=t, detail=d, hash=h) for (k, n), (t, d, h) in live[()].items()]
        self.assertNotEqual(schema_check.compare(expected, live[("-n",)])[1], [])
        self.assertEqual(schema_check.compare(expected, live[("-n",)], ["-n"])[1], [])

    def test_an_incomplete_backup_is_named_and_the_finished_one_is_kept(self):
        home = self.home_with(MAIN=self.main[:len(self.main) * 2 // 3], SUF=self.suf)
        code, screen = kit_run(home, "pripremi")
        self.assertEqual(code, 2, screen)
        self.assertIn("oštećen ili nije ceo prekopiran", screen)
        (home / "backup" / "MAIN.fbk").write_bytes(self.main)
        code, screen = kit_run(home, "pripremi")
        self.assertEqual(code, 0, screen)
        self.assertIn("SUF: već je vraćena", screen)

    def test_swapped_files_and_wrong_names_are_noticed(self):
        for backups, text in ((dict(MAIN=self.suf, SUF=self.main), "zamenjeni"), (dict(MAIN=self.suf), "nije baza MAIN"),
                              ({"MAIN": self.main, "SUF.fbk": self.suf}, "Preimenujte ili sklonite: SUF.fbk.fbk")):
            code, screen = kit_run(self.home_with(**backups), "pripremi")
            self.assertEqual(code, 2, screen)
            self.assertIn(text, screen)

    def test_a_missing_suf_must_be_confirmed(self):
        home = self.home_with(MAIN=self.main)
        self.assertEqual(kit_run(home, "pripremi", answer="")[0], 2)
        self.assertEqual(kit_run(home, "pripremi")[0], 0)


if __name__ == "__main__":
    unittest.main()
