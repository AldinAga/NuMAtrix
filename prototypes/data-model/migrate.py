"""Load one posting set of the invented ACIS sample into an empty NexORIS model.

    python migrate.py SOURCE.fdb DATABASE [--port 5490] [--crosswalk FILE]

Everything happens in one transaction. A row whose meaning is not known is held back together with
its document and is listed; it is never guessed and never dropped silently. Rules: ADR-0023 and
docs/database/new-model/MIGRATION-MAPPING.md.
"""
import argparse
import datetime as dt
import hashlib
import json
import re
from collections import Counter, defaultdict
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

from common import HERE, LOOKUP_TABLES, MASTER_TABLES, SET_TABLES, Source, mapping, open_target

FOUR = Decimal("0.0001")
LINE_TABLE = 3  # DNEVNIK, the only line table that ACIS counts in stock
LOSSY = re.compile(r"[\ufffd\x00]|\?\w|\w\?")  # a letter that a character set could not hold
AMOUNTS = {  # which ACIS columns are the document's own amounts: list prices, then net, VAT, gross
    "FAK": ("FAK_CENA_BEZ_P", "FAK_CENA_SA_P", "FAK_V_BEZRAB_BEZP", "PLACENI_PDV_ZBIRNO", "FAK_V_BEZRAB_SAP"),
    "COST": ("NAB_CENA_BEZ_P", "NAB_CENA_SA_P", "NAB_VRED_BEZ_P", "PLACENI_PDV_ZBIRNO", "NAB_VRED_SA_P"),
    "PROD": ("PROD_CENA_BEZ_P", "PROD_CENA_SA_P", "PROD_V_BEZRAB_BEZP", "OBRACUNATI_PDV_ZBIRNO", "PROD_V_BEZRAB_SAP"),
}


def number(value):
    return Decimal(0) if value is None else Decimal(value)


def text(value):
    value = (value or "").replace("\x00", "").strip()  # PostgreSQL has no place for a zero byte
    return value or None


def key(value):
    """ACIS writes both NULL and 0 for 'none'."""
    return value or None


def unique_codes(rows, column, limit):
    """Code for each row ID. A blank or repeated one gets ~ and the ACIS key, within the length of the field."""
    codes = {row["ID"]: text(row[column]) for row in rows}
    used = Counter(codes.values())
    taken = {code for code, n in used.items() if n == 1}
    result = {}
    for number_, code in codes.items():
        if code is None or used[code] > 1:
            tail = f"~{number_}"
            code = (code or "ACIS")[:limit - len(tail)] + tail
            while code in taken:
                tail += "~"
                code = code[:limit - len(tail)] + tail
            taken.add(code)
        result[number_] = code
    return result


