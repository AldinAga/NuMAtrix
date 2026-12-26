"""Fill a copy of an empty ACIS bench with an invented company.

    python sample.py BENCH TARGET [--set final|initial] [--defects] [--opening] [--copies N]

BENCH is made by `parity/parity.py build`. Lines are entered the way a clerk enters them, so the
ACIS triggers calculate prices and VAT and the ACIS procedure calculates stock. Nothing here is
real data. --defects adds the kinds of damage that the loader and the reconciliation must notice.
--opening adds what only the opening state needs: orders, a ledger and goods set aside before the day.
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

    # -- special offers and prices per customer ------------------------------------------------------
    def promotion_kinds(self):
        for number in range(1, 11):
            self.insert("VRSTA_AKCIJE", ID=number, NAZIV=f"KIND {number}", PRIORITET=number)
        for number in range(1, 7):
            self.insert("NOSIOC_AKCIJE", ID=number, NAZIV=f"HOLDER {number}")
        for number, value, table, turn in ((1, 0, "", 9), (2, 2, "NACIN_PLACANJA", 1), (3, 1, "NACIN_ISPORUKE", 2)):
            self.insert("AKCIJA_USLOV", ID=number, NAZIV=f"CONDITION {number}", USLOV_VREDNOST_ID=value, TABELA_ZA_USLOV=table,
                        PRIORITET=turn)
        self.insert("PARAMETAR", ID=122, VREDNOST=1)  # conditions are looked at
        self.insert("PARAMETAR", ID=170, VREDNOST=1)  # offers for one item come first
        for number, name in ((1, "NO GROUP"), (2, "DEALERS")):
            self.insert("PP_GRUPA", ID=number, NAZIV=name)
        self.run.execute("UPDATE POSLOVNI_PARTNER SET PP_GRUPA_ID = 2 WHERE ID IN (5, 6, 7)")

    def promotion(self, holder, who, kind_, what, site=1, condition=1, decided="2026-06-28", header=None, **line):
        """One offer with one line. Without other values it is valid in the second half of 2026."""
        number = self.offers = getattr(self, "offers", 0) + 1
        holder_column = "NOSIOC_AKCIJE_ID" if self.run.which == "initial" else "NOSIOC_AKCIJE"
        self.insert("~AKCIJA_IZLAZ", **{"ID": number, "BROJ_AKCIJE": number, "DATUM": decided, "VRSTA_AKCIJE_ID": kind_,
                                        holder_column: holder, "OBJEKAT_ID": site, "NOSIOC_ID": who,
                                        "AKCIJA_USLOV_ID": condition, "STRANA_VALUTA": 0, **(header or {})})
        self.insert("~AKCIJA_IZLAZ_DNEVNIK", **{
            "ID": number, "AKCIJA_ID": number, "ID_ARTIKAL_PROIZ_DOB_GRUPA": what, "POCETAK_AKCIJE": "2026-07-01",
            "KRAJ_AKCIJE": "2026-12-31", "OD_VREMENA": "00:00:00", "DO_VREMENA": "23:59:59", **line})

    def promotions(self):
        self.promotion(1, 3, 1, 7, CENA_BEZ_P=44)
        self.promotion(1, 3, 1, 8, RABAT=5, RABAT_2=3, RABAT_2_NA_BRUTO=1, header={"NAPOMENA": "Dogovor sa kupcem"})
        self.promotion(4, 2, 5, 1, RABAT=8)
        self.promotion(3, 0, 5, 2, RABAT=6)
        self.promotion(3, 0, 10, 0, condition=2, RABAT=4)
        self.promotion(1, 4, 10, 0, RABAT=10)
        self.promotion(1, 4, 1, 9, CENA_SA_P=110)
        self.promotion(3, 0, 1, 10, site=2, decided="2026-06-27", CENA_BEZ_P=90)
        self.promotion(3, 0, 1, 10, site=2, RABAT=7)  # newer: ACIS takes its discount and the price of the older one
        self.promotion(3, 0, 1, 11, RABAT=12, POCETAK_AKCIJE="2026-07-10", KRAJ_AKCIJE="2026-07-20")
        self.promotion(1, 3, 1, 12, CENA_BEZ_P=1, header={"STRANA_VALUTA": 1})
        self.promotion(4, 2, 1, 13, CENA_BEZ_P=60, CENA_SA_P=72, RABAT=2)
        self.promotion(3, 0, 1, 13, condition=2, RABAT=15)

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

    # -- orders and the ledger, for the opening state ---------------------------------------------
    def accounts(self):
        for number, code in ((1, "9999"), (10, "2040"), (11, "204001"), (20, "4350"), (30, "4300"), (40, "1500"),
                             (50, "2410"), (60, "6040"), (70, "5010")):
            self.insert("KONTO", ID=number, OZNAKA=code, NAZIV=f"ACCOUNT {code}")
        self.run.execute("UPDATE POSLOVNI_PARTNER SET KONTO_KUP = 10, KONTO_DOB = 20")
        self.run.execute("UPDATE POSLOVNI_PARTNER SET KONTO_KUP = 11 WHERE ID = 6")  # one customer with an account of its own
        for document_type in (7, 8):
            self.insert("VRSTA_DOKUMENTA", ID=kind(document_type), NAZIV=f"TYPE {document_type}", MODUL_ID=1,
                        TIP_DOKUMENTA=document_type, TABELA_VRSTA_ID=4, ZA_KOND_GRUPISI_ART_PO_NABCENI=0)

    def order(self, document_type, date, partner, lines, site=1, **header):
        """An order: a customer's (8) or one to a supplier (7). Its lines are in DNEVNIK_PRIV."""
        given = {"OBRADJEN": 0, "DATUM_ISPORUKE": None, **header}  # without the NULL, ACIS puts the day of entry as the day of delivery
        alias = self.document(document_type, site, date, [], POSLOVNI_PARTNER_ID=partner, **given)
        for number, values in enumerate(lines, 1):
            self.run.line(f"{alias}.{number}", alias, dict(values), table="~DNEVNIK_PRIV")
        return alias

    def entry(self, date, account, debit=0, credit=0, document=None, closes=None, against=50, **more):
        """A booked amount and its other side. Returns the name of the row on the first account."""
        self.entries = getattr(self, "entries", 0) + 1
        name = f"entry{self.entries}"
        journal = f"journal{self.entries}"
        self.run.insert(journal, "~FIN_NALOG", {"BROJ": self.entries, "DATUM": date})
        for row, side, d, c in ((name, account, debit, credit), (f"{name}.other", against, credit, debit)):
            self.run.insert(row, "~FIN_NALOG_DNEVNIK", {
                "FIN_NALOG_ID": "@" + journal, "DATUM": date, "KONTO_ID": side, "DUGUJE": d, "POTRAZUJE": c,
                "OPIS": f"ENTRY {self.entries}", "ZAGLAVLJE_ID": "@" + document if document else 0,
                "ID_REDA_ZA_ZATVARANJE": "@" + closes if closes and row == name else 0, **more})
        return name

    def spread_orders(self):
        self.run.execute("SELECT DISTINCT D.ARTIKAL_ID, Z.OBJEKAT_ID FROM {} D JOIN {} Z ON Z.ID = D.ZAGLAVLJE_ID".format(
            *(self.run.structure.twin(t, self.run.which) for t in ("~DNEVNIK_PRIV", "~ZAGLAVLJE"))))
        for item, site in self.run.cursor.fetchall():
            self.run.call("P_AZURIRAJ_NARUCENE_KOLICINE", [item, site, "$rm"])
            self.run.result = []

    def opening(self):
        self.accounts()
        for item, quantity in ((24, 2), (25, 1)):  # goods set aside before the day; the others come after it
            self.document(6, 1, "2026-06-01", [{"ARTIKAL_ID": item, "IZLAZ": quantity}], INTERNI_DOK=1, INT_OBJEKAT_ID=5)
            self.document(5, 5, "2026-06-01", [{"ARTIKAL_ID": item, "ULAZ": quantity, "NAB_CENA_BEZ_P": 30 + item * 4}],
                          INTERNI_DOK=1, INT_OBJEKAT_ID=1)
            self.count(1, item)
        waiting = self.order(8, "2026-05-20", 3, [{"ARTIKAL_ID": 21, "IZLAZ": 2, "PROC_RAB1": 5}, {"ARTIKAL_ID": 22, "IZLAZ": 1}],
                             AVANS_PROCENAT=30, AVANS_IZNOS=150, DATUM_ISPORUKE="2026-07-10", NAPOMENA="Montaža kod kupca")
        self.entry("2026-05-20", 30, credit=150, document=waiting)
        partly = self.order(8, "2026-05-22", 5, [{"ARTIKAL_ID": 23, "IZLAZ": 4}, {"ARTIKAL_ID": 24, "IZLAZ": 1}], site=2)
        self.document(2, 2, "2026-06-02", [{"ARTIKAL_ID": 23, "IZLAZ": 3}], POSLOVNI_PARTNER_ID=5, ZAGLAVLJE_ID="@" + partly)
        done = self.order(8, "2026-05-23", 6, [{"ARTIKAL_ID": 25, "IZLAZ": 1}], OBRADJEN=1)
        sale = self.document(2, 1, "2026-06-03", [{"ARTIKAL_ID": 25, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=6)
        self.insert("~ZAGLAVLJE_VEZA", ID=1, ZAGLAVLJE_ID="@" + sale, KREIRAN_OD_ZAGLAVLJE_ID="@" + done)
        supply = self.order(7, "2026-05-25", 4, [{"ARTIKAL_ID": 30, "ULAZ": 10, "FAK_CENA_BEZ_P": 150, "PROC_RAB1": 10}], site=4)
        self.entry("2026-05-26", 40, debit=500, document=supply)
        self.order(8, "2026-06-16", 7, [{"ARTIKAL_ID": 26, "IZLAZ": 1}])  # after the day: entered in the new system
        # invoices: open, partly paid, paid in two parts, and paid after the day
        bill = self.entry("2026-06-03", 11, debit=1000, document=sale, against=60)
        self.entry("2026-06-05", 11, credit=400, closes=bill)
        bill = self.entry("2026-04-02", 10, debit="250.55", document=self.document(
            2, 1, "2026-04-02", [{"ARTIKAL_ID": 31, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=8, ROK_PLACANJA=30), against=60)
        self.entry("2026-06-20", 10, credit="250.55", closes=bill, document=None)
        for partner, amount in ((9, 700), (10, 300)):
            sold = self.document(2, 1, "2026-05-05", [{"ARTIKAL_ID": 32, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=partner)
            bill = self.entry("2026-05-05", 10, debit=amount, document=sold, against=60)
            for date in ("2026-05-10", "2026-05-20"):
                self.entry(date, 10, credit=amount // 2, document=sold, closes=bill)
        bought = self.document(1, 4, "2026-06-04", [{"ARTIKAL_ID": 33, "ULAZ": 5, "FAK_CENA_BEZ_P": 160}],
                               POSLOVNI_PARTNER_ID=4, ROK_PLACANJA=45)
        self.entry("2026-06-04", 20, credit=960, document=bought, against=70)

    def pin_dates(self):
        """ACIS stamps rows with the clock; a fixed value makes two samples equal."""
        for table in ("ZAGLAVLJE", "DNEVNIK", "DNEVNIK_PRIV", "FIN_NALOG", "FIN_NALOG_DNEVNIK", "ZAGLAVLJE_VEZA"):
            self.run.execute(f"UPDATE {self.run.structure.twin('~' + table, self.run.which)} SET DATUM_RADA = "
                             "'2026-06-30', VREME_RADA = '12:00:00'")


def defects(company, opening=False) -> list[str]:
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
    unusual_promotions(company, attempt)
    if opening:
        opening_defects(company, attempt)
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


def unusual_promotions(company, attempt):
    offer, run = company.promotion, company.run

    def without_lines():
        offer(3, 0, 1, 20, RABAT=1)
        run.execute(f"DELETE FROM {run.structure.twin('~AKCIJA_IZLAZ_DNEVNIK', run.which)} WHERE ID = {company.offers}")

    for name, action in {
        "OFFER_FOR_INNER_SITE": lambda: offer(2, 2, 1, 20, RABAT=5),
        "OFFER_FOR_CONTACT": lambda: offer(5, 1, 1, 20, RABAT=5),
        "OFFER_FOR_CATEGORY": lambda: offer(3, 0, 3, 1, RABAT=5),
        "OFFER_FOR_BRAND": lambda: offer(3, 0, 8, 1, RABAT=5),
        "OFFER_BY_DELIVERY": lambda: offer(3, 0, 1, 20, condition=3, RABAT=5),
        "OFFER_BY_QUANTITY": lambda: offer(3, 0, 1, 20, OD_KOLICINE=5, DO_KOLICINE=9, RABAT=5),
        "OFFER_BY_AMOUNT": lambda: offer(3, 0, 1, 20, OD_IZNOSA=1000, DO_IZNOSA=5000, RABAT=5),
        "OFFER_LIMIT_EMPTY": lambda: offer(3, 0, 1, 20, OD_KOLICINE=None, RABAT=5),
        "OFFER_BACKWARDS": lambda: offer(3, 0, 1, 20, KRAJ_AKCIJE="2026-06-01", RABAT=5),
        "OFFER_WITHOUT_END": lambda: offer(3, 0, 1, 20, KRAJ_AKCIJE=None, RABAT=5),
        "OFFER_OF_NOTHING": lambda: offer(3, 0, 1, 20),
        "OFFER_NEGATIVE": lambda: offer(3, 0, 1, 20, RABAT=-5),
        "OFFER_WITHOUT_DATE": lambda: offer(3, 0, 1, 20, decided=None, RABAT=5),
        "OFFER_FOR_MISSING_ITEM": lambda: offer(3, 0, 1, 99999, RABAT=5),
        "OFFER_FOR_MISSING_PARTNER": lambda: offer(1, 999, 1, 20, RABAT=5),
        "OFFER_FOR_GROUP_ONE": lambda: offer(4, 1, 1, 20, RABAT=5),
        "OFFER_ALL_WITH_KEY": lambda: offer(3, 0, 10, 7, RABAT=5),
        "OFFER_SAME_DAY": lambda: [offer(3, 0, 1, 21, RABAT=n) for n in (5, 6)],
        "OFFER_WITHOUT_LINES": without_lines,
        "OFFER_ORDER": lambda: company.insert("PARAMETAR", ID=520, VREDNOST=1),
        "PARTNER_GROUP_MISSING": lambda: run.execute("UPDATE POSLOVNI_PARTNER SET PP_GRUPA_ID = 77 WHERE ID = 16"),
    }.items():
        attempt(name, action)


def opening_defects(company, attempt):
    """Orders and booked amounts that a real copy may hold and that an opening state must not guess about."""
    run = company.run
    header, stock_line = (run.structure.twin(t, run.which) for t in ("~ZAGLAVLJE", "~DNEVNIK"))
    day = "2026-05-28"

    def sale(partner, item=33, **more):
        return company.document(2, 1, day, [{"ARTIKAL_ID": item, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=partner, **more)

    def order(partner=3, item=33, quantity=2, **more):
        return company.order(8, day, partner, [{"ARTIKAL_ID": item, "IZLAZ": quantity}], **more)

    def shared():
        first, second = order(), order(item=34)
        delivery = sale(3, ZAGLAVLJE_ID="@" + first)
        company.insert("~ZAGLAVLJE_VEZA", ID=2, ZAGLAVLJE_ID="@" + delivery, KREIRAN_OD_ZAGLAVLJE_ID="@" + second)

    def unknown_kind():
        company.insert("VRSTA_DOKUMENTA", ID=90035, NAZIV="INTERNAL ORDER", MODUL_ID=1, TIP_DOKUMENTA=35, TABELA_VRSTA_ID=4)
        order(VRSTA_DOKUMENTA_ID=90035)

    def both_sides():
        run.insert(None, "~DNEVNIK_PRIV", {"ZAGLAVLJE_ID": "@" + order(), "ARTIKAL_ID": 35, "ULAZ": 1, "IZLAZ": 1,
                                           "ISKLJUCI_SVE_TRIGERE": 1})

    def raw_stock(item, **line):
        receipt = company.document(1, 4, day, [], POSLOVNI_PARTNER_ID=1)
        run.insert(None, "~DNEVNIK", {"ZAGLAVLJE_ID": "@" + receipt, "ARTIKAL_ID": item, "ISKLJUCI_SVE_TRIGERE": 1, "ULAZ": 0,
                                      "IZLAZ": 0, **line})

    def stock_empty_with_value():
        run.execute(f"SELECT COALESCE(SUM(COALESCE(D.ULAZ, 0) - COALESCE(D.IZLAZ, 0)), 0) FROM {stock_line} D JOIN {header} Z "
                    "ON Z.ID = D.ZAGLAVLJE_ID WHERE Z.OBJEKAT_ID = 4 AND D.ARTIKAL_ID = 41 AND Z.DATUM_DOKUMENTA < '2026-06-15'")
        raw_stock(41, IZLAZ=run.cursor.fetchone()[0], NAB_CENA_BEZ_P=1)

    def chain():
        bill = company.entry(day, 10, debit=90, document=sale(12), against=60)
        part = company.entry(day, 10, credit=40, closes=bill)
        company.entry(day, 10, credit=10, closes=part)

    def circle():
        bill = company.entry(day, 10, debit=80, document=sale(13), against=60)
        run.update(bill, {"ID_REDA_ZA_ZATVARANJE": "@" + company.entry(day, 10, credit=30, closes=bill, document=sale(13))})

    def reserved():
        me = order(item=36)
        for kind, site, other, way in ((6, 1, 5, {"IZLAZ": 2}), (5, 5, 1, {"ULAZ": 2, "NAB_CENA_BEZ_P": 174})):
            company.document(kind, site, day, [{"ARTIKAL_ID": 36, **way}], INTERNI_DOK=1, INT_OBJEKAT_ID=other, ZAGLAVLJE_ID="@" + me)

    def returned():
        delivery = sale_of(order(partner=18, item=37, quantity=4), 37, 3)
        company.document(4, 1, day, [{"ARTIKAL_ID": 37, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=18, ZAGLAVLJE_ID="@" + delivery)

    def sale_of(me, item, quantity, date=day):
        return company.document(2, 1, date, [{"ARTIKAL_ID": item, "IZLAZ": quantity}], POSLOVNI_PARTNER_ID=18, ZAGLAVLJE_ID="@" + me)

    def partner_account_not_listed():
        company.insert("KONTO", ID=80, OZNAKA="2050", NAZIV="CUSTOMERS ABROAD")
        run.execute("UPDATE POSLOVNI_PARTNER SET KONTO_KUP = 80 WHERE ID = 19")
        company.entry(day, 80, debit=310, document=sale(19), against=60)

    def bought_for_a_customer():
        supply = company.order(7, day, 4, [{"ARTIKAL_ID": 40, "ULAZ": 1, "FAK_CENA_BEZ_P": 10}], ZAGLAVLJE_ID="@" + order(item=40, quantity=1))
        sale_of(supply, 40, 1)

    def returns_booked():  # ACIS writes a return as a negative quantity; one of each kind is booked in time, one later
        for date in (day, "2026-06-20"):
            back = company.document(4, 1, day, [{"ARTIKAL_ID": 33, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=2)
            company.entry(date, 10, credit=50, document=back, against=60)
            back = company.document(3, 4, day, [{"ARTIKAL_ID": 33, "ULAZ": 1, "FAK_CENA_BEZ_P": 160}], POSLOVNI_PARTNER_ID=4)
            company.entry(date, 20, debit=50, document=back, against=70)

    def advance_to_a_supplier():  # his order was made from a customer's order and is processed
        supply = company.order(7, day, 4, [{"ARTIKAL_ID": 40, "ULAZ": 1, "FAK_CENA_BEZ_P": 10}], OBRADJEN=1, ZAGLAVLJE_ID="@" + order(item=40))
        company.entry(day, 40, debit=500, document=supply)

    def paid_before_booked():  # not linked, and the invoice is booked on the day or later
        sold = sale(2)
        company.entry(day, 10, credit=40, document=sold)
        company.entry("2026-06-20", 10, debit=100, document=sold, against=60)

    def paid_first():  # the payment is older than the invoice that it closes
        bill = company.entry("2026-06-10", 10, debit=200, against=60, document=company.document(
            2, 1, "2026-06-10", [{"ARTIKAL_ID": 33, "IZLAZ": 1}], POSLOVNI_PARTNER_ID=18, ROK_PLACANJA=10))
        company.entry(day, 10, credit=50, closes=bill)

    def settled_without_partner():
        company.entry(day, 10, credit=66, closes=company.entry(day, 10, debit=66))

    def booked_later():
        company.entry(day, 10, credit=20, document=sale(20), closes=company.entry("2026-06-20", 10, debit=20, document=sale(20), against=60))

    def foreign_rest():
        bill = company.entry(day, 10, debit=117, document=sale(20), against=60, VALUTA_ID=2, DUGUJE_DRUGA_VALUTA=2, POTRAZUJE_DRUGA_VALUTA=0)
        company.entry(day, 10, credit=117, closes=bill, VALUTA_ID=2, DUGUJE_DRUGA_VALUTA=0, POTRAZUJE_DRUGA_VALUTA=1)

    def contact():
        company.insert("KONTAKT", ID=1, NAZIV="INVENTED PERSON")

    for name, action in {
        "ORDER_MARK_EMPTY": lambda: order(OBRADJEN=None),
        "ORDER_REVERSED": lambda: order(STORNO=1),
        "ORDER_WITH_FISCAL_NOTE": lambda: order(NAPOMENA="Fiskalni 123"),
        "ORDER_DELIVERED_NOT_CLOSED": lambda: sale(3, ZAGLAVLJE_ID="@" + order(quantity=1)),
        "ORDER_OTHER_GOODS_DELIVERED": lambda: sale(3, 36, ZAGLAVLJE_ID="@" + order()),
        "ORDER_SHARED_DELIVERY": shared,
        "ORDER_KIND_UNKNOWN": unknown_kind,
        "ORDER_LINE_BOTH_SIDES": both_sides,
        "ORDER_ITEM_BLOCKED": lambda: run.insert(None, "~DNEVNIK_PRIV", {
            "ZAGLAVLJE_ID": "@" + order(), "ARTIKAL_ID": 58, "IZLAZ": 1, "ISKLJUCI_SVE_TRIGERE": 1}),
        "ORDER_OF_A_CONTACT": lambda: (contact(), order(partner=0, KONTAKT_ID=1)),
        "ORDER_WITHOUT_CUSTOMER": lambda: order(partner=0),
        "ORDER_RESERVED": reserved,
        "ORDER_RETURNED": returned,
        "ORDER_FOLLOWED": lambda: order(item=38, ZAGLAVLJE_ID="@" + order(item=38)),
        "ORDER_OVER_A_SUPPLIER": bought_for_a_customer,
        "ORDER_PROCESSED_LATER": lambda: sale_of(order(item=39, OBRADJEN=1), 39, 2, "2026-06-20"),
        "ORDER_ADDRESS_UNKNOWN": lambda: order(partner=0, ADRESA_PP_ID=999),
        "ORDER_NOTE_DAMAGED": lambda: order(NAPOMENA="Monta?a"),
        "ORDER_LINE_WITHOUT_TAX": lambda: run.insert(None, "~DNEVNIK_PRIV", {
            "ZAGLAVLJE_ID": "@" + order(), "ARTIKAL_ID": 35, "ULAZ": 0, "IZLAZ": 1, "PROD_V_BEZRAB_BEZP": 100, "PROD_V_BEZRAB_SAP": 100,
            "TARIFA_ID": None, "ISKLJUCI_SVE_TRIGERE": 1}),
        "ORDER_WITHOUT_LINES": lambda: company.order(8, day, 3, []),
        "ORDER_FOREIGN_WITHOUT_RATE": lambda: order(VALUTA_ID=2, KURS=0),
        "ORDER_ADVANCE_NOT_BOOKED": lambda: order(AVANS_IZNOS=77),
        "ADVANCE_WITHOUT_ORDER": lambda: company.entry(day, 30, credit=60, document=sale(14)),
        "ADVANCE_OF_A_HELD_ORDER": lambda: company.entry(day, 30, credit=65, document=order(OBRADJEN=None)),
        "BALANCE_WITHOUT_PARTNER": lambda: company.entry(day, 10, debit=55),
        "BALANCE_OF_TWO_PARTNERS": lambda: company.entry(day, 11, debit=45, document=sale(12), against=60),
        "BALANCE_OVERPAID": lambda: company.entry(day, 10, credit=35, document=sale(15)),
        "BALANCE_FOREIGN": lambda: company.entry(day, 10, debit=1170, document=sale(16), against=60, VALUTA_ID=2,
                                                 DUGUJE_DRUGA_VALUTA=10, POTRAZUJE_DRUGA_VALUTA=0),
        "BALANCE_REVERSED": lambda: company.entry(day, 10, debit=25, document=sale(17), against=60, STORNO=1),
        "BALANCE_WITHOUT_DATE": lambda: (run.update(company.entry(day, 10, debit=15, document=sale(17), against=60), {"DATUM": None}),
                                         run.update(f"journal{company.entries}", {"DATUM": None})),
        "BALANCE_WITHOUT_ACCOUNT": lambda: run.update(company.entry(day, 10, debit=12, document=sale(17), against=60), {"KONTO_ID": None}),
        "BALANCE_ON_AN_ACCOUNT_NOT_LISTED": partner_account_not_listed,
        "SALE_WITHOUT_PARTNER": lambda: sale(0),
        "SALE_TO_A_CONTACT": lambda: sale(0, KONTAKT_ID=1),
        "RETURNS_BOOKED": returns_booked,
        "ADVANCE_TO_A_SUPPLIER": advance_to_a_supplier,
        "BALANCE_PAID_BEFORE_BOOKED": paid_before_booked,
        "BALANCE_PAID_FIRST": paid_first,
        "BALANCE_SETTLED_WITHOUT_PARTNER": settled_without_partner,
        "BALANCE_BOOKED_LATER": booked_later,
        "BALANCE_FOREIGN_REST": foreign_rest,
        "BALANCE_CHAIN": chain,
        "BALANCE_CIRCLE": circle,
        "BALANCE_CLOSES_MISSING": lambda: company.entry(day, 10, credit=5, document=sale(17), ID_REDA_ZA_ZATVARANJE=123456),
        "STOCK_NEGATIVE": lambda: raw_stock(42, IZLAZ=500, NAB_CENA_BEZ_P=10),
        "STOCK_EMPTY_WITH_VALUE": stock_empty_with_value,
        "STOCK_WITHOUT_COST": lambda: company.document(1, 4, day, [{"ARTIKAL_ID": 60, "ULAZ": 2}], POSLOVNI_PARTNER_ID=1),
        "STOCK_WITHOUT_PRICE": lambda: (company.insert("ARTIKAL", ID=70, SIFRA="00070", NAZIV="NO PRICE", JEDINICA_MERE_ID=1,
                                                       ARTIKAL_VRSTA_ID=1, ARTIKAL_GRUPA_ID=1, ARTIKAL_AKTIVAN=1, NE_KORISTI_SE=0),
                                        company.document(1, 2, day, [{"ARTIKAL_ID": 70, "ULAZ": 2, "FAK_CENA_BEZ_P": 10}],
                                                         POSLOVNI_PARTNER_ID=1)),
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


def build(bench, target, which="final", with_defects=False, copies=1, opening=False):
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
    company.promotion_kinds()
    company.promotions()
    if opening:
        company.opening()
    refused = defects(company, opening) if with_defects else []
    if opening:
        company.spread_orders()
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
    parser.add_argument("--opening", action="store_true")
    parser.add_argument("--copies", type=int, default=1)
    options = parser.parse_args()
    for reason in build(options.bench, options.target, options.set, options.defects, options.copies, options.opening):
        print("ACIS refused", reason)
