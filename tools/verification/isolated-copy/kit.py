"""Isolated copy kit. The administrator starts it through the .cmd files; see UPUTSTVO.txt.

    python kit.py pripremi                            restore the backups and lock the copies
    python kit.py pokreni [--samo NAZIV] [--ponovo]   run the read-only checks and make the archive
    python kit.py obrisi                              delete the databases, keep the results
"""
from __future__ import annotations

import argparse
import ctypes
import hashlib
import json
import os
import platform
import re
import shutil
import sys
import time
import traceback
import uuid
import zipfile
from dataclasses import dataclass, field
from functools import cached_property
from datetime import datetime
from pathlib import Path

CODE = Path(__file__).resolve().parent
sys.path.insert(0, str(CODE))  # The portable Python may start without the script's folder.

import benchmark  # noqa: E402
import error_checks  # noqa: E402
import guard  # noqa: E402
import privacy  # noqa: E402
import schema_check  # noqa: E402
import settings_export  # noqa: E402
import stock  # noqa: E402
import usage  # noqa: E402
import windows  # noqa: E402
from engine import Engine, QueryError, QueryTimeout, literal, quote  # noqa: E402

STAGES = {
    "sema": ("Poređenje strukture baze", schema_check.run),
    "podesavanja": ("Izvoz podešavanja", settings_export.run),
    "tabele": ("Broj redova i upotreba tabela", usage.run),
    "kontrole": ("Kontrole ERR_*", error_checks.run),
    "zalihe": ("Poređenje zaliha", stock.run),
    "brzina": ("Merenje brzine", benchmark.run),
}
DONE, PARTLY, FAILED = "urađeno", "urađeno delimično", "greška"
ALMOST_FULL = 50_000_000
DISK_FACTOR = 5  # restored file, second file for measurements, temporary files
BACKUP_NOTE = "OVDE-STAVITE-BACKUP.txt"
# Only these files enter the archive, whatever else somebody puts into the folder.
ARCHIVED = re.compile(r"(okolina|pregled|sema-\w+-(zbir|razlike|prava)|podesavanja-(pregled|nedostaju-parametri)|tabele-\w+|"
                      r"err-(pogledi|zamene|razlika-u-ceni|prazne-vrednosti)|dupli-brojevi|dokumenta-u-upotrebi|"
                      r"zalihe-(zbir|razlike|napomene)|brzina-(zbir|uzorci|planovi|numeracija)|podesavanja/(" + "|".join(settings_export.TABLES) + r"))\.csv")
# What gbak says when old data do not fit: message, options that let the restore continue, explanation.
REMEDIES = (
    (re.compile("FIX_FSS_DATA", re.I), ["-fix_fss_data", "WIN1250"], "stari zapis slova u podacima"),
    (re.compile("FIX_FSS_METADATA", re.I), ["-fix_fss_metadata", "WIN1250"], "stari zapis slova u opisu baze"),
    (re.compile("validation error", re.I), ["-n"], "podaci ne prolaze proveru"),
    (re.compile("violation of|duplicate value|cannot commit index|could not be activated|not online due to", re.I), ["-n", "-i"],
     "dupli ključevi ili pokidane veze, vraćam bez indeksa"),
)
FATAL = (
    (re.compile("No (?:free )?space (?:left|found|on device)|not enough space|There is not enough", re.I), "nema mesta na disku. Oslobodite prostor i pokrenite ponovo"),
    (re.compile("unexpected end of file|end of file|volume|expected (backup|record)|do not recognize|"
                "bad attribute|checksum", re.I),
     "backup fajl je oštećen ili nije ceo prekopiran. Prekopirajte ga ponovo; ako se ponovi, uzmite drugi backup"),
    (re.compile("malformed string|transliterat", re.I),
     "u bazi ima slova koja Firebird ne može da pročita ni posle popravke. Novi prepis neće pomoći; javite vlasniku"),
    (re.compile("unsupported|requires version|format version", re.I), "backup je iz novije verzije Firebirda od 3.0. Javite vlasniku"),
)


