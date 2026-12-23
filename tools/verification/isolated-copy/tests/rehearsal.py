"""Builds databases with invented data, backs them up and runs the whole kit on the backups.

Used by test_kit.py. With the DDL exports it also repeats everything on the real schema:

    python rehearsal.py --main MAIN.sql --suf SUF.sql

The network check is replaced here, because a build machine has a network. Its own tests are in test_kit.py.
"""
from __future__ import annotations

import argparse
import os
import random
import re
import shutil
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KIT), str(KIT.parent), str(KIT.parents[1] / "metadata")]

import guard  # noqa: E402
import kit  # noqa: E402
import privacy  # noqa: E402
from engine import Engine  # noqa: E402

PRICE_COLUMNS = ("FAK_CENA_BEZ_P, FAK_CENA_SA_P, NAB_CENA_BEZ_P, NAB_CENA_SA_P, PROD_CENA_BEZ_P, PROD_CENA_SA_P, "
                 "FAK_VRED_BEZ_P, FAK_VRED_SA_P, NAB_VRED_BEZ_P, NAB_VRED_SA_P, PROD_V_BEZRAB_BEZP")
# (object, item): documents as (kind, other object, incoming, outgoing, price, value of a correction)
CASES = {
    (1, 1): [(1, 0, 10, 0, 100, 0), (1, 0, 10, 0, 130, 0), (2, 0, 0, 5, 115, 0)],
    (1, 2): [(1, 0, 10, 0, 100, 0), (2, 0, 0, 4, 100, 0), (2, 0, 0, -1, 120, 0)],
    (1, 3): [(1, 0, 10, 0, 100, 0), (2, 0, 0, 15, 100, 0)],
    (1, 4): [(1, 0, 10, 0, 100, 0), (2, 0, 0, 15, 100, 0), (1, 0, 10, 0, 120, 0)],
    (1, 5): [(1, 0, 7000, 0, "142.8571", 0)],
    (1, 6): [(1, 0, 10, 0, 100, 0), (875, 0, 0, 0, 0, 50)],
    (1, 7): [(1, 0, 10, 0, 100, 0), (2, 0, 0, 10, 100, 0), (875, 0, 0, 0, 0, "50.005")],
    (2, 8): [(1, 0, 10, 0, 100, 0), (2, 0, 0, 5, 100, 0)] + [(2, 0, 0, 1, 100, 0)] * 12,
    (3, 9): [(1, 0, 10, 0, 100, 0), (5, 4, 0, 3, 100, 0)],
    (4, 9): [(5, 3, 3, 0, 100, 0)],
}
# (object, item): quantity, received, issued, reserved, purchase average, sales average
BALANCES = {
    (1, 1): (15, 20, 5, 0, 115, 115), (1, 2): (7, 10, 3, 0, "102.8571", "102.8571"),
    (1, 3): (-5, 10, 15, 0, 100, 100), (1, 4): (5, 20, 15, 0, 140, 140),
    (1, 5): (7000, 7000, 0, 0, "142.8571", "142.8571"), (1, 6): (10, 10, 0, 0, 105, 100),
    (1, 7): (0, 10, 10, 0, "100.0005", 100), (2, 8): ("8.5838", 10, "1.4162", 0, 100, 100),
    (3, 9): (10, 10, 0, 3, 100, 100), (4, 9): (3, 3, 0, 0, 100, 100),
}


