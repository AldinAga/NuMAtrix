"""Isolated copy kit. The administrator starts it through the .cmd files; see UPUTSTVO.txt.

    python kit.py pripremi [--bez-provere-podataka]   restore the backups and lock the copies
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
import shutil
import sys
import time
import uuid
import zipfile
from dataclasses import dataclass, field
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
from engine import Engine, QueryError, QueryTimeout, literal  # noqa: E402

STAGES = {
    "sema": ("Poređenje strukture baze", schema_check.run),
    "podesavanja": ("Izvoz podešavanja", settings_export.run),
    "tabele": ("Broj redova i upotreba tabela", usage.run),
    "kontrole": ("Kontrole ERR_*", error_checks.run),
    "zalihe": ("Poređenje zaliha", stock.run),
    "brzina": ("Merenje brzine", benchmark.run),
}
DISK_FACTOR = 5  # restored file, second file for measurements, temporary files


@dataclass
class Context:
    home: Path
    engine: Engine
    databases: dict[str, Path]
    reference_date: str = ""
    timeout: int = 300
    marker: str = guard.MARKER_TABLE
    expected: Path = CODE / "expected"
    pseudonyms: privacy.Pseudonyms | None = field(default=None)

    @property
    def out(self) -> Path:
        return self.home / "rezultati" / "ZA-PREDAJU"

    @property
    def private(self) -> Path:
        return self.home / "rezultati" / "NE-IZNOSITI"

    def note(self, subject: str, error: Exception) -> None:
        """Full error text can hold data, so it goes only into the local log."""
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


def prepare(home: Path, skip_validity: bool) -> None:
    guard.check_folder(home)
    guard.check_machine()
    engine = Engine(home)
    if manifest_path(home).exists():
        raise guard.Refused("Kopija je već pripremljena. Pokrenite 2-POKRENI, ili prvo 3-OBRISI.")
    backups = {"MAIN": home / "backup" / "MAIN.fbk"}
    guard.check_backup(backups["MAIN"])
    if (home / "backup" / "SUF.fbk").exists():
        backups["SUF"] = home / "backup" / "SUF.fbk"
        guard.check_backup(backups["SUF"])
    else:
        print("Napomena: nema fajla SUF.fbk. Nastavljam samo sa glavnom bazom.")
    needed = DISK_FACTOR * sum(p.stat().st_size for p in backups.values())
    free = shutil.disk_usage(home).free
    if free < needed:
        raise guard.Refused(f"Potrebno je bar {needed / 1e9:.0f} GB slobodnog mesta, a ima {free / 1e9:.0f} GB.")
    engine.write_config()

    entries = {}
    for name, backup in backups.items():
        size = backup.stat().st_size
        print(f"{name}: vraćam backup od {size / 1e9:.1f} GB. Ovo može da traje satima.", flush=True)
        partial, final = engine.databases / f"{name}.deo", engine.databases / f"{name}.fdb"
        partial.unlink(missing_ok=True)  # Left behind by an interrupted attempt of this kit.
        if final.exists():
            raise guard.Refused(f"U folderu baze već postoji {final.name}. Prvo pokrenite 3-OBRISI.")
        started = time.monotonic()
        # -c never overwrites an existing database.
        try:
            engine.tool("gbak", "-c", *(["-n"] if skip_validity else []), str(backup), str(partial), message="vraćanje")
        except QueryError as error:
            if skip_validity or "validation error" not in error.detail:
                raise
            (engine.temporary / "greska.txt").write_text(error.detail, encoding="utf-8")
            raise guard.Refused("Podaci ne prolaze proveru pri vraćanju. Pokrenite 1B-PRIPREMI-BEZ-PROVERE.") from None
        marker = uuid.uuid4().hex
        engine.script(partial, f"""SET AUTODDL ON;