@dataclass
class Context:
    home: Path
    engine: Engine
    databases: dict[str, Path]
    restore_options: dict[str, list[str]] = field(default_factory=dict)
    reference_date: str = ""
    timeout: int = 300
    marker: str = guard.MARKER_TABLE
    expected: Path = CODE / "expected"
    unfinished: int = 0  # queries of the current stage that gave no result

    @property
    def out(self) -> Path:
        return self.home / "rezultati" / "ZA-PREDAJU"

    @property
    def private(self) -> Path:
        return self.home / "rezultati" / "NE-IZNOSITI"

    @cached_property
    def pseudonyms(self) -> privacy.Pseudonyms:
        self.private.mkdir(parents=True, exist_ok=True)
        return privacy.Pseudonyms(self.private)

    @cached_property
    def known_names(self) -> set[str]:
        return {row[c] for row in privacy.read_csv(self.expected / "objects.csv") for c in ("name", "table")}

    def public_name(self, kind: str, name: str) -> str:
        """Names from the exports are in expected/objects.csv, so in the repository. Any other name was given on site and can hold anything."""
        return name if name in self.known_names or re.fullmatch(r"(RDB\$\w+|INTEG_\d+)", name) else self.pseudonyms.label(kind, name)

    def note(self, subject: str, error: Exception, unfinished: bool = True) -> None:
        """Full error text can hold data, so it goes only into the local log."""
        self.unfinished += unfinished
        detail = getattr(error, "detail", "") or f"{type(error).__name__} {error}"
        with open(self.private / "dnevnik.txt", "a", encoding="utf-8") as log:
            log.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {subject}: {detail}\n")


def sha256(path: Path) -> str:
    with open(path, "rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def manifest_path(home: Path) -> Path:
    return home / "baze" / "kopija.json"


def verify_copy(engine: Engine, database: Path, entry: dict) -> None:
    """The file is ours, it carries our marker, and the engine itself refuses every write to it."""
    guard.check_copy_path(database, engine.databases)
    refusal = guard.Refused(f"Baza {database.name} nije kopija koju je ovaj paket napravio. Ništa nije pokrenuto.")
    try:
        row = engine.select(database, {"M": "M.ID", "R": "D.MON$READ_ONLY"},
                            f"FROM {guard.MARKER_TABLE} M CROSS JOIN MON$DATABASE D")
    except QueryError as error:
        (engine.temporary / "greska.txt").write_text(error.detail, encoding="utf-8")
        raise refusal from None
    if [r["M"] for r in row] != [entry["marker"]] or row[0]["R"] != "1":
        raise refusal


def write_json(path: Path, content: dict) -> None:
    """A power cut in the middle must leave the old file or the new one, never a half."""
    temporary = path.with_suffix(".novo")
    temporary.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, path)


def read_json(path: Path) -> dict:
    try:
        content = json.loads(path.read_text(encoding="utf-8"))
        return content if isinstance(content, dict) else {}
    except (OSError, ValueError):
        return {}


def find_backups(folder: Path) -> dict[str, Path]:
    # SUF first: it is small, so a swapped or missing file shows up before the long restore.
    backups = {"SUF": folder / "SUF.fbk", "MAIN": folder / "MAIN.fbk"}
    others = [p.name for p in folder.iterdir() if p.name != BACKUP_NOTE and p.name.lower() not in ("suf.fbk", "main.fbk")]
    if others:
        raise guard.Refused("U folderu backup smeju da budu samo MAIN.fbk i SUF.fbk. Preimenujte ili sklonite: " +
                            ", ".join(sorted(others)))
    if not backups["SUF"].exists():
        guard.check_backup(backups["MAIN"])
        if input("Nema fajla SUF.fbk. Za nastavak samo sa glavnom bazom upišite DA\n"
                 "(ako SUF dodate kasnije, sve provere kreću iz početka): ").strip().upper() != "DA":
            raise guard.Refused("Stavite SUF.fbk u folder backup, pa pokrenite ponovo.")
        del backups["SUF"]
    for backup in backups.values():
        guard.check_backup(backup)
    if "SUF" in backups and backups["SUF"].stat().st_size > backups["MAIN"].stat().st_size and \
            input("SUF.fbk je veći od MAIN.fbk, pa su možda zamenjeni. Ako ste sigurni da nisu, upišite DA: ").strip().upper() != "DA":
        raise guard.Refused("Proverite koji fajl je glavna baza. Ako su MAIN.fbk i SUF.fbk zamenjeni, zamenite im imena.")
    return backups


