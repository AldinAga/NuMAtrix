"""Compare a loaded model with the ACIS sample it came from. Shares no conversion code with migrate.py.

    python reconcile.py SOURCE.fdb DATABASE [--port 5490] [--report FILE.json]

Every difference is put in one of these classes:
  LOAD   the new database is not what the ACIS rows say: an error of the migration, must be 0
  ACIS   an ACIS table disagrees with ACIS's own documents: a finding about the old data
  HELD   rows that were held back; their effect is measured, so the rest can still be checked
  REVIEW loaded, but a person has to decide
Exit code 0: nothing in LOAD and nothing held back as BLOCK. 1: something is.
"""
import argparse
import hashlib
import json
from collections import Counter, defaultdict
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path

from common import HERE, MASTER_TABLES, SET_TABLES, Source, mapping, open_target

ZERO = Decimal(0)
CLASSES = ("LOAD", "ACIS", "HELD", "REVIEW")
# One row per ACIS line, with ACIS's own arithmetic done by Firebird itself. ASIDE is filled when the line
# reserves: its site is the one that the other site names for reservations. ACIS then divides by the
# pieces of the other site. An empty quantity makes a product empty, so ACIS leaves it out of its cost sum.
PIECES = """(SELECT A.ARTIKAL_ID, CAST(A.U_JEDINICI_MERE AS INTEGER) AS N FROM ARTIKAL_PAKOVANJA A
              WHERE EXISTS (SELECT 1 FROM PARAMETAR WHERE ID = 22 AND VREDNOST = 1)
                AND CAST(A.U_JEDINICI_MERE AS INTEGER) > 1
                AND A.ID = (SELECT MIN(B.ID) FROM ARTIKAL_PAKOVANJA B WHERE B.ARTIKAL_ID = A.ARTIKAL_ID))"""
ACIS_LINES = f"""
SELECT D.ID, D.ZAGLAVLJE_ID, Z.DATUM_DOKUMENTA AS DOCUMENT_DAY, Z.OBJEKAT_ID AS SITE, D.ARTIKAL_ID AS ITEM, Z.INT_OBJEKAT_ID AS COUNTER,
       O.OBJEKAT_ID_01_ZA_REZERVACIJE AS RESERVED_AT,
       COALESCE(D.ULAZ, 0) - COALESCE(D.IZLAZ, 0) / COALESCE(P.N, 1) AS QUANTITY,
       CASE WHEN C.OBJEKAT_ID_01_ZA_REZERVACIJE = Z.OBJEKAT_ID
            THEN COALESCE(D.ULAZ, 0) - COALESCE(D.IZLAZ, 0) / COALESCE(CP.N, 1) END AS ASIDE,
       COALESCE(D.ULAZ, 0) AS QUANTITY_IN, COALESCE(D.IZLAZ, 0) / COALESCE(P.N, 1) AS QUANTITY_OUT,
       (COALESCE(D.ULAZ, 0) - COALESCE(D.IZLAZ, 0)) * COALESCE(D.NAB_CENA_BEZ_P, 0) AS COST,
       COALESCE((D.ULAZ - D.IZLAZ) * D.NAB_CENA_BEZ_P, 0) AS ACIS_COST,
       COALESCE(D.ULAZ, 0) * COALESCE(D.NAB_CENA_BEZ_P, 0) AS COST_IN,
       CASE WHEN C.OBJEKAT_ID_01_ZA_REZERVACIJE = Z.OBJEKAT_ID THEN CP.N ELSE P.N END AS PIECES,
       CASE WHEN Z.VRSTA_DOKUMENTA_ID = 875 AND D.ULAZ = 0 AND D.IZLAZ = 0
            THEN COALESCE(D.NAB_VRED_BEZ_P, 0) ELSE 0 END AS CORRECTION
  FROM {{line}} D JOIN {{header}} Z ON Z.ID = D.ZAGLAVLJE_ID LEFT JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID
  LEFT JOIN OBJEKAT C ON C.ID = Z.INT_OBJEKAT_ID
  LEFT JOIN {PIECES} P ON P.ARTIKAL_ID = D.ARTIKAL_ID AND O.VRSTA_OBJEKTA_ID = 1
  LEFT JOIN {PIECES} CP ON CP.ARTIKAL_ID = D.ARTIKAL_ID AND C.VRSTA_OBJEKTA_ID = 1"""
SIDES = {"FAK": ("D.FAK_CENA_BEZ_P", "D.FAK_CENA_SA_P", "D.FAK_V_BEZRAB_BEZP", "D.PLACENI_PDV_ZBIRNO", "D.FAK_V_BEZRAB_SAP"),
         "COST": ("D.NAB_CENA_BEZ_P", "D.NAB_CENA_SA_P", "D.NAB_VRED_BEZ_P", "D.PLACENI_PDV_ZBIRNO", "D.NAB_VRED_SA_P"),
         "PROD": ("D.PROD_CENA_BEZ_P", "D.PROD_CENA_SA_P", "D.PROD_V_BEZRAB_BEZP", "D.OBRACUNATI_PDV_ZBIRNO", "D.PROD_V_BEZRAB_SAP"),
         "PROD_CHANGE": ("D.PROD_CENA_BEZ_P", "D.PROD_CENA_SA_P", "D.PROD_VRED_BEZ_P - D.PROD_V_BEZRAB_BEZP",
                         "D.OBRACUNATI_PDV_ZBIRNO", "D.PROD_VRED_SA_P - D.PROD_V_BEZRAB_SAP")}
# A reference may be lost only if the loader said so, with the code that belongs to that column.
LOST = {"PP_GRUPA_ID": "PARTNER_GROUP_UNKNOWN", "INT_OBJEKAT_ID": "COUNTER_SITE_UNUSABLE", "ADRESA_PP_ID": "ADDRESS_OF_ANOTHER_PARTNER",
        "NACIN_PLACANJA_ID": "PAYMENT_METHOD_UNKNOWN", "ARTIKAL_GRUPA_NAD_ID": "GROUP_PARENT_BROKEN"}
NATIVE = ("series_id", "series_number", "origin_node", "origin_number", "reverses_document_id")  # empty after migration
AMOUNT_NAMES = ("list_price_net", "list_price_gross", "net_amount", "vat_amount", "gross_amount")


def filled(sql):
    """An empty amount counts as 0, also inside a difference of two columns."""
    return " - ".join(f"COALESCE({part}, 0)" for part in sql.split(" - "))


def two(value):
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def clean(value):
    return value.replace("\0", "").strip() or None if isinstance(value, str) else value


def damaged(value):
    """A question mark that touches a letter, or a sign that stands for an unknown byte."""
    if not value:
        return False
    beside = any(c == "?" and any(n.isalnum() or n == "_" for n in (value[i - 1:i], value[i + 1:i + 2])) for i, c in enumerate(value))
    return beside or "\ufffd" in value or "\0" in value


