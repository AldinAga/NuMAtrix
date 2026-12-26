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
import json
from collections import defaultdict
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path

from common import HERE, MASTER_TABLES, SET_TABLES, Source, mapping, open_target

ZERO = Decimal(0)
CLASSES = ("LOAD", "ACIS", "HELD", "REVIEW")
# One row per ACIS line that ACIS counts in stock, with ACIS's own arithmetic done by Firebird itself.
ACIS_LINES = """
SELECT D.ID, D.ZAGLAVLJE_ID, Z.OBJEKAT_ID AS SITE, D.ARTIKAL_ID AS ITEM, Z.INT_OBJEKAT_ID AS COUNTER,
       O.OBJEKAT_ID_01_ZA_REZERVACIJE AS RESERVED_AT,
       COALESCE(D.ULAZ, 0) - COALESCE(D.IZLAZ, 0) / COALESCE(P.N, 1) AS QUANTITY,
       COALESCE(D.ULAZ, 0) AS QUANTITY_IN,
       (COALESCE(D.ULAZ, 0) - COALESCE(D.IZLAZ, 0)) * COALESCE(D.NAB_CENA_BEZ_P, 0) AS COST,
       COALESCE(D.ULAZ, 0) * COALESCE(D.NAB_CENA_BEZ_P, 0) AS COST_IN,
       CASE WHEN Z.VRSTA_DOKUMENTA_ID = 875 AND D.ULAZ = 0 AND D.IZLAZ = 0
            THEN COALESCE(D.NAB_VRED_BEZ_P, 0) ELSE 0 END AS CORRECTION
  FROM {line} D JOIN {header} Z ON Z.ID = D.ZAGLAVLJE_ID LEFT JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID
  LEFT JOIN (SELECT A.ARTIKAL_ID, MAX(CAST(A.U_JEDINICI_MERE AS INTEGER)) AS N FROM ARTIKAL_PAKOVANJA A
              WHERE EXISTS (SELECT 1 FROM PARAMETAR WHERE ID = 22 AND VREDNOST = 1)
              GROUP BY 1 HAVING MAX(CAST(A.U_JEDINICI_MERE AS INTEGER)) > 1) P
    ON P.ARTIKAL_ID = D.ARTIKAL_ID AND O.VRSTA_OBJEKTA_ID = 1"""
SIDES = {"FAK": ("D.FAK_CENA_BEZ_P", "D.FAK_CENA_SA_P", "D.FAK_V_BEZRAB_BEZP", "D.PLACENI_PDV_ZBIRNO", "D.FAK_V_BEZRAB_SAP"),
         "FAK_LIST": ("D.FAK_CENA_BEZ_P", "D.FAK_CENA_SA_P", "D.FAK_VRED_BEZ_P", "D.PLACENI_PDV_ZBIRNO", "D.FAK_VRED_SA_P"),
         "PROD": ("D.PROD_CENA_BEZ_P", "D.PROD_CENA_SA_P", "D.PROD_V_BEZRAB_BEZP", "D.OBRACUNATI_PDV_ZBIRNO", "D.PROD_V_BEZRAB_SAP"),
         "PROD_CHANGE": ("D.PROD_CENA_BEZ_P", "D.PROD_CENA_SA_P", "D.PROD_VRED_BEZ_P - D.PROD_V_BEZRAB_BEZP",
                         "D.OBRACUNATI_PDV_ZBIRNO", "D.PROD_VRED_SA_P - D.PROD_V_BEZRAB_SAP")}
AMOUNT_NAMES = ("list_price_net", "list_price_gross", "net_amount", "vat_amount", "gross_amount")


def two(value):
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def clean(value):
    return value.strip() or None if isinstance(value, str) else value