def remove_partial(partial: Path) -> None:
    """Left behind by an interrupted attempt of this kit."""
    try:
        partial.unlink(missing_ok=True)
    except PermissionError:
        raise guard.Refused("Prethodno vraćanje baze još radi. Restartujte računar i pokrenite ponovo.") from None


def activate_indexes(engine: Engine, name: str, database: Path) -> int:
    """After -i no index works and large tables cannot be compared. Turn on all that the data allow; return the rest."""
    inactive = "FROM RDB$INDICES I LEFT JOIN RDB$RELATION_CONSTRAINTS C ON C.RDB$INDEX_NAME = I.RDB$INDEX_NAME " \
               "WHERE COALESCE(I.RDB$SYSTEM_FLAG, 0) = 0 AND COALESCE(I.RDB$INDEX_INACTIVE, 0) <> 0"
    rows = engine.select(database, {"N": "TRIM(I.RDB$INDEX_NAME)"},
                         inactive + " ORDER BY IIF(I.RDB$FOREIGN_KEY IS NULL, 0, 1), 1")  # A foreign key needs its primary key.
    print(f"{name}: uključujem indekse, ukupno {len(rows)}.", flush=True)
    log = engine.attempt(database, [f"ALTER INDEX {quote(r['N'])} ACTIVE" for r in rows], f"{name}: indeksi")
    check_space(name, log, database)
    left = int(engine.select(database, {"N": "COUNT(*)"}, inactive)[0]["N"])
    print(f"{name}: uključeno {len(rows) - left}; ostalo isključeno zbog starih podataka {left}.", flush=True)
    return left


def check_space(name: str, message: str, database: Path) -> None:
    full, reason = FATAL[0]
    # On a full disk the log of a Firebird program can stay empty.
    if full.search(message) or shutil.disk_usage(database.parent).free < ALMOST_FULL:
        raise guard.Refused(f"{name}: {reason}.") from None


def restore(engine: Engine, name: str, backup: Path, partial: Path) -> list[str]:
    """Restore a backup. When old data do not fit, repeat with the option that lets them through.

    Returns the options used; they are part of the results.
    """
    options: list[str] = []
    while True:
        remove_partial(partial)
        try:
            # -c never overwrites an existing database, -k does not create shadow files.
            engine.tool("gbak", "-c", "-k", *options, str(backup), str(partial), message=f"{name}: vraćanje")
            return options
        except QueryError as error:
            (engine.temporary / "greska.txt").write_text(error.detail, encoding="utf-8")
            check_space(name, error.detail, partial)
            for pattern, extra, reason in REMEDIES:
                if pattern.search(error.detail) and not set(extra) <= set(options):
                    # Two repairs can each need the same character set; only -n must not be repeated.
                    options += [o for o in extra if o not in options or not o.startswith("-")]
                    print(f"{name}: {reason}. Pokušavam ponovo, bez vaše pomoći.", flush=True)
                    break
            else:
                known = next((reason for pattern, reason in FATAL if pattern.search(error.detail)), None)
                raise guard.Refused(f"{name}: {known or 'vraćanje nije uspelo iz nepoznatog razloga. Javite vlasniku ovu poruku: ' + error.code}.") from None


def is_main_database(engine: Engine, database: Path) -> bool:
    return bool(engine.select(database, {"N": "RDB$RELATION_ID"}, "FROM RDB$RELATIONS WHERE RDB$RELATION_NAME = 'RM_ZAGLAVLJE'"))