class Reconciliation:
    def __init__(self, source, target, raw_crosswalk):
        self.source, self.target, self.crosswalk = source, target, json.loads(raw_crosswalk)
        self.crosswalk_hash = hashlib.sha256(raw_crosswalk).hexdigest()
        self.findings = []
        self.figures = {}
        self.mapped, self.held = defaultdict(dict), defaultdict(dict)
        for table, number, where, target_id in self.new("SELECT * FROM import_map"):
            self.mapped[table][number] = (where, target_id)
        for table, number, code in self.new("SELECT * FROM import_quarantine"):
            self.held[table][number] = code
        self.expected, self.checked = Counter(), set()  # messages that the loader had to leave
        self.notes = {(table, number, code) for table, number, code in
                      self.new("SELECT source_table, source_id, code FROM import_issue")}

    def new(self, sql, values=()):
        return self.target.execute(sql, values).fetchall()

    def new_rows(self, table):
        cursor = self.target.execute(f"SELECT * FROM {table}")
        names = [d.name for d in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]

    def acis(self, sql):
        return self.source.rows(sql.format(header=self.source.name("ZAGLAVLJE"), line=self.source.name("DNEVNIK"),
                                           stock=self.source.name("TRENUTNO_STANJE"),
                                           prices=self.source.name("CENOVNIK"),
                                           price_lines=self.source.name("CENOVNIK_DNEVNIK"),
                                           offers=self.source.name("AKCIJA_IZLAZ"),
                                           offer_lines=self.source.name("AKCIJA_IZLAZ_DNEVNIK")))

    def find(self, check, kind, what, detail):
        self.findings.append({"check": check, "class": kind, "what": what, "detail": detail})

    # -- R1: nothing lost, nothing invented ------------------------------------------------------
    def rows(self):
        total = {}
        for table in (*MASTER_TABLES, *SET_TABLES):
            name = self.source.name(table)
            there = {r["ID"] for r in self.source.rows(f"SELECT ID FROM {name}")}
            loaded, held = set(self.mapped[name]), set(self.held[name])
            total[name] = {"source": len(there), "loaded": len(loaded), "held": len(held)}
            for label, ids in (("source row is neither loaded nor held", there - loaded - held),
                               ("row is both loaded and held", loaded & held),
                               ("row does not exist in the source", (loaded | held) - there)):
                for number in sorted(ids):
                    self.find("R1", "LOAD", f"{name} {number}", label)
            for number in sorted(held):
                self.find("R1", "HELD", f"{name} {number}", self.held[name][number])
        for table in ("unit", "tax_category", "payment_method", "site", "item_group", "item", "partner_group", "partner",
                      "partner_address", "document_kind", "document", "document_line"):
            want = {i for rows in self.mapped.values() for where, i in rows.values() if where == table}
            have = {i for (i,) in self.new(f"SELECT id FROM {table}")}
            for number in sorted(want ^ have):
                self.find("R1", "LOAD", f"{table} {number}", "missing in the target" if number in want
                          else "in the target without a source row")
        header, line = self.source.name("ZAGLAVLJE"), self.source.name("DNEVNIK")
        parent = {r["ID"]: r["Z"] for r in self.acis("SELECT ID, ZAGLAVLJE_ID AS Z FROM {line}")}
        for name, rows in self.held.items():
            for number, code in rows.items():
                whole = name == line and self.held[header].get(parent.get(number)) == code  # said once, for the document
                if not whole and (name, number, code) not in self.notes:
                    self.find("R1", "LOAD", f"{name} {number}", f"held back as {code} without a message")
        self.outside()
        self.figures["rows"] = total

    def outside(self):
        """Rows held back without blocking anything: is the stated reason true?"""
        header, barcode = self.source.name("ZAGLAVLJE"), "ARTIKAL_BARKOD"
        lines = self.with_lines = {r["Z"] for r in self.acis("SELECT DISTINCT ZAGLAVLJE_ID AS Z FROM {line}")}
        other = {r["ID"] for r in self.acis("SELECT Z.ID FROM {header} Z JOIN VRSTA_DOKUMENTA V ON V.ID = Z.VRSTA_DOKUMENTA_ID "
                                            "WHERE V.TABELA_VRSTA_ID IS DISTINCT FROM 3")}
        quiet = {(t, i) for t, i in self.new("SELECT source_table, source_id FROM import_issue WHERE severity = 'INFO'")}
        retired = {r["ID"] for r in self.source.table(barcode, "ID, BARKOD, NE_KORISTI_SE")
                   if r["NE_KORISTI_SE"] == 1 or clean(r["BARKOD"]) is None}
        lists = self.source.name("CENOVNIK")
        unused = {r["ID"] for r in self.acis("SELECT ID FROM {prices} WHERE NE_KORISTITI_SE_U_DOKUMENTU IS DISTINCT FROM 0")}
        quiet |= {(lists, n) for n, code in self.held[lists].items() if code == "PRICE_LIST_NOT_FOR_USE"}
        packed = {r["ID"] for r in self.source.table("ARTIKAL_PAKOVANJA", "ID, U_JEDINICI_MERE") if (r["U_JEDINICI_MERE"] or 0) <= 0}
        for name, fine in ((header, other - lines), (barcode, retired), (lists, unused), ("ARTIKAL_PAKOVANJA", packed)):
            for number in sorted(n for n in self.held[name] if (name, n) in quiet and n not in fine):
                self.find("R1", "LOAD", f"{name} {number}", f"{self.held[name][number]} is not true")
        for number in sorted(other & set(self.mapped[header])):
            self.find("R1", "LOAD", f"{header} {number}", "its lines are in another table, but it was loaded")

    # -- R2 and R3: stock quantity, reservations, value ------------------------------------------
    def stock(self):
        """rule: what ACIS counts at a place. want: what the new balance has to hold."""
        out = self.held[self.source.name("ZAGLAVLJE")]
        rule, want, held = (defaultdict(lambda: defaultdict(Decimal)) for _ in range(3))
        skipped, aside, aside_held, set_aside = (defaultdict(Decimal) for _ in range(4))
        lines = defaultdict(int)
        for r in self.acis(ACIS_LINES):
            place, away = (r["SITE"], r["ITEM"]), r["ZAGLAVLJE_ID"] in out
            lines[place] += 1
            if r["ASIDE"] is not None:
                aside[r["COUNTER"], r["ITEM"]] += r["ASIDE"]
                if away:
                    aside_held[r["COUNTER"], r["ITEM"]] += r["ASIDE"]
            # ACIS compares with <>, which is never true for NULL
            counted = not r["RESERVED_AT"] or r["COUNTER"] is not None and r["COUNTER"] != r["RESERVED_AT"]
            if counted:
                for name, value in (("quantity", r["QUANTITY"]), ("in", r["QUANTITY_IN"]), ("out", r["QUANTITY_OUT"]),
                                    ("cost", r["ACIS_COST"]), ("cost_in", r["COST_IN"]), ("correction", r["CORRECTION"])):
                    rule[place][name] += value
                    if away:
                        held[place][name] += value
            elif r["COUNTER"] is None and not away:
                skipped[place] += r["QUANTITY"]
            if r["ASIDE"] is not None and counted and not away:
                set_aside[place] += r["QUANTITY"]
            if not away and r["ASIDE"] is None and (counted or r["COUNTER"] is None):
                want[place]["quantity"] += r["QUANTITY"]
                want[place]["cost"] += r["COST"] + r["CORRECTION"]
        new = {(s, i): (q, c) for s, i, q, c in
               self.new("SELECT site_id, item_id, quantity, cost_amount FROM stock_balance")}
        reserved = {(s, i): q for s, i, q in
                    self.new("SELECT site_id, item_id, SUM(quantity) FROM stock_reservation GROUP BY 1, 2")}
        table = defaultdict(list)
        for r in self.acis("SELECT ID, OBJEKAT_ID, ARTIKAL_ID, KOLICINA, UKUPAN_ULAZ, UKUPAN_IZLAZ, PROSECNA_NAB_CENA_BEZ_P, "
                           "REZERVISANO, RASPOLOZIVO FROM {stock} ORDER BY ID"):
            table[r["OBJEKAT_ID"], r["ARTIKAL_ID"]].append(r)
        exact = values = equal = 0
        twice = {}
        for place in sorted({*rule, *want, *new, *table, *aside, *reserved, *skipped}, key=str):
            site_item = f"site {place[0]}, item {place[1]}"
            documents, (quantity, cost) = rule[place], new.get(place, (ZERO, ZERO))
            if quantity != want[place]["quantity"]:
                self.find("R2", "LOAD", site_item, f"quantity {quantity}, off by {quantity - want[place]['quantity']}")
            if abs(off := cost - want[place]["cost"]) > Decimal("0.00005") * (lines[place] + 1):  # rounded once a movement
                self.find("R3", "LOAD", site_item, f"value {cost}, off by {off}")
            if reserved.get(place, ZERO) != aside[place] - aside_held[place]:
                self.find("R2", "LOAD", site_item, f"reserved {reserved.get(place)}, documents give {aside[place]}")
            if aside_held[place]:
                self.find("R2", "HELD", site_item, f"held documents reserve {aside_held[place]}")
            if held[place]["quantity"] or held[place]["cost"] or held[place]["correction"]:
                self.find("R2", "HELD", site_item, f"held documents carry {held[place]['quantity']}, "
                                                   f"value {held[place]['cost'] + held[place]['correction']}")
            if skipped[place]:
                self.find("R2", "REVIEW", site_item, f"ACIS leaves out {skipped[place]} (no counter site)")
            rows = table[place]
            if len(rows) > 1:
                self.find("R2", "ACIS", site_item, f"{len(rows)} stock rows")
            if not rows:
                if documents["quantity"] or aside[place]:
                    self.find("R2", "ACIS", site_item, f"no stock row, documents give {documents['quantity']}")
                continue
            row = rows[0]
            free = None if row["REZERVISANO"] is None else documents["quantity"] - aside[place]  # NULL when nothing is reserved
            same = True
            for column, value in (("KOLICINA", documents["quantity"]), ("UKUPAN_ULAZ", documents["in"]),
                                  ("UKUPAN_IZLAZ", documents["out"]), ("REZERVISANO", aside[place]), ("RASPOLOZIVO", free)):
                if (row[column] or ZERO) != (value or ZERO):
                    self.find("R2", "ACIS", site_item, f"{column} {row[column]}, documents give {value}")
                    same = same and column != "KOLICINA"
            exact += same
            equal += row["KOLICINA"] == quantity
            if row["KOLICINA"] != quantity and same and set_aside[place]:
                twice[site_item] = str(set_aside[place])
            values += self.average(site_item, row, documents)
        self.figures["stock"] = {"places": len(set(rule) | set(new)), "quantity_equal_in_acis_table": exact,
                                 "quantity_equal_in_acis_table_and_new_balance": equal,
                                 "set_aside_and_counted_twice_by_acis": twice,
                                 "average_cost_equal": values}  # the rest has no average that ACIS keeps

    def average(self, site_item, row, rule):
        """ACIS's average cost, repeated from the documents with ACIS's rounding (BR-INV-002, 003)."""
        if two(rule["quantity"]) > 0:
            amount, by = two(two(rule["cost"]) + rule["correction"]), rule["quantity"]
        elif two(rule["in"]) != 0:
            amount, by = two(two(rule["cost_in"]) + rule["correction"]) - rule["correction"], rule["in"]
        else:
            return 0
        average = (amount / by).quantize(Decimal("0.000001"), ROUND_DOWN).quantize(Decimal("0.0001"), ROUND_HALF_UP)
        if average < 0:
            return 0  # ACIS then writes the last purchase price instead (BR-INV-004)
        if average != row["PROSECNA_NAB_CENA_BEZ_P"]:
            self.find("R3", "ACIS", site_item, f"average {row['PROSECNA_NAB_CENA_BEZ_P']}, documents give {average}")
            return 0
        return 1

    # -- R4: turnover by month, site and kind ------------------------------------------------------
    def totals(self):
        names = ("lines", "net", "vat", "gross", "cost", "retail")
        old, away = {}, {}
        sides = {k: v["amounts"] for k, v in self.crosswalk["document_kinds"].items()}
        out = self.held[self.source.name("ZAGLAVLJE")]
        for number, side in sides.items():
            net, vat, gross = map(filled, SIDES[side][2:])
            for r in self.acis(f"SELECT Z.ID, EXTRACT(YEAR FROM Z.DATUM_DOKUMENTA) * 100 + EXTRACT(MONTH FROM "
                               f"Z.DATUM_DOKUMENTA) AS P, Z.OBJEKAT_ID AS S, COUNT(*) AS N, SUM({net}) AS A, "
                               f"SUM({vat}) AS B, SUM({gross}) AS C, SUM(D.NAB_VRED_BEZ_P) AS E, "
                               f"SUM(D.PROD_VRED_SA_P) AS F FROM {{line}} D JOIN {{header}} Z ON Z.ID = D.ZAGLAVLJE_ID "
                               f"WHERE Z.VRSTA_DOKUMENTA_ID = {int(number)} GROUP BY 1, 2, 3"):
                into, place = (away if r["ID"] in out else old), (r["P"], r["S"], int(number))
                sums = [r["N"], *(r[c] or ZERO for c in "ABCEF")]
                into[place] = [a + b for a, b in zip(into.get(place, [0] * 6), sums)]
        new = {(p, s, k): list(rest) for p, s, k, *rest in self.new(
            "SELECT EXTRACT(YEAR FROM d.document_date)::int * 100 + EXTRACT(MONTH FROM d.document_date)::int, d.site_id, "
            "d.document_kind_id, COUNT(*), SUM(net_amount), SUM(vat_amount), SUM(gross_amount), SUM(cost_amount), "
            "SUM(l.retail_amount) FROM document_line l JOIN document d ON d.id = l.document_id GROUP BY 1, 2, 3")}
        for place in sorted(set(old) | set(new), key=str):
            for name, a, b in zip(names, old.get(place, [0] * 6), new.get(place, [0] * 6)):
                if a != b:
                    self.find("R4", "LOAD", f"period {place[0]}, site {place[1]}, kind {place[2]}",
                              f"{name}: ACIS {a}, new {b}")
        for place, sums in sorted(away.items(), key=str):
            self.find("R4", "HELD", f"period {place[0]}, site {place[1]}, kind {place[2]}",
                      ", ".join(f"{n} {v}" for n, v in zip(names, sums)))
        unknown = sum(r["N"] for r in self.acis("SELECT VRSTA_DOKUMENTA_ID AS K, COUNT(*) AS N FROM {header} GROUP BY 1")
                      if str(r["K"]) not in sides)
        self.figures["totals"] = {
            "groups": len(old), "gross": str(sum((v[3] for v in new.values()), ZERO)),
            "held": {n: str(sum((v[i] for v in away.values()), ZERO)) for i, n in enumerate(names)},
            "held_documents_of_unknown_kind": unknown}  # nobody knows which of their amounts to add up
        self.figures["documents_by_mark"] = {
            f"kind {r['K']}, PROKNJIZEN {r['P']}, STORNO {r['S']}": r["N"] for r in self.acis(
                "SELECT VRSTA_DOKUMENTA_ID AS K, PROKNJIZEN AS P, STORNO AS S, COUNT(*) AS N FROM {header} GROUP BY 1, 2, 3")}

    # -- R5: every mapped field of every loaded row ----------------------------------------------
    def fields(self):
        rules = defaultdict(list)
        for r in mapping("mapped"):
            if r["rule"] != "custom":
                rules[r["source_table"]].append((r["source_column"], *r["target"].split("."), r["rule"]))
        keys = {"import_document_flags": "document_id", "item_barcode": "barcode"}
        compared = 0
        for table, columns in rules.items():
            loaded = self.mapped[self.source.name(table)]
            new = {}
            for target in {c[1] for c in columns}:
                if target == "item_tax":
                    new[target] = {(r["item_id"], r["valid_from"]): r for r in self.new_rows(target)}
                else:
                    own = keys.get(target, "item_id" if target == "item_packaging" else "id")
                    new[target] = {r[own]: r for r in self.new_rows(target)}
            wanted = dict.fromkeys(["ID", *(c[0] for c in columns)])
            for row in self.source.table(table, ", ".join(wanted)):
                if row["ID"] not in loaded:
                    continue
                for column, target, field, rule in columns:
                    at = {"item_tax": lambda: (row["ARTIKAL_ID"], row["OD_DATUMA"]),
                          "item_barcode": lambda: clean(row["BARKOD"]),
                          "item_packaging": lambda: row["ARTIKAL_ID"]}.get(target, lambda: row["ID"])()
                    mine = new[target].get(at)
                    compared += 1
                    if mine is None:
                        self.find("R5", "LOAD", f"{table} {row['ID']}", f"no row in {target}")
                        break
                    self.field(table, row, column, mine[field], rule)
        self.figures["fields_compared"] = compared + self.lines() + self.headers()

    def field(self, table, row, column, mine, rule):
        old = clean(row[column])
        if rule == "text":
            fine = mine == old or old is None and str(mine) == f"ACIS-{row['ID']}"
        elif rule == "flag":
            fine = mine == (old == 1)
        elif rule == "not_flag":
            fine = mine == (old != 1)
        elif rule == "ref":
            fine = mine == (old or None)
            if not fine and mine is None:  # the loader may drop a reference, but it has to say so
                fine = (self.source.name(table), row["ID"], LOST.get(column)) in self.notes
        else:
            fine = mine == old or old is None and mine == 0
        if not fine:
            self.find("R5", "LOAD", f"{table} {row['ID']}", f"{column}: ACIS {old!r}, new {mine!r}")

    def lines(self):
        """Quantity, the amounts of the document's own side, discounts, and what the line did to stock."""
        new = {r["id"]: r for r in self.new_rows("document_line")}
        moved = {r["document_line_id"]: r for r in self.new_rows("stock_movement")}
        kept = {r["document_line_id"]: r for r in self.new_rows("stock_reservation")}
        discounts = defaultdict(dict)
        for r in self.new_rows("document_line_discount"):
            discounts[r["document_line_id"]][r["step_no"]] = (r["percent"], r["amount"])
        rebates = ", ".join(f"D.PROC_RAB{i}, D.VRED_RAB{i}" for i in range(1, 6))
        rule = {r["ID"]: r for r in self.acis(ACIS_LINES)}
        place, last = {}, defaultdict(int)  # lines keep the order of their ACIS keys
        for r in self.acis("SELECT ID, ZAGLAVLJE_ID AS Z FROM {line} ORDER BY ID"):
            last[r["Z"]] += 1
            place[r["ID"]] = last[r["Z"]]
        count = self.rounding = 0
        for number, entry in self.crosswalk["document_kinds"].items():
            wanted = ", ".join(f"{filled(sql)} AS A{i}" for i, sql in enumerate(SIDES[entry["amounts"]]))
            # one empty column makes the sum empty
            empty = f"IIF({' + '.join(SIDES[entry['amounts']][2:]).replace(' - ', ' + ')} IS NULL, 1, 0)"
            bought = entry["amounts"] in ("FAK", "COST")  # ACIS has a tariff of its own for input VAT
            tariff = "NULLIF(D.TARIFA_ULAZ_ID, 0)" if bought else "NULLIF(D.TARIFA_ID, 0)"
            for r in self.acis(f"SELECT D.ID, D.ULAZ, D.IZLAZ, D.KOLICINA, Z.DATUM_DOKUMENTA AS DAY_, D.PROD_CENA_SA_P AS RP, "
                               f"{wanted}, {rebates}, {tariff} AS TAX, "
                               f"D.PLACENI_PDV_POLJOP AS FARMER, D.NAB_CENA_BEZ_P AS UC, D.NAB_VRED_BEZ_P AS CV, "
                               f"Z.VRSTA_DOKUMENTA_ID AS K, {empty} AS EMPTY, "
                               "COALESCE(T.STOPA1, 0) + COALESCE(T.STOPA2, 0) + COALESCE(T.STOPA3, 0) AS RATE "
                               f"FROM {{line}} D JOIN {{header}} Z ON Z.ID = D.ZAGLAVLJE_ID "
                               f"LEFT JOIN TARIFA T ON T.ID = {tariff} WHERE Z.VRSTA_DOKUMENTA_ID = {int(number)}"):
                mine = new.get(r["ID"])
                if mine is None:
                    continue  # R1 says why
                into, out = r["ULAZ"] or ZERO, r["IZLAZ"] or ZERO
                expected = {"direction": "IN" if into else "OUT" if out else "NONE",
                            "quantity": into or out or r["KOLICINA"] or ZERO, "tax_category_id": r["TAX"],
                            "line_no": place[r["ID"]],
                            **{name: r[f"A{i}"] or ZERO for i, name in enumerate(AMOUNT_NAMES)}}
                for name, value in expected.items():
                    count += 1
                    if mine[name] != value:
                        self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", f"{name}: ACIS {value}, new {mine[name]}")
                self.line_messages(r, rule[r["ID"]], expected, bought, entry)
                steps = {i: (r[f"PROC_RAB{i}"] or ZERO, r[f"VRED_RAB{i}"] or ZERO) for i in range(1, 6)}
                if {i: v for i, v in steps.items() if any(v)} != discounts[r["ID"]]:
                    self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", "discounts differ")
                self.effect(r, rule[r["ID"]], moved.get(r["ID"]), kept.get(r["ID"]),
                            r["A4"] if entry["flow"] == "REVALUE" else ZERO)
        self.figures["lines_where_net_plus_vat_is_off_by_rounding"] = self.rounding
        return count

    def line_messages(self, r, rule, expected, bought, entry):
        """What had to be said about this line, worked out again from ACIS."""
        net, vat, gross = (expected[n] for n in ("net_amount", "vat_amount", "gross_amount"))
        gap, value, quantity = abs(net + vat - gross), r["CV"] or ZERO, expected["quantity"]
        self.rounding += 0 < gap <= Decimal("0.05")
        moved = rule["QUANTITY"] if rule["ASIDE"] is None else rule["ASIDE"]
        off = r["TAX"] and gap <= Decimal("0.05") and abs(net * (r["RATE"] or ZERO) / 100 - vat) > Decimal("0.05")
        cut_short = rule["PIECES"] and r["IZLAZ"] and moved * rule["PIECES"] != -r["IZLAZ"]
        self.must_say("DNEVNIK", r["ID"], {
            "NET_PLUS_VAT_IS_NOT_GROSS": gap > Decimal("0.05"),
            "VAT_DIFFERS_FROM_RATE": off and ("REVIEW" if vat else "INFO"),
            "LINE_TAX_EMPTY": not r["TAX"] and any((net, vat, gross)),
            "COST_EMPTY": bool(r["ULAZ"] or r["IZLAZ"]) and (r["UC"] is None or r["CV"] is None),
            "LINE_AMOUNT_EMPTY": r["EMPTY"] == 1,
            "FARMER_COMPENSATION": bought and (r["FARMER"] or 0) != 0,
            "QUANTITY_EMPTY": (r["ULAZ"] is None) != (r["IZLAZ"] is None),
            "COST_SIGN_DIFFERS": bool(r["ULAZ"] or r["IZLAZ"]) and quantity * (r["UC"] or ZERO) * value < 0,
            "PIECES_DO_NOT_DIVIDE": cut_short and ("INFO" if moved else "REVIEW"),
            "CORRECTION_NOT_COUNTED": r["K"] == 875 and value != 0 and not (r["ULAZ"] or r["IZLAZ"])
            and (r["ULAZ"] is None or r["IZLAZ"] is None) and rule["ASIDE"] is None
            and not (rule["COUNTER"] and rule["COUNTER"] == rule["RESERVED_AT"])})

    def must_say(self, table, number, truths):
        """code -> False, or True (REVIEW), or the severity. Compared with the loader's messages by issues()."""
        for code, severity in truths.items():
            self.checked.add((self.source.name(table), code))
            if severity:
                self.expected[self.source.name(table), number, code, "REVIEW" if severity is True else severity] += 1

    def effect(self, r, rule, moved, kept, price_change):
        """Movement or reservation of one line. Shop prices are per piece, so value uses the entered quantity."""
        sign = (r["ULAZ"] or ZERO) - (r["IZLAZ"] or ZERO)
        want = held = None
        if rule["ASIDE"] is not None:
            held = (rule["ZAGLAVLJE_ID"], rule["ITEM"], rule["COUNTER"], rule["ASIDE"]) if rule["ASIDE"] else None
        elif rule["COUNTER"] and rule["COUNTER"] == rule["RESERVED_AT"]:
            pass
        elif sign or rule["CORRECTION"] or price_change:
            kind = "QUANTITY" if sign and rule["QUANTITY"] else "VALUE" if sign or rule["CORRECTION"] else "RETAIL"
            want = (rule["ZAGLAVLJE_ID"], kind, rule["SITE"], rule["ITEM"], r["DAY_"], rule["QUANTITY"] if sign else ZERO,
                    (rule["COST"] + rule["CORRECTION"]).quantize(Decimal("0.0001"), ROUND_HALF_UP),
                    (sign * (r["RP"] or ZERO) if sign else ZERO if rule["CORRECTION"] else price_change)
                    .quantize(Decimal("0.0001"), ROUND_HALF_UP))
        mine = moved and (moved["document_id"], moved["kind"], moved["site_id"], moved["item_id"], moved["movement_date"], moved["quantity"],
                          moved["cost_amount"], moved["retail_amount"])
        if mine != want:
            self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", f"movement {mine}, expected {want}")
        if (kept and (kept["document_id"], kept["item_id"], kept["site_id"], kept["quantity"])) != held:
            self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", f"reservation {kept}, expected {held}")

    def headers(self):
        new = {r["id"]: r for r in self.new_rows("document")}
        links = {(r["from_document_id"], r["to_document_id"], r["kind"]) for r in self.new_rows("document_link")}
        valuta, wanted = self.crosswalk["valuta"], set()
        rows = self.source.table("ZAGLAVLJE", "ID, PREFIKS, BROJ_DOKUMENTA, SUFIKS, VALUTA_ID, KURS, ZAGLAVLJE_ID, "
                                 "DATUM_DOKUMENTA, ROK_PLACANJA, VRSTA_DOKUMENTA_ID, OBJEKAT_ID, INT_OBJEKAT_ID, "
                                 "ADRESA_PP_ID, POSLOVNI_PARTNER_ID, NACIN_PLACANJA_ID, STORNO")
        reserved_at = {r["ID"]: r["R"] for r in self.acis("SELECT ID, OBJEKAT_ID_01_ZA_REZERVACIJE AS R FROM OBJEKAT")}
        addresses = {r["ID"]: r["PP_ID"] for r in self.source.table("PP_OBJEKAT", "ID, PP_ID")}
        numbers = Counter()
        base = self.crosswalk["company"]["base_currency"]
        for r in rows:
            mine = new.get(r["ID"])
            if mine is None:
                continue
            shown = "".join(clean(str(r[c])) or "" for c in ("PREFIKS", "BROJ_DOKUMENTA", "SUFIKS") if r[c] is not None)
            days = r["ROK_PLACANJA"] or 0
            unusual = days < 0 or days >= 3660
            due = mine["due_date"] and (mine["due_date"] - r["DATUM_DOKUMENTA"]).days
            currency = valuta[str(r["VALUTA_ID"] or 0)]
            same = r["VRSTA_DOKUMENTA_ID"], r["OBJEKAT_ID"], r["DATUM_DOKUMENTA"].year, shown
            numbers[same] += 1
            counter, address, payment, parent = (r[c] or 0 for c in (
                "INT_OBJEKAT_ID", "ADRESA_PP_ID", "NACIN_PLACANJA_ID", "ZAGLAVLJE_ID"))
            self.must_say("ZAGLAVLJE", r["ID"], {
                "DOCUMENT_NUMBER_DAMAGED": damaged(r["PREFIKS"]) or damaged(r["SUFIKS"]),
                "PAYMENT_TERMS_UNUSUAL": unusual, "FOREIGN_CURRENCY": currency != base,
                "EXCHANGE_RATE_IGNORED": currency == base and (r["KURS"] or 0) not in (0, 1),
                "DOCUMENT_NUMBER_REPEATED": numbers[same] == 2, "DOCUMENT_MARKED_REVERSED": r["STORNO"] == 1,
                "DOCUMENT_WITHOUT_LINES": r["ID"] not in self.with_lines,
                "LINK_TO_MISSING_DOCUMENT": parent and (parent == r["ID"] or parent not in new),
                "ACIS_SKIPS_NULL_COUNTER_SITE": r["INT_OBJEKAT_ID"] is None and (reserved_at[r["OBJEKAT_ID"]] or 0) != 0,
                "COUNTER_SITE_UNUSABLE": counter and (counter == r["OBJEKAT_ID"] or counter not in self.mapped["OBJEKAT"]),
                "ADDRESS_OF_ANOTHER_PARTNER": address and (address not in self.mapped["PP_OBJEKAT"]
                                                           or addresses[address] != (r["POSLOVNI_PARTNER_ID"] or 0)),
                "PAYMENT_METHOD_UNKNOWN": payment and payment not in self.mapped["NACIN_PLACANJA"]})
            for name, value, expected in (
                    ("number", mine["display_number"], shown or f"ACIS-{r['ID']}"),
                    ("currency", mine["currency_code"], currency),
                    ("rate", mine["exchange_rate"], 1 if currency == base else r["KURS"]),
                    ("status", mine["status"], "POSTED"), ("origin", mine["origin"], "MIGRATED"),
                    ("days to pay", due, None if unusual else days or None),
                    *((name, mine[name], None) for name in NATIVE)):
                if value != expected:
                    self.find("R5", "LOAD", f"ZAGLAVLJE {r['ID']}", f"{name}: expected {expected}, new {value}")
            if r["ZAGLAVLJE_ID"] in new and r["ZAGLAVLJE_ID"] != r["ID"]:
                flow = self.crosswalk["document_kinds"][str(r["VRSTA_DOKUMENTA_ID"])]["flow"]
                wanted.add((r["ID"], r["ZAGLAVLJE_ID"], "TRANSFER" if flow == "INTERNAL" else "DERIVED"))
        for pair in sorted(links ^ wanted):
            self.find("R5", "LOAD", f"document {pair[0]}", f"link {pair[2]} to {pair[1]} is {'extra' if pair in links else 'missing'}")
        return 11 * len(new)

    def masters(self):
        """Fields that go through the crosswalk or a rule of their own."""
        walk = self.crosswalk

        def expect(what, table, key, value, expected):
            if value != expected:
                self.find("R5", "LOAD", f"{table} {key}", f"{what}: expected {expected!r}, new {value!r}")

        sites = {r["id"]: r for r in self.new_rows("site")}
        for r in self.source.table("OBJEKAT", "ID, VRSTA_OBJEKTA_ID"):
            if r["ID"] in sites:
                expect("kind", "OBJEKAT", r["ID"], sites[r["ID"]]["kind"], walk["site_kinds"].get(str(r["VRSTA_OBJEKTA_ID"])))
        items = {r["id"]: r for r in self.new_rows("item")}
        rows = self.source.table("ARTIKAL", "ID, SIFRA, ARTIKAL_VRSTA_ID")
        for r in rows:
            if r["ID"] in items:
                expect("kind", "ARTIKAL", r["ID"], items[r["ID"]]["kind"], walk["item_kinds"].get(str(r["ARTIKAL_VRSTA_ID"])))
        units = {r["id"]: r for r in self.new_rows("unit")}
        self.codes("ARTIKAL", [(r["ID"], clean(r["SIFRA"])) for r in rows], items)
        self.codes("JEDINICA_MERE", [(r["ID"], clean(r["OZNAKA"])) for r in self.source.table("JEDINICA_MERE", "ID, OZNAKA")], units)
        kinds = {r["id"]: r for r in self.new_rows("document_kind")}
        for number, entry in walk["document_kinds"].items():
            if int(number) in kinds:
                mine = kinds[int(number)]
                effect = {"875": "VALUE", "REVALUE": "RETAIL"}
                expect("kind", "VRSTA_DOKUMENTA", number, (mine["code"], mine["name"], mine["flow"], mine["stock_effect"]),
                       (entry["code"], entry["name"], entry["flow"], effect.get(number) or effect.get(entry["flow"], "QUANTITY")))
        have = {r["id"]: (r["code"], r["name"]) for r in self.new_rows("tax_category")}
        rates = {(r["tax_category_id"], str(r["valid_from"]), r["percent"]) for r in self.new_rows("tax_rate")}
        wanted = set()
        for r in self.source.table("TARIFA", "ID, STOPA1, STOPA2, STOPA3"):
            if r["ID"] in have:
                tax = walk["tax"][str(r["ID"])]
                expect("tax", "TARIFA", r["ID"], have[r["ID"]], (tax["code"], tax["name"]))
                wanted.add((r["ID"], tax["valid_from"], sum(r[c] or ZERO for c in ("STOPA1", "STOPA2", "STOPA3"))))
        self.same_set("tax_rate", rates, wanted)
        self.same_set("currency", {(r["code"], r["name"]) for r in self.new_rows("currency")}, set(walk["currencies"].items()))
        self.same_set("company", {(r["id"], r["name"], r["base_currency"]) for r in self.new_rows("company")},
                      {(1, walk["company"]["name"], walk["company"]["base_currency"])})
        self.same_set("unit", {(n, u["decimals"]) for n, u in units.items()}, {(n, 4) for n in units})
        self.same_set("site", {(n, x["code"], x["company_id"]) for n, x in sites.items()}, {(n, str(n), 1) for n in sites})
        for table in ("partner", "payment_method"):
            self.same_set(table, set(self.new(f"SELECT id, code FROM {table}")),
                          {(n, str(n)) for (n,) in self.new(f"SELECT id FROM {table}")})
        self.same_set("document_series", set(self.new("SELECT id FROM document_series")), set())
        self.same_set("import_run", {tuple(r) for r in self.new("SELECT source_name, posting_set, crosswalk_sha256, opening_day FROM import_run")},
                      {("invented sample", self.source.set, self.crosswalk_hash, None)})
        # tables without a key of their own: exactly the rows that ACIS has and that were not held back
        self.same_set("item_barcode", {(r["barcode"], r["item_id"]) for r in self.new_rows("item_barcode")},
                      {(clean(r["BARKOD"]), r["ARTIKAL_ID"]) for r in self.source.table("ARTIKAL_BARKOD", "ID, BARKOD, ARTIKAL_ID")
                       if r["ID"] not in self.held["ARTIKAL_BARKOD"]})
        self.same_set("item_tax", {(r["item_id"], r["valid_from"]) for r in self.new_rows("item_tax")},
                      {(r["ARTIKAL_ID"], r["OD_DATUMA"]) for r in self.source.table("ARTIKAL_TARIFA", "ID, ARTIKAL_ID, OD_DATUMA")
                       if r["ID"] not in self.held["ARTIKAL_TARIFA"]})
        self.same_set("item_packaging", {r["item_id"] for r in self.new_rows("item_packaging")},
                      {r["ARTIKAL_ID"] for r in self.source.table("ARTIKAL_PAKOVANJA", "ID, ARTIKAL_ID")
                       if r["ID"] not in self.held["ARTIKAL_PAKOVANJA"]})
        self.same_set("attribute_def", {tuple(r) for r in self.new("SELECT code, name, unit_text FROM attribute_def")},
                      {("LENGTH", "Length", None), ("WIDTH", "Width", None), ("HEIGHT", "Height", None)})
        sizes = {(r["item_id"], r["attribute_code"]): r["attribute_value"] for r in self.new_rows("item_attribute")}
        old = {}
        for r in self.source.table("ARTIKAL_DIMENZIJE", "ID, ARTIKAL_ID, DUZINA, SIRINA, VISINA"):
            if r["ID"] in self.mapped["ARTIKAL_DIMENZIJE"]:
                for column, code in (("DUZINA", "LENGTH"), ("SIRINA", "WIDTH"), ("VISINA", "HEIGHT")):
                    if r[column]:
                        old[r["ARTIKAL_ID"], code] = format(r[column].normalize(), "f")
        for place in sorted(set(old) | set(sizes)):
            expect("dimension", "ARTIKAL", place, sizes.get(place), old.get(place))

    def same_set(self, table, have, wanted, check="R5"):
        for row in sorted(have ^ wanted, key=str):
            self.find(check, "LOAD", f"{table} {row}", "only in the new database" if row in have else "missing in the new database")

    def codes(self, table, rows, new):
        """A code may be changed only if ACIS repeats it or leaves it blank, and the change must be said."""
        used = defaultdict(int)
        for _, code in rows:
            used[code] += 1
        for number, code in rows:
            if number not in new:
                continue
            mine = new[number]["code"]
            self.must_say(table, number, {"CODE_BLANK": not code and "FIX", "CODE_REPEATED": code and used[code] > 1 and "FIX"})
            if code and used[code] == 1:
                if mine != code:
                    self.find("R5", "LOAD", f"{table} {number}", f"code: expected {code!r}, new {mine!r}")
                continue
            start, _, end = mine.rpartition(f"~{number}")
            note = "CODE_REPEATED" if code else "CODE_BLANK"
            if not start or not (code or "ACIS").startswith(start) or end.strip("~") or (table, number, note) not in self.notes:
                self.find("R5", "LOAD", f"{table} {number}", f"code {mine!r} was changed without a note or a reason")

    # -- R6: prices --------------------------------------------------------------------------------
    def prices(self):
        """Every price with its date and currency against the ACIS lists, and the newest one against the
        copy in the ACIS stock table."""
        columns = [f"CENOVNIK_CENA{t}_{s}" for t in ("", "_2", "_3") for s in ("BEZ_P", "SA_P")]
        foreign, base = self.crosswalk["foreign_price_list_currency"], self.crosswalk["company"]["base_currency"]
        header, line = (self.source.name(t) for t in ("CENOVNIK", "CENOVNIK_DNEVNIK"))
        rule, by_list = {}, {}  # (list, item, tier, date) -> price, for sites and for lists that partners use
        copied, newest, newest_loaded, blocked = {}, {}, {}, set()  # copied: the price that ACIS keeps in its stock table
        day, self.price_severity = defaultdict(list), {}
        lists = {r["ID"]: r for r in self.source.table("CENOVNIK", "ID, OBJEKAT_ID")}
        for r in self.acis(f"SELECT C.OBJEKAT_ID, C.DATUM, C.STRANA_VALUTA AS F, P.ID AS LINE, P.CENOVNIK_ID, P.ARTIKAL_ID, "
                           f"{', '.join('P.' + c.removeprefix('CENOVNIK_') for c in columns)} FROM {{prices}} C "
                           "JOIN {price_lines} P ON P.CENOVNIK_ID = C.ID WHERE C.DATUM IS NOT NULL "
                           # a sale takes the latest date, then the highest number of the list (BR-PRC-008), then what the trial showed
                           "ORDER BY C.DATUM, C.BROJ_CENOVNIKA NULLS FIRST, C.ID DESC, P.ID DESC"):
            place = r["OBJEKAT_ID"], r["ARTIKAL_ID"]
            price = {t + 1: (r[columns[2 * t].removeprefix("CENOVNIK_")] or ZERO,
                             r[columns[2 * t + 1].removeprefix("CENOVNIK_")] or ZERO, foreign if r["F"] == 1 else base)
                     for t in range(3)}
            # the copy goes by the key of the list instead of its number
            order = r["DATUM"], r["CENOVNIK_ID"], -r["LINE"]
            if place not in copied or order > copied[place][1]:
                copied[place] = price, order
            newest[place] = price, r["DATUM"]
            reason = self.held[line].get(r["LINE"], "PRICE_REPLACED_SAME_DAY")
            if r["CENOVNIK_ID"] in self.held[header] or reason != "PRICE_REPLACED_SAME_DAY":
                blocked.add(place)
                self.price_severity[line, r["LINE"]] = "INFO" if r["CENOVNIK_ID"] in self.held[header] else "BLOCK"
                continue
            newest_loaded[place] = price
            day[(*place, r["DATUM"])].append((r["LINE"], price))
            for tier, value in price.items():
                rule[f"SITE-{place[0]}", place[1], tier, r["DATUM"]] = value
                by_list[f"PARTNER-{r['CENOVNIK_ID']}", place[1], tier, r["DATUM"]] = value  # the lowest line ID, read last
        for number, code in self.held[line].items():
            if code == "PRICE_NOT_LOADED":
                self.price_severity.setdefault((line, number), "INFO")  # its list has no date and is held
        if self.mapped[header] and self.source.rows("SELECT ID FROM PARAMETAR WHERE ID IN (171, 172) AND VREDNOST = 1"):
            self.find("R6", "LOAD", "price lists", "ACIS chooses them by payment method, which the model cannot hold")
        loaded_sites = {r["OBJEKAT_ID"] for r in lists.values() if r["ID"] in self.mapped[header]}
        # who pays what where; rank 1 and ranks above 3 read no list price
        users = set()
        for r in self.source.table("POSLOVNI_PARTNER", "ID, CENOVNIK_ID, RANG_CENE_U_CENOVNIKU"):
            rank, listed = r["RANG_CENE_U_CENOVNIKU"] or 0, r["CENOVNIK_ID"] or 0
            clear = rank <= 0 or rank in (2, 3)
            loaded = listed in self.mapped[header]
            self.must_say("POSLOVNI_PARTNER", r["ID"], {
                "PARTNER_PRICE_RANK_UNCLEAR": not clear, "PARTNER_PRICE_LIST_NOT_LOADED": clear and listed and not loaded})
            if clear and loaded:
                users.add((r["ID"], lists[listed]["OBJEKAT_ID"], f"PARTNER-{listed}", max(rank, 0) or 1))
            elif clear and not listed and rank > 0:
                users |= {(r["ID"], site, f"SITE-{site}", rank) for site in loaded_sites}
        used = {code for _, _, code, _ in users}
        for rows in day.values():  # the last one wins; a different price that loses needs a person
            for number, price in rows[:-1]:
                self.price_severity[line, number] = "INFO" if price == rows[-1][1] else "REVIEW"
        self.same_set("partner_price_list", {tuple(r) for r in self.new(
            "SELECT p.partner_id, p.site_id, l.code, p.tier FROM partner_price_list p JOIN price_list l ON l.id = p.price_list_id")}, users)
        self.same_set("site_price_list", {tuple(r) for r in self.new(
            "SELECT s.site_id, l.code FROM site_price_list s JOIN price_list l ON l.id = s.price_list_id")},
            {(s, f"SITE-{s}") for s in loaded_sites})
        clients = {f"SITE-{s}" for s in loaded_sites} | used
        self.same_set("price_list", {tuple(r) for r in self.new("SELECT code, name FROM price_list")},
                      {(c, c.replace("SITE-", "Site ").replace("PARTNER-", "Partner price list ")) for c in clients})
        wanted = rule | {k: v for k, v in by_list.items() if k[0] in clients}
        new = {(c, i, t, d): (n, g, cur) for c, i, t, d, n, g, cur in self.new(
            "SELECT l.code, e.item_id, e.tier, e.valid_from, e.price_net, e.price_gross, e.currency_code "
            "FROM price_list_entry e JOIN price_list l ON l.id = e.price_list_id")}
        for place in sorted(set(new) | set(wanted), key=str):
            if new.get(place) != wanted.get(place):
                self.find("R6", "LOAD", f"{place[0]}, item {place[1]}, price {place[2]}, from {place[3]}",
                          f"price lists {wanted.get(place)}, new {new.get(place)}".replace("Decimal", ""))
        for place in sorted(blocked, key=str):
            if newest[place][0] != newest_loaded.get(place):
                self.find("R6", "HELD", f"site {place[0]}, item {place[1]}", "the newest price is on a list that was held back")
        for place, (price, _) in sorted(copied.items(), key=str):
            if price != newest[place][0]:
                self.find("R6", "REVIEW", f"site {place[0]}, item {place[1]}",
                          "two lists of the newest day: the ACIS stock table shows one and a sale takes the other")
        today = self.source.rows("SELECT CURRENT_DATE AS D FROM RDB$DATABASE")[0]["D"]
        for place, (_, date) in sorted(newest.items(), key=str):
            if date > today:
                self.find("R6", "REVIEW", f"site {place[0]}, item {place[1]}",
                          f"ACIS already shows the price that is valid from {date}; the new system will not")
        same, seen = 0, set()
        nothing = {t: (ZERO, ZERO, base) for t in (1, 2, 3)}, None
        for r in self.acis(f"SELECT OBJEKAT_ID, ARTIKAL_ID, CENA_IZ_CENOVNIKA_DRUGA_VALUTA AS F, {', '.join(columns)} "
                           "FROM {stock} ORDER BY ID"):
            place = r["OBJEKAT_ID"], r["ARTIKAL_ID"]
            if place in seen:
                continue
            seen.add(place)
            old = {t + 1: (r[columns[2 * t]] or ZERO, r[columns[2 * t + 1]] or ZERO, foreign if r["F"] == 1 else base)
                   for t in range(3)}
            if old == copied.get(place, nothing)[0]:
                same += 1
            else:
                self.find("R6", "ACIS", f"site {place[0]}, item {place[1]}",
                          f"stock table {old}, price lists {copied.get(place, nothing)[0]}".replace("Decimal", ""))
        self.figures["prices"] = {"entries": len(new), "places": len(newest_loaded), "stock_rows_equal": same,
                                  "partner_rows": len(users)}

    # -- R6 as well: special offers and prices per customer ------------------------------------------
    # Per ACIS line: what the new rule must be, and every reason for which it may be held back.
    OFFERS = """
SELECT D.ID, D.AKCIJA_ID AS OFFER, H.OBJEKAT_ID AS SITE, H.{holder} AS HOLDER, H.NOSIOC_ID AS WHO, H.VRSTA_AKCIJE_ID AS KIND,
       D.ID_ARTIKAL_PROIZ_DOB_GRUPA AS WHAT, K.PRIORITET AS TURN, H.AKCIJA_USLOV_ID AS TERM, U.ID AS TERM_ROW, U.USLOV_VREDNOST_ID AS TERM_VALUE,
       TRIM(U.TABELA_ZA_USLOV) AS TERM_TABLE, H.DATUM AS DECIDED, D.POCETAK_AKCIJE + D.OD_VREMENA AS BEGINS,
       D.KRAJ_AKCIJE + D.DO_VREMENA AS ENDS, H.STRANA_VALUTA AS FOREIGN_, D.OD_KOLICINE AS L1, D.DO_KOLICINE AS L2,
       D.OD_IZNOSA AS L3, D.DO_IZNOSA AS L4, COALESCE(D.CENA_BEZ_P, 0) AS NET, COALESCE(D.CENA_SA_P, 0) AS GROSS,
       COALESCE(D.RABAT, 0) AS R1, COALESCE(D.RABAT_2, 0) AS R2, COALESCE(D.RABAT_3, 0) AS R3, COALESCE(D.RABAT_4, 0) AS R4,
       COALESCE(D.RABAT_5, 0) AS R5, D.RABAT_2_NA_BRUTO AS G2, D.RABAT_3_NA_BRUTO AS G3, D.RABAT_4_NA_BRUTO AS G4, D.RABAT_5_NA_BRUTO AS G5
  FROM {{offer_lines}} D LEFT JOIN {{offers}} H ON H.ID = D.AKCIJA_ID LEFT JOIN VRSTA_AKCIJE K ON K.ID = H.VRSTA_AKCIJE_ID
  LEFT JOIN AKCIJA_USLOV U ON U.ID = H.AKCIJA_USLOV_ID ORDER BY D.ID"""

    def offers(self):
        header, line = self.source.name("AKCIJA_IZLAZ"), self.source.name("AKCIJA_IZLAZ_DNEVNIK")
        setting = {r["ID"]: r["VREDNOST"] for r in self.source.rows("SELECT ID, VREDNOST FROM PARAMETAR WHERE ID IN (122, 170, 520)")}
        notes = {r["ID"]: clean(r["NAPOMENA"]) for r in self.source.table("AKCIJA_IZLAZ", "ID, NAPOMENA")}
        rules, discounts, usable, seen = set(), set(), set(), []
        for r in self.acis(self.OFFERS.format(holder="NOSIOC_AKCIJE_ID" if self.source.set == "INITIAL" else "NOSIOC_AKCIJE")):
            why = self.offer_reasons(r, setting.get(122) == 1)
            code = self.held[line].get(r["ID"])
            if code or why:
                if code not in why:
                    self.find("R6", "LOAD", f"{line} {r['ID']}", f"held back as {code}, ACIS gives {sorted(why)}")
                self.price_severity[line, r["ID"]] = "REVIEW" if code == "PROMOTION_NEVER_USED" else "BLOCK"
                continue
            usable.add(r["OFFER"])
            method = None if r["TERM"] == 1 else r["TERM_VALUE"]
            place = (r["SITE"], r["WHO"] if r["HOLDER"] == 1 else None, r["WHO"] if r["HOLDER"] == 4 else None, r["KIND"],
                     r["WHAT"], method, r["DECIDED"])
            self.must_say("AKCIJA_IZLAZ_DNEVNIK", r["ID"], {"PROMOTION_SAME_DAY": any(
                p == place and b <= r["ENDS"] and r["BEGINS"] <= e for p, b, e in seen)})
            seen.append((place, r["BEGINS"], r["ENDS"]))
            rules.add((r["ID"], r["SITE"], {1: "PARTNER", 3: "EVERYONE", 4: "PARTNER_GROUP"}[r["HOLDER"]], place[1], place[2],
                       {1: "ITEM", 5: "ITEM_GROUP", 10: "ALL_ITEMS"}[r["KIND"]], r["WHAT"] if r["KIND"] == 1 else None,
                       r["WHAT"] if r["KIND"] == 5 else None, method, r["DECIDED"], r["BEGINS"], r["ENDS"],
                       self.crosswalk["foreign_price_list_currency"] if r["FOREIGN_"] == 1 else self.crosswalk["company"]["base_currency"],
                       r["NET"] or None, r["GROSS"] or None, notes[r["OFFER"]]))
            discounts |= {(r["ID"], n, r[f"R{n}"], n > 1 and r[f"G{n}"] == 1) for n in range(1, 6) if r[f"R{n}"]}
        self.same_set("price_rule", {tuple(r) for r in self.new(
            "SELECT id, site_id, audience, partner_id, partner_group_id, scope, item_id, item_group_id, payment_method_id, decided_on, "
            "valid_from, valid_to, currency_code, price_net, price_gross, note FROM price_rule")}, rules, "R6")
        self.same_set("price_rule_discount", {tuple(r) for r in self.new(
            "SELECT price_rule_id, step_no, percent, on_gross FROM price_rule_discount")}, discounts, "R6")
        for number in notes:
            if (number in usable) != (number in self.mapped[header]):
                self.find("R6", "LOAD", f"{header} {number}", "loaded or held back unlike its lines")
            self.price_severity[header, number] = "INFO"
        for number, usual in ((170, 1), (520, 0)):
            self.must_say("PARAMETAR", number, {"PROMOTION_ORDER_UNUSUAL": rules and number in setting and (setting[number] or 0) != usual})
        self.figures["price_rules"] = {"loaded": len(rules), "held": len(self.held[line])}

    def offer_reasons(self, r, terms_on):
        if r["HOLDER"] is None and r["KIND"] is None:
            return {"PROMOTION_REFERENCE_UNKNOWN"}
        limits, values = [r[f"L{n}"] for n in range(1, 5)], [r["NET"], r["GROSS"], *(r[f"R{n}"] for n in range(1, 6))]
        general, mapped = r["TERM"] == 1, self.mapped
        never = (r["KIND"] in (7, 8, 9) or not general and r["TERM_ROW"] is not None and (not terms_on or (r["TERM_VALUE"] or 0) <= 0)
                 or None in limits or r["BEGINS"] is None or r["ENDS"] is None or r["ENDS"] < r["BEGINS"] or not any(values)
                 or r["HOLDER"] == 4 and (r["WHO"] or 0) <= 1 or r["KIND"] == 10 and r["WHAT"] != 0)
        unknown = (r["SITE"] not in mapped["OBJEKAT"] or r["HOLDER"] == 1 and r["WHO"] not in mapped["POSLOVNI_PARTNER"]
                   or r["HOLDER"] == 4 and r["WHO"] not in mapped["PP_GRUPA"] or r["KIND"] == 1 and r["WHAT"] not in mapped["ARTIKAL"]
                   or r["KIND"] == 5 and r["WHAT"] not in mapped["ARTIKAL_GRUPA"]
                   or not general and r["TERM_VALUE"] not in mapped["NACIN_PLACANJA"])
        return {code for code, true in {
            "PROMOTION_FOR_OTHER_HOLDER": r["HOLDER"] not in (1, 3, 4),
            "PROMOTION_FOR_OTHER_ITEMS": r["KIND"] not in (1, 5, 7, 8, 9, 10) or r["TURN"] != r["KIND"],
            "PROMOTION_CONDITION_UNCLEAR": r["TERM_ROW"] is None or bool(r["TERM_VALUE"]) if general else
            r["TERM_ROW"] is None or r["TERM_TABLE"] != "NACIN_PLACANJA",
            "PROMOTION_BY_QUANTITY_OR_AMOUNT": any(limits), "PROMOTION_NEVER_USED": never,
            "PROMOTION_VALUE_UNCLEAR": min(values) < 0 or max(values[2:]) > 100 or r["DECIDED"] is None,
            "PROMOTION_REFERENCE_UNKNOWN": unknown}.items() if true}

    # -- R7: the new database agrees with itself ---------------------------------------------------
    def inside(self):
        checks = {
            "balance is not the sum of movements": """
                SELECT COALESCE(b.site_id, m.site_id), COALESCE(b.item_id, m.item_id) FROM stock_balance b FULL JOIN
                (SELECT site_id, item_id, SUM(quantity) q, SUM(cost_amount) c, SUM(retail_amount) r FROM stock_movement
                 GROUP BY 1, 2) m ON m.site_id = b.site_id AND m.item_id = b.item_id
                WHERE (b.quantity, b.cost_amount, b.retail_amount) IS DISTINCT FROM (m.q, m.c, m.r)""",
            "line number repeated or missing": """
                SELECT document_id, COUNT(*) FROM document_line GROUP BY 1 HAVING MAX(line_no) <> COUNT(*)""",
            "a line both moves and reserves": """
                SELECT document_line_id, m.id FROM stock_movement m JOIN stock_reservation r USING (document_line_id)""",
            "movement date is not the document date": """
                SELECT m.document_id, m.id FROM stock_movement m JOIN document d ON d.id = m.document_id
                WHERE m.movement_date <> d.document_date"""}
        for what, sql in checks.items():
            for row in self.new(sql):
                self.find("R7", "LOAD", str(row), what)

    # -- R8: what the loader itself could not decide -----------------------------------------------
    def issues(self):
        said = Counter()
        for severity, code, table, number, detail in self.new(
                "SELECT severity, code, source_table, source_id, detail FROM import_issue ORDER BY code, source_id"):
            if (table, code) in self.checked and number not in self.held[table]:
                said[table, number, code, severity] += 1
            elif self.held[table].get(number) != code and code not in ("CODE_BLANK", "CODE_REPEATED"):
                self.find("R8", "LOAD", f"{table} {number}", f"{code} is said, but the row is not held back for it")
            elif severity != self.held_severity(table, number, code):
                self.find("R8", "LOAD", f"{table} {number}", f"{code} is marked {severity}")
            if severity in ("BLOCK", "REVIEW"):
                self.find("R8", "HELD" if severity == "BLOCK" else "REVIEW", f"{table} {number}", f"{code} {detail}")
        for table, number, code, severity in sorted((said - self.expected) + (self.expected - said), key=str):
            true = self.expected[table, number, code, severity]
            self.find("R8", "LOAD", f"{table} {number}", f"{severity} {code} " + ("is not said" if true else "is said, but not true"))
        self.figures["issues"] = {f"{s} {c}": n for s, c, n in self.new(
            "SELECT severity, code, COUNT(*) FROM import_issue GROUP BY 1, 2 ORDER BY 1, 2")}

    def held_severity(self, table, number, code):
        """BLOCK, unless the row could not be used in ACIS either."""
        if code in ("CODE_REPEATED", "CODE_BLANK"):
            return "FIX"
        if code in ("BARCODE_RETIRED", "PACKAGING_EMPTY"):
            return "INFO"
        if code == "PRICE_LIST_NOT_FOR_USE" or code == "LINES_IN_ANOTHER_TABLE" and table == "VRSTA_DOKUMENTA":
            return "REVIEW"
        if code == "LINES_IN_ANOTHER_TABLE":
            return "BLOCK" if number in self.with_lines else "INFO"
        return self.price_severity.get((table, number), "BLOCK")

    def marks(self):
        """Messages about names, texts and marks of loaded rows."""
        for table in MASTER_TABLES + SET_TABLES:
            rules = [r for r in mapping("mapped") if r["source_table"] == table and (
                r["rule"] in ("text", "flag", "not_flag") or r["source_column"] == "SIFRA")]
            loaded = self.mapped[self.source.name(table)]
            for row in self.source.table(table, ", ".join(["ID", *(r["source_column"] for r in rules)])) if rules else ():
                if row["ID"] not in loaded:
                    continue
                for r in rules:
                    value = row[r["source_column"]]
                    if "flag" in r["rule"]:
                        self.must_say(table, row["ID"], {"FLAG_UNUSUAL": value not in (None, 0, 1)})
                    else:
                        self.must_say(table, row["ID"], {
                            "TEXT_MAY_BE_DAMAGED": damaged(value),
                            "NAME_BLANK": r["target"].endswith(".name") and clean(value) is None})
                if table == "POSLOVNI_PARTNER":
                    for column in ("U_PDVU", "STRANI"):
                        self.must_say(table, row["ID"], {"PARTNER_FLAG_UNKNOWN": row[column] is None})
        for row in self.source.table("POSLOVNI_PARTNER", "ID, PP_GRUPA_ID"):
            if row["ID"] in self.mapped["POSLOVNI_PARTNER"]:
                self.must_say("POSLOVNI_PARTNER", row["ID"], {
                    "PARTNER_GROUP_UNKNOWN": row["PP_GRUPA_ID"] and row["PP_GRUPA_ID"] not in self.mapped["PP_GRUPA"]})
        parents = {r["ID"]: r["ARTIKAL_GRUPA_NAD_ID"] or 0 for r in self.source.table("ARTIKAL_GRUPA", "ID, ARTIKAL_GRUPA_NAD_ID")}
        for r in self.new_rows("item_group"):
            if r["id"] not in parents:  # R1 reports it
                continue
            up, seen = parents[r["id"]], set()
            while up in parents and up not in seen:
                seen.add(up)
                up = parents[up]
            # a circle may be opened at any of its groups, but only there
            broken = parents[r["id"]] and (parents[r["id"]] not in parents or r["id"] in seen and r["parent_id"] is None)
            self.must_say("ARTIKAL_GRUPA", r["id"], {"GROUP_PARENT_BROKEN": broken})
        taxed = {r["item_id"] for r in self.new_rows("item_tax")}
        for number in self.mapped["ARTIKAL"]:
            self.must_say("ARTIKAL", number, {"ITEM_WITHOUT_TAX": number not in taxed})

    def unmapped(self):
        """Columns that hold data but are not carried over, so nobody finds out after the switch."""
        by_table = defaultdict(list)
        for r in mapping("open", "later", "drop_candidate"):
            by_table[r["source_table"]].append(r["source_column"])
        used = {}
        for table, columns in by_table.items():
            large = [c for c in columns if c in self.blobs(table)]  # pictures and long texts: only counted
            if large:
                row = self.acis("SELECT " + ", ".join(f"COUNT({c}) AS N{i}" for i, c in enumerate(large))
                                + f" FROM {self.source.name(table)}")[0]
                used.update({f"{table}.{c}": row[f"N{i}"] for i, c in enumerate(large) if row[f"N{i}"]})
            columns = [c for c in columns if c not in large]
            for start in range(0, len(columns), 60):
                part = columns[start:start + 60]
                row = self.acis("SELECT " + ", ".join(f"COUNT(DISTINCT {c}) AS N{i}, "
                                                      + (f"MAX(CHAR_LENGTH(TRIM({c}))) AS V{i}" if c in self.source.texts(table)
                                                         else f"MAX({c}) AS V{i}")
                                                      for i, c in enumerate(part)) + f" FROM {self.source.name(table)}")[0]
                used.update({f"{table}.{c}": row[f"N{i}"] for i, c in enumerate(part)
                             if row[f"N{i}"] > 1 or row[f"N{i}"] == 1 and clean(row[f"V{i}"]) not in (None, 0)})
        self.figures["columns_with_data_not_carried"] = used

    def blobs(self, table):
        return {r["N"].strip() for r in self.source.rows(
            "SELECT R.RDB$FIELD_NAME AS N FROM RDB$RELATION_FIELDS R JOIN RDB$FIELDS F "
            "ON F.RDB$FIELD_NAME = R.RDB$FIELD_SOURCE WHERE R.RDB$RELATION_NAME = ? AND F.RDB$FIELD_TYPE = 261", (table,))}

    def run(self):
        for check in (self.rows, self.stock, self.totals, self.fields, self.masters, self.prices, self.offers,
                      self.inside, self.marks, self.issues, self.unmapped):
            check()
        count = {c: sum(f["class"] == c for f in self.findings) for c in CLASSES}
        blocked = self.new("SELECT COUNT(*) FROM import_issue WHERE severity = 'BLOCK'")[0][0]
        return {"posting_set": self.source.set, "count": count, "blocked": blocked,
                "loaded_correctly": count["LOAD"] == 0, "nothing_held_back": blocked == 0,
                "figures": self.figures, "findings": self.findings}


def reconcile(source_path, database, port, crosswalk_path):
    source = Source(source_path)
    try:
        with open_target(port, database) as target:
            target.read_only = True
            return Reconciliation(source, target, crosswalk_path.read_bytes()).run()
    finally:
        source.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source")
    parser.add_argument("database")
    parser.add_argument("--port", type=int, default=5490)
    parser.add_argument("--crosswalk", type=Path, default=HERE / "mapping" / "crosswalk.sample.json")
    parser.add_argument("--report", type=Path)
    options = parser.parse_args()
    result = reconcile(options.source, options.database, options.port, options.crosswalk)
    if options.report:
        options.report.write_text(json.dumps(result, indent=1, default=str, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "findings"}, indent=1, default=str))
    for finding in [f for f in result["findings"] if f["class"] in ("LOAD", "ACIS")][:40]:
        print(finding["check"], finding["class"], finding["what"], "-", finding["detail"])
    raise SystemExit(0 if result["loaded_correctly"] and result["nothing_held_back"] else 1)