class Reconciliation:
    def __init__(self, source, target, crosswalk):
        self.source, self.target, self.crosswalk = source, target, crosswalk
        self.findings = []
        self.figures = {}
        self.mapped, self.held = defaultdict(dict), defaultdict(dict)
        for table, number, where, target_id in self.new("SELECT * FROM import_map"):
            self.mapped[table][number] = (where, target_id)
        for table, number, code in self.new("SELECT * FROM import_quarantine"):
            self.held[table][number] = code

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
                                           price_lines=self.source.name("CENOVNIK_DNEVNIK")))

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
        for table in ("unit", "tax_category", "payment_method", "site", "item_group", "item", "partner",
                      "partner_address", "document_kind", "document", "document_line"):
            want = {i for rows in self.mapped.values() for where, i in rows.values() if where == table}
            have = {i for (i,) in self.new(f"SELECT id FROM {table}")}
            for number in sorted(want ^ have):
                self.find("R1", "LOAD", f"{table} {number}", "missing in the target" if number in want
                          else "in the target without a source row")
        self.figures["rows"] = total

    # -- R2 and R3: stock quantity, reservations, value ------------------------------------------
    def stock(self):
        header = self.source.name("ZAGLAVLJE")
        full, held = defaultdict(lambda: defaultdict(Decimal)), defaultdict(lambda: defaultdict(Decimal))
        skipped = defaultdict(lambda: defaultdict(Decimal))
        counted = defaultdict(int)
        reserving = {r["R"] for r in self.acis("SELECT OBJEKAT_ID_01_ZA_REZERVACIJE AS R FROM OBJEKAT") if r["R"]}
        aside, aside_held = defaultdict(Decimal), defaultdict(Decimal)
        for r in self.acis(ACIS_LINES):
            place = r["SITE"], r["ITEM"]
            if r["SITE"] in reserving and r["COUNTER"]:
                aside[r["COUNTER"], r["ITEM"]] += r["QUANTITY"]
                if r["ZAGLAVLJE_ID"] in self.held[header]:
                    aside_held[r["COUNTER"], r["ITEM"]] += r["QUANTITY"]
            numbers = {"quantity": r["QUANTITY"], "in": r["QUANTITY_IN"], "cost": r["COST"], "cost_in": r["COST_IN"],
                       "correction": Decimal(r["CORRECTION"])}
            counted[place] += 1
            if r["RESERVED_AT"]:
                if r["COUNTER"] is None:  # ACIS compares with <>, which is never true for NULL
                    if r["ZAGLAVLJE_ID"] not in self.held[header]:
                        for name, value in numbers.items():
                            skipped[place][name] += value
                    continue
                if r["COUNTER"] == r["RESERVED_AT"]:
                    continue
            for name, value in numbers.items():
                full[place][name] += value
                if r["ZAGLAVLJE_ID"] in self.held[header]:
                    held[place][name] += value
        new = {(s, i): {"quantity": q, "cost": c} for s, i, q, c in
               self.new("SELECT site_id, item_id, quantity, cost_amount FROM stock_balance")}
        for s, i, q in self.new("SELECT d.site_id, r.item_id, SUM(r.quantity) FROM stock_reservation r "
                                "JOIN document d ON d.id = r.document_id GROUP BY 1, 2"):
            new[s, i] = {"quantity": q, "cost": None}
        reserved = {(s, i): q for s, i, q in
                    self.new("SELECT site_id, item_id, SUM(quantity) FROM stock_reservation GROUP BY 1, 2")}
        table = defaultdict(list)
        for r in self.acis("SELECT ID, OBJEKAT_ID, ARTIKAL_ID, KOLICINA, PROSECNA_NAB_CENA_BEZ_P, REZERVISANO "
                           "FROM {stock} ORDER BY ID"):
            table[r["OBJEKAT_ID"], r["ARTIKAL_ID"]].append(r)
        blank = {"quantity": ZERO, "cost": ZERO}
        exact = values = 0
        for place in sorted(set(full) | set(new) | set(table) | set(held) | set(aside) | set(reserved), key=str):
            site_item = f"site {place[0]}, item {place[1]}"
            rule, mine, gone, extra = full[place], new.get(place, blank), held[place], skipped[place]
            wrong = mine["quantity"] - (rule["quantity"] - gone["quantity"] + extra["quantity"])
            if wrong:
                self.find("R2", "LOAD", site_item, f"quantity {mine['quantity']}, off by {wrong}")
            if gone["quantity"]:
                self.find("R2", "HELD", site_item, f"held documents carry {gone['quantity']}")
            if extra["quantity"]:
                self.find("R2", "REVIEW", site_item, f"ACIS leaves out {extra['quantity']} (no counter site)")
            if mine["cost"] is not None:
                off = mine["cost"] - (rule["cost"] + rule["correction"] - gone["cost"] - gone["correction"]
                                      + extra["cost"] + extra["correction"])
                if abs(off) > Decimal("0.00005") * (counted[place] + 1):  # each movement is rounded once
                    self.find("R3", "LOAD", site_item, f"value {mine['cost']}, off by {off}")
            if reserved.get(place, ZERO) != aside[place] - aside_held[place]:
                self.find("R2", "LOAD", site_item, f"reserved {reserved.get(place)}, documents give {aside[place]}")
            rows = table[place]
            if len(rows) > 1:
                self.find("R2", "ACIS", site_item, f"{len(rows)} stock rows")
            if not rows:
                if rule["quantity"]:
                    self.find("R2", "ACIS", site_item, f"no stock row, documents give {rule['quantity']}")
                continue
            if rows[0]["KOLICINA"] != rule["quantity"]:
                self.find("R2", "ACIS", site_item, f"stock row {rows[0]['KOLICINA']}, documents give {rule['quantity']}")
            else:
                exact += 1
            if (rows[0]["REZERVISANO"] or ZERO) != aside[place]:
                self.find("R2", "ACIS", site_item, f"reserved {rows[0]['REZERVISANO']}, documents give {aside[place]}")
            values += self.average(site_item, rows[0], rule)
        self.figures["stock"] = {"places": len(set(full) | set(new)), "quantity_equal_in_acis_table": exact,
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
        old = {}
        sides = {k: v["amounts"] for k, v in self.crosswalk["document_kinds"].items()}
        out = self.held[self.source.name("ZAGLAVLJE")]
        for number, side in sides.items():
            _, _, net, vat, gross = SIDES[side]
            for r in self.acis(f"SELECT Z.ID, EXTRACT(YEAR FROM Z.DATUM_DOKUMENTA) * 100 + EXTRACT(MONTH FROM "
                               f"Z.DATUM_DOKUMENTA) AS P, Z.OBJEKAT_ID AS S, COUNT(*) AS N, SUM({net}) AS A, "
                               f"SUM({vat}) AS B, SUM({gross}) AS C, SUM(D.NAB_VRED_BEZ_P) AS E, "
                               f"SUM(D.PROD_VRED_SA_P) AS F FROM {{line}} D JOIN {{header}} Z ON Z.ID = D.ZAGLAVLJE_ID "
                               f"WHERE Z.VRSTA_DOKUMENTA_ID = {int(number)} GROUP BY 1, 2, 3"):
                if r["ID"] in out:
                    continue
                place = r["P"], r["S"], int(number)
                sums = [r["N"], *(r[c] or ZERO for c in "ABCEF")]
                old[place] = [a + b for a, b in zip(old.get(place, [0] * 6), sums)]
        new = {(p, s, k): list(rest) for p, s, k, *rest in self.new(
            "SELECT EXTRACT(YEAR FROM d.document_date)::int * 100 + EXTRACT(MONTH FROM d.document_date)::int, d.site_id, "
            "d.document_kind_id, COUNT(*), SUM(net_amount), SUM(vat_amount), SUM(gross_amount), SUM(cost_amount), "
            "SUM(l.retail_amount) FROM document_line l JOIN document d ON d.id = l.document_id GROUP BY 1, 2, 3")}
        for place in sorted(set(old) | set(new), key=str):
            for name, a, b in zip(names, old.get(place, [0] * 6), new.get(place, [0] * 6)):
                if a != b:
                    self.find("R4", "LOAD", f"period {place[0]}, site {place[1]}, kind {place[2]}",
                              f"{name}: ACIS {a}, new {b}")
        self.figures["totals"] = {"groups": len(old), "gross": str(sum((v[3] for v in new.values()), ZERO))}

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
                fine = self.noted(table, row["ID"])
        else:
            fine = mine == old or old is None and mine == 0
        if not fine:
            self.find("R5", "LOAD", f"{table} {row['ID']}", f"{column}: ACIS {old!r}, new {mine!r}")

    def noted(self, table, number):
        return bool(self.new("SELECT 1 FROM import_issue WHERE source_table = %s AND source_id = %s AND code IN "
                             "('COUNTER_SITE_UNUSABLE', 'ADDRESS_OF_ANOTHER_PARTNER', 'PAYMENT_METHOD_UNKNOWN', "
                             "'LINE_TAX_UNKNOWN', 'GROUP_PARENT_BROKEN') LIMIT 1", (self.source.name(table), number)))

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
        reserving = {r["R"] for r in self.acis("SELECT OBJEKAT_ID_01_ZA_REZERVACIJE AS R FROM OBJEKAT") if r["R"]}
        count = 0
        for number, entry in self.crosswalk["document_kinds"].items():
            wanted = ", ".join(f"{sql} AS A{i}" for i, sql in enumerate(SIDES[entry["amounts"]]))
            for r in self.acis(f"SELECT D.ID, D.ULAZ, D.IZLAZ, D.KOLICINA, Z.DATUM_DOKUMENTA AS DAY_, D.PROD_CENA_SA_P AS RP, "
                               f"{wanted}, {rebates} FROM {{line}} D JOIN {{header}} Z ON Z.ID = D.ZAGLAVLJE_ID "
                               f"WHERE Z.VRSTA_DOKUMENTA_ID = {int(number)}"):
                mine = new.get(r["ID"])
                if mine is None:
                    continue  # R1 says why
                into, out = r["ULAZ"] or ZERO, r["IZLAZ"] or ZERO
                expected = {"direction": "IN" if into else "OUT" if out else "NONE",
                            "quantity": into or out or r["KOLICINA"] or ZERO,
                            **{name: r[f"A{i}"] or ZERO for i, name in enumerate(AMOUNT_NAMES)}}
                for name, value in expected.items():
                    count += 1
                    if mine[name] != value:
                        self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", f"{name}: ACIS {value}, new {mine[name]}")
                steps = {i: (r[f"PROC_RAB{i}"] or ZERO, r[f"VRED_RAB{i}"] or ZERO) for i in range(1, 6)}
                if {i: v for i, v in steps.items() if any(v)} != discounts[r["ID"]]:
                    self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", "discounts differ")
                self.effect(r, rule[r["ID"]], moved.get(r["ID"]), kept.get(r["ID"]), reserving,
                            r["A4"] if entry["flow"] == "REVALUE" else ZERO)
        return count

    def effect(self, r, rule, moved, kept, reserving, price_change):
        """Movement or reservation of one line. Shop prices are per piece, so value uses the entered quantity."""
        sign = (r["ULAZ"] or ZERO) - (r["IZLAZ"] or ZERO)
        want = held = None
        if rule["SITE"] in reserving:
            held = (rule["COUNTER"], rule["QUANTITY"]) if sign and rule["COUNTER"] else None
        elif rule["COUNTER"] and rule["COUNTER"] == rule["RESERVED_AT"]:
            pass
        elif sign or rule["CORRECTION"] or price_change:
            want = (rule["SITE"], rule["ITEM"], r["DAY_"], rule["QUANTITY"] if sign else ZERO,
                    (rule["COST"] + rule["CORRECTION"]).quantize(Decimal("0.0001"), ROUND_HALF_UP),
                    (sign * (r["RP"] or ZERO) if sign else price_change).quantize(Decimal("0.0001"), ROUND_HALF_UP))
        mine = moved and (moved["site_id"], moved["item_id"], moved["movement_date"], moved["quantity"],
                          moved["cost_amount"], moved["retail_amount"])
        if mine != want:
            self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", f"movement {mine}, expected {want}")
        if (kept and (kept["site_id"], kept["quantity"])) != held:
            self.find("R5", "LOAD", f"DNEVNIK {r['ID']}", f"reservation {kept}, expected {held}")

    def headers(self):
        new = {r["id"]: r for r in self.new_rows("document")}
        links = {(r["from_document_id"], r["to_document_id"]) for r in self.new_rows("document_link")}
        valuta, wanted = self.crosswalk["valuta"], set()
        rows = self.acis("SELECT ID, PREFIKS, BROJ_DOKUMENTA, SUFIKS, VALUTA_ID, KURS, ZAGLAVLJE_ID, DATUM_DOKUMENTA, "
                         "ROK_PLACANJA FROM {header}")
        for r in rows:
            mine = new.get(r["ID"])
            if mine is None:
                continue
            shown = "".join(str(r[c]).strip() for c in ("PREFIKS", "BROJ_DOKUMENTA", "SUFIKS") if r[c] is not None)
            days = r["ROK_PLACANJA"] or 0
            due = (mine["due_date"] - r["DATUM_DOKUMENTA"]).days if mine["due_date"] else 0
            for name, value, expected in (
                    ("number", mine["display_number"], shown or f"ACIS-{r['ID']}"),
                    ("currency", mine["currency_code"], valuta[str(r["VALUTA_ID"] or 0)]),
                    ("rate", mine["exchange_rate"], r["KURS"] if (r["KURS"] or 0) > 0 else 1),
                    ("status", mine["status"], "POSTED"), ("origin", mine["origin"], "MIGRATED"),
                    ("days to pay", due, days if 0 < days < 3660 else 0)):
                if value != expected:
                    self.find("R5", "LOAD", f"ZAGLAVLJE {r['ID']}", f"{name}: expected {expected}, new {value}")
            if r["ZAGLAVLJE_ID"] in new and r["ZAGLAVLJE_ID"] != r["ID"]:
                wanted.add((r["ID"], r["ZAGLAVLJE_ID"]))
        for pair in sorted(links ^ wanted):
            self.find("R5", "LOAD", f"document {pair[0]}", f"link to {pair[1]} is {'extra' if pair in links else 'missing'}")
        return 6 * len(new)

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
        changed = {n for (n,) in self.new("SELECT source_id FROM import_issue WHERE code LIKE 'ITEM_CODE%%'")}
        rows = self.source.table("ARTIKAL", "ID, SIFRA, ARTIKAL_VRSTA_ID")
        used = defaultdict(int)
        for r in rows:
            used[clean(r["SIFRA"])] += 1
        for r in rows:
            mine, code = items.get(r["ID"]), clean(r["SIFRA"])
            if mine is None:
                continue
            expect("kind", "ARTIKAL", r["ID"], mine["kind"], walk["item_kinds"].get(str(r["ARTIKAL_VRSTA_ID"])))
            if code and used[code] == 1:
                expect("code", "ARTIKAL", r["ID"], mine["code"], code)
            elif r["ID"] not in changed or not mine["code"].startswith(f"{code or 'ACIS'}~{r['ID']}"):
                self.find("R5", "LOAD", f"ARTIKAL {r['ID']}", f"code {mine['code']} was changed without a note")
        kinds = {r["id"]: r for r in self.new_rows("document_kind")}
        for number, entry in walk["document_kinds"].items():
            if int(number) in kinds:
                mine = kinds[int(number)]
                effect = {"875": "VALUE", "REVALUE": "RETAIL"}
                expect("kind", "VRSTA_DOKUMENTA", number, (mine["code"], mine["flow"], mine["stock_effect"]),
                       (entry["code"], entry["flow"], effect.get(number) or effect.get(entry["flow"], "QUANTITY")))
        rates = {r["tax_category_id"]: r for r in self.new_rows("tax_rate")}
        names = {r["id"]: r["code"] for r in self.new_rows("tax_category")}
        for r in self.source.table("TARIFA", "ID, STOPA1, STOPA2, STOPA3"):
            if r["ID"] in names:
                total = sum(r[c] or ZERO for c in ("STOPA1", "STOPA2", "STOPA3"))
                expect("rate", "TARIFA", r["ID"], (names[r["ID"]], rates[r["ID"]]["percent"] if r["ID"] in rates else None),
                       (walk["tax"][str(r["ID"])]["code"], total))
        sizes = {(r["item_id"], r["attribute_code"]): Decimal(r["attribute_value"]) for r in self.new_rows("item_attribute")}
        old = {}
        for r in self.source.table("ARTIKAL_DIMENZIJE", "ID, ARTIKAL_ID, DUZINA, SIRINA, VISINA"):
            if r["ID"] in self.mapped["ARTIKAL_DIMENZIJE"]:
                for column, code in (("DUZINA", "LENGTH"), ("SIRINA", "WIDTH"), ("VISINA", "HEIGHT")):
                    if r[column]:
                        old[r["ARTIKAL_ID"], code] = r[column]
        for place in sorted(set(old) | set(sizes)):
            expect("dimension", "ARTIKAL", place, sizes.get(place), old.get(place))
        lists = {r["partner_id"]: r for r in self.new_rows("partner_price_list")}
        names = {r["id"]: r["code"] for r in self.new_rows("price_list")}
        for r in self.source.table("POSLOVNI_PARTNER", "ID, CENOVNIK_ID, RANG_CENE_U_CENOVNIKU"):
            wanted = r["CENOVNIK_ID"] in self.mapped[self.source.name("CENOVNIK")]
            mine = lists.get(r["ID"])
            expect("price list", "POSLOVNI_PARTNER", r["ID"], mine and (names[mine["price_list_id"]], mine["tier"]),
                   (f"PARTNER-{r['CENOVNIK_ID']}", r["RANG_CENE_U_CENOVNIKU"] or 1) if wanted else None)
        for r in self.new("SELECT s.site_id, p.code FROM site_price_list s JOIN price_list p ON p.id = s.price_list_id"):
            expect("price list", "OBJEKAT", r[0], r[1], f"SITE-{r[0]}")

    # -- R6: prices --------------------------------------------------------------------------------
    def prices(self):
        """Newest price of each site: new database, ACIS price lists, and what ACIS copied into the stock table."""
        columns = [f"CENOVNIK_CENA{t}_{s}" for t in ("", "_2", "_3") for s in ("BEZ_P", "SA_P")]
        new = defaultdict(dict)
        for site, item, tier, net, gross, currency in self.new(
                "SELECT DISTINCT ON (s.site_id, e.item_id, e.tier) s.site_id, e.item_id, e.tier, e.price_net, "
                "e.price_gross, e.currency_code FROM price_list_entry e JOIN site_price_list s USING (price_list_id) "
                "ORDER BY s.site_id, e.item_id, e.tier, e.valid_from DESC"):
            new[site, item][tier] = net, gross, currency
        foreign = self.crosswalk["foreign_price_list_currency"]
        base = self.crosswalk["company"]["base_currency"]
        by_all, by_loaded, held = {}, {}, set()
        lists, lines = (self.held[self.source.name(t)] for t in ("CENOVNIK", "CENOVNIK_DNEVNIK"))
        for r in self.acis(f"SELECT C.OBJEKAT_ID, C.DATUM, C.STRANA_VALUTA AS F, P.ID AS LINE, P.CENOVNIK_ID, P.ARTIKAL_ID, "
                           f"{', '.join('P.' + c.removeprefix('CENOVNIK_') for c in columns)} FROM {{prices}} C "
                           "JOIN {price_lines} P ON P.CENOVNIK_ID = C.ID WHERE C.DATUM IS NOT NULL "
                           "ORDER BY C.DATUM, C.ID, P.ID DESC"):  # ACIS: the latest date, then the highest list
            place = r["OBJEKAT_ID"], r["ARTIKAL_ID"]
            price = {t + 1: (r[columns[2 * t].removeprefix("CENOVNIK_")] or ZERO,
                             r[columns[2 * t + 1].removeprefix("CENOVNIK_")] or ZERO, foreign if r["F"] == 1 else base)
                     for t in range(3)}
            by_all[place] = price
            if r["CENOVNIK_ID"] in lists or lines.get(r["LINE"], "PRICE_REPLACED_SAME_DAY") != "PRICE_REPLACED_SAME_DAY":
                held.add(place)
            else:
                by_loaded[place] = price
        for place in sorted(set(new) | set(by_loaded), key=str):
            if new.get(place) != by_loaded.get(place):
                self.find("R6", "LOAD", f"site {place[0]}, item {place[1]}",
                          f"price lists {by_loaded.get(place)}, new {new.get(place)}".replace("Decimal", ""))
        for place in sorted(held, key=str):
            if by_all[place] != by_loaded.get(place):
                self.find("R6", "HELD", f"site {place[0]}, item {place[1]}", "the newest price is on a list that was held back")
        same, seen = 0, set()
        nothing = {t: (ZERO, ZERO, base) for t in (1, 2, 3)}
        for r in self.acis(f"SELECT OBJEKAT_ID, ARTIKAL_ID, CENA_IZ_CENOVNIKA_DRUGA_VALUTA AS F, {', '.join(columns)} "
                           "FROM {stock} ORDER BY ID"):
            place = r["OBJEKAT_ID"], r["ARTIKAL_ID"]
            if place in seen:
                continue
            seen.add(place)
            old = {t + 1: (r[columns[2 * t]] or ZERO, r[columns[2 * t + 1]] or ZERO, foreign if r["F"] == 1 else base)
                   for t in range(3)}
            if old == by_all.get(place, nothing):
                same += 1
            else:
                self.find("R6", "ACIS", f"site {place[0]}, item {place[1]}",
                          f"stock table {old}, price lists {by_all.get(place)}".replace("Decimal", ""))
        partner = {(p, i, t): (n, g) for p, i, t, n, g in self.new(
            "SELECT p.partner_id, e.item_id, e.tier, e.price_net, e.price_gross FROM partner_price_list p "
            "JOIN price_list_entry e USING (price_list_id)")}
        old = {}
        for r in self.acis("SELECT B.ID AS B, C.ARTIKAL_ID AS I, C.* FROM POSLOVNI_PARTNER B JOIN {price_lines} C "
                           "ON C.CENOVNIK_ID = B.CENOVNIK_ID WHERE B.CENOVNIK_ID > 0"):
            if r["CENOVNIK_ID"] not in self.held[self.source.name("CENOVNIK")] and r["I"] in self.mapped["ARTIKAL"]:
                for tier, column in ((1, "CENA"), (2, "CENA_2"), (3, "CENA_3")):
                    old[r["B"], r["I"], tier] = r[column + "_BEZ_P"] or ZERO, r[column + "_SA_P"] or ZERO
        for place in sorted(set(old) | set(partner)):
            if old.get(place) != partner.get(place):
                self.find("R6", "LOAD", f"partner {place[0]}, item {place[1]}, price {place[2]}",
                          f"ACIS {old.get(place)}, new {partner.get(place)}")
        self.figures["prices"] = {"places": len(new), "stock_rows_equal": same, "partner_prices": len(old)}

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
            "movement date is not the document date": """
                SELECT m.document_id, m.id FROM stock_movement m JOIN document d ON d.id = m.document_id
                WHERE m.movement_date <> d.document_date"""}
        for what, sql in checks.items():
            for row in self.new(sql):
                self.find("R7", "LOAD", str(row), what)

    # -- R8: what the loader itself could not decide -----------------------------------------------
    def issues(self):
        for severity, code, table, number, detail in self.new(
                "SELECT severity, code, source_table, source_id, detail FROM import_issue "
                "WHERE severity IN ('BLOCK', 'REVIEW') ORDER BY code, source_id"):
            self.find("R8", "HELD" if severity == "BLOCK" else "REVIEW", f"{table} {number}", f"{code} {detail}")
        self.figures["issues"] = {f"{s} {c}": n for s, c, n in self.new(
            "SELECT severity, code, COUNT(*) FROM import_issue GROUP BY 1, 2 ORDER BY 1, 2")}

    def unmapped(self):
        """Columns that hold data but are not carried over, so nobody finds out after the switch."""
        by_table = defaultdict(list)
        for r in mapping("open", "later", "drop_candidate"):
            by_table[r["source_table"]].append(r["source_column"])
        used = {}
        for table, columns in by_table.items():
            large = self.blobs(table)
            columns = [c for c in columns if c not in large]
            for start in range(0, len(columns), 60):
                part = columns[start:start + 60]
                row = self.acis("SELECT " + ", ".join(f"COUNT(DISTINCT {c}) AS N{i}, MAX({c}) AS V{i}"
                                                      for i, c in enumerate(part)) + f" FROM {self.source.name(table)}")[0]
                used.update({f"{table}.{c}": row[f"N{i}"] for i, c in enumerate(part)
                             if row[f"N{i}"] > 1 or row[f"N{i}"] == 1 and clean(row[f"V{i}"]) not in (None, 0)})
        self.figures["columns_with_data_not_carried"] = used

    def blobs(self, table):
        return {r["N"].strip() for r in self.source.rows(
            "SELECT R.RDB$FIELD_NAME AS N FROM RDB$RELATION_FIELDS R JOIN RDB$FIELDS F "
            "ON F.RDB$FIELD_NAME = R.RDB$FIELD_SOURCE WHERE R.RDB$RELATION_NAME = ? AND F.RDB$FIELD_TYPE = 261", (table,))}

    def run(self):
        for check in (self.rows, self.stock, self.totals, self.fields, self.masters, self.prices,
                      self.inside, self.issues, self.unmapped):
            check()
        count = {c: sum(f["class"] == c for f in self.findings) for c in CLASSES}
        blocked = self.new("SELECT COUNT(*) FROM import_issue WHERE severity = 'BLOCK'")[0][0]
        return {"posting_set": self.source.set, "count": count, "blocked": blocked,
                "loaded_correctly": count["LOAD"] == 0, "nothing_held_back": blocked == 0,
                "figures": self.figures, "findings": self.findings}


def reconcile(source_path, database, port, crosswalk_path):
    crosswalk = json.loads(crosswalk_path.read_text(encoding="utf-8"))
    source = Source(source_path)
    try:
        with open_target(port, database) as target:
            target.read_only = True
            return Reconciliation(source, target, crosswalk).run()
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