def prepare(home: Path) -> None:
    guard.check_machine()
    engine = Engine(home)
    entries = read_json(manifest_path(home))
    backups = find_backups(home / "backup")
    engine.write_config()
    for name in list(entries):  # Finished by an earlier attempt; the others are restored now.
        database = engine.databases / f"{name}.fdb"
        if not database.exists():
            del entries[name]
            continue
        verify_copy(engine, database, entries[name])
        backups.pop(name, None)
        print(f"{name}: već je vraćena.")
    if not backups:
        raise guard.Refused("Kopija je već pripremljena. Pokrenite 2-POKRENI, ili prvo 3-OBRISI ako je backup bio pogrešan.")
    for leftover in engine.databases.glob("*.deo"):
        remove_partial(leftover)
    needed = DISK_FACTOR * sum(p.stat().st_size for p in backups.values())
    free = shutil.disk_usage(home).free
    if free < needed:
        raise guard.Refused(f"Potrebno je bar {needed / 1e9:.0f} GB slobodnog mesta, a ima {free / 1e9:.0f} GB.")

    for name, backup in backups.items():
        size = backup.stat().st_size
        print(f"{name}: vraćam backup od {size / 1e9:.1f} GB. Ovo može da traje satima.", flush=True)
        partial, final = engine.databases / f"{name}.deo", engine.databases / f"{name}.fdb"
        if final.exists():
            raise guard.Refused(f"U folderu baze već postoji {final.name}, a nije napravljen ovim paketom. Prvo pokrenite 3-OBRISI.")
        started = time.monotonic()
        options = restore(engine, name, backup, partial)
        if is_main_database(engine, partial) != (name == "MAIN"):
            partial.unlink()
            raise guard.Refused(f"Fajl {backup.name} nije baza {name}. Verovatno su MAIN.fbk i SUF.fbk zamenjeni.")
        inactive = activate_indexes(engine, name, partial) if "-i" in options else 0
        marker = uuid.uuid4().hex
        engine.script(partial, f"""SET AUTODDL ON;
CREATE TABLE {guard.MARKER_TABLE} (ID VARCHAR(32) CHARACTER SET ASCII NOT NULL);
COMMIT;
INSERT INTO {guard.MARKER_TABLE} (ID) VALUES ({literal(marker)});
COMMIT;
""")
        engine.tool("gfix", "-mode", "read_only", str(partial))
        entries[name] = {"marker": marker, "backup_bytes": size,
                         "backup_file_date": f"{datetime.fromtimestamp(backup.stat().st_mtime):%Y-%m-%d}",
                         "restore_seconds": round(time.monotonic() - started), "restore_options": options,
                         "indexes_not_active": inactive}
        write_json(manifest_path(home), entries)
        partial.rename(final)
        verify_copy(engine, final, entries[name])
        print(f"{name}: gotovo. Kopija je zaključana samo za čitanje.", flush=True)
    print("\nPriprema je završena. Sada pokrenite 2-POKRENI.")


def memory_gb() -> str:
    if sys.platform == "win32":
        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + \
                       [(f"field{i}", ctypes.c_ulonglong) for i in range(7)]
        status = Status(length=ctypes.sizeof(Status))
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        return f"{status.field0 / 2**30:.0f}"
    return f"{os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') / 2**30:.0f}"


def write_environment(context: Context, entries: dict) -> None:
    rows = [["računar", "operativni sistem", platform.platform()], ["računar", "procesora", os.cpu_count()],
            ["računar", "memorija GB", memory_gb()], ["računar", "diskovi", windows.disk_kinds()],
            ["Firebird", "režim", "u istom procesu (embedded), Classic, bez mreže i bez klijenta"]]
    for name, database in context.databases.items():
        info = context.engine.select(
            database, {"verzija kopije Firebirda": "RDB$GET_CONTEXT('SYSTEM', 'ENGINE_VERSION')",
                       "ODS": "MON$ODS_MAJOR || '.' || MON$ODS_MINOR", "veličina stranice": "MON$PAGE_SIZE",
                       "stranica u kešu": "MON$PAGE_BUFFERS", "stranica": "MON$PAGES", "dijalekt": "MON$SQL_DIALECT"},
            "FROM MON$DATABASE")[0]
        entry = {k: v for k, v in entries[name].items() if k != "marker"}
        entry["restore_options"] = " ".join(entry["restore_options"]) or "bez izuzetaka"
        rows += [[name, key, value] for key, value in {**info, **entry}.items()]
    rows.append(["MAIN", "referentni datum", context.reference_date])
    privacy.write_csv(context.out / "okolina.csv", ["gde", "podatak", "vrednost"], rows)