class Loader:
    def __init__(self, source, crosswalk):
        self.source, self.crosswalk = source, crosswalk
        self.out = defaultdict(list)      # target table -> rows as dictionaries
        self.map, self.held = {}, {}      # (source table, id) -> target, or the reason it was held back
        self.issues = []
        self.percent = {}                 # tax category -> rate
        columns = defaultdict(list)  # only what the mapping lists: using another column is an error here
        for r in mapping("mapped", "read"):
            columns[r["source_table"]].append(r["source_column"])
        self.data = {t: source.table(t, ", ".join(columns[t])) for t in (*MASTER_TABLES, *LOOKUP_TABLES, *SET_TABLES)}

    def issue(self, severity, code, table, row_id, detail=""):
        self.issues.append((severity, code, self.source.name(table), row_id, detail.replace("\x00", "")[:500]))

    def hold(self, table, row_id, code, detail="", severity="BLOCK"):
        if (table, row_id) not in self.held:
            self.held[table, row_id] = code
            self.issue(severity, code, table, row_id, detail)

    def put(self, table, row_id, target, **values):
        self.out[target].append(values)
        self.map.setdefault((table, row_id), (target, values.get("id", row_id)))

    def known(self, table, row_id):
        return (table, row_id) in self.map

    def look(self):
        """Every text and yes/no mark that was loaded, whatever table it is in."""
        for r in mapping("mapped"):
            if r["rule"] in ("flag", "not_flag"):
                table, column = r["source_table"], r["source_column"]
                for row in self.data[table]:
                    if row[column] not in (None, 0, 1) and self.known(table, row["ID"]):
                        self.issue("REVIEW", "FLAG_UNUSUAL", table, row["ID"], f"{column} {row[column]}")
            if r["rule"] == "text" or (r["source_table"], r["source_column"]) == ("ARTIKAL", "SIFRA"):
                table, column = r["source_table"], r["source_column"]
                for row in self.data[table]:
                    if row[column] and LOSSY.search(row[column]) and self.known(table, row["ID"]):
                        self.issue("REVIEW", "TEXT_MAY_BE_DAMAGED", table, row["ID"], f"{column}: {row[column]}")

    def named(self, table, row, column="NAZIV"):
        name = text(row[column])
        if name is None:
            self.issue("REVIEW", "NAME_BLANK", table, row["ID"], column)
        return name or f"ACIS-{row['ID']}"

    def recode(self, table, column, limit):
        codes = unique_codes(self.data[table], column, limit)
        for row in self.data[table]:
            old, new = text(row[column]), codes[row["ID"]]
            if old != new:
                self.issue("FIX", "CODE_REPEATED" if old else "CODE_BLANK", table, row["ID"], f"{old or ''} became {new}")
        return codes

    # -- master data ---------------------------------------------------------------------------
    def masters(self):
        walk = self.crosswalk
        for code, name in walk["currencies"].items():
            self.out["currency"].append({"code": code, "name": name})
        self.out["company"].append({"id": 1, **walk["company"]})
        codes = self.recode("JEDINICA_MERE", "OZNAKA", 10)
        for row in self.data["JEDINICA_MERE"]:
            self.put("JEDINICA_MERE", row["ID"], "unit", id=row["ID"], code=codes[row["ID"]],
                     name=self.named("JEDINICA_MERE", row, "OPIS"))
        for row in self.data["TARIFA"]:
            tax = walk["tax"].get(str(row["ID"]))
            total = sum(number(row[c]) for c in ("STOPA1", "STOPA2", "STOPA3"))
            if not tax or Decimal(tax["percent"]) != total:
                self.hold("TARIFA", row["ID"], "TAX_NOT_IN_CROSSWALK", f"rate {total}")
                continue
            self.percent[row["ID"]] = total
            self.put("TARIFA", row["ID"], "tax_category", id=row["ID"], code=tax["code"], name=tax["name"])
            self.out["tax_rate"].append({"tax_category_id": row["ID"], "valid_from": tax["valid_from"], "percent": total})
        for row in self.data["NACIN_PLACANJA"]:
            self.put("NACIN_PLACANJA", row["ID"], "payment_method", id=row["ID"], code=str(row["ID"]),
                     name=self.named("NACIN_PLACANJA", row), is_cash=row["GOTOVINA"] == 1)
        for row in self.data["OBJEKAT"]:
            site_kind = walk["site_kinds"].get(str(row["VRSTA_OBJEKTA_ID"]))
            if not site_kind:
                self.hold("OBJEKAT", row["ID"], "SITE_KIND_NOT_IN_CROSSWALK", str(row["VRSTA_OBJEKTA_ID"]))
                continue
            self.put("OBJEKAT", row["ID"], "site", id=row["ID"], company_id=1, code=str(row["ID"]),
                     name=self.named("OBJEKAT", row), kind=site_kind, is_active=row["NE_KORISTI_SE"] != 1,
                     allow_negative=row["DOZVOLJENO_NEGATIVNO_STANJE"] == 1)
        self.groups()
        self.items()
        self.partners()
        for row in self.data["VRSTA_DOKUMENTA"]:
            if row["TABELA_VRSTA_ID"] != LINE_TABLE:
                self.hold("VRSTA_DOKUMENTA", row["ID"], "LINES_IN_ANOTHER_TABLE", text(row["NAZIV"]) or "", "REVIEW")
                continue
            entry = walk["document_kinds"].get(str(row["ID"]))
            if not entry:
                self.hold("VRSTA_DOKUMENTA", row["ID"], "DOCUMENT_KIND_NOT_IN_CROSSWALK", text(row["NAZIV"]) or "")
                continue
            effect = "VALUE" if row["ID"] == 875 else "RETAIL" if entry["flow"] == "REVALUE" else "QUANTITY"
            self.put("VRSTA_DOKUMENTA", row["ID"], "document_kind", id=row["ID"], code=entry["code"],
                     name=entry["name"], flow=entry["flow"], stock_effect=effect)

    def groups(self):
        parents = {row["ID"]: key(row["ARTIKAL_GRUPA_NAD_ID"]) for row in self.data["ARTIKAL_GRUPA"]}
        waiting = list(self.data["ARTIKAL_GRUPA"])
        while waiting:  # parents first
            ready = [r for r in waiting if parents[r["ID"]] not in parents
                     or self.known("ARTIKAL_GRUPA", parents[r["ID"]])]
            broken = not ready
            if broken:  # only a circle is left, perhaps with groups under it: open the circle at one place
                node, seen = waiting[0]["ID"], set()
                while node not in seen:
                    seen.add(node)
                    node = parents[node]
                ready = [r for r in waiting if r["ID"] == node]
            for row in ready:
                parent = parents[row["ID"]]
                if broken or parent and parent not in parents:
                    self.issue("REVIEW", "GROUP_PARENT_BROKEN", "ARTIKAL_GRUPA", row["ID"], str(parent))
                    parent = None
                self.put("ARTIKAL_GRUPA", row["ID"], "item_group", id=row["ID"], parent_id=parent,
                         name=self.named("ARTIKAL_GRUPA", row))
            waiting = [r for r in waiting if not self.known("ARTIKAL_GRUPA", r["ID"])]

    def items(self):
        codes = self.recode("ARTIKAL", "SIFRA", 50)
        for row in self.data["ARTIKAL"]:
            number_ = row["ID"]
            code = codes[number_]
            if not self.known("JEDINICA_MERE", row["JEDINICA_MERE_ID"]):
                self.hold("ARTIKAL", number_, "ITEM_WITHOUT_UNIT")
                continue
            item_kind = self.crosswalk["item_kinds"].get(str(row["ARTIKAL_VRSTA_ID"]))
            if not item_kind:
                self.hold("ARTIKAL", number_, "ITEM_KIND_NOT_IN_CROSSWALK", str(row["ARTIKAL_VRSTA_ID"]))
                continue
            group = key(row["ARTIKAL_GRUPA_ID"])
            self.put("ARTIKAL", number_, "item", id=number_, code=code, name=self.named("ARTIKAL", row),
                     description=text(row["NAZIV_PRODUZENI"]), kind=item_kind, unit_id=row["JEDINICA_MERE_ID"],
                     item_group_id=group if self.known("ARTIKAL_GRUPA", group) else None,
                     is_active=row["NE_KORISTI_SE"] != 1)
        self.item_details()

    def item_details(self):
        def owner(table, row):
            if self.known("ARTIKAL", row["ARTIKAL_ID"]):
                return True
            self.hold(table, row["ID"], "ITEM_NOT_LOADED", str(row["ARTIKAL_ID"]))

        barcodes = set()
        for row in self.data["ARTIKAL_BARKOD"]:
            if text(row["BARKOD"]) is None or row["NE_KORISTI_SE"] == 1:
                self.hold("ARTIKAL_BARKOD", row["ID"], "BARCODE_RETIRED", severity="INFO")
            elif text(row["BARKOD"]) in barcodes:
                self.hold("ARTIKAL_BARKOD", row["ID"], "BARCODE_REPEATED", text(row["BARKOD"]))
            elif owner("ARTIKAL_BARKOD", row):
                barcodes.add(text(row["BARKOD"]))
                self.put("ARTIKAL_BARKOD", row["ID"], "item_barcode", barcode=text(row["BARKOD"]),
                         item_id=row["ARTIKAL_ID"], is_primary=row["PODRAZUMVENA_VREDNOST"] == 1)
        dates = set()
        for row in self.data["ARTIKAL_TARIFA"]:
            if not owner("ARTIKAL_TARIFA", row):
                continue
            place = row["ARTIKAL_ID"], row["OD_DATUMA"]
            if not self.known("TARIFA", row["TARIFA_ID"]) or row["OD_DATUMA"] is None or place in dates:
                self.hold("ARTIKAL_TARIFA", row["ID"], "ITEM_TAX_UNCLEAR", f"item {row['ARTIKAL_ID']}")
                continue
            dates.add(place)
            self.put("ARTIKAL_TARIFA", row["ID"], "item_tax", item_id=place[0], valid_from=place[1],
                     tax_category_id=row["TARIFA_ID"])
        for item in {i for (t, i) in self.map if t == "ARTIKAL"} - {i for i, _ in dates}:
            self.issue("REVIEW", "ITEM_WITHOUT_TAX", "ARTIKAL", item)
        packed = set()
        for row in self.data["ARTIKAL_PAKOVANJA"]:
            if not owner("ARTIKAL_PAKOVANJA", row):
                continue
            if row["ARTIKAL_ID"] in packed or number(row["U_JEDINICI_MERE"]) <= 0:
                self.hold("ARTIKAL_PAKOVANJA", row["ID"], "PACKAGING_REPEATED" if row["ARTIKAL_ID"] in packed
                          else "PACKAGING_EMPTY", severity="BLOCK" if row["ARTIKAL_ID"] in packed else "INFO")
                continue
            packed.add(row["ARTIKAL_ID"])
            self.put("ARTIKAL_PAKOVANJA", row["ID"], "item_packaging", item_id=row["ARTIKAL_ID"],
                     pieces_per_unit=row["U_JEDINICI_MERE"])
        sizes = {"DUZINA": ("LENGTH", "Length"), "SIRINA": ("WIDTH", "Width"), "VISINA": ("HEIGHT", "Height")}
        for code, name in sizes.values():
            self.out["attribute_def"].append({"code": code, "name": name, "unit_text": None})  # unit: open question
        measured = set()
        for row in self.data["ARTIKAL_DIMENZIJE"]:
            if not owner("ARTIKAL_DIMENZIJE", row):
                continue
            if row["ARTIKAL_ID"] in measured:
                self.hold("ARTIKAL_DIMENZIJE", row["ID"], "DIMENSIONS_REPEATED")
                continue
            measured.add(row["ARTIKAL_ID"])
            self.map["ARTIKAL_DIMENZIJE", row["ID"]] = ("item_attribute", row["ARTIKAL_ID"])
            for column, (code, _) in sizes.items():
                if number(row[column]):
                    self.out["item_attribute"].append({"item_id": row["ARTIKAL_ID"], "attribute_code": code,
                                                       "attribute_value": format(row[column].normalize(), "f")})

    def partners(self):
        for row in self.data["PP_GRUPA"]:
            self.put("PP_GRUPA", row["ID"], "partner_group", id=row["ID"], name=self.named("PP_GRUPA", row))
        for row in self.data["POSLOVNI_PARTNER"]:
            for column in ("U_PDVU", "STRANI"):
                if row[column] is None:
                    self.issue("REVIEW", "PARTNER_FLAG_UNKNOWN", "POSLOVNI_PARTNER", row["ID"], f"{column} taken as no")
            group = key(row["PP_GRUPA_ID"])
            if group and not self.known("PP_GRUPA", group):
                self.issue("REVIEW", "PARTNER_GROUP_UNKNOWN", "POSLOVNI_PARTNER", row["ID"], str(group))
                group = None
            self.put("POSLOVNI_PARTNER", row["ID"], "partner", id=row["ID"], code=str(row["ID"]),
                     name=self.named("POSLOVNI_PARTNER", row), tax_number=text(row["PIB"]),
                     registration_number=text(row["MATICNI_BROJ"]), partner_group_id=group, is_vat_registered=row["U_PDVU"] == 1,
                     is_foreign=row["STRANI"] == 1, is_farmer=row["POLJOPRIVREDNIK"] == 1,
                     is_active=row["NE_KORISTI_SE"] != 1)
        for row in self.data["PP_OBJEKAT"]:
            if not self.known("POSLOVNI_PARTNER", row["PP_ID"]):
                self.hold("PP_OBJEKAT", row["ID"], "PARTNER_NOT_LOADED", str(row["PP_ID"]))
                continue
            self.put("PP_OBJEKAT", row["ID"], "partner_address", id=row["ID"], partner_id=row["PP_ID"],
                     name=self.named("PP_OBJEKAT", row))

    # -- prices --------------------------------------------------------------------------------
    def prices(self):
        lists = {row["ID"]: row for row in self.data["CENOVNIK"]}
        owners, ranked, tiers = [], [], {}
        for partner in self.data["POSLOVNI_PARTNER"]:
            rank = partner["RANG_CENE_U_CENOVNIKU"] or 0
            if rank == 1 or rank > 3:  # ACIS then reads no list price at all (BR-PRC-008)
                self.issue("REVIEW", "PARTNER_PRICE_RANK_UNCLEAR", "POSLOVNI_PARTNER", partner["ID"],
                           f"rank {rank}, price list {partner['CENOVNIK_ID']} not assigned")
                continue
            tiers[partner["ID"]] = max(rank, 1)
            if key(partner["CENOVNIK_ID"]):
                owners.append(partner)
            elif rank > 1:
                ranked.append(partner["ID"])
        by_method = self.source.rows("SELECT ID FROM PARAMETAR WHERE ID IN (171, 172) AND VREDNOST = 1")
        own = sorted({p["CENOVNIK_ID"] for p in owners})
        good = {}
        for number_, row in lists.items():
            if by_method:
                self.hold("CENOVNIK", number_, "PRICE_LISTS_BY_PAYMENT_METHOD", f"method {row['NACIN_PLACANJA_ID']}")
            elif row["NE_KORISTITI_SE_U_DOKUMENTU"] != 0:  # ACIS asks for 0, so an empty mark counts as well
                self.hold("CENOVNIK", number_, "PRICE_LIST_NOT_FOR_USE", severity="REVIEW")
            elif row["ZA_ARTIKAL_POD"] != 0:
                self.hold("CENOVNIK", number_, "PRICE_LIST_FOR_SUBITEMS")
            elif row["DATUM"] is None or not self.known("OBJEKAT", row["OBJEKAT_ID"]):
                self.hold("CENOVNIK", number_, "PRICE_LIST_WITHOUT_SITE_OR_DATE")
            else:
                good[number_] = row
        targets = {}
        for site in sorted({row["OBJEKAT_ID"] for row in good.values()}):
            targets["SITE", site] = len(targets) + 1
            self.out["price_list"].append({"id": targets["SITE", site], "code": f"SITE-{site}", "name": f"Site {site}"})
            self.out["site_price_list"].append({"site_id": site, "price_list_id": targets["SITE", site]})
            for partner in ranked:
                self.out["partner_price_list"].append({"partner_id": partner, "site_id": site, "tier": tiers[partner],
                                                       "price_list_id": targets["SITE", site]})
        for number_ in own:
            if number_ in good:
                targets["OWN", number_] = len(targets) + 1
                self.out["price_list"].append({"id": targets["OWN", number_], "code": f"PARTNER-{number_}",
                                               "name": f"Partner price list {number_}"})
        for number_, row in good.items():
            self.map["CENOVNIK", number_] = ("price_list", targets["SITE", row["OBJEKAT_ID"]])
        for partner in owners:
            if partner["CENOVNIK_ID"] not in good:
                self.issue("REVIEW", "PARTNER_PRICE_LIST_NOT_LOADED", "POSLOVNI_PARTNER", partner["ID"])
                continue
            self.out["partner_price_list"].append({"partner_id": partner["ID"],
                                                   "site_id": good[partner["CENOVNIK_ID"]]["OBJEKAT_ID"], "tier": tiers[partner["ID"]],
                                                   "price_list_id": targets["OWN", partner["CENOVNIK_ID"]]})
        newest, own_rows, usable = {}, {}, []
        for row in self.data["CENOVNIK_DNEVNIK"]:
            header = good.get(row["CENOVNIK_ID"])
            if not header or row["ARTIKAL_POD_ID"] != 0 or not self.known("ARTIKAL", row["ARTIKAL_ID"]):
                self.hold("CENOVNIK_DNEVNIK", row["ID"], "PRICE_NOT_LOADED", f"list {row['CENOVNIK_ID']}",
                          "INFO" if not header else "BLOCK")
                continue
            usable.append(row)
            place = header["OBJEKAT_ID"], row["ARTIKAL_ID"], header["DATUM"]
            # when ACIS prices a sale, the higher list number wins on the same day. It sets no order for equal
            # numbers; in the trial it took the list with the lower ID
            if place not in newest or self.strength(good, row) > self.strength(good, newest[place]):
                newest[place] = row
            if ("OWN", row["CENOVNIK_ID"]) in targets:
                own_rows.setdefault((row["CENOVNIK_ID"], row["ARTIKAL_ID"]), row)
        for (site, _, _), row in newest.items():
            self.price(row, good[row["CENOVNIK_ID"]], targets["SITE", site])
        for (number_, _), row in own_rows.items():
            self.price(row, good[number_], targets["OWN", number_])
        for row in usable:
            if not self.known("CENOVNIK_DNEVNIK", row["ID"]):
                header = good[row["CENOVNIK_ID"]]
                winner = newest[header["OBJEKAT_ID"], row["ARTIKAL_ID"], header["DATUM"]]
                same = self.prices_of(row, header) == self.prices_of(winner, good[winner["CENOVNIK_ID"]])
                self.hold("CENOVNIK_DNEVNIK", row["ID"], "PRICE_REPLACED_SAME_DAY",
                          f"list {winner['CENOVNIK_ID']}, line {winner['ID']} was taken", "INFO" if same else "REVIEW")

    @staticmethod
    def strength(lists, row):
        number_ = lists[row["CENOVNIK_ID"]]["BROJ_CENOVNIKA"]
        return number_ is not None, number_ or 0, -row["CENOVNIK_ID"]

    def prices_of(self, row, header):
        currency = self.crosswalk["foreign_price_list_currency"] if header["STRANA_VALUTA"] == 1 \
            else self.crosswalk["company"]["base_currency"]
        return [(tier, currency, number(row[column + "_BEZ_P"]), number(row[column + "_SA_P"]))
                for tier, column in ((1, "CENA"), (2, "CENA_2"), (3, "CENA_3"))]

    def price(self, row, header, target):
        for tier, currency, net, gross in self.prices_of(row, header):
            self.out["price_list_entry"].append({
                "price_list_id": target, "item_id": row["ARTIKAL_ID"], "tier": tier, "valid_from": header["DATUM"],
                "currency_code": currency, "price_net": net, "price_gross": gross})
        self.map.setdefault(("CENOVNIK_DNEVNIK", row["ID"]), ("price_list_entry", target))

    # -- special offers and prices per customer -----------------------------------------------------
    def promotions(self):
        """Kinds, holders and conditions as in BR-PRC-002 to 005. What the model cannot say is held back."""
        self.kinds = {row["ID"]: row["PRIORITET"] for row in self.data["VRSTA_AKCIJE"]}
        self.conditions = {row["ID"]: row for row in self.data["AKCIJA_USLOV"]}
        setting = {r["ID"]: r["VREDNOST"] for r in self.source.rows(
            "SELECT ID, VREDNOST FROM PARAMETAR WHERE ID IN (122, 170, 520) ORDER BY ID")}
        self.conditions_on = setting.get(122) == 1
        headers = {row["ID"]: row for row in self.data["AKCIJA_IZLAZ"]}
        first, places = {}, defaultdict(list)
        for row in self.data["AKCIJA_IZLAZ_DNEVNIK"]:
            header = headers.get(row["AKCIJA_ID"])
            problem = self.promotion_problem(header, row) if header else ("BLOCK", "PROMOTION_REFERENCE_UNKNOWN", "header")
            if problem:
                severity, code, detail = problem
                self.hold("AKCIJA_IZLAZ_DNEVNIK", row["ID"], code, detail, severity)
                continue
            rule = self.promotion(header, row)
            place = tuple(rule[c] for c in ("site_id", "partner_id", "partner_group_id", "scope", "item_id", "item_group_id",
                                            "payment_method_id", "decided_on"))
            for other in places[place]:
                if other["valid_from"] <= rule["valid_to"] and rule["valid_from"] <= other["valid_to"]:
                    self.issue("REVIEW", "PROMOTION_SAME_DAY", "AKCIJA_IZLAZ_DNEVNIK", row["ID"],
                               f"line {other['id']} was decided on the same day; ACIS sets no order between them")
                    break
            places[place].append(rule)
            first.setdefault(row["AKCIJA_ID"], row["ID"])
        for number_ in headers:
            if number_ in first:
                self.map["AKCIJA_IZLAZ", number_] = ("price_rule", first[number_])
            else:
                self.hold("AKCIJA_IZLAZ", number_, "PROMOTION_WITHOUT_USABLE_LINES", severity="INFO")
        if first:
            for number_, usual in ((170, 1), (520, 0)):
                if number_ in setting and (setting[number_] or 0) != usual:
                    self.issue("REVIEW", "PROMOTION_ORDER_UNUSUAL", "PARAMETAR", number_, f"value {setting[number_]}")

    def promotion_problem(self, header, row):
        """The first reason why a promotion cannot be loaded, or can never apply in ACIS."""
        holder, kind = header["NOSIOC_AKCIJE"], header["VRSTA_AKCIJE_ID"]
        condition = self.conditions.get(header["AKCIJA_USLOV_ID"])
        never = "PROMOTION_NEVER_USED"
        if holder not in (1, 3, 4):
            return "BLOCK", "PROMOTION_FOR_OTHER_HOLDER", f"holder kind {holder}"  # inner site, contact, group of contacts
        if kind in (7, 8, 9):
            return "REVIEW", never, f"kind {kind} is not looked up"
        if kind not in (1, 5, 10) or self.kinds.get(kind) != kind:
            return "BLOCK", "PROMOTION_FOR_OTHER_ITEMS", f"kind {kind}, priority {self.kinds.get(kind)}"
        if not condition:
            return "BLOCK", "PROMOTION_CONDITION_UNCLEAR", str(header["AKCIJA_USLOV_ID"])
        if condition["ID"] != 1:
            if not self.conditions_on or not (condition["USLOV_VREDNOST_ID"] or 0) > 0:
                return "REVIEW", never, "its condition is switched off"
            if text(condition["TABELA_ZA_USLOV"]) != "NACIN_PLACANJA":
                return "BLOCK", "PROMOTION_CONDITION_UNCLEAR", text(condition["TABELA_ZA_USLOV"]) or ""
        elif key(condition["USLOV_VREDNOST_ID"]):
            return "BLOCK", "PROMOTION_CONDITION_UNCLEAR", "the general condition has a value"
        limits = [row[c] for c in ("OD_KOLICINE", "DO_KOLICINE", "OD_IZNOSA", "DO_IZNOSA")]
        if any(limits):
            return "BLOCK", "PROMOTION_BY_QUANTITY_OR_AMOUNT", " ".join(map(str, limits))
        period = [row[c] for c in ("POCETAK_AKCIJE", "OD_VREMENA", "KRAJ_AKCIJE", "DO_VREMENA")]
        if None in limits or None in period or dt.datetime.combine(*period[2:]) < dt.datetime.combine(*period[:2]):
            return "REVIEW", never, "no valid period or an empty limit"
        values = [number(row[c]) for c in ("CENA_BEZ_P", "CENA_SA_P", "RABAT", "RABAT_2", "RABAT_3", "RABAT_4", "RABAT_5")]
        if min(values) < 0 or max(values[2:]) > 100 or header["DATUM"] is None:
            return "BLOCK", "PROMOTION_VALUE_UNCLEAR", " ".join(map(str, values))
        if not any(values):
            return "REVIEW", never, "gives nothing"
        who, what = header["NOSIOC_ID"] or 0, row["ID_ARTIKAL_PROIZ_DOB_GRUPA"]
        if holder == 4 and who <= 1 or kind == 10 and what != 0:
            return "REVIEW", never, f"holder {who}, key {what}"
        wanted = [("OBJEKAT", header["OBJEKAT_ID"])]
        if holder != 3:
            wanted.append(({1: "POSLOVNI_PARTNER", 4: "PP_GRUPA"}[holder], who))
        if kind != 10:
            wanted.append(({1: "ARTIKAL", 5: "ARTIKAL_GRUPA"}[kind], what))
        if condition["ID"] != 1:
            wanted.append(("NACIN_PLACANJA", condition["USLOV_VREDNOST_ID"]))
        for table, number_ in wanted:
            if not self.known(table, number_):
                return "BLOCK", "PROMOTION_REFERENCE_UNKNOWN", f"{table} {number_}"
        return None

    def promotion(self, header, row):
        holder, kind = header["NOSIOC_AKCIJE"], header["VRSTA_AKCIJE_ID"]
        what = row["ID_ARTIKAL_PROIZ_DOB_GRUPA"]
        rule = {
            "id": row["ID"], "site_id": header["OBJEKAT_ID"],
            "audience": {1: "PARTNER", 3: "EVERYONE", 4: "PARTNER_GROUP"}[holder],
            "partner_id": header["NOSIOC_ID"] if holder == 1 else None,
            "partner_group_id": header["NOSIOC_ID"] if holder == 4 else None,
            "scope": {1: "ITEM", 5: "ITEM_GROUP", 10: "ALL_ITEMS"}[kind],
            "item_id": what if kind == 1 else None, "item_group_id": what if kind == 5 else None,
            "payment_method_id": self.conditions[header["AKCIJA_USLOV_ID"]]["USLOV_VREDNOST_ID"]
            if header["AKCIJA_USLOV_ID"] != 1 else None,
            "decided_on": header["DATUM"],
            "valid_from": dt.datetime.combine(row["POCETAK_AKCIJE"], row["OD_VREMENA"]),
            "valid_to": dt.datetime.combine(row["KRAJ_AKCIJE"], row["DO_VREMENA"]),
            "currency_code": self.crosswalk["foreign_price_list_currency"] if header["STRANA_VALUTA"] == 1
            else self.crosswalk["company"]["base_currency"],
            "price_net": number(row["CENA_BEZ_P"]) or None, "price_gross": number(row["CENA_SA_P"]) or None,
            "note": text(header["NAPOMENA"])}
        self.put("AKCIJA_IZLAZ_DNEVNIK", row["ID"], "price_rule", **rule)
        for step in range(1, 6):
            suffix = f"_{step}" if step > 1 else ""
            if number(row["RABAT" + suffix]):
                self.out["price_rule_discount"].append({
                    "price_rule_id": row["ID"], "step_no": step, "percent": row["RABAT" + suffix],
                    "on_gross": step > 1 and row[f"RABAT{suffix}_NA_BRUTO"] == 1})
        return rule

    # -- documents and stock ---------------------------------------------------------------------
    def documents(self):
        lines = defaultdict(list)
        for row in self.data["DNEVNIK"]:
            lines[row["ZAGLAVLJE_ID"]].append(row)
        self.reserved_at = {row["ID"]: key(row["OBJEKAT_ID_01_ZA_REZERVACIJE"]) for row in self.data["OBJEKAT"]}
        self.by_piece = {}
        if self.source.rows("SELECT ID FROM PARAMETAR WHERE ID = 22 AND VREDNOST = 1"):
            # ACIS keeps the number of pieces in an integer, so 6.5 counts as 7
            pieces = {}
            for r in self.data["ARTIKAL_PAKOVANJA"]:
                pieces.setdefault(r["ARTIKAL_ID"], int(number(r["U_JEDINICI_MERE"]).quantize(Decimal(1), ROUND_HALF_UP)))
            self.by_piece = {(s["ID"], item): n for s in self.data["OBJEKAT"] if s["VRSTA_OBJEKTA_ID"] == 1
                             for item, n in pieces.items() if n > 1}
        numbers, loaded = Counter(), []
        for row in self.data["ZAGLAVLJE"]:
            mine = lines.pop(row["ID"], [])
            reason = self.why_not(row, mine)
            if reason:
                code, table, row_id, detail = reason
                # an order without core lines is outside the core; with them it would change stock
                self.hold("ZAGLAVLJE", row["ID"], code, detail,
                          "INFO" if code == "LINES_IN_ANOTHER_TABLE" and not mine else "BLOCK")
                for line in mine:
                    self.held["DNEVNIK", line["ID"]] = code
                if table == "DNEVNIK":
                    self.issue("BLOCK", code, "DNEVNIK", row_id, detail)
                continue
            self.document(row, numbers)
            if not mine:
                self.issue("REVIEW", "DOCUMENT_WITHOUT_LINES", "ZAGLAVLJE", row["ID"])
            for position, line in enumerate(mine, 1):
                self.line(row, line, position)
            loaded.append(row)
        for orphans in lines.values():
            for line in orphans:
                self.hold("DNEVNIK", line["ID"], "LINE_WITHOUT_HEADER", str(line["ZAGLAVLJE_ID"]))
        for row in loaded:
            self.link(row)

    def why_not(self, row, lines):
        """The first reason why a document cannot be loaded. A document is loaded whole or not at all."""
        if self.held.get(("VRSTA_DOKUMENTA", row["VRSTA_DOKUMENTA_ID"])) == "LINES_IN_ANOTHER_TABLE":
            return "LINES_IN_ANOTHER_TABLE", "ZAGLAVLJE", row["ID"], f"kind {row['VRSTA_DOKUMENTA_ID']}"
        for table, column, code in (("VRSTA_DOKUMENTA", "VRSTA_DOKUMENTA_ID", "DOCUMENT_KIND_NOT_IN_CROSSWALK"),
                                    ("OBJEKAT", "OBJEKAT_ID", "DOCUMENT_WITHOUT_SITE")):
            if not self.known(table, row[column]):
                return code, "ZAGLAVLJE", row["ID"], f"{column} {row[column]}"
        if row["DATUM_DOKUMENTA"] is None:
            return "DOCUMENT_WITHOUT_DATE", "ZAGLAVLJE", row["ID"], ""
        partner, counter = key(row["POSLOVNI_PARTNER_ID"]), key(row["INT_OBJEKAT_ID"])
        if partner and not self.known("POSLOVNI_PARTNER", partner):
            return "PARTNER_NOT_LOADED", "ZAGLAVLJE", row["ID"], str(partner)
        if counter and self.reserved_at.get(counter) == row["OBJEKAT_ID"] and not self.known("OBJEKAT", counter):
            return "RESERVATION_FOR_UNKNOWN_SITE", "ZAGLAVLJE", row["ID"], str(counter)
        currency = self.crosswalk["valuta"].get(str(row["VALUTA_ID"] or 0))
        if not currency:
            return "CURRENCY_NOT_IN_CROSSWALK", "ZAGLAVLJE", row["ID"], str(row["VALUTA_ID"])
        if currency != self.crosswalk["company"]["base_currency"] and number(row["KURS"]) <= 0:
            return "EXCHANGE_RATE_MISSING", "ZAGLAVLJE", row["ID"], f"{currency}, rate {row['KURS']}"
        for line in lines:
            if not self.known("ARTIKAL", line["ARTIKAL_ID"]):
                return "ITEM_NOT_LOADED", "DNEVNIK", line["ID"], f"item {line['ARTIKAL_ID']}"
            if number(line["ULAZ"]) and number(line["IZLAZ"]):
                return "LINE_IN_AND_OUT", "DNEVNIK", line["ID"], f"{line['ULAZ']} in, {line['IZLAZ']} out"
            if key(line["ARTIKAL_POD_ID"]):
                return "LINE_WITH_SUBITEM", "DNEVNIK", line["ID"], str(line["ARTIKAL_POD_ID"])
            tax = self.tax(row, line)
            if tax and not self.known("TARIFA", tax):
                return "LINE_TAX_UNKNOWN", "DNEVNIK", line["ID"], str(tax)
        return None

    def tax(self, header, row):
        """ACIS calculates input VAT from the purchase tariff, which may differ from the sales tariff."""
        side = self.crosswalk["document_kinds"][str(header["VRSTA_DOKUMENTA_ID"])]["amounts"]
        return key(row["TARIFA_ULAZ_ID" if side in ("FAK", "COST") else "TARIFA_ID"])

    def document(self, row, numbers):
        me = row["ID"]
        base = self.crosswalk["company"]["base_currency"]
        currency = self.crosswalk["valuta"][str(row["VALUTA_ID"] or 0)]
        rate = number(row["KURS"])
        if currency != base:
            self.issue("REVIEW", "FOREIGN_CURRENCY", "ZAGLAVLJE", me, f"{currency}, rate {rate} as in ACIS, direction not known")
        elif rate not in (0, 1):
            self.issue("REVIEW", "EXCHANGE_RATE_IGNORED", "ZAGLAVLJE", me, f"{rate} on a document in {base} loaded as 1")
            rate = 1
        counter = key(row["INT_OBJEKAT_ID"])
        if counter and (counter == row["OBJEKAT_ID"] or not self.known("OBJEKAT", counter)):
            self.issue("REVIEW", "COUNTER_SITE_UNUSABLE", "ZAGLAVLJE", me, str(counter))
            counter = None
        address = key(row["ADRESA_PP_ID"])
        if address and (not self.known("PP_OBJEKAT", address) or
                        self.address_owner.get(address) != key(row["POSLOVNI_PARTNER_ID"])):
            self.issue("REVIEW", "ADDRESS_OF_ANOTHER_PARTNER", "ZAGLAVLJE", me, str(address))
            address = None
        payment = key(row["NACIN_PLACANJA_ID"])
        if payment and not self.known("NACIN_PLACANJA", payment):
            self.issue("REVIEW", "PAYMENT_METHOD_UNKNOWN", "ZAGLAVLJE", me, str(payment))
            payment = None
        shown = "".join(text(str(row[c])) or "" for c in ("PREFIKS", "BROJ_DOKUMENTA", "SUFIKS") if row[c] is not None)
        if LOSSY.search(f"{row['PREFIKS'] or ''} {row['SUFIKS'] or ''}"):
            self.issue("REVIEW", "DOCUMENT_NUMBER_DAMAGED", "ZAGLAVLJE", me, shown)
        place = row["VRSTA_DOKUMENTA_ID"], row["OBJEKAT_ID"], row["DATUM_DOKUMENTA"].year, shown
        numbers[place] += 1
        if numbers[place] == 2:
            self.issue("REVIEW", "DOCUMENT_NUMBER_REPEATED", "ZAGLAVLJE", me, f"number {shown}, site {place[1]}")
        if row["STORNO"] == 1:
            self.issue("REVIEW", "DOCUMENT_MARKED_REVERSED", "ZAGLAVLJE", me, "loaded, ACIS still counts it in stock")
        terms = row["ROK_PLACANJA"] or 0
        if terms and not 0 < terms < 3660:
            self.issue("REVIEW", "PAYMENT_TERMS_UNUSUAL", "ZAGLAVLJE", me, f"{terms} days, no due date loaded")
        self.put("ZAGLAVLJE", me, "document", id=me, document_kind_id=row["VRSTA_DOKUMENTA_ID"],
                 site_id=row["OBJEKAT_ID"], counter_site_id=counter, partner_id=key(row["POSLOVNI_PARTNER_ID"]),
                 partner_address_id=address, status="POSTED", origin="MIGRATED", display_number=shown or f"ACIS-{me}",
                 document_date=row["DATUM_DOKUMENTA"], supply_date=row["DATUM_PROMETA"],
                 posting_date=row["DATUM_KNJIZENJA"],
                 due_date=row["DATUM_DOKUMENTA"] + dt.timedelta(days=terms) if 0 < terms < 3660 else None,
                 external_number=text(row["BROJ_DOKUMENTA_PP"]), external_date=row["DATUM_DOK_PP"],
                 payment_method_id=payment, currency_code=currency, exchange_rate=rate if rate > 0 else Decimal(1),
                 note=text(row["NAPOMENA"]))
        self.out["import_document_flags"].append({
            "document_id": me, "booked": row["PROKNJIZEN"], "locked": row["ZAKLJUCAN"], "closed": row["ZATVOREN"],
            "reversed": row["STORNO"], "is_relative": row["RELATIVNO"]})
        if counter is None and row["INT_OBJEKAT_ID"] is None and self.reserved_at.get(row["OBJEKAT_ID"]):
            self.issue("REVIEW", "ACIS_SKIPS_NULL_COUNTER_SITE", "ZAGLAVLJE", me, "counted here, not in ACIS stock")

    def line(self, header, row, position):
        me, item, site = row["ID"], row["ARTIKAL_ID"], header["OBJEKAT_ID"]
        entry = self.crosswalk["document_kinds"][str(header["VRSTA_DOKUMENTA_ID"])]
        into, out = number(row["ULAZ"]), number(row["IZLAZ"])
        direction = "IN" if into else "OUT" if out else "NONE"
        used = ("PROD_VRED_BEZ_P", "PROD_V_BEZRAB_BEZP", "OBRACUNATI_PDV_ZBIRNO", "PROD_VRED_SA_P", "PROD_V_BEZRAB_SAP") \
            if entry["amounts"] == "PROD_CHANGE" else AMOUNTS[entry["amounts"]][2:]
        if empty := [c for c in used if row[c] is None]:
            self.issue("REVIEW", "LINE_AMOUNT_EMPTY", "DNEVNIK", me, f"{', '.join(empty)} loaded as 0")
        if entry["amounts"] == "PROD_CHANGE":  # new value less old value; the VAT column holds the difference
            prices = [number(row[c]) for c in ("PROD_CENA_BEZ_P", "PROD_CENA_SA_P")]
            amounts = [number(row["PROD_VRED_BEZ_P"]) - number(row["PROD_V_BEZRAB_BEZP"]),
                       number(row["OBRACUNATI_PDV_ZBIRNO"]),
                       number(row["PROD_VRED_SA_P"]) - number(row["PROD_V_BEZRAB_SAP"])]
        else:
            values = [number(row[c]) for c in AMOUNTS[entry["amounts"]]]
            prices, amounts = values[:2], values[2:]
        if abs(amounts[0] + amounts[1] - amounts[2]) > Decimal("0.05"):
            self.issue("REVIEW", "NET_PLUS_VAT_IS_NOT_GROSS", "DNEVNIK", me, " ".join(map(str, amounts)))
        elif tax := self.tax(header, row):
            due = amounts[0] * self.percent[tax] / 100
            if abs(due - amounts[1]) > Decimal("0.05"):  # no VAT at all is usual when the partner is outside VAT
                self.issue("REVIEW" if amounts[1] else "INFO", "VAT_DIFFERS_FROM_RATE", "DNEVNIK", me,
                           f"net {amounts[0]}, VAT {amounts[1]}, rate {self.percent[tax]}")
        if any(amounts) and not self.tax(header, row):
            self.issue("REVIEW", "LINE_TAX_EMPTY", "DNEVNIK", me, " ".join(map(str, amounts)))
        if entry["amounts"] in ("FAK", "COST") and number(row["PLACENI_PDV_POLJOP"]):
            self.issue("REVIEW", "FARMER_COMPENSATION", "DNEVNIK", me, f"{row['PLACENI_PDV_POLJOP']} is inside the VAT amount")
        if (row["ULAZ"] is None) != (row["IZLAZ"] is None):
            self.issue("REVIEW", "QUANTITY_EMPTY", "DNEVNIK", me, "ACIS leaves the line out of its cost sum")
        cost = number(row["NAB_CENA_BEZ_P"])
        quantity = into or out or number(row["KOLICINA"])
        cost_amount = number(row["NAB_VRED_BEZ_P"])
        if direction != "NONE" and None in (row["NAB_CENA_BEZ_P"], row["NAB_VRED_BEZ_P"]):
            self.issue("REVIEW", "COST_EMPTY", "DNEVNIK", me, f"price {row['NAB_CENA_BEZ_P']}, value {row['NAB_VRED_BEZ_P']}")
        if direction != "NONE" and quantity * cost * cost_amount < 0:
            self.issue("REVIEW", "COST_SIGN_DIFFERS", "DNEVNIK", me, f"{quantity} x {cost}, value {cost_amount}")
        self.put("DNEVNIK", me, "document_line", id=me, document_id=header["ID"], line_no=position, item_id=item,
                 direction=direction, quantity=quantity, list_price_net=prices[0], list_price_gross=prices[1],
                 net_amount=amounts[0], vat_amount=amounts[1], gross_amount=amounts[2], tax_category_id=self.tax(header, row),
                 unit_cost=cost, cost_amount=cost_amount, retail_price_gross=number(row["PROD_CENA_SA_P"]),
                 retail_amount=number(row["PROD_VRED_SA_P"]), note=text(row["NAPOMENA"]))
        for step in range(1, 6):
            percent, amount = number(row[f"PROC_RAB{step}"]), number(row[f"VRED_RAB{step}"])
            if percent or amount:
                self.out["document_line_discount"].append(
                    {"document_line_id": me, "step_no": step, "percent": percent, "amount": amount})
        self.move(header, row, site, item, into, out, entry, amounts)

    def move(self, header, row, site, item, into, out, entry, amounts):
        """ACIS's stock rule. A document reserves for its other site only if that site names this one for reservations."""
        me, sign = row["ID"], into - out
        counter = key(header["INT_OBJEKAT_ID"])
        reserves = counter and self.reserved_at.get(counter) == site
        moved = sign
        pieces = self.by_piece.get((counter if reserves else site, item))
        if pieces and out:  # the shop sells pieces, stock is in units; ACIS cuts at four decimals
            moved = -(out / pieces).quantize(FOUR, ROUND_DOWN)
            if moved * pieces != -out:
                self.issue("INFO" if moved else "REVIEW", "PIECES_DO_NOT_DIVIDE", "DNEVNIK", me, f"{out} / {pieces}")
        place = {"document_id": header["ID"], "document_line_id": me, "item_id": item}
        if reserves:
            if moved:
                self.out["stock_reservation"].append({**place, "site_id": counter, "quantity": moved})
            return
        if counter and counter == self.reserved_at.get(site):
            return  # setting goods aside does not move them
        cost = number(row["NAB_CENA_BEZ_P"])
        values = None
        if sign:  # pieces are priced per piece, so the value uses the quantity as entered
            values = "QUANTITY" if moved else "VALUE", moved, sign * cost, sign * number(row["PROD_CENA_SA_P"])
        elif header["VRSTA_DOKUMENTA_ID"] == 875 and number(row["NAB_VRED_BEZ_P"]):
            if row["ULAZ"] is None or row["IZLAZ"] is None:
                self.issue("REVIEW", "CORRECTION_NOT_COUNTED", "DNEVNIK", me, "empty quantity, not counted by ACIS either")
            else:
                values = "VALUE", Decimal(0), number(row["NAB_VRED_BEZ_P"]), Decimal(0)
        elif entry["flow"] == "REVALUE" and amounts[2]:
            values = "RETAIL", Decimal(0), Decimal(0), amounts[2]
        if values:
            kind, quantity, cost_amount, retail = values
            self.out["stock_movement"].append({
                **place, "site_id": site, "movement_date": header["DATUM_DOKUMENTA"], "kind": kind,
                "quantity": quantity, "cost_amount": cost_amount.quantize(FOUR, ROUND_HALF_UP),
                "retail_amount": retail.quantize(FOUR, ROUND_HALF_UP)})

    def link(self, row):
        parent = key(row["ZAGLAVLJE_ID"])
        if not parent:
            return
        if parent == row["ID"] or not self.known("ZAGLAVLJE", parent):
            self.issue("REVIEW", "LINK_TO_MISSING_DOCUMENT", "ZAGLAVLJE", row["ID"], str(parent))
            return
        flow = self.crosswalk["document_kinds"][str(row["VRSTA_DOKUMENTA_ID"])]["flow"]
        self.out["document_link"].append({"from_document_id": row["ID"], "to_document_id": parent,
                                          "kind": "TRANSFER" if flow == "INTERNAL" else "DERIVED"})

    def convert(self):
        self.masters()
        self.address_owner = {row["ID"]: row["PP_ID"] for row in self.data["PP_OBJEKAT"]}
        self.prices()
        self.promotions()
        self.documents()
        self.look()


