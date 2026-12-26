"""Fill a copy of an empty ACIS bench with an invented company.

    python sample.py BENCH TARGET [--set final|initial] [--defects] [--copies N]

BENCH is made by `parity/parity.py build`. Lines are entered the way a clerk enters them, so the
ACIS triggers calculate prices and VAT and the ACIS procedure calculates stock. Nothing here is
real data. --defects adds the kinds of damage that the loader and the reconciliation must notice.
--copies repeats the documents for a volume test, without triggers and stock calculation.
"""
import argparse
import datetime as dt
import random
import shutil
import sys
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "parity"))
from harness.bench import connect, open_bench  # noqa: E402
from harness.runner import FIRST_CASE_ID, Run, Structure  # noqa: E402

MARKER = "NXR_INVENTED_SAMPLE"
SITES = {1: 2, 2: 1, 3: 1, 4: 3, 5: 2}  # site: kind of site; 1 is retail. Site 5 only holds reservations.
SERVICE, PIECES = 60, (11, 12, 13)      # item 60 is a service; items 11-13 hold 6 pieces in a stock unit
KINDS = {1: 3, 2: 3, 3: 3, 4: 3, 5: 3, 6: 3, 10: 3, 11: 3, 15: 3}  # document type: number of the line table
CORRECTION = 875                        # value without quantity, a kind number that ACIS code names


def kind(document_type):
    return 90_000 + document_type