def archive_path(home: Path) -> Path:
    return home / "rezultati" / "REZULTATI-ZA-PREDAJU.zip"


def make_archive(context: Context) -> Path:
    archive = archive_path(context.home)
    archive.unlink(missing_ok=True)
    findings = privacy.scan(context.out)
    if findings:
        privacy.write_csv(context.private / "sumnjivi-redovi.csv", ["mesto"], [[f] for f in findings])
        raise guard.Refused(
            f"Arhiva nije napravljena: {len(findings)} redova liči na lične podatke ili lozinke.\n"
            "Spisak mesta je u rezultati\\NE-IZNOSITI\\sumnjivi-redovi.csv. Javite vlasniku koliko ih je i u kojim fajlovima, "
            "i sačekajte odgovor. Ništa ne brišite i ne menjajte.")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for path in sorted(p for p in context.out.rglob("*") if p.is_file()):
            name = path.relative_to(context.out).as_posix()
            if ARCHIVED.fullmatch(name):
                target.write(path, name)
            else:
                print("Nije deo rezultata, ne ide u arhivu: " + name)
    return archive


def set_aside_older_results(context: Context, markers: dict[str, str]) -> dict:
    """Return the state of the stages. Results of another copy must never mix with these."""
    state_file = context.private / "stanje.json"
    state = read_json(state_file)
    if state.get("kopije") == markers:
        return state
    if context.out.exists():
        older = context.home / "rezultati" / f"STARO-{datetime.now():%Y%m%d-%H%M%S}"
        older.mkdir()
        for path in (context.out, state_file, archive_path(context.home)):
            if path.exists():
                path.rename(older / path.name)
        print(f"Rezultati prethodne kopije su sklonjeni u {older.name}.")
    return {"kopije": markers}


def run(home: Path, only: str | None, again: bool, timeout: int) -> int:
    guard.check_machine()
    engine = Engine(home)
    engine.limit = timeout * 6
    engine.check_config()
    entries = read_json(manifest_path(home))
    if "MAIN" not in entries:
        raise guard.Refused("Kopija nije pripremljena. Prvo pokrenite 1-PRIPREMI.")
    databases = {name: engine.databases / f"{name}.fdb" for name in ("MAIN", "SUF") if name in entries}
    for name, database in databases.items():
        verify_copy(engine, database, entries[name])

    context = Context(home, engine, databases, {n: e["restore_options"] for n, e in entries.items()}, timeout=timeout)
    context.private.mkdir(parents=True, exist_ok=True)
    state = set_aside_older_results(context, {n: e["marker"] for n, e in entries.items()})
    context.out.mkdir(parents=True, exist_ok=True)
    write_json(context.private / "stanje.json", state)
    # "Today" of the copy: its newest entry, but never later than the real date.
    context.reference_date = engine.select(
        databases["MAIN"], {"D": "CAST(COALESCE(MAX(DATUM_RADA), CURRENT_DATE) AS DATE)"},
        "FROM RM_ZAGLAVLJE WHERE DATUM_RADA <= CURRENT_DATE")[0]["D"]
    write_environment(context, entries)

    for number, (key, (title, stage)) in enumerate(STAGES.items(), 1):
        if only and key != only:
            continue
        if state.get(key, {}).get("stanje") in (DONE, PARTLY) and not again and not only:
            print(f"{number}/{len(STAGES)} {title}: već urađeno")
            continue
        guard.check_machine()  # Hours can pass between two stages.
        print(f"{number}/{len(STAGES)} {title}: radi...", flush=True)
        started, context.unfinished = time.monotonic(), 0
        try:
            message = stage(context)
            state[key] = {"stanje": PARTLY if context.unfinished else DONE, "rezultat": message}
        except (guard.Refused, PermissionError):  # A file open in Excel is quickly solved on site.
            raise
        except Exception as error:  # One failed stage must not cost the administrator the others.
            context.note(key, error)
            state[key] = {"stanje": FAILED, "rezultat": getattr(error, "code", type(error).__name__)}
        state[key]["sekundi"] = round(time.monotonic() - started)
        context.pseudonyms.save()  # A resumed run does not repeat this stage.
        write_json(context.private / "stanje.json", state)
        print(f"   {state[key]['stanje']}: {state[key]['rezultat']}", flush=True)
    context.pseudonyms.save()
    privacy.write_csv(context.out / "pregled.csv", ["korak", "stanje", "rezultat", "sekundi"],
                      [[k, *(state[k][f] for f in ("stanje", "rezultat", "sekundi"))] for k in STAGES if k in state])

    archive = make_archive(context)
    print(f"\nArhiva za predaju: {archive}\nSHA-256: {sha256(archive)}")
    for label, hint in ((FAILED, "Nije urađeno"), (PARTLY, "Urađeno delimično, neki upiti su prekinuti")):
        stages = [k for k in STAGES if state.get(k, {}).get("stanje") == label]
        if stages:
            print(f"{hint}: {', '.join(stages)}. Predajte arhivu i ovako.")
    return 1 if any(state.get(k, {}).get("stanje") not in (DONE, PARTLY) for k in STAGES) else 0


