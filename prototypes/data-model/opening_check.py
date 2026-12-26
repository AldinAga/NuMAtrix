"""Compare an opening state with ACIS itself. Shares no conversion code with opening.py or migrate.py.

    python opening_check.py SOURCE.fdb STAGING TARGET [--port 5490] [--report FILE.json]

STAGING is first compared with ACIS by reconcile.py, because O1 and O2 use it. The day is read from TARGET.
Every row that must be there is worked out again from ACIS, and the whole rows are compared.
  LOAD   the new database is not what ACIS says for the day: an error of the program, must be 0
  ACIS   an ACIS table disagrees with ACIS's own documents: a finding about the old data
  HELD   rows that were held back, and what they carry
  REVIEW taken over, but a person has to decide
Exit code 0: nothing in LOAD and nothing held back as BLOCK, in the staging load either. 1: something is.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import reconcile
from common import HERE, Source, open_target
from reconcile import ACIS_LINES, CLASSES, clean, damaged

ZERO, FOUR = Decimal(0), Decimal("0.0001")
AS_IN_STAGING = ("currency", "unit", "tax_category", "tax_rate", "payment_method", "company", "site", "item_group", "item",
                 "item_barcode", "item_tax", "item_packaging", "attribute_def", "item_attribute", "partner_group", "partner",
                 "partner_address", "price_list", "site_price_list", "partner_price_list")
MUST_BE_EMPTY = ("document_series", "document_link", "import_document_flags")
SUMS = {"RECEIVABLE": 1, "ADVANCE_PAID": 1, "PAYABLE": -1, "ADVANCE_RECEIVED": -1}  # debit less credit, or the reverse
HEADER = """SELECT Z.ID, Z.VRSTA_DOKUMENTA_ID AS KIND, Z.OBJEKAT_ID AS SITE, Z.POSLOVNI_PARTNER_ID AS PARTNER, Z.ADRESA_PP_ID AS ADDRESS,
 A.PP_ID AS ADDRESS_OWNER, Z.KONTAKT_ID AS CONTACT, Z.DATUM_DOKUMENTA AS D, Z.DATUM_PROMETA AS SUPPLY, Z.DATUM_KNJIZENJA AS POSTED,
 Z.DATUM_ISPORUKE AS DELIVERY, Z.DATUM_DOK_PP AS OUTSIDE, Z.NACIN_PLACANJA_ID AS PAYMENT, N.ID AS PAYMENT_KNOWN, Z.VALUTA_ID AS VALUTA,
 Z.KURS AS RATE, Z.OBRADJEN AS DONE, Z.STORNO AS REVERSED, Z.ROK_PLACANJA AS TERMS, COALESCE(Z.AVANS_PROCENAT, 0) AS ADVANCE_PERCENT,
 COALESCE(Z.AVANS_IZNOS, 0) AS ADVANCE, Z.ZAGLAVLJE_ID AS PARENT, CASE WHEN Z.INT_OBJEKAT_ID > 0 AND Z.OBJEKAT_ID > 0 AND (O.OBJEKAT_ID_01_ZA_REZERVACIJE =
 Z.INT_OBJEKAT_ID OR C.OBJEKAT_ID_01_ZA_REZERVACIJE = Z.OBJEKAT_ID) THEN 1 ELSE 0 END AS SETS_ASIDE, V.TABELA_VRSTA_ID AS LINES_IN,
 V.TIP_DOKUMENTA AS TYPE
 FROM {0} Z LEFT JOIN VRSTA_DOKUMENTA V ON V.ID = Z.VRSTA_DOKUMENTA_ID LEFT JOIN PP_OBJEKAT A ON A.ID = Z.ADRESA_PP_ID
 LEFT JOIN NACIN_PLACANJA N ON N.ID = Z.NACIN_PLACANJA_ID LEFT JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID
 LEFT JOIN OBJEKAT C ON C.ID = Z.INT_OBJEKAT_ID"""
SALE = ("PROD_CENA_BEZ_P", "PROD_CENA_SA_P", "PROD_V_BEZRAB_BEZP", "OBRACUNATI_PDV_ZBIRNO", "PROD_V_BEZRAB_SAP", "TARIFA_ID", "IZLAZ", "ULAZ")
PURCHASE = ("FAK_CENA_BEZ_P", "FAK_CENA_SA_P", "NAB_VRED_BEZ_P", "PLACENI_PDV_ZBIRNO", "NAB_VRED_SA_P", "TARIFA_ULAZ_ID", "ULAZ", "IZLAZ")


class OpeningCheck:
    def __init__(self, source, staging, target, raw_crosswalk):
        self.source, self.staging, self.target, self.walk = source, staging, target, json.loads(raw_crosswalk)
        self.hash = hashlib.sha256(raw_crosswalk).hexdigest()
        self.base = self.walk["company"]["base_currency"]
        self.findings, self.figures, self.said = [], {}, Counter()
        runs = target.execute("SELECT opening_day FROM import_run").fetchall()
        self.day = runs[0][0] if len(runs) == 1 else None
        self.held = {(t, i): c for t, i, c in target.execute("SELECT source_table, source_id, code FROM import_quarantine")}
        self.traced = {(t, i): (w, n) for t, i, w, n in target.execute("SELECT * FROM import_map")}
        self.away = {(t, i) for t, i in staging.execute("SELECT source_table, source_id FROM import_quarantine")}
        self.want_trace, self.want_held = {}, {}

    def name(self, table):
        return self.source.name(table)

    def acis(self, sql):
        return self.source.rows(sql)

    @staticmethod
    def rows(connection, table, where="", values=()):
        from psycopg.rows import dict_row
        return connection.cursor(row_factory=dict_row).execute(f"SELECT * FROM {table} {where}", values).fetchall()

    def find(self, check, kind, what, detail):
        self.findings.append({"check": check, "class": kind, "what": what, "detail": str(detail)})

    def say(self, severity, code, table, number):
        """A message that the program had to leave."""
        self.said[severity, code, self.name(table), number] += 1

    def hold(self, severity, code, table, number):
        self.want_held[self.name(table), number] = code
        self.say(severity, code, table, number)

    def same(self, check, table, have, want, own="id"):
        """Whole rows, by key. `want` may leave out columns that only have to be empty."""
        have = {r[own] if isinstance(own, str) else tuple(r[c] for c in own): r for r in have}
        for number in sorted(set(have) | set(want), key=str):
            if number not in have or number not in want:
                self.find(check, "LOAD", f"{table} {number}", "missing" if number not in have else "not in ACIS for this day")
                continue
            for column, value in have[number].items():
                if value != want[number].get(column):
                    self.find(check, "LOAD", f"{table} {number}", f"{column} {value}, ACIS gives {want[number].get(column)}")

    # -- O1: the same master data, and nothing of the history ----------------------------------------
    def masters(self):
        run = self.target.execute("SELECT source_name, posting_set, crosswalk_sha256 FROM import_run").fetchall()
        if run != [("invented sample", self.source.set, self.hash)] or not self.day:
            self.find("O1", "LOAD", "import_run", "another source, crosswalk or no day")
        for table in AS_IN_STAGING:
            old, new = (Counter(map(repr, c.execute(f"SELECT * FROM {table}"))) for c in (self.staging, self.target))
            for row, count in ((old - new) + (new - old)).items():
                self.find("O1", "LOAD", table, f"{'missing' if old[row] > new[row] else 'added'}: {row[:150]} x{count}")
        for table in MUST_BE_EMPTY:
            if self.target.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]:
                self.find("O1", "LOAD", table, "must be empty at the start")
        for t, i, w, n in self.staging.execute("SELECT * FROM import_map"):
            if w in (*AS_IN_STAGING, "document_kind"):
                self.want_trace[t, i] = (w, n)
        kinds = {r["id"]: r for r in self.rows(self.staging, "document_kind")}
        for number, entry in self.walk["order_kinds"].items():
            if self.acis(f"SELECT ID FROM VRSTA_DOKUMENTA WHERE ID = {int(number)} AND TABELA_VRSTA_ID = 4"):
                kinds[int(number)] = {"id": int(number), "code": entry["code"], "name": entry["name"], "flow": "ORDER", "stock_effect": "NONE"}
                self.want_trace["VRSTA_DOKUMENTA", int(number)] = ("document_kind", int(number))
        used = {k for (k,) in self.target.execute("SELECT DISTINCT document_kind_id FROM document")}
        have = self.rows(self.target, "document_kind")
        self.opening_kind = {}
        for r in have:
            if r["code"] in ("OPENING_STOCK", "OPENING_RESERVATION"):
                self.opening_kind[r["code"]] = r["id"]
                kinds.setdefault(r["id"], {**r, "flow": "STOCKTAKE", "stock_effect": "QUANTITY" if r["code"] == "OPENING_STOCK" else "NONE",
                                           "name": {"OPENING_STOCK": "Stock on the starting day",
                                                    "OPENING_RESERVATION": "Goods set aside on the starting day"}[r["code"]]})
                if r["id"] not in used:
                    self.find("O1", "LOAD", f"document_kind {r['id']}", "is used by nothing")
        self.same("O1", "document_kind", have, kinds)

    # -- O2: prices of the day and later ones --------------------------------------------------------
    def prices(self):
        for table, own, wanted in (
                ("price_list_entry", ("price_list_id", "item_id", "tier", "valid_from"),
                 "SELECT * FROM price_list_entry e WHERE NOT EXISTS (SELECT 1 FROM price_list_entry n WHERE n.price_list_id = "
                 "e.price_list_id AND n.item_id = e.item_id AND n.tier = e.tier AND n.valid_from > e.valid_from AND n.valid_from <= %s)"),
                ("price_rule", "id", "SELECT * FROM price_rule WHERE NOT valid_to < %s"),
                ("price_rule_discount", ("price_rule_id", "step_no"), "SELECT d.* FROM price_rule_discount d WHERE price_rule_id IN "
                 "(SELECT id FROM price_rule WHERE NOT valid_to < %s)")):
            from psycopg.rows import dict_row
            want = self.staging.cursor(row_factory=dict_row).execute(wanted, (self.day,)).fetchall()
            self.same("O2", table, self.rows(self.target, table),
                      {r[own] if isinstance(own, str) else tuple(r[c] for c in own): r for r in want}, own)
        kept = {i for (i,) in self.target.execute("SELECT id FROM price_rule")}
        offers = {}  # an offer header is traced to its first line; when that line has ended, the trace goes with it
        for t, i, n in self.staging.execute("SELECT source_table, source_id, target_id FROM import_map WHERE target_table = 'price_rule'"):
            offers[t, i] = n
        self.want_trace.update({place: ("price_rule", n) for place, n in offers.items() if n in kept})
        for t, i, n in self.staging.execute("SELECT source_table, source_id, target_id FROM import_map WHERE target_table = 'price_list_entry'"):
            self.want_trace[t, i] = ("price_list_entry", n)

    # -- O3: stock and goods set aside, from the lines of ACIS ---------------------------------------
    def stock(self):
        header = self.name("ZAGLAVLJE")
        want, aside, held, later = (defaultdict(lambda: [ZERO, ZERO, 0]) for _ in range(4))
        twice = defaultdict(Decimal)  # goods set aside that ACIS counts as stock of the place for reservations as well
        for r in self.acis(ACIS_LINES.format(line=self.name("DNEVNIK"), header=header)):
            place, away = (r["SITE"], r["ITEM"]), (header, r["ZAGLAVLJE_ID"]) in self.away
            counted = not r["RESERVED_AT"] or r["COUNTER"] is None or r["COUNTER"] != r["RESERVED_AT"]
            if r["ASIDE"] is not None:
                if counted:
                    twice[place] += r["QUANTITY"]
                into, place, values = aside, (r["COUNTER"], r["ITEM"]), (r["ASIDE"], ZERO)
            elif counted:
                into, values = want, (r["QUANTITY"], (r["COST"] + r["CORRECTION"]))
            else:
                continue
            if away:
                into = held
            elif r["DOCUMENT_DAY"] >= self.day:
                if into is aside:
                    continue
                into = later
            into[place] = [into[place][0] + values[0], into[place][1] + values[1], into[place][2] + 1]
        self.movements(want)
        self.set_aside(aside)
        for place, (quantity, cost, _) in sorted(held.items(), key=str):
            if quantity or cost:
                self.find("O3", "HELD", f"site {place[0]}, item {place[1]}", f"held documents carry {quantity}, value {cost}")
        self.old_table(want, held, later, twice)
        self.transfers()

    def movements(self, want):
        price = {(s, i): (g, c) for s, i, g, c in self.staging.execute(
            "SELECT s.site_id, e.item_id, e.price_gross, e.currency_code FROM price_list_entry e JOIN site_price_list s USING (price_list_id) "
            "WHERE e.tier = 1 AND e.valid_from = (SELECT MAX(x.valid_from) FROM price_list_entry x WHERE x.price_list_id = e.price_list_id "
            "AND x.item_id = e.item_id AND x.tier = 1 AND x.valid_from <= %s)", (self.day,))}
        shops = {i for (i,) in self.staging.execute("SELECT id FROM site WHERE kind = 'RETAIL'")}
        packs = {}
        if self.acis("SELECT ID FROM PARAMETAR WHERE ID = 22 AND VREDNOST = 1"):
            packs = dict(self.staging.execute("SELECT item_id, pieces_per_unit FROM item_packaging").fetchall())
        self.lines, self.documents, moves, balance, documents = {}, {}, {}, {}, defaultdict(list)
        numbers = {(d, i): n for d, i, n in self.target.execute(
            "SELECT d.display_number, l.item_id, l.id FROM document_line l JOIN document d ON d.id = l.document_id "
            "WHERE d.display_number LIKE 'OPENING%'")}
        tolerance = {}
        services = {i for (i,) in self.staging.execute("SELECT id FROM item WHERE kind = 'SERVICE'")}
        for (site, item), (quantity, cost, count) in sorted(want.items()):
            if item in services:
                continue
            if not quantity:
                if abs(cost) > FOUR * count:
                    self.say("REVIEW", "OPENING_VALUE_WITHOUT_QUANTITY", "ARTIKAL", item)
                continue
            documents[site].append(item)
            cost = cost.quantize(FOUR, ROUND_HALF_UP)
            each = shown = ZERO
            if site in shops:
                each, currency = price.get((site, item), (ZERO, self.base))
                if each <= 0 or currency != self.base:
                    self.say("REVIEW", "OPENING_WITHOUT_PRICE", "ARTIKAL", item)
                    each = ZERO
                if item in packs and packs[item] != 1:
                    self.say("REVIEW", "OPENING_PRICE_PER_PIECE", "ARTIKAL", item)
                shown = (each * packs.get(item, 1) * quantity).quantize(FOUR)
            if quantity < 0:
                self.say("REVIEW", "OPENING_NEGATIVE_STOCK", "ARTIKAL", item)
            if cost == 0 or (quantity < 0) != (cost < 0):
                self.say("REVIEW", "OPENING_COST_UNUSABLE", "ARTIKAL", item)
            line = numbers.get((f"OPENING_STOCK-{site}", item))
            moves[site, item] = {"quantity": quantity, "cost_amount": cost, "retail_amount": shown, "document_line_id": line,
                                 "movement_date": self.day, "kind": "QUANTITY", "site_id": site, "item_id": item}
            balance[site, item] = {"site_id": site, "item_id": item, "quantity": quantity, "cost_amount": cost, "retail_amount": shown}
            tolerance[site, item] = Decimal("0.00005") * (count + 1)  # each movement of the staging database was rounded once
            self.lines[line] = {"item_id": item, "direction": "IN" if quantity > 0 else "OUT", "quantity": abs(quantity), "unit_cost": None,
                                "cost_amount": abs(cost), "retail_price_gross": each, "retail_amount": abs(shown), "line_no": len(documents[site])}
        have = {(r["site_id"], r["item_id"]): r for r in self.rows(self.target, "stock_movement")}
        for place, row in moves.items():  # accept the rounding, then compare everything exactly with the accepted value
            if place in have and abs(have[place]["cost_amount"] - row["cost_amount"]) <= tolerance[place]:
                row["cost_amount"] = balance[place]["cost_amount"] = have[place]["cost_amount"]
                self.lines[row["document_line_id"]]["cost_amount"] = abs(row["cost_amount"])
            line = self.lines[row["document_line_id"]]
            line["unit_cost"] = (line["cost_amount"] / line["quantity"] * (1 if (row["cost_amount"] < 0) == (row["quantity"] < 0) else -1)
                                 ).quantize(FOUR)
        self.opening_documents("OPENING_STOCK", documents)
        for site in documents:
            for row in (m for m in moves.values() if m["site_id"] == site):
                row["document_id"] = self.lines[row["document_line_id"]]["document_id"] = self.number.get(("OPENING_STOCK", site))
        for (site, item), row in have.items():
            row.pop("id")
        self.same("O3", "stock_movement", have.values(), moves, ("site_id", "item_id"))
        self.same("O3", "stock_balance", self.rows(self.target, "stock_balance"), balance, ("site_id", "item_id"))
        self.figures["stock"] = {
            "places": len(moves), "cost_by_site": {str(s): str(sum(m["cost_amount"] for m in moves.values() if m["site_id"] == s)) for s in documents},
            "retail_by_site": {str(s): {"new, at the price of the day": str(sum(m["retail_amount"] for m in moves.values() if m["site_id"] == s)),
                                        "sum of the old documents": str(q)} for s, q in self.staging.execute(
                "SELECT m.site_id, SUM(m.retail_amount) FROM stock_movement m JOIN site s ON s.id = m.site_id WHERE s.kind = 'RETAIL' "
                "AND m.movement_date < %s GROUP BY 1 ORDER BY 1", (self.day,))}}

    def flow(self, kind):
        return self.walk["document_kinds"].get(str(kind), {}).get("flow")

    def transfers(self):
        services = {i for (i,) in self.staging.execute("SELECT id FROM item WHERE kind = 'SERVICE'")}
        between = defaultdict(lambda: ZERO)
        kinds = {r["ID"]: r["K"] for r in self.acis(f"SELECT ID, VRSTA_DOKUMENTA_ID AS K FROM {self.name('ZAGLAVLJE')}")}
        for r in self.acis(ACIS_LINES.format(line=self.name("DNEVNIK"), header=self.name("ZAGLAVLJE"))):
            if (r["COUNTER"] and r["COUNTER"] != r["SITE"] and r["ASIDE"] is None and r["COUNTER"] != r["RESERVED_AT"] and r["DOCUMENT_DAY"]
                    and r["DOCUMENT_DAY"] < self.day and self.loaded("OBJEKAT", r["COUNTER"]) and self.flow(kinds[r["ZAGLAVLJE_ID"]]) == "INTERNAL" and r["ITEM"] not in services
                    and (self.name("ZAGLAVLJE"), r["ZAGLAVLJE_ID"]) not in self.away):
                between[frozenset((r["SITE"], r["COUNTER"])), r["ITEM"]] += r["QUANTITY"]
        for (_, item), quantity in between.items():
            if abs(quantity) >= Decimal("0.01"):
                self.say("REVIEW", "TRANSFER_NOT_IN_BALANCE", "ARTIKAL", item)

    def opening_documents(self, code, sites):
        self.number = getattr(self, "number", {})
        have = {r["display_number"]: r["id"] for r in self.rows(self.target, "document")}
        for site in sites:
            me = self.number[code, site] = have.get(f"{code}-{site}")
            self.documents[me] = {"id": me, "document_kind_id": self.opening_kind.get(code), "site_id": site, "status": "POSTED", "origin": "MIGRATED",
                                  "display_number": f"{code}-{site}", "document_date": self.day, "posting_date": self.day,
                                  "currency_code": self.base, "exchange_rate": 1}

    def set_aside(self, aside):
        want, sites = {}, defaultdict(int)
        numbers = {(s, i): n for s, i, n in self.target.execute(
            "SELECT d.site_id, l.item_id, l.id FROM document_line l JOIN document d ON d.id = l.document_id WHERE d.display_number LIKE 'OPENING_RES%'")}
        places = sorted(p for p, (quantity, *_) in aside.items() if quantity)
        self.opening_documents("OPENING_RESERVATION", {s: 0 for s, _ in places})
        for site, item in places:
            quantity, line, sites[site] = aside[site, item][0], numbers.get((site, item)), sites[site] + 1
            document = self.number["OPENING_RESERVATION", site]
            if quantity < 0:
                self.say("REVIEW", "OPENING_NEGATIVE_RESERVATION", "ARTIKAL", item)
            want[site, item] = {"site_id": site, "item_id": item, "quantity": quantity, "document_id": document, "document_line_id": line}
            self.lines[line] = {"document_id": document, "item_id": item, "direction": "NONE", "quantity": abs(quantity), "line_no": sites[site]}
        have = self.rows(self.target, "stock_reservation")
        for row in have:
            row.pop("id")
        self.same("O3", "stock_reservation", have, want, ("site_id", "item_id"))

    def old_table(self, want, held, later, twice):
        """The stock record of ACIS as an outside figure: the opening quantity, held and later documents together."""
        equal = 0
        rows = self.acis(f"SELECT OBJEKAT_ID AS S, ARTIKAL_ID AS I, MIN(KOLICINA) AS Q, COUNT(*) AS N FROM {self.name('TRENUTNO_STANJE')} GROUP BY 1, 2")
        skipped = {(r["S"], r["I"]) for r in self.acis(  # ACIS leaves these out, the new database does not
            f"SELECT Z.OBJEKAT_ID AS S, D.ARTIKAL_ID AS I FROM {self.name('DNEVNIK')} D JOIN {self.name('ZAGLAVLJE')} Z ON Z.ID = D.ZAGLAVLJE_ID "
            "JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID WHERE Z.INT_OBJEKAT_ID IS NULL AND O.OBJEKAT_ID_01_ZA_REZERVACIJE > 0")}
        for r in rows:
            place = r["S"], r["I"]
            documents = sum((into[place][0] for into in (want, held, later) if place in into), twice[place])
            if (r["Q"] or ZERO) == documents and r["N"] == 1:
                equal += 1
            else:
                self.find("O3", "ACIS", f"site {place[0]}, item {place[1]}", f"stock record {r['Q']} in {r['N']} rows, documents give {documents}"
                          + (", one has no counter site" if place in skipped else ""))
        self.figures["stock"]["set_aside_and_counted_twice_by_acis"] = {f"site {s}, item {i}": str(q) for (s, i), q in sorted(twice.items()) if q}
        self.figures["stock"]["equal_to_the_stock_record_of_acis"] = f"{equal} of {len(rows)}"

    # -- O4: orders ------------------------------------------------------------------------------
    def orders(self):
        header, orders_, stock_lines = self.name("ZAGLAVLJE"), self.name("DNEVNIK_PRIV"), self.name("DNEVNIK")
        self.headers = {r["ID"]: r for r in self.acis(HEADER.format(header))}
        texts = {r["ID"]: r for r in self.source.table("ZAGLAVLJE", "ID, PREFIKS, BROJ_DOKUMENTA, SUFIKS, BROJ_DOKUMENTA_PP, NAPOMENA")}
        for number, r in self.headers.items():
            parts = texts[number]
            shown = "".join(clean(str(parts[c])) or "" for c in ("PREFIKS", "BROJ_DOKUMENTA", "SUFIKS") if parts[c] is not None)
            r.update(DAMAGED=any(damaged(parts[c]) for c in ("PREFIKS", "SUFIKS", "BROJ_DOKUMENTA_PP", "NAPOMENA")),
                     SHOWN=shown or f"ACIS-{number}", NOTE=clean(parts["NAPOMENA"]), OUTSIDE_NUMBER=clean(parts["BROJ_DOKUMENTA_PP"]))
        made_from = f"""SELECT ID AS CHILD, ZAGLAVLJE_ID AS PARENT FROM {header} WHERE ZAGLAVLJE_ID > 0 AND ZAGLAVLJE_ID <> ID
            UNION SELECT ZAGLAVLJE_ID, KREIRAN_OD_ZAGLAVLJE_ID FROM {self.name('ZAGLAVLJE_VEZA')}
            WHERE KREIRAN_OD_ZAGLAVLJE_ID > 0 AND ZAGLAVLJE_ID > 0 AND ZAGLAVLJE_ID <> KREIRAN_OD_ZAGLAVLJE_ID"""
        self.parents = defaultdict(set)
        for r in self.acis(made_from):
            self.parents[r["CHILD"]].add(r["PARENT"])
        delivered, shared = self.delivered_by_order(stock_lines)
        columns = dict.fromkeys(("ID", "ZAGLAVLJE_ID", "ARTIKAL_ID", "ARTIKAL_POD_ID", "NAPOMENA", *SALE, *PURCHASE,
                                 *(f"{w}_RAB{n}" for n in range(1, 6) for w in ("PROC", "VRED"))))
        lines = defaultdict(list)
        for r in self.source.table("DNEVNIK_PRIV", ", ".join(columns)):
            lines[r["ZAGLAVLJE_ID"]].append(r)
        self.terms, self.done, self.discounts, self.taken = {}, {}, {}, set()
        sums, counted = Counter(), defaultdict(lambda: ZERO)
        for number, r in self.headers.items():
            if r["LINES_IN"] != 4:
                continue
            if r["DONE"] == 1 or r["D"] and r["D"] >= self.day:
                sums["processed" if r["DONE"] == 1 else "after the day"] += 1
                if r["DONE"] == 1 and r["D"] and r["D"] < self.day and "ORDER_PROCESSED_LATER" in self.marks[number]:
                    self.say("REVIEW", "ORDER_PROCESSED_LATER", "ZAGLAVLJE", number)
            elif reason := self.why_not(r, lines[number], shared, delivered[number]):
                self.hold(*reason, "ZAGLAVLJE", number)
                sums["held back"] += 1
            else:
                sums["taken over"] += 1
                self.order(r, lines[number], delivered[number])
            if r["TYPE"] in (7, 8) and r["DONE"] not in (None, 1) and "Fisk" not in (r["NOTE"] or ""):  # what ACIS calls ordered, whatever the date
                for line in lines[number]:
                    counted[r["SITE"], line["ARTIKAL_ID"], "ULAZ"] += line["ULAZ"] or 0
                    counted[r["SITE"], line["ARTIKAL_ID"], "IZLAZ"] += line["IZLAZ"] or 0
        self.figures["orders"] = dict(sums)
        self.ordered(counted)

    def delivered_by_order(self, stock_lines):
        """Go down from each order to the documents made from it, up to the next order. Sales deliver sales orders, purchases purchase orders."""
        made = defaultdict(set)
        for child, parents in self.parents.items():
            for parent in parents:
                made[parent].add(child)
        self.marks, belongs = defaultdict(set), defaultdict(set)
        for order, r in self.headers.items():
            entry = self.walk["order_kinds"].get(str(r["KIND"]))
            if r["LINES_IN"] != 4 or not entry:
                continue
            below, wait = set(), list(made[order])
            while wait:
                child = wait.pop()
                if child in below or child == order or child not in self.headers:
                    continue
                below.add(child)
                if self.headers[child]["LINES_IN"] != 4:
                    wait += made[child]
            for child in below:
                c = self.headers[child]
                if c["LINES_IN"] == 4:
                    self.marks[order].add("ORDER_FOLLOWED_BY_ORDER")
                    continue
                fits = self.flow(c["KIND"]) == entry["side"] and not c["SETS_ASIDE"]
                if not c["D"] or c["D"] >= self.day:
                    if fits:
                        self.marks[order].add("ORDER_PROCESSED_LATER")
                elif fits:
                    belongs[child].add(order)
                else:
                    self.marks[order].add("ORDER_HAS_OTHER_DOCUMENTS")
        delivered, shared = defaultdict(lambda: defaultdict(lambda: ZERO)), set()
        for r in self.acis(f"SELECT ZAGLAVLJE_ID AS Z, ARTIKAL_ID AS I, COALESCE(IZLAZ, 0) - COALESCE(ULAZ, 0) AS Q FROM {stock_lines}"):
            for order in belongs.get(r["Z"], ()):
                delivered[order][r["I"]] += r["Q"]
                back = r["Q"] < 0 if self.side(self.headers[order]) is SALE else r["Q"] > 0
                if back:
                    self.marks[order].add("ORDER_HAS_RETURN")
                if len(belongs[r["Z"]]) > 1:
                    shared.add(order)
        return delivered, shared

    def side(self, r):
        entry = self.walk["order_kinds"].get(str(r["KIND"]))
        return entry and (SALE if entry["side"] == "SALE" else PURCHASE)

    def loaded(self, table, number):
        return (self.name(table), number) in self.want_trace

    def why_not(self, r, lines, shared, delivered):
        side, currency = self.side(r), self.walk["valuta"].get(str(r["VALUTA"] or 0))
        partner_missing = r["PARTNER"] and not self.loaded("POSLOVNI_PARTNER", r["PARTNER"])
        for true, severity, code in (
                (r["DONE"] is None, "REVIEW", "ORDER_MARK_EMPTY"), (r["REVERSED"] == 1, "REVIEW", "ORDER_MARKED_REVERSED"),
                (not side, "BLOCK", "ORDER_KIND_NOT_IN_CROSSWALK"), (r["D"] is None, "BLOCK", "DOCUMENT_WITHOUT_DATE"),
                (not self.loaded("OBJEKAT", r["SITE"]), "BLOCK", "DOCUMENT_WITHOUT_SITE"), (partner_missing, "BLOCK", "PARTNER_NOT_LOADED"),
                (not currency, "BLOCK", "CURRENCY_NOT_IN_CROSSWALK"),
                (currency != self.base and (r["RATE"] or 0) <= 0, "BLOCK", "EXCHANGE_RATE_MISSING"), (not lines, "REVIEW", "ORDER_WITHOUT_LINES")):
            if true:
                return severity, code
        for line in lines:
            if not self.loaded("ARTIKAL", line["ARTIKAL_ID"]) or line["ARTIKAL_POD_ID"]:
                return "BLOCK", "ITEM_NOT_LOADED"
            if line[side[7]] or not (line[side[6]] or 0) > 0:
                return "BLOCK", "ORDER_QUANTITY_UNCLEAR"
            if line[side[5]] and not self.loaded("TARIFA", line[side[5]]):
                return "BLOCK", "LINE_TAX_UNKNOWN"
        if r["ID"] in shared:
            return "BLOCK", "ORDER_DELIVERY_SHARED"
        wanted = Counter()
        for line in lines:
            wanted[line["ARTIKAL_ID"]] += line[side[6]]
        sign = 1 if side is SALE else -1
        if all(sign * delivered.get(item, ZERO) >= quantity for item, quantity in wanted.items()):
            return "REVIEW", "ORDER_DELIVERED_NOT_CLOSED"
        return None

    def order(self, r, lines, delivered):
        me, side, currency = r["ID"], self.side(r), self.walk["valuta"][str(r["VALUTA"] or 0)]
        self.taken.add(me)
        self.want_trace[self.name("ZAGLAVLJE"), me] = ("document", me)
        partner, address = r["PARTNER"] or None, r["ADDRESS"] or None
        wrong_address = address and (not self.loaded("PP_OBJEKAT", address) or r["ADDRESS_OWNER"] != partner)
        wrong_payment = r["PAYMENT"] and not self.loaded("NACIN_PLACANJA", r["PAYMENT"])
        sign = 1 if side is SALE else -1
        used = Counter()
        for position, line in enumerate(lines, 1):
            number, item, quantity = line["ID"], line["ARTIKAL_ID"], line[side[6]]
            values = [line[c] or ZERO for c in side[:5]]
            if any(values[2:]) and not line[side[5]]:
                self.say("REVIEW", "LINE_TAX_EMPTY", "DNEVNIK_PRIV", number)
            done = max(min(sign * delivered.get(item, ZERO) - used[item], quantity), ZERO)
            used[item] += done
            if done:
                self.done[number] = {"document_line_id": number, "delivered_quantity": done}
            if abs(values[2] + values[3] - values[4]) > Decimal("0.05"):
                self.say("REVIEW", "NET_PLUS_VAT_IS_NOT_GROSS", "DNEVNIK_PRIV", number)
            if damaged(line["NAPOMENA"]) and clean(line["NAPOMENA"]):
                self.say("REVIEW", "TEXT_MAY_BE_DAMAGED", "DNEVNIK_PRIV", number)
            self.want_trace[self.name("DNEVNIK_PRIV"), number] = ("document_line", number)
            self.lines[number] = {
                "document_id": me, "line_no": position, "item_id": item, "direction": "NONE", "quantity": quantity, "list_price_net": values[0],
                "list_price_gross": values[1], "net_amount": values[2], "vat_amount": values[3], "gross_amount": values[4],
                "tax_category_id": line[side[5]] or None, "note": clean(line["NAPOMENA"])}
            for n in range(1, 6):
                percent, amount = line[f"PROC_RAB{n}"] or ZERO, line[f"VRED_RAB{n}"] or ZERO
                if percent or amount:
                    self.discounts[number, n] = {"document_line_id": number, "step_no": n, "percent": percent, "amount": amount}
        items = {line["ARTIKAL_ID"] for line in lines}
        for true, code in (
                (currency != self.base, "FOREIGN_CURRENCY"), (not partner and r["CONTACT"], "ORDER_CUSTOMER_IS_CONTACT"),
                (not partner and not r["CONTACT"], "ORDER_WITHOUT_PARTNER"), (wrong_address, "ADDRESS_OF_ANOTHER_PARTNER"),
                (wrong_payment, "PAYMENT_METHOD_UNKNOWN"), (r["DAMAGED"], "TEXT_MAY_BE_DAMAGED"),
                *((mark in self.marks[me], mark) for mark in ("ORDER_HAS_OTHER_DOCUMENTS", "ORDER_FOLLOWED_BY_ORDER", "ORDER_HAS_RETURN")),
                ("Fisk" in (r["NOTE"] or ""), "ORDER_NOT_COUNTED_BY_ACIS"),
                (any(used.values()), "ORDER_PARTLY_DELIVERED"),
                (any(sign * q != used[i] for i, q in delivered.items()) or any(used[i] and i not in delivered for i in items),
                 "ORDER_DELIVERY_DOES_NOT_FIT")):
            if true:
                self.say("REVIEW", code, "ZAGLAVLJE", me)
        self.terms[me] = {"document_id": me, "delivery_date": r["DELIVERY"], "advance_percent": r["ADVANCE_PERCENT"], "advance_amount": r["ADVANCE"]}
        self.documents[me] = {
            "id": me, "document_kind_id": r["KIND"], "site_id": r["SITE"], "partner_id": partner, "partner_address_id": None if wrong_address else address,
            "status": "POSTED", "origin": "MIGRATED", "display_number": r["SHOWN"], "document_date": r["D"], "supply_date": r["SUPPLY"],
            "posting_date": r["POSTED"], "external_number": r["OUTSIDE_NUMBER"], "external_date": r["OUTSIDE"],
            "payment_method_id": None if wrong_payment else r["PAYMENT"] or None, "currency_code": currency,
            "exchange_rate": r["RATE"] if currency != self.base else 1, "note": r["NOTE"]}

    def ordered(self, counted):
        """The ordered quantity that ACIS keeps in its stock record; internal orders (type 35) are counted by other rules."""
        equal = 0
        rows = self.acis(f"SELECT OBJEKAT_ID AS S, ARTIKAL_ID AS I, MIN(NARUCENO_ULAZ) AS U, MIN(NARUCENO_IZLAZ) AS O "
                         f"FROM {self.name('TRENUTNO_STANJE')} GROUP BY 1, 2")
        for r in rows:
            got = tuple(counted.pop((r["S"], r["I"], c), ZERO) for c in ("ULAZ", "IZLAZ"))
            if (r["U"] or ZERO, r["O"] or ZERO) == got:
                equal += 1
            else:
                self.find("O4", "ACIS", f"site {r['S']}, item {r['I']}", f"ordered {r['U']} in, {r['O']} out; open orders give {got[0]}, {got[1]}")
        self.figures["orders"]["equal_to_the_ordered_quantity_of_acis"] = f"{equal} of {len(rows)}"

    # -- O5: every document, line, discount and term that must be there, and no other -----------------
    def written(self):
        lines = self.rows(self.target, "document_line")
        zero = dict.fromkeys(("list_price_net", "list_price_gross", "net_amount", "vat_amount", "gross_amount", "unit_cost", "cost_amount",
                              "retail_price_gross", "retail_amount"), ZERO)
        self.same("O5", "document", self.rows(self.target, "document"), self.documents)
        self.same("O5", "document_line", lines, {n: {**zero, "id": n, **r} for n, r in self.lines.items()})
        self.same("O5", "document_line_discount", self.rows(self.target, "document_line_discount"), self.discounts, ("document_line_id", "step_no"))
        self.same("O5", "order_terms", self.rows(self.target, "order_terms"), self.terms, "document_id")
        self.same("O5", "order_opening", self.rows(self.target, "order_opening"), self.done, "document_line_id")

    # -- what the staging load held back: missing in the new database too, unless it is later or has ended ------
    def carried(self):
        days = {number: r["D"] for number, r in self.headers.items()}
        ends = {r["ID"]: r["K"] for r in self.acis(f"SELECT ID, KRAJ_AKCIJE AS K FROM {self.name('AKCIJA_IZLAZ_DNEVNIK')}")}
        for code, table, number in self.staging.execute("SELECT code, source_table, source_id FROM import_issue WHERE severity = 'BLOCK'").fetchall():
            later = table == self.name("ZAGLAVLJE") and days.get(number) and days[number] >= self.day
            end = ends.get(number) if table == self.name("AKCIJA_IZLAZ_DNEVNIK") else None
            if not later and not (end and end < self.day):
                self.said["BLOCK", code, table, number] += 1

    def not_booked(self, rows, later, kind_of):
        """Documents with an amount and no ledger row on their own side: goods out ask for a debit, goods in for a credit."""
        out, into, whole, waiting = defaultdict(lambda: ZERO), defaultdict(lambda: ZERO), defaultdict(lambda: ZERO), defaultdict(list)
        for r in self.acis(f"SELECT ZAGLAVLJE_ID AS Z, COALESCE(IZLAZ, 0) - COALESCE(ULAZ, 0) AS Q, ABS(COALESCE(FAK_V_BEZRAB_SAP, 0)) AS F, "
                           f"ABS(COALESCE(PROD_V_BEZRAB_SAP, 0)) AS P FROM {self.name('DNEVNIK')}"):
            entry = self.walk["document_kinds"].get(str((self.headers.get(r["Z"]) or {}).get("KIND")), {})
            amount = r["F" if entry.get("amounts") == "FAK" else "P"]
            whole[r["Z"]] += amount
            if r["Q"]:  # a line without quantity is on neither side
                (out if r["Q"] > 0 else into)[r["Z"]] += amount

        def has(ledger, number):
            debit = {r["A"] > 0 for r in ledger.values() if r["Z"] == number and r["A"] and kind_of[r["K"]] in ("RECEIVABLE", "PAYABLE")}
            return out[number] >= into[number] and True in debit or out[number] <= into[number] and False in debit
        for number, r in self.headers.items():
            entry = self.walk["document_kinds"].get(str(r["KIND"]), {})
            if (entry.get("flow") in ("SALE", "PURCHASE") and r["D"] and r["D"] < self.day and whole[number]
                    and (self.name("ZAGLAVLJE"), number) not in self.away
                    and not has(rows, number)):
                if not r["PARTNER"]:
                    waiting["DOCUMENTS_WITHOUT_PARTNER", r["KIND"]].append(number)
                elif has(later, number):
                    self.say("REVIEW", "DOCUMENT_BOOKED_LATER", "ZAGLAVLJE", number)
                else:
                    waiting["DOCUMENTS_NOT_BOOKED", r["KIND"]].append(number)
        for (code, kind), found in waiting.items():
            self.say("REVIEW", code, "VRSTA_DOKUMENTA", kind)
            want = [Decimal(len(found)), sum(whole[n] for n in found), Decimal(sum(1 for n in found if self.headers[n]["CONTACT"]))]
            for (detail,) in self.target.execute("SELECT detail FROM import_issue WHERE code = %s AND source_id = %s", (code, kind)):
                if [Decimal(n) for n in re.findall(r"[\d.]+", detail)] != want:  # people use these figures
                    self.find("O6", "LOAD", f"{code} {kind}", f"says {detail}, ACIS gives {' '.join(map(str, want))}")

    # -- O6: unpaid amounts and advances, from the ledger ----------------------------------------------
    def balances(self):
        ledger, journal = self.name("FIN_NALOG_DNEVNIK"), self.name("FIN_NALOG")
        prefixes = sorted(self.walk["balance_accounts"].items(), key=lambda p: -len(p[0]))
        kind_of, codes = {}, self.source.table("KONTO", "ID, OZNAKA")
        for r in codes:
            kind_of[r["ID"]] = next((k for p, k in prefixes if (clean(r["OZNAKA"]) or "").startswith(p)), None)
        single = {r["K"]: r["P"] for r in self.acis(
            "SELECT K, MIN(P) AS P FROM (SELECT KONTO_KUP AS K, ID AS P FROM POSLOVNI_PARTNER UNION SELECT KONTO_DOB, ID FROM POSLOVNI_PARTNER) "
            "GROUP BY K HAVING COUNT(*) = 1")}
        everything = {r["ID"]: r for r in self.acis(
            f"SELECT L.ID, L.KONTO_ID AS K, COALESCE(L.DATUM, J.DATUM) AS D, COALESCE(L.DUGUJE, 0) - COALESCE(L.POTRAZUJE, 0) AS A, "
            f"COALESCE(L.DUGUJE_DRUGA_VALUTA, 0) - COALESCE(L.POTRAZUJE_DRUGA_VALUTA, 0) AS F, COALESCE(L.VALUTA_ID, 0) AS V, "
            f"COALESCE(L.ZAGLAVLJE_ID, 0) AS Z, COALESCE(L.ID_REDA_ZA_ZATVARANJE, 0) AS C, L.STORNO AS S "
            f"FROM {ledger} L LEFT JOIN {journal} J ON J.ID = L.FIN_NALOG_ID")}
        rows = {number: r for number, r in everything.items() if kind_of.get(r["K"])}
        others = defaultdict(lambda: ZERO)
        for number, r in everything.items():
            if number not in rows and (r["D"] is None or r["D"] < self.day):
                if r["K"] not in kind_of:
                    self.hold("BLOCK", "BALANCE_WITHOUT_ACCOUNT", "FIN_NALOG_DNEVNIK", number)
                others[r["K"]] += r["A"]
        of_partners = {r["K"] for r in self.acis("SELECT KONTO_KUP AS K FROM POSLOVNI_PARTNER UNION SELECT KONTO_DOB FROM POSLOVNI_PARTNER")}
        for account, amount in others.items():
            if account in kind_of and (amount or account in of_partners):
                self.say(*(("BLOCK", "PARTNER_ACCOUNT_NOT_LISTED") if account in of_partners else ("INFO", "ACCOUNT_NOT_TAKEN_OVER")), "KONTO", account)
        words = {r["ID"]: clean(r["OPIS"]) for r in self.source.table("FIN_NALOG_DNEVNIK", "ID, OPIS")}
        for number, r in list(rows.items()):
            if r["D"] is None:
                self.hold("BLOCK", "BALANCE_WITHOUT_DATE", "FIN_NALOG_DNEVNIK", number)
            if r["D"] is None or r["D"] >= self.day:
                del rows[number]
        start, unknown = self.starts(rows)
        for number in unknown:
            closed = everything.get(rows[number]["C"])
            self.say("REVIEW", "BALANCE_CLOSES_LATER_ROW" if closed and closed["D"] and closed["D"] >= self.day else "BALANCE_CLOSES_UNKNOWN_ROW",
                     "FIN_NALOG_DNEVNIK", number)
        ledger_sum, held_sum, groups = defaultdict(lambda: ZERO), defaultdict(lambda: ZERO), defaultdict(list)
        nobody = defaultdict(list)
        for number, r in rows.items():
            kind = kind_of[r["K"]]
            own = (self.headers.get(r["Z"]) or {}).get("PARTNER") or None
            by_account, by_start = single.get(r["K"]), (self.headers.get(rows[start[number]]["Z"]) or {}).get("PARTNER") or None
            who = own or by_account or by_start
            place = rows[start[number]]["Z"] or -start[number]
            if own and by_account and own != by_account:
                self.hold("BLOCK", "BALANCE_PARTNER_UNCLEAR", "FIN_NALOG_DNEVNIK", number)
                held_sum[kind] += SUMS[kind] * r["A"]
                continue
            if not who or not self.loaded("POSLOVNI_PARTNER", who):
                nobody[kind, place].append(r)
                continue
            if r["S"] == 1:
                self.say("REVIEW", "BALANCE_ROW_REVERSED", "FIN_NALOG_DNEVNIK", number)
            ledger_sum[kind, who] += SUMS[kind] * r["A"]
            groups[kind, who, place].append(r)
        for (kind, _), members in nobody.items():
            if amount := sum(r["A"] for r in members):
                held_sum[kind] += SUMS[kind] * amount
                for r in members:
                    self.hold("BLOCK", "BALANCE_WITHOUT_PARTNER", "FIN_NALOG_DNEVNIK", r["ID"])
            elif sum(r["F"] for r in members):
                self.say("REVIEW", "BALANCE_FOREIGN_REST", "FIN_NALOG_DNEVNIK", min(r["ID"] for r in members))
        self.items(groups, words, rows, start)
        if all(amount == 0 for amount in ledger_sum.values()):  # also when the ledger is empty
            self.say("BLOCK", "LEDGER_HAS_NOTHING_OPEN", "FIN_NALOG_DNEVNIK", None)
        self.not_booked(rows, {r["ID"]: r for r in everything.values() if kind_of.get(r["K"]) and r["D"] and r["D"] >= self.day}, kind_of)
        new = {(k, p): a for k, p, a in self.target.execute("SELECT kind, partner_id, SUM(amount) FROM open_item GROUP BY 1, 2")}
        for place in sorted({p for p, a in ledger_sum.items() if a} | set(new)):
            if new.get(place, ZERO) != ledger_sum[place]:
                self.find("O6", "LOAD", f"{place[0]} of partner {place[1]}", f"{new.get(place, ZERO)}, the ledger gives {ledger_sum[place]}")
        total = defaultdict(lambda: ZERO)
        for (kind, _), amount in ledger_sum.items():
            total[kind] += amount
        whole = defaultdict(lambda: ZERO)
        for r in rows.values():
            whole[kind_of[r["K"]]] += SUMS[kind_of[r["K"]]] * r["A"]
        self.figures["balances"] = {k: {"taken over": str(total[k]), "held back": str(held_sum[k]), "ledger": str(whole[k])} for k in sorted(whole)}
        for kind, amount in held_sum.items():
            if amount:
                self.find("O6", "HELD", kind, f"held rows carry {amount}")

    def starts(self, rows):
        """The row that each row leads to over the closing links. A circle is known by the lowest number in it."""
        start, unknown = {}, set()
        for number in rows:
            seen, at = [], number
            while at not in seen:
                seen.append(at)
                following = rows[at]["C"]
                if following and following not in rows:
                    unknown.add(at)
                if following in rows:
                    at = following
            circle = seen[seen.index(at):]
            start[number] = min(circle)
            if len(circle) > 1:
                self.say("REVIEW", "BALANCE_LINKS_IN_A_CIRCLE", "FIN_NALOG_DNEVNIK", number)
        return start, unknown

    def items(self, groups, words, rows, start):
        want, booked = {}, defaultdict(lambda: ZERO)
        for (kind, partner, _), members in groups.items():
            amount = SUMS[kind] * sum(r["A"] for r in members)
            me = min(r["ID"] for r in members)
            if amount == 0:
                if sum(r["F"] for r in members):
                    self.say("REVIEW", "BALANCE_FOREIGN_REST", "FIN_NALOG_DNEVNIK", me)
                continue
            begins = [rows[start[r["ID"]]] for r in members]  # what was closed; if payment and invoice are not linked, the invoice
            begins = [r for r in begins if SUMS[kind] * r["A"] > 0] or begins
            first = sorted(begins, key=lambda r: (r["D"], r["ID"]))[0]
            document = self.headers.get(first["Z"])
            due = order = foreign = foreign_amount = None
            if document and document["D"] and 1 <= (document["TERMS"] or 0) <= 3659:
                due = document["D"] + dt.timedelta(document["TERMS"])
            if kind in ("ADVANCE_RECEIVED", "ADVANCE_PAID"):
                near = {r["Z"] for r in members if r["Z"]}
                near = {o for z in near for o in (z, *self.parents.get(z, ()))} & self.taken
                near = {o for o in near if (self.side(self.headers[o]) is SALE) == (kind == "ADVANCE_RECEIVED")}
                if len(near) == 1:
                    (order,) = near
                    booked[order] += amount
                else:
                    self.say("REVIEW", "ADVANCE_WITHOUT_ORDER", "FIN_NALOG_DNEVNIK", me)
            if amount < 0:
                self.say("REVIEW", "BALANCE_ON_OTHER_SIDE", "FIN_NALOG_DNEVNIK", me)
            money = {self.walk["valuta"].get(str(r["V"])) for r in members}
            if money != {self.base}:
                self.say("REVIEW", "BALANCE_IN_FOREIGN_CURRENCY", "FIN_NALOG_DNEVNIK", me)
                if len(money) == 1 and None not in money:
                    foreign, foreign_amount = next(iter(money)), SUMS[kind] * sum(r["F"] for r in members)
            for r in members:
                self.want_trace[self.name("FIN_NALOG_DNEVNIK"), r["ID"]] = ("open_item", me)
            want[me] = {"id": me, "partner_id": partner, "kind": kind, "order_document_id": order, "item_date": first["D"], "due_date": due,
                        "reference": document["SHOWN"] if document else words[first["ID"]] or f"ACIS-{me}", "amount": amount,
                        "foreign_currency": foreign, "foreign_amount": foreign_amount}
        self.same("O6", "open_item", self.rows(self.target, "open_item"), want)
        for number, terms in self.terms.items():
            if terms["advance_amount"] not in (ZERO, booked[number]):
                self.say("REVIEW", "ADVANCE_DIFFERS_FROM_ORDER", "ZAGLAVLJE", number)

    # -- O7: the trace, what was held back, and the messages -----------------------------------------
    def messages(self):
        for what, have, want in (("import_map", self.traced, self.want_trace), ("import_quarantine", self.held, self.want_held)):
            for place in sorted({*have, *want}, key=str):
                if have.get(place) != want.get(place):
                    self.find("O7", "LOAD", f"{what} {place[0]} {place[1]}", f"{have.get(place)}, expected {want.get(place)}")
        there = Counter()
        for severity, code, table, number, detail in self.target.execute(
                "SELECT severity, code, source_table, source_id, detail FROM import_issue ORDER BY code, source_id"):
            there[severity, code, table, number] += 1
            self.find("O7", "HELD" if (table, number) in self.held or severity == "BLOCK" else "REVIEW", f"{table} {number}", f"{code} {detail}")
        for message in sorted((there - self.said) + (self.said - there), key=str):
            self.find("O7", "LOAD", f"{message[2]} {message[3]}", f"{message[1]} is {'not true' if there[message] > self.said[message] else 'not said'}")
        self.figures["messages"] = dict(sorted(Counter(f"{s} {c}" for s, c, *_ in there.elements()).items()))

    def run(self):
        self.masters()
        if self.day:
            self.prices()
            self.stock()
            self.orders()
            self.written()
            self.carried()
            self.balances()
            self.messages()
        count = Counter(f["class"] for f in self.findings)
        blocked = self.target.execute("SELECT COUNT(*) FROM import_issue WHERE severity = 'BLOCK'").fetchone()[0]
        return {"day": str(self.day), "posting_set": self.source.set, "correct": not count["LOAD"], "nothing_blocked": not blocked,
                "count": {c: count[c] for c in CLASSES}, "figures": self.figures,
                "findings": sorted(self.findings, key=lambda f: (CLASSES.index(f["class"]), f["check"], f["what"]))}


def check(source_path, staging_name, target_name, port, crosswalk_path):
    wrong = reconcile.reconcile(source_path, staging_name, port, crosswalk_path)["count"]["LOAD"]
    source = Source(source_path)
    try:
        with open_target(port, staging_name) as staging, open_target(port, target_name) as target:
            work = OpeningCheck(source, staging, target, crosswalk_path.read_bytes())
            if wrong:
                work.find("O1", "LOAD", "staging database", f"is not a correct load of this source: {wrong} differences, see reconcile.py")
            return work.run()
    finally:
        source.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source")
    parser.add_argument("staging")
    parser.add_argument("target")
    parser.add_argument("--port", type=int, default=5490)
    parser.add_argument("--crosswalk", type=Path, default=HERE / "mapping" / "crosswalk.sample.json")
    parser.add_argument("--report", type=Path)
    options = parser.parse_args()
    result = check(options.source, options.staging, options.target, options.port, options.crosswalk)
    if options.report:
        options.report.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "findings"}, indent=1, ensure_ascii=False))
    for finding in result["findings"][:60]:
        print(f"{finding['class']:6} {finding['check']} {finding['what']}: {finding['detail']}")
    raise SystemExit(0 if result["correct"] and result["nothing_blocked"] else 1)