class Company:
    def __init__(self, connection, which):
        fixture = {"document_defaults": {"KURS": 0, "INTERNI_DOK": 0, "STORNO": 0, "IZ_PROSLE_GODINE": 0},
                   "line_tables": {"~DNEVNIK": {"TABELA_VRSTA_ID": 3, "types": list(KINDS)}}, "steps": []}
        self.run = Run(connection, None, Structure(connection), {}, fixture, {"steps": []}, which)
        self.random = random.Random(12)
        self.stock = {}
        self.number = {}

    def insert(self, table, **values):
        self.run.insert(None, table, values)

    # -- master data ---------------------------------------------------------------------------
    def masters(self):
        self.insert("OSNOVNI_PODACI", ID=1, FIRMA_JE_U_PDVU=1, GODINA_RADA=2026)
        for number in (1, 2):
            self.run.execute("SELECT COUNT(*) FROM AZURIRANJE_TABELA WHERE ID = ?", [number])
            if not self.run.cursor.fetchone()[0]:
                self.insert("AZURIRANJE_TABELA", ID=number, TRENUTNO_SE_AZURIRA=0)
        self.insert("PARAMETAR", ID=22, VREDNOST=1)  # shops sell by the piece
        for number, rate, general in ((1, 20, 1), (2, 10, 2), (3, 0, 0)):
            self.insert("TARIFA", ID=number, SIFRA=rate, STOPA1=rate, STOPA2=0, STOPA3=0, VRSTA_TARIFE=general,
                        POLJOPRIVREDNA_STOPA=0, OD_DATUMA="2010-01-01", DO_DATUMA="2999-12-31")
        for number in sorted(set(SITES.values())):
            self.insert("VRSTA_OBJEKTA", ID=number, NAZIV=f"KIND OF SITE {number}")
        for site, site_kind in SITES.items():
            self.insert("OBJEKAT", ID=site, NAZIV=f"SITE {site}", VRSTA_OBJEKTA_ID=site_kind,
                        PROD_CENA_SAP_JE_PODRAZUMEVANA=1, DOZVOLJENO_NEGATIVNO_STANJE=int(site == 2))
        self.run.execute("UPDATE OBJEKAT SET OBJEKAT_ID_01_ZA_REZERVACIJE = 5 WHERE ID = 1")
        self.insert("NACIN_PLACANJA", ID=1, NAZIV="TRANSFER", GOTOVINA=0, NEGOTOVINA=1)
        self.insert("NACIN_PLACANJA", ID=2, NAZIV="CASH", GOTOVINA=1, NEGOTOVINA=0)
        for number, code in ((1, "KOM"), (2, "M2")):
            self.insert("JEDINICA_MERE", ID=number, OZNAKA=code, OPIS=f"UNIT {code}")
        for number, name in ((1, "GOODS"), (2, "MATERIAL"), (9, "SERVICE")):
            self.insert("ARTIKAL_VRSTA", ID=number, NAZIV=name)
        self.insert("ARTIKAL_GRUPA", ID=1, NAZIV="FURNITURE")
        self.insert("ARTIKAL_GRUPA", ID=2, NAZIV="KITCHENS", ARTIKAL_GRUPA_NAD_ID=1)
        for item in range(1, 61):
            self.insert("ARTIKAL", ID=item, SIFRA=f"{item:05d}", NAZIV=f"ORMAR ČŠĐŽĆ {item}",
                        NAZIV_PRODUZENI=f"Invented item {item}", JEDINICA_MERE_ID=1 + (item % 10 == 0),
                        ARTIKAL_VRSTA_ID=9 if item == SERVICE else 1 + (item > 50), ARTIKAL_GRUPA_ID=1 + item % 2,
                        ARTIKAL_AKTIVAN=1, NE_KORISTI_SE=int(item == 59))
            self.run.execute("DELETE FROM ARTIKAL_TARIFA WHERE ARTIKAL_ID = ?", [item])
            self.insert("ARTIKAL_TARIFA", ARTIKAL_ID=item, TARIFA_ID=2 if item % 9 == 0 else 1,
                        OD_DATUMA="2010-01-01", DO_DATUMA="2999-12-31")
            self.insert("ARTIKAL_BARKOD", ARTIKAL_ID=item, BARKOD=f"860{item:010d}", NE_KORISTI_SE=0,
                        PODRAZUMVENA_VREDNOST=1)
            if item <= 20:
                self.insert("ARTIKAL_DIMENZIJE", ARTIKAL_ID=item, DUZINA=item * 10, SIRINA=60, VISINA="72.5")
        for item in PIECES:
            self.insert("ARTIKAL_PAKOVANJA", ARTIKAL_ID=item, U_JEDINICI_MERE=6)
        for partner in range(1, 21):
            self.insert("POSLOVNI_PARTNER", ID=partner, NAZIV=f"PARTNER {partner} D.O.O.",
                        PIB=f"{900000000 + partner}", MATICNI_BROJ=f"{80000000 + partner}", NE_PLACA_PDV=0,
                        U_PDVU=int(partner % 5 != 0), STRANI=int(partner == 20), POLJOPRIVREDNIK=int(partner == 19))
        for number, partner in ((1, 2), (2, 2), (3, 7)):
            self.insert("PP_OBJEKAT", ID=number, PP_ID=partner, NAZIV=f"ADDRESS {number}")
        for document_type, table in KINDS.items():
            self.insert("VRSTA_DOKUMENTA", ID=kind(document_type), NAZIV=f"TYPE {document_type}", MODUL_ID=1,
                        TIP_DOKUMENTA=document_type, TABELA_VRSTA_ID=table, ZA_KOND_GRUPISI_ART_PO_NABCENI=0)
        self.insert("VRSTA_DOKUMENTA", ID=CORRECTION, NAZIV="VALUE CORRECTION", MODUL_ID=1, TIP_DOKUMENTA=10,
                    TABELA_VRSTA_ID=3, ZA_KOND_GRUPISI_ART_PO_NABCENI=0)

    # -- price lists ---------------------------------------------------------------------------
    def price_list(self, number, site, date, factor, items=range(1, 61), foreign=0, **more):
        self.insert("~CENOVNIK", ID=number, DATUM=date, OBJEKAT_ID=site, STRANA_VALUTA=foreign,
                    NACIN_PLACANJA_ID=0, **{"BROJ_CENOVNIKA": number, "NE_KORISTITI_SE_U_DOKUMENTU": 0, "ZA_ARTIKAL_POD": 0, **more})
        for item in items:
            rate = Decimal("1.1") if item % 9 == 0 else Decimal("1.2")
            net = (Decimal(50 + item * 7) * Decimal(factor)).quantize(Decimal("0.01"))
            tiers = {f"CENA{tier}_{side}": (net * cut * (rate if side == "SA_P" else 1)).quantize(Decimal("0.0001"))
                     for tier, cut in (("", 1), ("_2", Decimal("0.9")), ("_3", Decimal("0.8")))
                     for side in ("BEZ_P", "SA_P")}
            self.insert("~CENOVNIK_DNEVNIK", CENOVNIK_ID=number, ARTIKAL_ID=item, ARTIKAL_POD_ID=0, **tiers)

    def spread_prices(self):
        for site in (1, 2, 3):
            for item in range(1, 61):
                self.run.call("P_AZURIRAJ_CENE_PO_CENOVNIKU", ["$rm", site, item])
                self.run.result = []

    # -- documents -----------------------------------------------------------------------------
    def document(self, document_type, site, date, lines, stock=True, **header):
        key = (document_type, site)
        self.number[key] = self.number.get(key, 0) + 1
        alias = f"d{len(self.run.type_of) + 1}"
        values = {"VRSTA_DOKUMENTA_ID": kind(document_type), "OBJEKAT_ID": site, "BROJ_DOKUMENTA": self.number[key],
                  "DATUM_DOKUMENTA": date, "DATUM_KNJIZENJA": date, "DATUM_PROMETA": date, "NACIN_PLACANJA_ID": 1,
                  "INT_OBJEKAT_ID": 0, **header}
        self.run.doc(alias, values)
        for number, values in enumerate(lines, 1):
            self.run.line(f"{alias}.{number}", alias, dict(values))
            if stock:
                self.count(site, values["ARTIKAL_ID"])
        return alias

    def count(self, site, item):
        self.run.stock(item, site)
        self.run.result = []

    def year(self):
        pick, day = self.random, dt.date(2026, 1, 5)
        for site in (1, 2, 3, 4):  # opening receipts, so later documents have something to move
            for start in range(1, 60, 10):
                self.document(1, site, str(day), [
                    {"ARTIKAL_ID": item, "ULAZ": pick.randint(20, 60), "FAK_CENA_BEZ_P": 30 + item * 4,
                     "PROD_CENA_BEZ_P": 50 + item * 7} for item in range(start, min(start + 10, 60))],
                    POSLOVNI_PARTNER_ID=1 + start % 18, BROJ_DOKUMENTA_PP=f"UL-{start}", DATUM_DOK_PP=str(day))
        for step in range(220):
            date = str(day + dt.timedelta(days=1 + step * 3 // 4))
            site = pick.choice((1, 2, 3, 4))
            items = pick.sample(range(1, 60), pick.randint(1, 4))
            sale = [{"ARTIKAL_ID": i, "IZLAZ": pick.randint(1, 6 if i in PIECES else 3)} for i in items]
            what = pick.choice("SSSSSSPPTTRUWCN")
            if what == "S":
                if pick.random() < 0.4:
                    sale[0]["PROC_RAB1"] = pick.choice((5, 10, 15))
                if pick.random() < 0.1:
                    sale.append({"ARTIKAL_ID": SERVICE, "IZLAZ": 1})
                partner = pick.randint(1, 18)
                self.document(2, site, date, sale, POSLOVNI_PARTNER_ID=partner, NACIN_PLACANJA_ID=pick.choice((1, 2)),
                              ADRESA_PP_ID={2: 1, 7: 3}.get(partner), ROK_PLACANJA=15, NAPOMENA="Isporuka čim stigne")
            elif what == "P":
                self.document(1, site, date, [{"ARTIKAL_ID": i, "ULAZ": pick.choice((5, 10, "7.5")),
                                               "FAK_CENA_BEZ_P": 30 + i * 4 + pick.randint(-3, 6), "PROC_RAB1": 3}
                                              for i in items], POSLOVNI_PARTNER_ID=pick.randint(1, 18))
            elif what == "T":
                other = pick.choice([s for s in (1, 2, 3, 4) if s != site])
                sent = self.document(6, site, date, [{"ARTIKAL_ID": i, "IZLAZ": 2} for i in items],
                                     INTERNI_DOK=1, INT_OBJEKAT_ID=other)
                self.document(5, other, date, [{"ARTIKAL_ID": i, "ULAZ": 2, "NAB_CENA_BEZ_P": 30 + i * 4}
                                               for i in items], INTERNI_DOK=1, INT_OBJEKAT_ID=site,
                              ZAGLAVLJE_ID="@" + sent)
            elif what == "R":
                sold = self.document(2, site, date, sale, POSLOVNI_PARTNER_ID=3)
                self.document(4, site, date, [{"ARTIKAL_ID": items[0], "IZLAZ": 1}], POSLOVNI_PARTNER_ID=3,
                              ZAGLAVLJE_ID="@" + sold)
            elif what == "U":
                self.document(3, site, date, [{"ARTIKAL_ID": items[0], "ULAZ": 1, "FAK_CENA_BEZ_P": 30 + items[0] * 4}],
                              POSLOVNI_PARTNER_ID=4)
            elif what == "W":
                self.document(11, site, date, [{"ARTIKAL_ID": items[0], "IZLAZ": 1}])
            elif what == "C":
                self.document(10, site, date, [{"ARTIKAL_ID": items[0], "ULAZ": 1}])
            elif site in (2, 3):  # price change in a shop
                self.document(15, site, date, [{"ARTIKAL_ID": items[0], "KOLICINA": 10,
                                                "PROD_CENA_SA_P": 80 + items[0] * 9}])
        self.reservations()
        self.correction()

    def reservations(self):
        """Goods set aside: out of site 1 towards site 5, and into site 5 for site 1."""
        for item, quantity in ((21, 2), (22, 3), (23, 1)):
            self.document(6, 1, "2026-06-20", [{"ARTIKAL_ID": item, "IZLAZ": quantity}], INTERNI_DOK=1, INT_OBJEKAT_ID=5)
            self.document(5, 5, "2026-06-20", [{"ARTIKAL_ID": item, "ULAZ": quantity, "NAB_CENA_BEZ_P": 30 + item * 4}],
                          INTERNI_DOK=1, INT_OBJEKAT_ID=1)
            self.count(1, item)

    def correction(self):
        alias = self.document(10, 1, "2026-06-21", [], VRSTA_DOKUMENTA_ID=CORRECTION)
        self.run.insert("fix", "~DNEVNIK", {"ZAGLAVLJE_ID": "@" + alias, "ARTIKAL_ID": 5, "ULAZ": 0, "IZLAZ": 0})
        self.run.update("fix", {"ISKLJUCI_SVE_TRIGERE": 1, "NAB_VRED_BEZ_P": 50, "PLACENI_PDV_ZBIRNO": 10,
                               "NAB_VRED_SA_P": 60})
        self.count(1, 5)

    def pin_dates(self):
        """ACIS stamps rows with the clock; a fixed value makes two samples equal."""
        for table in ("ZAGLAVLJE", "DNEVNIK"):
            self.run.execute(f"UPDATE {self.run.structure.twin('~' + table, self.run.which)} SET DATUM_RADA = "
                             "'2026-06-30', VREME_RADA = '12:00:00'")


def defects(company) -> list[str]:
    """Plant damage. Returns what ACIS itself refused, because that cannot be in a real copy either."""
    run, refused = company.run, []
    header = run.structure.twin("~ZAGLAVLJE", run.which)
    line = run.structure.twin("~DNEVNIK", run.which)
    stock = run.structure.twin("~TRENUTNO_STANJE", run.which)

    def attempt(name, action):
        run.cursor.execute("SAVEPOINT defect")
        try:
            action()
        except Exception as error:  # the engine's message is the finding
            run.cursor.execute("ROLLBACK TO SAVEPOINT defect")
            refused.append(f"{name}: {' '.join(str(error).split())[:300]}")

    def sale(item=30, **more):
        return company.document(2, 1, "2026-06-25", [{"ARTIKAL_ID": item, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=3, **more)

    def on(alias, table, **values):
        run.execute(f"UPDATE {table} SET {', '.join(c + ' = ?' for c in values)} WHERE ID = ?",
                    [*values.values(), "@" + alias])

    def raw_line(alias, **values):
        """Quiet flag set, so no trigger repairs or refuses the row."""
        run.insert(None, "~DNEVNIK", {"ZAGLAVLJE_ID": "@" + alias, "ISKLJUCI_SVE_TRIGERE": 1, "ULAZ": 0, "IZLAZ": 0,
                                      **values})

    attempt("ITEM_MISSING", lambda: raw_line(sale(), ARTIKAL_ID=99999, IZLAZ=1))
    attempt("ITEM_ZERO", lambda: raw_line(sale(), ARTIKAL_ID=0, IZLAZ=1))
    attempt("LINE_WITHOUT_HEADER", lambda: run.insert(None, "~DNEVNIK", {
        "ZAGLAVLJE_ID": 77777, "ARTIKAL_ID": 30, "ISKLJUCI_SVE_TRIGERE": 1, "IZLAZ": 1}))
    attempt("KIND_UNKNOWN", lambda: (company.insert("VRSTA_DOKUMENTA", ID=95555, NAZIV="NEW KIND", TIP_DOKUMENTA=63,
                                                    TABELA_VRSTA_ID=3, MODUL_ID=1),
                                     sale(31, VRSTA_DOKUMENTA_ID=95555)))
    attempt("SITE_MISSING", lambda: on(sale(32), header, OBJEKAT_ID=None))
    attempt("DATE_MISSING", lambda: on(sale(33), header, DATUM_DOKUMENTA=None))
    attempt("BOTH_DIRECTIONS", lambda: raw_line(sale(), ARTIKAL_ID=34, ULAZ=2, IZLAZ=1, NAB_CENA_BEZ_P=100))
    attempt("NUMBER_REPEATED", lambda: sale(35, BROJ_DOKUMENTA=1))
    attempt("CODE_REPEATED", lambda: run.execute("UPDATE ARTIKAL SET SIFRA = '00036' WHERE ID = 37"))
    attempt("CODE_BLANK", lambda: run.execute("UPDATE ARTIKAL SET SIFRA = '' WHERE ID = 38"))
    attempt("TEXT_LOSSY", lambda: run.execute("UPDATE ARTIKAL SET NAZIV = 'KREVET ?EREMO' WHERE ID = 39"))
    attempt("UNIT_MISSING", lambda: run.execute("UPDATE ARTIKAL SET JEDINICA_MERE_ID = NULL WHERE ID = 58"))
    attempt("PIECES_CHANGED_LATER", lambda: run.execute(
        "UPDATE ARTIKAL_PAKOVANJA SET U_JEDINICI_MERE = 4 WHERE ARTIKAL_ID = 13"))
    attempt("SIGN_MISMATCH", lambda: raw_line(company.document(3, 1, "2026-06-25", [], POSLOVNI_PARTNER_ID=4),
                                              ARTIKAL_ID=40, ULAZ=-2, NAB_CENA_BEZ_P=100, NAB_VRED_BEZ_P=200))
    attempt("VAT_DOES_NOT_ADD_UP", lambda: raw_line(sale(), ARTIKAL_ID=41, IZLAZ=1, PROD_V_BEZRAB_BEZP=100,
                                                    PROD_V_BEZRAB_SAP=120, OBRACUNATI_PDV_ZBIRNO=10))
    attempt("INTERNAL_SITE_NULL", lambda: on(sale(42), header, INT_OBJEKAT_ID=None))
    attempt("OWN_COUNTER_SITE", lambda: on(sale(43), header, INT_OBJEKAT_ID=1))
    attempt("STOCK_ROW_TWICE", lambda: company.insert("~TRENUTNO_STANJE", ARTIKAL_ID=44, OBJEKAT_ID=2, KOLICINA=3))
    attempt("STOCK_ROW_STALE", lambda: run.execute(f"UPDATE {stock} SET KOLICINA = KOLICINA + 7 "
                                                   "WHERE ARTIKAL_ID = 45 AND OBJEKAT_ID = 3"))
    attempt("LINE_OF_BLOCKED_ITEM", lambda: company.document(1, 4, "2026-06-25", [
        {"ARTIKAL_ID": 58, "ULAZ": 5, "FAK_CENA_BEZ_P": 200}], POSLOVNI_PARTNER_ID=1))
    attempt("PRICE_SAME_DAY", lambda: company.price_list(20, 1, "2026-04-01", "1.3", [1, 2, 3]))
    attempt("PRICE_FOREIGN", lambda: company.price_list(21, 2, "2026-05-01", "0.01", [4, 5], foreign=1))
    attempt("PRICE_NOT_FOR_USE", lambda: company.price_list(22, 3, "2026-05-01", "2", [6], NE_KORISTITI_SE_U_DOKUMENTU=1))
    attempt("PRICE_FOR_SUBITEM", lambda: company.price_list(23, 3, "2026-05-02", "2", [7], ZA_ARTIKAL_POD=1))
    attempt("PARTNER_FLAG_NULL", lambda: run.execute("UPDATE POSLOVNI_PARTNER SET U_PDVU = NULL WHERE ID = 18"))
    unusual(company, attempt, on, raw_line, header, line)
    company.spread_prices()
    for item in (13, 30, 31, 34, 35, 40, 41, 42, 43):
        company.count(1, item)
        company.count(2, item)
    for site, item in ((1, 26), (2, 26), (5, 26), (5, 27), (5, 28), (3, 12), (2, 11), (1, 46), (1, 47), (1, 48), (1, 49)):
        company.count(site, item)
    run.execute(f"SELECT COUNT(*) FROM {line}")
    return refused


def unusual(company, attempt, on, raw_line, header, line):
    """Rows that ACIS accepts and that a real copy may hold. None of them may stop the load."""
    run, day = company.run, "2026-06-26"

    def buy(item, site=1, **more):
        return company.document(1, site, day, [{"ARTIKAL_ID": item, "ULAZ": 4, "FAK_CENA_BEZ_P": 100}],
                                POSLOVNI_PARTNER_ID=1, **more)

    def set_aside(item, site, counter, document_type=5, **line):
        return company.document(document_type, site, day, [{"ARTIKAL_ID": item, "NAB_CENA_BEZ_P": 100, **line}],
                                INTERNI_DOK=1, INT_OBJEKAT_ID=counter)

    def site(number, site_kind, **more):
        company.insert("OBJEKAT", ID=number, NAZIV=f"SITE {number}", VRSTA_OBJEKTA_ID=site_kind,
                       PROD_CENA_SAP_JE_PODRAZUMEVANA=1, DOZVOLJENO_NEGATIVNO_STANJE=0, **more)

    def unknown_site():
        company.insert("VRSTA_OBJEKTA", ID=7, NAZIV="NEW KIND OF SITE")
        site(6, 7, OBJEKAT_ID_01_ZA_REZERVACIJE=5)
        set_aside(25, 5, 6, ULAZ=1)

    def pieces_aside():  # a shop that sells by the piece and has its own place for reservations
        site(8, 2)
        run.execute("UPDATE OBJEKAT SET OBJEKAT_ID_01_ZA_REZERVACIJE = 8 WHERE ID = 3")
        set_aside(12, 8, 3, ULAZ=2)
        set_aside(12, 8, 3, document_type=6, IZLAZ=6)

    def groups_in_a_circle():
        for number, parent in ((3, None), (4, 3), (5, 3)):
            company.insert("ARTIKAL_GRUPA", ID=number, NAZIV=f"GROUP {number}", ARTIKAL_GRUPA_NAD_ID=parent)
        run.execute("UPDATE ARTIKAL_GRUPA SET ARTIKAL_GRUPA_NAD_ID = 4 WHERE ID = 3")

    def order():
        company.insert("VRSTA_DOKUMENTA", ID=95001, NAZIV="ORDER", TIP_DOKUMENTA=30, TABELA_VRSTA_ID=1, MODUL_ID=1)
        company.document(1, 1, day, [], VRSTA_DOKUMENTA_ID=95001, POSLOVNI_PARTNER_ID=1)

    def unknown_tax():
        company.insert("TARIFA", ID=4, SIFRA=8, STOPA1=8, STOPA2=0, STOPA3=0, VRSTA_TARIFE=2, POLJOPRIVREDNA_STOPA=0,
                       OD_DATUMA="2010-01-01", DO_DATUMA="2999-12-31")
        raw_line(buy(46), ARTIKAL_ID=46, ULAZ=1, TARIFA_ID=4, TARIFA_ULAZ_ID=4)

    long_code = "X" * 50
    for name, action in {
        "RESERVES_FOR_UNKNOWN_SITE": unknown_site,
        "RESERVATION_PLACE_WITHOUT_COUNTER": lambda: set_aside(27, 5, 0, ULAZ=4),
        "RESERVATION_PLACE_FOR_ANOTHER_SITE": lambda: set_aside(26, 5, 2, ULAZ=4),
        "RESERVATION_PLACE_DANGLING": lambda: on(set_aside(28, 5, 0, ULAZ=4), header, INT_OBJEKAT_ID=777),
        "RESERVED_PIECES": pieces_aside,
        "PIECE_TOO_SMALL": lambda: raw_line(company.document(2, 2, day, [], POSLOVNI_PARTNER_ID=3), ARTIKAL_ID=11,
                                            IZLAZ="0.0005", NAB_CENA_BEZ_P=1000, PROD_CENA_SA_P=2000),
        "UNIT_REPEATED": lambda: company.insert("JEDINICA_MERE", ID=3, OZNAKA="KOM", OPIS="?TAP"),
        "BARCODE_WITH_BLANK": lambda: company.insert("ARTIKAL_BARKOD", ARTIKAL_ID=2, BARKOD=" 8600000000001",
                                                     NE_KORISTI_SE=0, PODRAZUMVENA_VREDNOST=0),
        "LONG_CODE_REPEATED": lambda: run.execute("UPDATE ARTIKAL SET SIFRA = ? WHERE ID IN (54, 55)", [long_code]),
        "GROUPS_IN_A_CIRCLE": groups_in_a_circle,
        "RANK_ONE": lambda: run.execute("UPDATE POSLOVNI_PARTNER SET CENOVNIK_ID = 4, RANG_CENE_U_CENOVNIKU = 1 WHERE ID = 8"),
        "RANK_TEN": lambda: run.execute("UPDATE POSLOVNI_PARTNER SET CENOVNIK_ID = 4, RANG_CENE_U_CENOVNIKU = 10 WHERE ID = 9"),
        "PARTNER_LIST_LOSES_THE_DAY": lambda: company.price_list(24, 1, "2025-12-01", "0.9", [3, 4]),
        "NUMBER_AGAINST_ID": lambda: company.price_list(26, 2, "2026-04-01", "1.4", [8, 9], BROJ_CENOVNIKA=1),
        "MARK_OF_LIST_EMPTY": lambda: company.price_list(27, 2, "2026-05-15", "1.7", [10], NE_KORISTITI_SE_U_DOKUMENTU=None),
        "ITEM_TWICE_IN_A_LIST": lambda: company.price_list(28, 3, "2026-03-01", "1.2", [14, 14]),
        "RANK_WITHOUT_LIST": lambda: run.execute("UPDATE POSLOVNI_PARTNER SET RANG_CENE_U_CENOVNIKU = 3 WHERE ID = 10"),
        "PRICE_IN_FUTURE": lambda: company.price_list(25, 1, "2099-01-01", "3", [8]),
        "ORDER": order,
        "NO_LINES": lambda: company.document(2, 1, day, [], POSLOVNI_PARTNER_ID=3),
        "RATE_MISSING": lambda: on(buy(46), header, VALUTA_ID=2),
        "RATE_GIVEN": lambda: on(buy(47), header, VALUTA_ID=2, KURS="117.2"),
        "RATE_NEGATIVE": lambda: on(buy(47), header, KURS=-1),
        "TERMS_TOO_LONG": lambda: buy(48, ROK_PLACANJA=4000),
        "TERMS_NEGATIVE": lambda: buy(48, ROK_PLACANJA=-5),
        "TAX_UNKNOWN": unknown_tax,
        "TAX_OF_PURCHASE": lambda: raw_line(buy(48), ARTIKAL_ID=48, ULAZ=1, TARIFA_ID=1, TARIFA_ULAZ_ID=2),
        "FARMER": lambda: raw_line(buy(48), ARTIKAL_ID=48, ULAZ=1, FAK_V_BEZRAB_BEZP=1000, PLACENI_PDV_ZBIRNO=80,
                                   PLACENI_PDV_POLJOP=80, FAK_V_BEZRAB_SAP=1080),
        "QUANTITY_NULL": lambda: raw_line(buy(49), ARTIKAL_ID=49, ULAZ=None, IZLAZ=1, NAB_CENA_BEZ_P=100),
        "CORRECTION_NULL": lambda: raw_line(company.document(10, 1, day, [], VRSTA_DOKUMENTA_ID=CORRECTION),
                                            ARTIKAL_ID=49, ULAZ=None, IZLAZ=None, NAB_VRED_BEZ_P=70, NAB_VRED_SA_P=70),
        "PURCHASE_TAX_EMPTY": lambda: raw_line(buy(48), ARTIKAL_ID=48, ULAZ=1, TARIFA_ID=1, TARIFA_ULAZ_ID=0,
                                               FAK_V_BEZRAB_BEZP=100, FAK_V_BEZRAB_SAP=100, PLACENI_PDV_ZBIRNO=None),
        "VAT_OF_ANOTHER_RATE": lambda: raw_line(buy(48), ARTIKAL_ID=48, ULAZ=1, TARIFA_ID=1, TARIFA_ULAZ_ID=1,
                                                FAK_V_BEZRAB_BEZP=100, PLACENI_PDV_ZBIRNO=10, FAK_V_BEZRAB_SAP=110),
        "TAX_EMPTY_AND_GROSS_OFF": lambda: raw_line(buy(48), ARTIKAL_ID=48, ULAZ=1, TARIFA_ID=1, TARIFA_ULAZ_ID=0,
                                                    FAK_V_BEZRAB_BEZP=100, PLACENI_PDV_ZBIRNO=10, FAK_V_BEZRAB_SAP=120),
        "COST_EMPTY": lambda: raw_line(buy(48), ARTIKAL_ID=48, ULAZ=1, TARIFA_ID=1, TARIFA_ULAZ_ID=1, NAB_CENA_BEZ_P=None,
                                       NAB_VRED_BEZ_P=None, FAK_V_BEZRAB_BEZP=100, PLACENI_PDV_ZBIRNO=20, FAK_V_BEZRAB_SAP=120),
        "PRICE_CHANGE_WITHOUT_OLD_VALUE": lambda: run.execute(
            f"UPDATE {line} SET ISKLJUCI_SVE_TRIGERE = 1, PROD_V_BEZRAB_BEZP = NULL, PROD_V_BEZRAB_SAP = NULL WHERE ID = (SELECT MIN(D.ID) "
            f"FROM {line} D JOIN {header} Z ON Z.ID = D.ZAGLAVLJE_ID WHERE Z.VRSTA_DOKUMENTA_ID = 90015)"),
        "PREFIX_WITH_A_ZERO_BYTE": lambda: run.execute(
            f"UPDATE {header} SET PREFIKS = _WIN1250 x'4100' WHERE ID = (SELECT MIN(ID) FROM {header})"),
        "PREFIX_OUTSIDE_THE_SET": lambda: run.execute(
            f"UPDATE {header} SET PREFIKS = _WIN1250 x'8141' WHERE ID = (SELECT MIN(ID) + 11 FROM {header})"),
        "RATE_PART_EMPTY": lambda: run.execute("UPDATE TARIFA SET STOPA3 = NULL WHERE ID = 2"),
        "SAME_DAY_AND_NUMBER": lambda: [company.price_list(n, 1, "2026-05-10", f, [16, 17], BROJ_CENOVNIKA=12)
                                        for n, f in ((29, "1.31"), (30, "1.47"))],
        "QUESTION_MARK_BY_UNDERSCORE": lambda: run.execute("UPDATE ARTIKAL SET NAZIV = 'SKU ?_1' WHERE ID = 49"),
        "RATE_ON_BASE_CURRENCY": lambda: on(buy(47), header, KURS="117.2"),
        "LINK_TO_HELD": lambda: on(buy(47), header, ZAGLAVLJE_ID=run.cursor.execute(
            f"SELECT MIN(ID) FROM {header} WHERE VALUTA_ID = 2 AND KURS = 0").fetchone()[0]),
        "REVERSED": lambda: on(buy(47), header, STORNO=1),
        "NAME_BLANK": lambda: run.execute("UPDATE ARTIKAL SET NAZIV = '' WHERE ID = 53"),
        "FLAG_UNUSUAL": lambda: run.execute("UPDATE POSLOVNI_PARTNER SET U_PDVU = -1 WHERE ID = 17"),
        "SQUARE_METRES": lambda: run.execute("UPDATE ARTIKAL SET NAZIV_PRODUZENI = _UTF8 x'506C6FC48D6120322C35206DC2B220D096' "
                                             "WHERE ID = 52"),
        "BYTE_OUTSIDE_THE_SET": lambda: run.execute("UPDATE ARTIKAL SET NAZIV = _WIN1250 x'4F8152' WHERE ID = 51"),
        "ZERO_BYTE": lambda: run.execute("UPDATE ARTIKAL SET NAZIV = _WIN1250 x'4F0052' WHERE ID = 50"),
        "NOTE_DAMAGED": lambda: buy(48, NAPOMENA="Ku?a na uglu"),
        "LONG_TEXT": lambda: run.execute("UPDATE OBJEKAT SET TEKST_ZA_STAMPU_ZAGLAVLJA = 'INVENTED' WHERE ID = 1"),
    }.items():
        attempt(name, action)


def multiply(connection, structure, which, copies):
    """Repeat all documents with new keys, server side and with triggers off, for a load test."""
    cursor = connection.cursor()
    header, line = (structure.twin(t, which) for t in ("~ZAGLAVLJE", "~DNEVNIK"))
    for table in (header, line):
        cursor.execute("SELECT TRIM(RDB$TRIGGER_NAME) FROM RDB$TRIGGERS WHERE RDB$RELATION_NAME = ? "
                       "AND COALESCE(RDB$SYSTEM_FLAG, 0) = 0", (table,))
        for (name,) in cursor.fetchall():
            cursor.execute(f'ALTER TRIGGER "{name}" INACTIVE')
    connection.commit()
    cursor.execute(f"SELECT MAX(ID) FROM {header}")
    documents = cursor.fetchone()[0]
    cursor.execute(f"SELECT MAX(ID) FROM {line}")
    lines = cursor.fetchone()[0]
    last = max(documents, lines)
    step = last - FIRST_CASE_ID + 1
    for table, key in ((header, "ID"), (line, "ZAGLAVLJE_ID")):
        columns = structure.columns[table]
        for copy in range(1, copies):
            shown = [f"{c} + {step * copy}" if c in ("ID", key) else c for c in columns]
            cursor.execute(f"INSERT INTO {table} ({', '.join(columns)}) SELECT {', '.join(shown)} FROM {table} "
                           f"WHERE ID <= {last}")
        connection.commit()


def build(bench, target, which="final", with_defects=False, copies=1):
    target = Path(target)
    if target.exists():
        raise SystemExit(f"{target} exists; choose a new file")
    open_bench(bench).close()  # refuses anything that parity did not build
    shutil.copyfile(bench, target)
    connection = connect(target)
    connection.cursor().execute(f"CREATE TABLE {MARKER} (POSTING_SET VARCHAR(8))")
    connection.commit()
    company = Company(connection, which)
    company.run.execute(f"INSERT INTO {MARKER} VALUES (?)", [which.upper()])
    company.masters()
    company.price_list(1, 1, "2026-01-01", "1")
    company.price_list(2, 2, "2026-01-01", "1.1")
    company.price_list(3, 3, "2026-01-01", "1.1")
    company.price_list(4, 1, "2025-12-01", "0.85", range(1, 31))  # used by partner 7, second tier
    run = company.run
    run.execute("UPDATE POSLOVNI_PARTNER SET CENOVNIK_ID = 4, RANG_CENE_U_CENOVNIKU = 2 WHERE ID = 7")
    company.year()
    company.price_list(5, 1, "2026-04-01", "1.05")
    company.price_list(6, 2, "2026-04-01", "1.15", range(1, 41))
    company.spread_prices()
    refused = defects(company) if with_defects else []
    company.pin_dates()
    connection.commit()
    if copies > 1:
        multiply(connection, run.structure, which, copies)
    connection.close()
    return refused


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("bench")
    parser.add_argument("target")
    parser.add_argument("--set", choices=("final", "initial"), default="final")
    parser.add_argument("--defects", action="store_true")
    parser.add_argument("--copies", type=int, default=1)
    options = parser.parse_args()
    for reason in build(options.bench, options.target, options.set, options.defects, options.copies):
        print("ACIS refused", reason)