def fixture_data() -> str:
    sql = ["INSERT INTO TIP_DOKUMENTA VALUES (%d, 'Izmišljen tip %d', 'Opis')" % (i, i) for i in (1, 2, 5)]
    for kind, base in ((1, 1), (2, 2), (5, 5), (875, 1), (234, 2)):
        sql.append(f"INSERT INTO VRSTA_DOKUMENTA (ID, NAZIV, TIP_DOKUMENTA, TAJNO) VALUES ({kind}, 'Vrsta {kind}', {base}, 'nepoznato')")
    sql += ["INSERT INTO VRSTA_DOKUMENTA_POC_KON VALUES (1, 1, 1001, 'pozvati 0601234567', 0)",
            "INSERT INTO PARAMETAR VALUES (22, 'Izlaz na komad', 1, 0, '', 7, '2026-01-01')",
            "INSERT INTO PARAMETAR VALUES (79, 'Kurs', 0, 123456789, 'D:\\tajna\\lozinka', 7, '2026-01-01')",
            "INSERT INTO KONTO VALUES (1, '204', 'Kupci u zemlji')",
            "INSERT INTO KONTO VALUES (2, '20401', 'Petar Izmišljeni')",
            "INSERT INTO RADNIK VALUES (1, 'Petar Izmišljeni', '0101990710006', '2020-01-01')",
            "INSERT INTO RM_FIN_NALOG VALUES (1)", "INSERT INTO RM_FIN_NALOG VALUES (2)",
            "INSERT INTO RM_FIN_NALOG_DNEVNIK VALUES (1, 1, NULL, 1)",
            "INSERT INTO ARTIKAL_BARKOD VALUES (1, 1, 'A1')", "INSERT INTO ARTIKAL_BARKOD VALUES (2, NULL, 'A2')",
            "INSERT INTO ARTIKAL_PAKOVANJA VALUES (1, 8, 12)", "INSERT INTO ARTIKAL_PAKOVANJA VALUES (2, 1, 6)"]
    for ident, kind, reserve in ((1, 2, 0), (2, 1, 0), (3, 2, 4), (4, 2, 0)):
        sql.append(f"INSERT INTO OBJEKAT VALUES ({ident}, 'Izmišljen objekat', {kind}, {reserve})")
    for item in range(1, 13):
        sql.append(f"INSERT INTO ARTIKAL VALUES ({item}, 'S{min(item, 11)}', 'Izmišljen artikal sa dugim nazivom {item}')")
    header = line = 0
    for (place, item), documents in CASES.items():
        for kind, other, incoming, outgoing, price, correction in documents:
            header, line = header + 1, line + 1
            sql.append("INSERT INTO RM_ZAGLAVLJE (ID, VRSTA_DOKUMENTA_ID, BROJ_DOKUMENTA, OBJEKAT_ID, INT_OBJEKAT_ID, "
                       f"DATUM_DOKUMENTA, PROKNJIZEN, DATUM_RADA) VALUES ({header}, {kind}, {header}, {place}, {other}, "
                       f"'2026-03-{1 + header % 28:02d}', {int(header == 1)}, '2026-03-15')")
            value = correction or f"{price} * {incoming or outgoing}"
            sql.append(f"INSERT INTO RM_DNEVNIK (ID, ZAGLAVLJE_ID, ARTIKAL_ID, ULAZ, IZLAZ, {PRICE_COLUMNS}) VALUES "
                       f"({line}, {header}, {item}, {incoming}, {outgoing}, " + ", ".join([str(price)] * 6 + [str(value)] * 5) + ")")
    for ident, ((place, item), (quantity, received, issued, reserved, buy, sell)) in enumerate(BALANCES.items(), 1):
        sql.append(f"INSERT INTO RM_TRENUTNO_STANJE (ID, OBJEKAT_ID, ARTIKAL_ID, KOLICINA, UKUPAN_ULAZ, UKUPAN_IZLAZ, "
                   "REZERVISANO, PROSECNA_FAK_CENA_BEZ_P, PROSECNA_FAK_CENA_SA_P, PROSECNA_NAB_CENA_BEZ_P, PROSECNA_NAB_CENA_SA_P, "
                   "PROSECNA_PROD_CENA_BEZ_P, PROSECNA_PROD_CENA_SA_P, PROD_CENA_SA_P, FAKTURNA_CENA_BEZ_P, FAKTURNA_CENA_SA_P, "
                   f"NABAVNA_CENA_BEZ_P, NABAVNA_CENA_SA_P, PROD_CENA_BEZ_P) VALUES ({ident}, {place}, {item}, {quantity}, {received}, {issued}, "
                   f"{reserved}, {buy}, {buy}, {buy}, {buy}, {sell}, {sell}, 100, 100, 100, 100, 100, 100)")
    # The kinds of the initial set also exist in the final one, but nothing was moved there.
    sql.append("UPDATE RM_ZAGLAVLJE SET BROJ_DOKUMENTA = 1 WHERE ID = 2")
    return ";\n".join(sql) + ";\nCOMMIT;\n"