ORDER = ("currency", "unit", "tax_category", "tax_rate", "payment_method", "company", "site", "item_group", "item",
         "item_barcode", "item_tax", "item_packaging", "attribute_def", "item_attribute", "partner_group", "partner", "partner_address",
         "price_list", "site_price_list", "partner_price_list", "price_list_entry", "price_rule", "price_rule_discount",
         "document_kind", "document",
         "document_line", "document_line_discount", "document_link", "stock_movement", "stock_reservation",
         "import_document_flags")
BALANCE = """INSERT INTO stock_balance (site_id, item_id, quantity, cost_amount, retail_amount)
SELECT site_id, item_id, SUM(quantity), SUM(cost_amount), SUM(retail_amount) FROM stock_movement
GROUP BY site_id, item_id"""


def copy(cursor, table, columns, rows):
    with cursor.copy(f"COPY {table} ({', '.join(columns)}) FROM STDIN") as stream:
        for row in rows:
            stream.write_row(row)


def write(loader, target, crosswalk_hash):
    cursor = target.cursor()
    cursor.execute("SELECT COUNT(*) FROM pg_class WHERE relnamespace = 'public'::regnamespace")
    if cursor.fetchone()[0]:
        raise SystemExit("the target database is not empty")
    for name in ("core", "import"):
        cursor.execute((HERE / "schema" / f"{name}.sql").read_text())
    for table in ORDER:
        rows = loader.out[table]
        if rows:
            columns = list(rows[0])
            copy(cursor, table, columns, ([row[c] for c in columns] for row in rows))
    cursor.execute(BALANCE)
    source = loader.source
    cursor.execute("INSERT INTO import_run (source_name, posting_set, started_at, crosswalk_sha256) "
                   "VALUES ('invented sample', %s, now(), %s)", (source.set, crosswalk_hash))
    copy(cursor, "import_map", ("source_table", "source_id", "target_table", "target_id"),
         ((source.name(t), i, *where) for (t, i), where in loader.map.items()))
    copy(cursor, "import_quarantine", ("source_table", "source_id", "code"),
         ((source.name(t), i, code) for (t, i), code in loader.held.items()))
    copy(cursor, "import_issue", ("severity", "code", "source_table", "source_id", "detail"), loader.issues)
    for table in ORDER:  # new rows continue after the migrated keys
        cursor.execute("SELECT pg_get_serial_sequence(%s, 'id') FROM pg_attribute WHERE attrelid = %s::regclass "
                       "AND attname = 'id'", (table, table))
        if (found := cursor.fetchone()) and found[0]:
            cursor.execute(f"SELECT setval(%s, (SELECT COALESCE(MAX(id), 0) + 1 FROM {table}), false)", found)
    cursor.execute((HERE / "schema" / "postgres.sql").read_text())  # last: it closes posted documents
    target.commit()


def migrate(source_path, database, port, crosswalk_path):
    raw = crosswalk_path.read_bytes()
    source = Source(source_path)
    try:
        loader = Loader(source, json.loads(raw))
        loader.convert()
        try:
            with open_target(port, database) as target:
                write(loader, target, hashlib.sha256(raw).hexdigest())
        except Exception as error:  # the lists would be lost with the transaction
            error.add_note("nothing was loaded; found so far: " + str(Counter(code for _, code, *_ in loader.issues)))
            raise
    finally:
        source.close()
    return Counter((severity, code) for severity, code, *_ in loader.issues), \
        {table: len(rows) for table, rows in loader.out.items()}


if __name__ == "__main__":
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source")
    parser.add_argument("database")
    parser.add_argument("--port", type=int, default=5490)
    parser.add_argument("--crosswalk", type=Path, default=HERE / "mapping" / "crosswalk.sample.json")
    options = parser.parse_args()
    issues, counts = migrate(options.source, options.database, options.port, options.crosswalk)
    for table, count in counts.items():
        print(f"{count:8} {table}")
    for (severity, code), count in sorted(issues.items()):
        print(f"{severity:6} {code}: {count}")