CREATE TABLE {guard.MARKER_TABLE} (ID VARCHAR(32) CHARACTER SET ASCII NOT NULL);
COMMIT;
INSERT INTO {guard.MARKER_TABLE} (ID) VALUES ({literal(marker)});
COMMIT;
""")
        engine.tool("gfix", "-mode", "read_only", str(partial))
        partial.rename(final)
        entries[name] = {"marker": marker, "backup_bytes": size, "backup_sha256": sha256(backup),
                         "backup_file_date": f"{datetime.fromtimestamp(backup.stat().st_mtime):%Y-%m-%d}",
                         "restore_seconds": round(time.monotonic() - started), "validity_checked": not skip_validity}
        verify_copy(engine, final, entries[name])
        print(f"{name}: gotovo. Kopija je zaključana samo za čitanje.", flush=True)
    manifest_path(home).write_text(json.dumps(entries, indent=2), encoding="ascii")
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
            ["računar", "memorija GB", memory_gb()]]
    for name, database in context.databases.items():
        info = context.engine.select(
            database, {"verzija kopije Firebirda": "RDB$GET_CONTEXT('SYSTEM', 'ENGINE_VERSION')",
                       "ODS": "MON$ODS_MAJOR || '.' || MON$ODS_MINOR", "veličina stranice": "MON$PAGE_SIZE",
                       "stranica u kešu": "MON$PAGE_BUFFERS", "stranica": "MON$PAGES", "dijalekt": "MON$SQL_DIALECT"},
            "FROM MON$DATABASE")[0]
        entry = {k: v for k, v in entries[name].items() if k != "marker"}
        rows += [[name, key, value] for key, value in {**info, **entry}.items()]
    rows.append(["MAIN", "referentni datum", context.reference_date])
    privacy.write_csv(context.out / "okolina.csv", ["gde", "podatak", "vrednost"], rows)


def make_archive(context: Context) -> Path:
    archive = context.home / "rezultati" / "REZULTATI-ZA-PREDAJU.zip"
    archive.unlink(missing_ok=True)
    findings = privacy.scan(context.out)
    if findings:
        privacy.write_csv(context.private / "sumnjivi-redovi.csv", ["mesto"], [[f] for f in findings])
        raise guard.Refused(
            f"Arhiva nije napravljena: {len(findings)} redova liči na lične podatke ili lozinke.\n"
            "Spisak mesta je u rezultati\\NE-IZNOSITI\\sumnjivi-redovi.csv. Javite koliko ih je i u kojim fajlovima.")
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as target:
        for path in sorted(p for p in context.out.rglob("*") if p.is_file()):
            target.write(path, path.relative_to(context.out).as_posix())
    return archive


def run(home: Path, only: str | None, again: bool, timeout: int) -> int:
    guard.check_folder(home)
    guard.check_machine()
    engine = Engine(home)
    engine.check_config()
    try:
        entries = json.loads(manifest_path(home).read_text(encoding="ascii"))
    except (OSError, ValueError):
        raise guard.Refused("Kopija nije pripremljena. Prvo pokrenite 1-PRIPREMI.") from None
    databases = {name: engine.databases / f"{name}.fdb" for name in entries}
    for name, database in databases.items():
        verify_copy(engine, database, entries[name])

    context = Context(home, engine, databases, timeout=timeout)
    context.out.mkdir(parents=True, exist_ok=True)
    context.private.mkdir(parents=True, exist_ok=True)
    context.pseudonyms = privacy.Pseudonyms(context.private)
    # "Today" of the copy: its newest entry, but never later than the real date.
    context.reference_date = engine.select(
        databases["MAIN"], {"D": "CAST(COALESCE(MAX(DATUM_RADA), CURRENT_DATE) AS DATE)"},
        "FROM RM_ZAGLAVLJE WHERE DATUM_RADA <= CURRENT_DATE")[0]["D"]
    write_environment(context, entries)

    state_file = context.private / "stanje.json"
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    for number, (key, (title, stage)) in enumerate(STAGES.items(), 1):
        if only and key != only:
            continue
        if state.get(key, {}).get("stanje") == "urađeno" and not again and not only:
            print(f"{number}/{len(STAGES)} {title}: već urađeno")
            continue
        print(f"{number}/{len(STAGES)} {title}: radi...", flush=True)
        started = time.monotonic()
        try:
            state[key] = {"stanje": "urađeno", "rezultat": stage(context)}
        except (QueryError, QueryTimeout, OSError) as error:
            # One failed stage must not cost the administrator the others.
            context.note(key, error)
            state[key] = {"stanje": "greška", "rezultat": getattr(error, "code", type(error).__name__)}
        state[key]["sekundi"] = round(time.monotonic() - started)
        state_file.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"   {state[key]['stanje']}: {state[key]['rezultat']}", flush=True)
    privacy.write_csv(context.out / "pregled.csv", ["korak", "stanje", "rezultat", "sekundi"],
                      [[k, *(state[k][f] for f in ("stanje", "rezultat", "sekundi"))] for k in STAGES if k in state])

    archive = make_archive(context)
    failed = [k for k in STAGES if state.get(k, {}).get("stanje") != "urađeno"]
    print(f"\nArhiva za predaju: {archive}\nSHA-256: {sha256(archive)}")
    if failed:
        print("Nije urađeno: " + ", ".join(failed) + ". Predajte arhivu i ovako.")
    return 1 if failed else 0


def delete(home: Path) -> None:
    guard.check_folder(home)
    if input("Brišem vraćene kopije baza iz ovog paketa. Rezultati ostaju. Upišite DA za nastavak: ").strip().upper() != "DA":
        raise guard.Refused("Ništa nije obrisano.")
    for folder in ("baze", "tmp"):
        if (home / folder).exists():
            shutil.rmtree(home / folder)
    print("Kopije baza su obrisane. Obrišite i fajlove u folderu backup, a kad rezultati budu primljeni, i ceo paket.")


def main(argv: list[str] | None = None, home: Path = CODE.parent) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("pripremi").add_argument("--bez-provere-podataka", action="store_true")
    runner = commands.add_parser("pokreni")
    runner.add_argument("--samo", choices=STAGES)
    runner.add_argument("--ponovo", action="store_true")
    runner.add_argument("--najduze", type=int, default=300, metavar="SEKUNDI")
    commands.add_parser("obrisi")
    args = parser.parse_args(argv)
    try:
        if args.command == "pripremi":
            prepare(home, args.bez_provere_podataka)
        elif args.command == "pokreni":
            return run(home, args.samo, args.ponovo, args.najduze)
        else:
            delete(home)
    except guard.Refused as refusal:
        print(f"\nZAUSTAVLJENO: {refusal}")
        return 2
    except QueryError as error:
        log = home / "tmp" / "greska.txt"
        log.write_text(error.detail, encoding="utf-8")
        print(f"\nGREŠKA: {error.code}. Ceo tekst je u tmp\\greska.txt i može da sadrži podatke, pa ga ne šaljite.")
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