DEFECTS = """UPDATE RM_TRENUTNO_STANJE SET KOLICINA = 14 WHERE OBJEKAT_ID = 1 AND ARTIKAL_ID = 1;
UPDATE RM_TRENUTNO_STANJE SET PROSECNA_NAB_CENA_BEZ_P = 102.8570 WHERE OBJEKAT_ID = 1 AND ARTIKAL_ID = 2;
DELETE FROM RM_TRENUTNO_STANJE WHERE OBJEKAT_ID = 1 AND ARTIKAL_ID = 6;
UPDATE RM_TRENUTNO_STANJE SET ARTIKAL_ID = 12 WHERE OBJEKAT_ID = 1 AND ARTIKAL_ID = 7;
COMMIT;
"""


def engine_folder(target: Path) -> None:
    """The Windows kit brings its programs; on Linux the system packages are linked."""
    source = os.environ.get("NXR_TEST_FIREBIRD")
    if source:
        shutil.copytree(source, target)
        return
    library = next(Path("/usr/lib").glob("*/firebird/3.0"))
    (target / "bin").mkdir(parents=True)
    for name in ("plugins", "intl", "plugins.conf", "firebird.msg"):
        (target / name).symlink_to(library / name)
    for name, program in (("isql", "isql-fb"), ("gbak", "gbak"), ("gfix", "gfix")):
        (target / "bin" / name).symlink_to(shutil.which(program))


def new_home(folder: Path) -> Path:
    home = folder.resolve() / "ACIS-KOPIJA"
    (home / "backup").mkdir(parents=True)
    engine_folder(home / "firebird")
    return home


def build_backup(home: Path, name: str, script: str, charset: str = "utf-8") -> None:
    """Create a database from a script in a separate place and back it up like the administrator's server would."""
    source = Engine(home)
    source.databases, source.temporary = home.parent / f"izvor-{name}", home.parent / f"izvor-{name}" / "tmp"
    source.databases.mkdir()
    source.root = source.databases / "firebird"  # The kit's own engine refuses files outside its folder.
    engine_folder(source.root)
    source.write_config()
    database, sql = source.databases / f"{name}.fdb", source.databases / "ulaz.sql"
    sql.write_bytes(script.replace("@DB@", str(database)).encode(charset))
    with open(source.databases / "izlaz.txt", "wb") as output:
        args = [source.program("isql"), "-q", "-m", "-nod", "-user", "SYSDBA", "-i", str(sql)]
        if charset == "utf-8":
            args[1:1] = ["-ch", "UTF8", "-b"]
        source.popen(args, stdout=output, stderr=output).wait()
    log = (source.databases / "izlaz.txt").read_bytes().decode("latin-1")
    failures = re.findall(r"Statement failed.*\n.*\n.*", log)
    if failures and charset == "utf-8":
        raise AssertionError(log[-2000:])
    print(f"{name}: failed statements while building: {len(failures)}")
    for failure in failures[:5]:
        print("  ", failure[:300])
    source.tool("gbak", "-b", str(database), str(home / "backup" / f"{name}.fbk"))


def fixture_script(defects: bool) -> str:
    schema = (Path(__file__).parent / "fixture.sql").read_text(encoding="utf-8")
    final = ""
    for table in ("ZAGLAVLJE", "DNEVNIK", "TRENUTNO_STANJE", "FIN_NALOG", "FIN_NALOG_DNEVNIK"):
        final += re.search(rf"CREATE TABLE RM_{table} \(.*?\);\n", schema, re.S)[0].replace("RM_", "", 1)
    return ("CREATE DATABASE '@DB@' PAGE_SIZE 16384 DEFAULT CHARACTER SET WIN1250;\n" + schema + final +
            "COMMIT;\n" + fixture_data() + (DEFECTS if defects else ""))


def isolated(function, *args):
    """Run with the machine checks replaced."""
    original = guard.network_addresses, guard.port_in_use
    guard.network_addresses, guard.port_in_use = (lambda: []), (lambda *_: False)
    try:
        return function(*args)
    finally:
        guard.network_addresses, guard.port_in_use = original


