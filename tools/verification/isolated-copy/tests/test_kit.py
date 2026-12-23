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
import error_checks  # noqa: E402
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

    def local_log(self):
        """The data are invented here, so a failure can show what the kit keeps on the machine."""
        return (self.home / "rezultati" / "NE-IZNOSITI" / "dnevnik.txt").read_text("utf-8")[-3000:]

    def test_everything_ran_and_the_copy_did_not_change(self):
        self.assertEqual((self.prepared[0], self.finished[0]), (0, 0), self.prepared[1] + self.finished[1])
        # The invented database has only a few of the views, so that stage cannot be complete.
        self.assertEqual({r[0]: r[1] for r in self.rows("pregled")},
                         {k: kit.PARTLY if k == "kontrole" else kit.DONE for k in kit.STAGES},
                         "\n" + self.local_log())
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

    def changed_clean(self, *statements):
        """The clean data in a writable file, with a few additions."""
        database = self.clean.databases / f"{self._testMethodName}.fdb"
        shutil.copyfile(self.clean.databases / "MAIN.fdb", database)
        self.addCleanup(database.unlink, missing_ok=True)
        self.clean.tool("gfix", "-mode", "read_write", str(database))
        self.clean.script(database, ";\n".join(statements) + ";\nCOMMIT;\n")
        context = kit.Context(self.clean.home, self.clean, {"MAIN": database})
        context.private.mkdir(parents=True, exist_ok=True)
        return context

    def lines(self, item, *amounts):
        return [f"INSERT INTO RM_DNEVNIK (ID, ZAGLAVLJE_ID, ARTIKAL_ID, ULAZ, IZLAZ, NAB_CENA_BEZ_P) "
                f"VALUES ({item}{number}, (SELECT MIN(ID) FROM RM_ZAGLAVLJE WHERE OBJEKAT_ID = 1), {item}, {received}, {issued}, {price})"
                for number, (received, issued, price) in enumerate(amounts)]

    def test_absurd_amounts_stay_out_of_the_value(self):
        kinds = {"1": "2", "2": "1", "3": "2", "4": "2"}
        good = 10 * len(rehearsal.BALANCES)
        # Each sum fits, but not their difference: 60 billion received back and 60 billion issued.
        opposite = self.lines(9001, (-60_000_000, 0, 1000), (0, 60_000_000, 1000))
        with mock.patch.object(stock, "MAX_LARGE_PAIRS", 1):
            for statements, exact, skipped in ((opposite, True, 1), (opposite + self.lines(9002, (10**9, 0, 1000)), False, 2)):
                context = self.changed_clean(*statements)
                result = stock.compare_set(context, "RM_", kinds, True)
                self.assertEqual((result.exact, result.uncounted, result.counts["2", "red stanja", "prevelik iznos: stari obračun može da pukne"]),
                                 (exact, skipped, skipped))
                self.assertEqual(sum(n for (_, _, label), n in result.counts.items() if label == "jednako"), good)
                self.assertLess(abs(result.table_value - result.line_value), 1)

    def test_a_document_with_two_final_kinds_counts_once(self):
        def count(*statements):
            context = self.changed_clean(*statements)
            row = self.clean.select(context.databases["MAIN"], {"N": "N"}, f"FROM ({error_checks.not_transferred(True)})")
            self.doCleanups()
            return int(row[0]["N"])

        before = count("DELETE FROM VRSTA_DOKUMENTA_POC_KON WHERE ID < 0")
        kind = "(SELECT FIRST 1 POC_VRSTA_DOKUMENTA_ID FROM VRSTA_DOKUMENTA_POC_KON WHERE COALESCE(NE_KORISTI_SE, 0) = 0)"
        self.assertGreater(before, 0)
        self.assertEqual(before, count("INSERT INTO VRSTA_DOKUMENTA_POC_KON (ID, POC_VRSTA_DOKUMENTA_ID, KON_DOKUMENT_VRSTA_ID) "
                                       f"SELECT 9999, {kind}, 9999 FROM RDB$DATABASE"))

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
            self.assertTrue(attempts, self.local_log())
            self.assertEqual(int(attempts), int(clients) * benchmark.DOCUMENTS_PER_CLIENT)
            self.assertEqual(saved, attempts)

    def test_a_second_run_skips_finished_steps(self):
        code, screen = kit_run(self.home, "pokreni")
        self.assertEqual((code, screen.count("već urađeno")), (0, len(kit.STAGES)), screen)

    def test_names_made_on_site_do_not_leave(self):
        header = (self.out / "podesavanja" / "VRSTA_DOKUMENTA.csv").read_text("utf-8-sig").splitlines()[0]
        self.assertNotIn("TAJNO", header)
        self.assertIn("KOL-", header)
        plans = " ".join(r[1] for r in self.rows("brzina-planovi"))
        self.assertIn("RDB$PRIMARY", plans)
        self.assertNotIn("IX_PETAR", plans)
        self.assertIn("IDX-", plans)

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

    def test_a_second_window_is_refused(self):
        with guard.only_one(self.home):
            self.refused(self.home, "pokreni", text="u drugom prozoru")

    def test_an_open_file_is_explained(self):
        home = self.copy_of_home()
        with mock.patch.object(kit, "write_environment", side_effect=PermissionError):
            self.refused(home, "pokreni", text="Zatvorite Excel")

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
CREATE TABLE STARI_DNEVNIK (OPIS VARCHAR(20) CHARACTER SET UNICODE_FSS, NOVO VARCHAR(20) CHARACTER SET UTF8);
COMMIT;
INSERT INTO STARI_DNEVNIK VALUES ('STARIPODATAK', 'NOVIPODATAK');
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

    def test_old_letters_in_the_data_are_repaired_or_explained(self):
        home = self.home_with(MAIN=self.patched(b"STARIPODATAK", b"STARI\xe8ODATAK"), SUF=self.suf)
        code, screen = kit_run(home, "pripremi")
        self.assertEqual((code, self.options(home)), (0, ["-fix_fss_data", "WIN1250"]), screen)
        both = self.main.replace(b"STARIPODATAK", b"STARI\xe8ODATAK").replace(b"STAROSLOVO", b"STARO\xe8LOVO")
        second = self.home_with(MAIN=both, SUF=self.suf)
        code, screen = kit_run(second, "pripremi")
        self.assertEqual((code, sorted(self.options(second))),
                         (0, ["-fix_fss_data", "-fix_fss_metadata", "WIN1250", "WIN1250"]), screen)
        engine = Engine(home)
        self.assertEqual(engine.select(engine.databases / "MAIN.fdb", {"O": "OPIS"}, "FROM STARI_DNEVNIK"), [{"O": "STARIčODATAK"}])
        home = self.home_with(MAIN=self.patched(b"NOVIPODATAK", b"NOVI\xe8ODATAK"), SUF=self.suf)
        code, screen = kit_run(home, "pripremi")
        self.assertEqual(code, 2, screen)
        self.assertIn("Novi prepis neće pomoći", screen)

    def test_duplicate_keys_leave_out_only_their_own_index(self):
        home = self.home_with(MAIN=self.patched(b"KLJUC-QWERZ", b"KLJUC-QWERT"), SUF=self.suf)
        code, screen = kit_run(home, "pripremi")
        self.assertEqual((code, self.options(home)), (0, ["-n", "-i"]), screen)
        code, screen = kit_run(home, "pokreni", "--samo", "brzina")
        self.assertIn("merenja 3 od 3", screen)
        self.assertEqual(kit.read_json(kit.manifest_path(home))["MAIN"]["indexes_not_active"], 1)
        with mock.patch.object(benchmark, "MEASURED_TABLES", ("OZNAKA",)):
            code, screen = kit_run(home, "pokreni", "--samo", "brzina")
        self.assertIn("urađeno delimično: preskočeno: tabelama koje se mere nedostaje indeks", screen)

    def test_a_disk_that_fills_while_indexes_are_built_is_noticed(self):
        home = self.home_with(MAIN=self.main, SUF=self.suf)
        engine = Engine(home)
        engine.write_config()
        database = engine.databases / "X.fdb"
        engine.tool("gbak", "-c", "-i", str(home / "backup" / "MAIN.fbk"), str(database))
        with mock.patch.object(engine, "attempt", return_value="No space left on device"), self.assertRaises(guard.Refused):
            kit.activate_indexes(engine, "MAIN", database)
        with mock.patch.object(kit, "ALMOST_FULL", 10**18), self.assertRaises(guard.Refused):
            kit.activate_indexes(engine, "MAIN", database)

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
        for backups, text in ((dict(MAIN=self.suf, SUF=self.main), "Fajl SUF.fbk nije baza SUF"), (dict(MAIN=self.suf), "nije baza MAIN"),
                              ({"MAIN": self.main, "SUF.fbk": self.suf}, "Preimenujte ili sklonite: SUF.fbk.fbk")):
            code, screen = kit_run(self.home_with(**backups), "pripremi")
            self.assertEqual(code, 2, screen)
            self.assertIn(text, screen)

    def test_a_suf_larger_than_main_is_asked_about_before_the_restore(self):
        code, screen = kit_run(self.home_with(MAIN=self.suf, SUF=self.main), "pripremi", answer="")
        self.assertEqual(code, 2)
        self.assertNotIn("vraćam", screen)

    def test_a_missing_suf_must_be_confirmed(self):
        home = self.home_with(MAIN=self.main)
        self.assertEqual(kit_run(home, "pripremi", answer="")[0], 2)
        self.assertEqual(kit_run(home, "pripremi")[0], 0)


if __name__ == "__main__":
    unittest.main()