def delete(home: Path) -> None:
    if input("Brišem vraćene kopije baza iz ovog paketa. Rezultati ostaju. Upišite DA za nastavak: ").strip().upper() != "DA":
        raise guard.Refused("Ništa nije obrisano.")
    # The raw configuration holds passwords and keys, so it goes together with the databases.
    for folder in (home / "baze", home / "tmp", home / "rezultati" / "NE-IZNOSITI" / "podesavanja"):
        if folder.exists():
            shutil.rmtree(folder)
    print("Kopije baza su obrisane. Obrišite i fajlove u folderu backup, a kad rezultati budu primljeni, i ceo folder paketa.")


def main(argv: list[str] | None = None, home: Path = CODE.parent) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("pripremi")
    runner = commands.add_parser("pokreni")
    runner.add_argument("--samo", choices=STAGES)
    runner.add_argument("--ponovo", action="store_true")
    runner.add_argument("--najduze", type=int, default=300, metavar="SEKUNDI")
    commands.add_parser("obrisi")
    args = parser.parse_args(argv)
    try:
        guard.check_folder(home)
        with guard.only_one(home):
            if args.command == "pripremi":
                prepare(home)
            elif args.command == "pokreni":
                return run(home, args.samo, args.ponovo, args.najduze)
            else:
                delete(home)
    except guard.Refused as refusal:
        print(f"\nZAUSTAVLJENO: {refusal}")
        return 2
    except PermissionError:
        print("\nZAUSTAVLJENO: Neki fajl paketa je otvoren u drugom programu. Zatvorite Excel, Notepad i otvorene foldere, "
              "pa pokrenite ponovo.")
        return 2
    except KeyboardInterrupt:
        print("\nPREKINUTO. Pokrenite isti fajl ponovo; nastavlja od poslednjeg završenog dela.")
        return 4
    except Exception as error:
        # The text of an error can hold data, so the screen shows only its kind.
        folder = home / "tmp"
        folder.mkdir(exist_ok=True)
        (folder / "greska.txt").write_text(getattr(error, "detail", "") + "\n" + traceback.format_exc(), encoding="utf-8")
        print(f"\nGREŠKA: {getattr(error, 'code', type(error).__name__)}. Pošaljite samo ovu poruku, ne i fajl tmp\\greska.txt.")
        return 3
    return 0


if __name__ == "__main__":
    windows.prepare_long_run()
    sys.exit(main())