# The real schema ------------------------------------------------------------------------------------

def real_script(path: Path, data: str) -> str:
    from engine_check import DESCRIPTION, LITERAL_COMMENT_OR_WORD, MAX_NAME
    renamed: dict[str, str] = {}

    def shorten(match: re.Match) -> str:
        token = match[0]
        if token.startswith(("'", "/*", "--")) or len(token) <= MAX_NAME:
            return token
        return renamed.setdefault(token.upper(), f"LONG_NAME_{len(renamed)}")

    # Firebird 3.0 rejects names over 31 characters. Code that has one differs from the export afterwards.
    sql = LITERAL_COMMENT_OR_WORD.sub(shorten, DESCRIPTION.sub("", path.read_bytes().decode("latin-1")))
    sql = re.sub(r"CREATE DATABASE '[^']*'\s+USER '[^']*' PASSWORD '[^']*'", "CREATE DATABASE '@DB@'", sql, count=1)
    return sql + "\n" + data


def real_data(seed: int = 7, items: int = 60, documents: int = 1500) -> str:
    """Random movements. Afterwards the legacy procedure itself fills the balance tables."""
    rnd = random.Random(seed)
    sql = ["COMMIT"]
    sql += ["""SET TERM ^;
EXECUTE BLOCK AS DECLARE N VARCHAR(63); BEGIN
  FOR SELECT TRIM(RDB$TRIGGER_NAME) FROM RDB$TRIGGERS WHERE COALESCE(RDB$SYSTEM_FLAG, 0) = 0 AND RDB$TRIGGER_INACTIVE = 0 INTO N DO
    EXECUTE STATEMENT 'ALTER TRIGGER "' || N || '" INACTIVE'; END^
SET TERM ;^
COMMIT"""]
    kinds = {1: 1, 2: 2, 5: 5, 6: 6, 10: 10, 15: 15, 875: 1}
    sql += [f"INSERT INTO TIP_DOKUMENTA (ID, NAZIV) VALUES ({i}, 'Tip {i}')" for i in (1, 2, 5, 6, 10, 15)]
    sql += [f"INSERT INTO VRSTA_DOKUMENTA (ID, NAZIV, TIP_DOKUMENTA, ZA_KOND_GRUPISI_ART_PO_NABCENI) VALUES ({k}, 'Vrsta {k}', {t}, 0)"
            for k, t in kinds.items()]
    sql += [f"INSERT INTO AZURIRANJE_TABELA (ID, NAZIV_TABELE, TRENUTNO_SE_AZURIRA) VALUES ({i}, 'x', 0)" for i in (1, 2)]
    sql += ["INSERT INTO PARAMETAR (ID, NAZIV, VREDNOST) VALUES (22, 'Izlaz na komad', 1)"]
    sql += [f"INSERT INTO VRSTA_OBJEKTA (ID, NAZIV) VALUES ({i}, 'Vrsta {i}')" for i in (1, 2, 3)]
    objects = {1: (2, 0), 2: (1, 0), 3: (3, 4), 4: (2, 0), 5: (1, 4)}
    sql += [f"INSERT INTO OBJEKAT (ID, NAZIV, VRSTA_OBJEKTA_ID, OBJEKAT_ID_01_ZA_REZERVACIJE, "
            f"MESTO_ID, ULICA_ID, DELATNOST_ID) VALUES ({i}, 'Objekat {i}', {k}, {r}, NULL, NULL, NULL)"
            for i, (k, r) in objects.items()]
    sql += [f"INSERT INTO ARTIKAL (ID, SIFRA, NAZIV, PROIZVODJAC_ID, DOBAVLJAC_ID, JEDINICA_MERE_ID, KATEGORIJA_ARTIKLA_ID, "
            "ARTIKAL_GRUPA_ID, ARTIKAL_VRSTA_ID, ARTIKAL_NAD_ID, ARTIKAL_PREFERENCIJ_POREKLO_ID) "
            f"VALUES ({i}, 'S{i}', 'Artikal broj {i}'" + ", NULL" * 8 + ")" for i in range(1, items + 1)]
    sql += [f"INSERT INTO ARTIKAL_PAKOVANJA (ID, ARTIKAL_ID, U_JEDINICI_MERE) VALUES ({i}, {i}, {rnd.choice([0, 1, 6, 12, 7.5])})"
            for i in range(1, items + 1, 2)]
    line, pairs = 0, set()
    for prefix in ("RM_", ""):
        for document in range(1, documents + 1):
            place = rnd.choice(list(objects))
            other = rnd.choice([0, 0, 0, 4]) if objects[place][1] else rnd.choice([0, 3, 5]) if place == 4 else 0
            kind = rnd.choices(list(kinds), [30, 40, 5, 5, 3, 5, 4])[0]
            sql.append(f"INSERT INTO {prefix}ZAGLAVLJE (ID, VRSTA_DOKUMENTA_ID, BROJ_DOKUMENTA, OBJEKAT_ID, INT_OBJEKAT_ID, "
                       f"DATUM_DOKUMENTA, NAPOMENA) VALUES ({document}, {kind}, {document}, {place}, {other}, "
                       f"'2026-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}', '')")
            for _ in range(rnd.randint(1, 3)):
                line += 1
                item = rnd.randint(1, items)
                pairs.add((prefix, place, item))
                quantity = rnd.choice([rnd.randint(1, 50), rnd.randint(1, 9999) / 1000, -rnd.randint(1, 3)])
                incoming, outgoing = (quantity, 0) if kinds[kind] in (1, 5, 10) else (0, quantity)
                if kind in (15, 875):
                    incoming = outgoing = 0
                prices = [rnd.randint(1, 999999) / 1000 for _ in range(6)]
                values = [rnd.randint(-90000, 90000) / 1000 for _ in range(5)] if kind == 875 else \
                    [round(p * quantity, 4) for p in prices[:4] + prices[4:5]]
                sql.append(f"INSERT INTO {prefix}DNEVNIK (ID, ZAGLAVLJE_ID, ARTIKAL_ID, ULAZ, IZLAZ, {PRICE_COLUMNS}, TARIFA_ID) VALUES ("
                           + ", ".join(map(str, [line, document, item, incoming, outgoing, *prices, *values])) + ", NULL)")
    sql += ["COMMIT", """SET TERM ^;
EXECUTE BLOCK AS DECLARE N VARCHAR(63); BEGIN
  FOR SELECT TRIM(RDB$TRIGGER_NAME) FROM RDB$TRIGGERS WHERE COALESCE(RDB$SYSTEM_FLAG, 0) = 0 AND RDB$TRIGGER_INACTIVE = 1 INTO N DO
    EXECUTE STATEMENT 'ALTER TRIGGER "' || N || '" ACTIVE'; END^
SET TERM ;^
COMMIT"""]
    sql += [f"EXECUTE PROCEDURE P_AZURIRAJ_TRENUTNO_STANJE ({int(p == 'RM_')}, {o}, {a}, 1)" for p, o, a in sorted(pairs)]
    return ";\n".join(sql) + ";\nCOMMIT;\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--main", required=True, type=Path)
    parser.add_argument("--suf", required=True, type=Path)
    parser.add_argument("--keep", type=Path, help="folder for the results")
    args = parser.parse_args()
    folder = args.keep or Path(tempfile.mkdtemp())
    folder.mkdir(parents=True, exist_ok=True)
    home = new_home(folder)
    if not (home / "backup" / "SUF.fbk").exists():
        with ThreadPoolExecutor() as pool:
            list(pool.map(lambda job: build_backup(home, *job, "latin-1"),
                          [("MAIN", real_script(args.main, real_data())), ("SUF", real_script(args.suf, ""))]))
    code = isolated(kit.main, ["pripremi"], home) or isolated(kit.main, ["pokreni", "--najduze", "60"], home)
    out = home / "rezultati" / "ZA-PREDAJU"
    for name in ("sema-MAIN-zbir", "sema-SUF-zbir", "zalihe-zbir", "zalihe-napomene", "brzina-zbir", "brzina-numeracija"):
        print(f"\n{name}")
        for row in privacy.read_csv(out / f"{name}.csv"):
            print("  ", " | ".join(row.values()))
    return code


if __name__ == "__main__":
    sys.exit(main())
