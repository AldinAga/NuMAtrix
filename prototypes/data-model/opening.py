"""Make the opening state of a chosen day: a new database without the history of ACIS.

    python opening.py SOURCE.fdb STAGING TARGET --day YYYY-MM-DD [--port 5490] [--crosswalk FILE]

STAGING is a database that migrate.py filled from the same source and reconcile.py checked. TARGET is empty. It gets
the master data, the prices that are still valid, one document with the stock of each site, the open orders with their
advances, and the unpaid amounts of partners. ACIS documents dated before the day count, later ones do not.
Everything happens in one transaction; what is not clear is held back and listed. Rules: ADR-0024 and
docs/database/new-model/OPENING-STATE.md. Before that, reconcile.py compares STAGING with SOURCE; a single difference
stops the program, so that an old copy cannot be used by mistake.
"""
import argparse
import datetime as dt
import hashlib
import json
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

import reconcile
from common import HERE, Source, open_target
from migrate import BALANCE, LOSSY, ORDER, Loader, copy, key, number, text

ZERO = Decimal(0)
COPIED = ORDER[:ORDER.index("document")]  # master data, prices and kinds of documents
NEW = ("document", "document_line", "document_line_discount", "order_terms", "order_opening", "stock_movement", "stock_reservation",
       "open_item")
STILL_VALID = {  # the rest of the prices is history
    "price_list_entry": "SELECT e.* FROM price_list_entry e WHERE valid_from >= (SELECT COALESCE(MAX(n.valid_from), e.valid_from) "
                        "FROM price_list_entry n WHERE (n.price_list_id, n.item_id, n.tier) = (e.price_list_id, e.item_id, e.tier) "
                        "AND n.valid_from <= %(day)s)",
    "price_rule": "SELECT * FROM price_rule WHERE valid_to >= %(day)s",
    "price_rule_discount": "SELECT d.* FROM price_rule_discount d JOIN price_rule r ON r.id = d.price_rule_id WHERE r.valid_to >= %(day)s"}
ORDER_AMOUNTS = {  # list prices, then net, VAT, gross. ACIS leaves the net invoice value of a purchase order empty
    "SALE": ("PROD_CENA_BEZ_P", "PROD_CENA_SA_P", "PROD_V_BEZRAB_BEZP", "OBRACUNATI_PDV_ZBIRNO", "PROD_V_BEZRAB_SAP"),
    "PURCHASE": ("FAK_CENA_BEZ_P", "FAK_CENA_SA_P", "NAB_VRED_BEZ_P", "PLACENI_PDV_ZBIRNO", "NAB_VRED_SA_P")}
OPENING_KINDS = {"QUANTITY": ("OPENING_STOCK", "Stock on the starting day"),
                 "NONE": ("OPENING_RESERVATION", "Goods set aside on the starting day")}


class Opening(Loader):
    def __init__(self, source, staging, day, crosswalk):
        self.source, self.staging, self.day, self.crosswalk = source, staging, day, crosswalk
        self.base = crosswalk["company"]["base_currency"]
        self.out, self.map, self.held, self.issues, self.left_out = defaultdict(list), {}, {}, [], Counter()
        # the part of the trace that belongs to what is copied, under the names of the final set
        self.trace = [r for r in self.old("SELECT * FROM import_map") if r["target_table"] in COPIED]
        for r in self.trace:
            self.map[r["source_table"].removeprefix("RM_"), r["source_id"]] = (r["target_table"], r["target_id"])
        for table in COPIED:
            self.out[table] = self.old(STILL_VALID.get(table, f"SELECT * FROM {table}"))
        self.left_out["prices that are no longer valid"] = (
            len(self.old("SELECT 1 FROM price_list_entry")) + len(self.old("SELECT 1 FROM price_rule"))
            - len(self.out["price_list_entry"]) - len(self.out["price_rule"]))
        self.said = set()
        self.services = {r["id"] for r in self.out["item"] if r["kind"] == "SERVICE"}
        self.site_kind = {r["id"]: r["kind"] for r in self.out["site"]}

    def old(self, sql):
        from psycopg.rows import dict_row
        return self.staging.cursor(row_factory=dict_row).execute(sql, {"day": self.day}).fetchall()

    def still_held(self):
        """What the staging load held back is missing here too, unless it has no meaning for the day."""
        ended = {("AKCIJA_IZLAZ_DNEVNIK", r["ID"]) for r in self.source.table("AKCIJA_IZLAZ_DNEVNIK", "ID, KRAJ_AKCIJE")
                 if r["KRAJ_AKCIJE"] and r["KRAJ_AKCIJE"] < self.day}
        for r in self.old("SELECT severity, code, source_table, source_id, detail FROM import_issue WHERE severity = 'BLOCK' ORDER BY id"):
            table = r["source_table"].removeprefix("RM_")
            header = self.headers.get(r["source_id"]) if table == "ZAGLAVLJE" else None
            if header and header["DATUM_DOKUMENTA"] and header["DATUM_DOKUMENTA"] >= self.day or (table, r["source_id"]) in ended:
                self.left_out["rows held back in the staging load that are later or have ended"] += 1
            else:
                self.issues.append(tuple(r.values()))
        held = {r["source_id"] for r in self.old("SELECT source_id FROM import_quarantine WHERE source_table LIKE '%%ZAGLAVLJE'")}
        self.incomplete = {(self.headers[r["ZAGLAVLJE_ID"]]["OBJEKAT_ID"], r["ARTIKAL_ID"])
                           for r in self.source.table("DNEVNIK", "ID, ZAGLAVLJE_ID, ARTIKAL_ID") if r["ZAGLAVLJE_ID"] in held
                           and not (self.headers[r["ZAGLAVLJE_ID"]]["DATUM_DOKUMENTA"] or dt.date.min) >= self.day}

    def convert(self):
        self.headers = {r["ID"]: r for r in self.source.table("ZAGLAVLJE", (
            "ID, VRSTA_DOKUMENTA_ID, OBJEKAT_ID, INT_OBJEKAT_ID, POSLOVNI_PARTNER_ID, ADRESA_PP_ID, KONTAKT_ID, DATUM_DOKUMENTA, DATUM_PROMETA, "
            "DATUM_KNJIZENJA, DATUM_ISPORUKE, PREFIKS, BROJ_DOKUMENTA, SUFIKS, BROJ_DOKUMENTA_PP, DATUM_DOK_PP, NACIN_PLACANJA_ID, "
            "VALUTA_ID, KURS, OBRADJEN, STORNO, ROK_PLACANJA, AVANS_PROCENAT, AVANS_IZNOS, ZAGLAVLJE_ID, NAPOMENA"))}
        self.parents = defaultdict(set)  # a document and the documents it was made from
        for r in self.headers.values():
            if key(r["ZAGLAVLJE_ID"]) and r["ZAGLAVLJE_ID"] != r["ID"]:
                self.parents[r["ID"]].add(r["ZAGLAVLJE_ID"])
        for r in self.source.table("ZAGLAVLJE_VEZA", "ID, ZAGLAVLJE_ID, KREIRAN_OD_ZAGLAVLJE_ID"):
            if key(r["ZAGLAVLJE_ID"]) and key(r["KREIRAN_OD_ZAGLAVLJE_ID"]) and r["ZAGLAVLJE_ID"] != r["KREIRAN_OD_ZAGLAVLJE_ID"]:
                self.parents[r["ZAGLAVLJE_ID"]].add(r["KREIRAN_OD_ZAGLAVLJE_ID"])
        self.still_held()
        self.orders()
        self.balances()
        self.not_booked()
        self.last = {t: max((r["id"] for r in self.out[t]), default=0) for t in ("document", "document_line", "document_kind")}
        self.stock()
        self.reservations()
        self.transfers()

    def next(self, table):
        self.last[table] += 1
        return self.last[table]

    # -- stock -----------------------------------------------------------------------------------
    def opening_document(self, site, effect):
        code, name = OPENING_KINDS[effect]
        kind = next((r["id"] for r in self.out["document_kind"] if r["code"] == code), None)
        if not kind:
            kind = self.next("document_kind")
            self.out["document_kind"].append({"id": kind, "code": code, "name": name, "flow": "STOCKTAKE", "stock_effect": effect})
        me = self.next("document")
        self.document_row(id=me, document_kind_id=kind, site_id=site, display_number=f"{code}-{site}", document_date=self.day,
                          posting_date=self.day, currency_code=self.base)
        return me

    def document_row(self, **values):
        names = ("id", "document_kind_id", "site_id", "partner_id", "partner_address_id", "status", "origin", "display_number",
                 "document_date", "supply_date", "posting_date", "due_date", "external_number", "external_date",
                 "payment_method_id", "currency_code", "exchange_rate", "note")
        self.out["document"].append({**dict.fromkeys(names), "status": "POSTED", "origin": "MIGRATED", "exchange_rate": 1, **values})

    def line_row(self, **values):
        zero = dict.fromkeys(("list_price_net", "list_price_gross", "net_amount", "vat_amount", "gross_amount", "unit_cost",
                              "cost_amount", "retail_price_gross", "retail_amount"), ZERO)
        self.out["document_line"].append({**zero, "tax_category_id": None, "note": None, **values})

    def retail_prices(self):
        """Price for everyone at a site on the day: the newest one that is not later."""
        lists = {r["price_list_id"]: r["site_id"] for r in self.out["site_price_list"]}
        prices = {}
        for r in sorted(self.out["price_list_entry"], key=lambda r: r["valid_from"]):
            if r["price_list_id"] in lists and r["tier"] == 1 and r["valid_from"] <= self.day:
                prices[lists[r["price_list_id"]], r["item_id"]] = r["price_gross"], r["currency_code"]
        return prices

    def stock(self):
        prices, documents, position = self.retail_prices(), {}, Counter()
        by_piece = self.source.rows("SELECT ID FROM PARAMETAR WHERE ID = 22 AND VREDNOST = 1")
        pieces = {r["item_id"]: r["pieces_per_unit"] for r in self.out["item_packaging"]} if by_piece else {}
        for r in self.old("SELECT site_id, item_id, SUM(quantity) AS quantity, SUM(cost_amount) AS cost FROM stock_movement "
                          "WHERE movement_date < %(day)s GROUP BY 1, 2 ORDER BY 1, 2"):
            site, item, quantity, cost = r["site_id"], r["item_id"], r["quantity"], r["cost"]
            place = f"site {site}, {quantity} pieces or units" + (", held documents are missing" if (site, item) in self.incomplete else "")
            if item in self.services:  # ACIS also counts how many services were sold
                self.left_out["counted quantities of services"] += 1
                continue
            if not quantity:
                if cost:
                    self.issue("REVIEW", "OPENING_VALUE_WITHOUT_QUANTITY", "ARTIKAL", item, f"site {site}, value {cost} not carried")
                continue
            if quantity < 0:
                self.issue("REVIEW", "OPENING_NEGATIVE_STOCK", "ARTIKAL", item, f"{place}, value {cost}")
            if quantity * cost <= 0:
                self.issue("REVIEW", "OPENING_COST_UNUSABLE", "ARTIKAL", item, f"{place}, value {cost}")
            price = retail = ZERO
            if self.site_kind[site] == "RETAIL":
                price, currency = prices.get((site, item), (ZERO, self.base))
                if price <= 0 or currency != self.base:
                    self.issue("REVIEW", "OPENING_WITHOUT_PRICE", "ARTIKAL", item, f"{place}, price {price} {currency}")
                    price = ZERO
                each = pieces.get(item, 1)
                if each != 1:
                    self.issue("REVIEW", "OPENING_PRICE_PER_PIECE", "ARTIKAL", item, f"{place}, {each} pieces in a unit, each at {price}")
                retail = (quantity * each * price).quantize(Decimal("0.0001"))
            if site not in documents:
                documents[site] = self.opening_document(site, "QUANTITY")
            position[site] += 1
            me, document = self.next("document_line"), documents[site]
            self.line_row(id=me, document_id=document, line_no=position[site], item_id=item, direction="IN" if quantity > 0 else "OUT",
                          quantity=abs(quantity), unit_cost=(cost / quantity).quantize(Decimal("0.0001")), cost_amount=abs(cost),
                          retail_price_gross=price, retail_amount=abs(retail))
            self.out["stock_movement"].append({
                "document_id": document, "document_line_id": me, "site_id": site, "item_id": item, "movement_date": self.day,
                "kind": "QUANTITY", "quantity": quantity, "cost_amount": cost, "retail_amount": retail})

    def reservations(self):
        documents, position = {}, Counter()
        for r in self.old("SELECT r.site_id, r.item_id, SUM(r.quantity) AS quantity FROM stock_reservation r JOIN document d "
                          "ON d.id = r.document_id WHERE d.document_date < %(day)s GROUP BY 1, 2 HAVING SUM(r.quantity) <> 0 ORDER BY 1, 2"):
            site, item, quantity = r["site_id"], r["item_id"], r["quantity"]
            if quantity < 0:
                self.issue("REVIEW", "OPENING_NEGATIVE_RESERVATION", "ARTIKAL", item, f"site {site}, {quantity}")
            if site not in documents:
                documents[site] = self.opening_document(site, "NONE")
            position[site] += 1
            me = self.next("document_line")
            self.line_row(id=me, document_id=documents[site], line_no=position[site], item_id=item, direction="NONE", quantity=abs(quantity))
            self.out["stock_reservation"].append({"document_line_id": me, "document_id": documents[site], "site_id": site,
                                                  "item_id": item, "quantity": quantity})

    def transfers(self):
        """Goods that left one site before the day and did not arrive at the other, or the reverse."""
        for r in self.old("SELECT LEAST(d.site_id, d.counter_site_id) AS a, GREATEST(d.site_id, d.counter_site_id) AS b, m.item_id, "
                          "SUM(m.quantity) AS q FROM stock_movement m JOIN document d ON d.id = m.document_id JOIN document_kind k ON "
                          "k.id = d.document_kind_id WHERE k.flow = 'INTERNAL' AND d.counter_site_id IS NOT NULL AND d.document_date < %(day)s "
                          "GROUP BY 1, 2, 3 HAVING ABS(SUM(m.quantity)) >= 0.01 ORDER BY 1, 2, 3"):
            if r["item_id"] not in self.services:
                self.issue("REVIEW", "TRANSFER_NOT_IN_BALANCE", "ARTIKAL", r["item_id"], f"sites {r['a']} and {r['b']}, {r['q']}")

    # -- orders ----------------------------------------------------------------------------------
    def orders(self):
        kinds, walk = {}, self.crosswalk["order_kinds"]
        for r in self.source.table("VRSTA_DOKUMENTA", "ID, TABELA_VRSTA_ID, NAZIV"):
            if r["TABELA_VRSTA_ID"] == 4:  # DNEVNIK_PRIV, the lines of orders
                kinds[r["ID"]] = walk.get(str(r["ID"]))
                if entry := kinds[r["ID"]]:
                    self.map["VRSTA_DOKUMENTA", r["ID"]] = ("document_kind", r["ID"])
                    self.out["document_kind"].append({"id": r["ID"], "code": entry["code"], "name": entry["name"], "flow": "ORDER",
                                                      "stock_effect": "NONE"})
        lines = defaultdict(list)
        for r in self.source.table("DNEVNIK_PRIV", "ID, ZAGLAVLJE_ID, ARTIKAL_ID, ARTIKAL_POD_ID, ULAZ, IZLAZ, TARIFA_ID, "
                                   "TARIFA_ULAZ_ID, NAPOMENA, " + ", ".join(dict.fromkeys(sum(ORDER_AMOUNTS.values(), ())))
                                   + "".join(f", PROC_RAB{n}, VRED_RAB{n}" for n in range(1, 6))):
            lines[r["ZAGLAVLJE_ID"]].append(r)
        self.deliveries(kinds)
        for me, row in self.headers.items():
            if row["VRSTA_DOKUMENTA_ID"] not in kinds:
                continue
            if row["OBRADJEN"] == 1:
                self.left_out["orders that ACIS marks as processed"] += 1
                if me in self.later and row["DATUM_DOKUMENTA"] and row["DATUM_DOKUMENTA"] < self.day:
                    self.issue("REVIEW", "ORDER_PROCESSED_LATER", "ZAGLAVLJE", me, f"by documents {sorted(self.later[me])} of the day or later")
            elif row["DATUM_DOKUMENTA"] and row["DATUM_DOKUMENTA"] >= self.day:
                self.left_out["orders dated on or after the day"] += 1
            elif problem := self.order_problem(row, kinds[row["VRSTA_DOKUMENTA_ID"]], lines[me]):
                severity, code, detail = problem
                self.hold("ZAGLAVLJE", me, code, detail, severity)
            else:
                self.order(row, kinds[row["VRSTA_DOKUMENTA_ID"]], lines[me])

    def orders_of(self, me, kinds):
        """The nearest orders that a document was made from, directly or over other documents."""
        found, seen, wait = set(), {me}, [me]
        while wait:
            for parent in self.parents.get(wait.pop(), ()):
                if parent in self.headers and parent not in seen:
                    seen.add(parent)
                    if self.headers[parent]["VRSTA_DOKUMENTA_ID"] in kinds:
                        found.add(parent)
                    else:
                        wait.append(parent)
        return found

    def deliveries(self, kinds):
        """Quantity per order and item on the sales or purchases made from it. Other documents are only listed."""
        reserved_at = {r["ID"]: key(r["OBJEKAT_ID_01_ZA_REZERVACIJE"]) for r in self.source.table("OBJEKAT", "ID, OBJEKAT_ID_01_ZA_REZERVACIJE")}
        self.delivered = defaultdict(lambda: defaultdict(Decimal))
        self.children, self.others, self.later, self.followed = (defaultdict(set) for _ in range(4))
        self.returned, owners = set(), {}
        for child, row in self.headers.items():
            site, counter, day = row["OBJEKAT_ID"], key(row["INT_OBJEKAT_ID"]), row["DATUM_DOKUMENTA"]
            mine = kinds.get(row["VRSTA_DOKUMENTA_ID"])
            flow = mine["side"] if mine else self.crosswalk["document_kinds"].get(str(row["VRSTA_DOKUMENTA_ID"]), {}).get("flow")
            sets_aside = site and counter and (reserved_at.get(counter) == site or reserved_at.get(site) == counter)
            for order in self.orders_of(child, kinds):
                entry = kinds[self.headers[order]["VRSTA_DOKUMENTA_ID"]]
                same = entry and entry["side"] == flow and not sets_aside
                if row["VRSTA_DOKUMENTA_ID"] in kinds:
                    where = self.followed  # also an order to a supplier: goods may reach the customer over it
                elif day is None or day >= self.day:
                    where = self.later if same else None
                else:
                    where = self.children if same else self.others
                    if same:
                        owners.setdefault(child, set()).add(order)
                if where is not None:
                    where[order].add(child)
        self.shared = set()
        for r in self.source.table("DNEVNIK", "ID, ZAGLAVLJE_ID, ARTIKAL_ID, ULAZ, IZLAZ"):
            orders = owners.get(r["ZAGLAVLJE_ID"], ())
            if len(orders) > 1:
                self.shared |= orders
            for order in orders:
                quantity = number(r["IZLAZ"]) - number(r["ULAZ"])
                self.delivered[order][r["ARTIKAL_ID"]] += quantity
                if (quantity < 0) == (kinds[self.headers[order]["VRSTA_DOKUMENTA_ID"]]["side"] == "SALE") and quantity:
                    self.returned.add(order)

    def order_problem(self, row, entry, lines):
        """The first reason why an order cannot be taken over."""
        me = row["ID"]
        if row["OBRADJEN"] is None:
            return "REVIEW", "ORDER_MARK_EMPTY", "ACIS does not count it as open"
        if row["STORNO"] == 1:
            return "REVIEW", "ORDER_MARKED_REVERSED", ""
        if not entry:
            return "BLOCK", "ORDER_KIND_NOT_IN_CROSSWALK", str(row["VRSTA_DOKUMENTA_ID"])
        if row["DATUM_DOKUMENTA"] is None:
            return "BLOCK", "DOCUMENT_WITHOUT_DATE", ""
        if not self.known("OBJEKAT", row["OBJEKAT_ID"]):
            return "BLOCK", "DOCUMENT_WITHOUT_SITE", str(row["OBJEKAT_ID"])
        partner = key(row["POSLOVNI_PARTNER_ID"])
        if partner and not self.known("POSLOVNI_PARTNER", partner):
            return "BLOCK", "PARTNER_NOT_LOADED", str(partner)
        currency = self.crosswalk["valuta"].get(str(row["VALUTA_ID"] or 0))
        if not currency or currency != self.base and number(row["KURS"]) <= 0:
            return "BLOCK", "EXCHANGE_RATE_MISSING" if currency else "CURRENCY_NOT_IN_CROSSWALK", f"{row['VALUTA_ID']}, rate {row['KURS']}"
        if not lines:
            return "REVIEW", "ORDER_WITHOUT_LINES", ""
        wanted, other = ("IZLAZ", "ULAZ") if entry["side"] == "SALE" else ("ULAZ", "IZLAZ")
        for r in lines:
            if not self.known("ARTIKAL", r["ARTIKAL_ID"]) or key(r["ARTIKAL_POD_ID"]):
                return "BLOCK", "ITEM_NOT_LOADED", f"line {r['ID']}, item {r['ARTIKAL_ID']}"
            if number(r[other]) or number(r[wanted]) <= 0:
                return "BLOCK", "ORDER_QUANTITY_UNCLEAR", f"line {r['ID']}, {r['ULAZ']} in, {r['IZLAZ']} out"
            tax = self.order_tax(entry, r)
            if tax and not self.known("TARIFA", tax):
                return "BLOCK", "LINE_TAX_UNKNOWN", f"line {r['ID']}, {tax}"
        if me in self.shared:
            return "BLOCK", "ORDER_DELIVERY_SHARED", "one document delivers several orders"
        left = self.allocate(me, entry, lines)
        if all(open_ <= 0 for _, open_ in left.values()):
            return "REVIEW", "ORDER_DELIVERED_NOT_CLOSED", "delivered in full, still open in ACIS"
        return None

    @staticmethod
    def order_tax(entry, row):
        return key(row["TARIFA_ID" if entry["side"] == "SALE" else "TARIFA_ULAZ_ID"])

    def allocate(self, me, entry, lines):
        """Delivered and still open quantity of each line. Deliveries fill the lines of an item in order."""
        sign = 1 if entry["side"] == "SALE" else -1
        rest = {item: sign * quantity for item, quantity in self.delivered[me].items()}
        result = {}
        for r in lines:
            quantity = number(r["IZLAZ" if sign == 1 else "ULAZ"])
            done = min(quantity, max(rest.get(r["ARTIKAL_ID"], ZERO), ZERO))
            rest[r["ARTIKAL_ID"]] = rest.get(r["ARTIKAL_ID"], ZERO) - done
            result[r["ID"]] = done, quantity - done
        self.surplus = {item: quantity for item, quantity in rest.items() if quantity}
        return result

    def order(self, row, entry, lines):
        me = row["ID"]
        currency, rate = self.crosswalk["valuta"][str(row["VALUTA_ID"] or 0)], number(row["KURS"])
        if currency != self.base:
            self.issue("REVIEW", "FOREIGN_CURRENCY", "ZAGLAVLJE", me, f"{currency}, rate {rate} as in ACIS, direction not known")
        address, partner, payment = (key(row[c]) for c in ("ADRESA_PP_ID", "POSLOVNI_PARTNER_ID", "NACIN_PLACANJA_ID"))
        if not partner:
            contact = key(row["KONTAKT_ID"])
            self.issue("REVIEW", "ORDER_CUSTOMER_IS_CONTACT" if contact else "ORDER_WITHOUT_PARTNER", "ZAGLAVLJE", me, str(contact or ""))
        owners = {r["id"]: r["partner_id"] for r in self.out["partner_address"]}
        if address and (address not in owners or owners[address] != partner):
            self.issue("REVIEW", "ADDRESS_OF_ANOTHER_PARTNER", "ZAGLAVLJE", me, str(address))
            address = None
        if payment and not self.known("NACIN_PLACANJA", payment):
            self.issue("REVIEW", "PAYMENT_METHOD_UNKNOWN", "ZAGLAVLJE", me, str(payment))
            payment = None
        if "Fisk" in (row["NAPOMENA"] or ""):  # the same words as in ACIS, which compares capital letters
            self.issue("REVIEW", "ORDER_NOT_COUNTED_BY_ACIS", "ZAGLAVLJE", me, "its note says that it was fiscalized")
        self.map["ZAGLAVLJE", me] = ("document", me)
        self.document_row(id=me, document_kind_id=row["VRSTA_DOKUMENTA_ID"], site_id=row["OBJEKAT_ID"], partner_id=partner,
                          partner_address_id=address, display_number=self.shown(row), document_date=row["DATUM_DOKUMENTA"],
                          supply_date=row["DATUM_PROMETA"], posting_date=row["DATUM_KNJIZENJA"],
                          external_number=text(row["BROJ_DOKUMENTA_PP"]), external_date=row["DATUM_DOK_PP"], payment_method_id=payment,
                          currency_code=currency, exchange_rate=rate if currency != self.base else 1, note=text(row["NAPOMENA"]))
        self.out["order_terms"].append({"document_id": me, "delivery_date": row["DATUM_ISPORUKE"],
                                        "advance_percent": number(row["AVANS_PROCENAT"]), "advance_amount": number(row["AVANS_IZNOS"])})
        if damaged := [c for c in ("PREFIKS", "SUFIKS", "BROJ_DOKUMENTA_PP", "NAPOMENA") if row[c] and LOSSY.search(row[c])]:
            self.issue("REVIEW", "TEXT_MAY_BE_DAMAGED", "ZAGLAVLJE", me, " ".join(damaged))
        for documents, code in ((self.others[me], "ORDER_HAS_OTHER_DOCUMENTS"), (self.followed[me], "ORDER_FOLLOWED_BY_ORDER"),
                                (me in self.returned and self.children[me], "ORDER_HAS_RETURN")):
            if documents:
                self.issue("REVIEW", code, "ZAGLAVLJE", me, f"documents {sorted(documents)}")
        done = self.allocate(me, entry, lines)
        if any(d for d, _ in done.values()):
            self.issue("REVIEW", "ORDER_PARTLY_DELIVERED", "ZAGLAVLJE", me, f"documents {sorted(self.children[me])}")
        if self.surplus:
            self.issue("REVIEW", "ORDER_DELIVERY_DOES_NOT_FIT", "ZAGLAVLJE", me,
                       "beyond the order: " + ", ".join(f"item {i} {q}" for i, q in sorted(self.surplus.items())))
        for position, r in enumerate(lines, 1):
            line = r["ID"]
            prices = [number(r[c]) for c in ORDER_AMOUNTS[entry["side"]]]
            if abs(prices[2] + prices[3] - prices[4]) > Decimal("0.05"):
                self.issue("REVIEW", "NET_PLUS_VAT_IS_NOT_GROSS", "DNEVNIK_PRIV", line, " ".join(map(str, prices[2:])))
            if text(r["NAPOMENA"]) and LOSSY.search(r["NAPOMENA"]):
                self.issue("REVIEW", "TEXT_MAY_BE_DAMAGED", "DNEVNIK_PRIV", line, "NAPOMENA")
            if any(prices[2:]) and not self.order_tax(entry, r):
                self.issue("REVIEW", "LINE_TAX_EMPTY", "DNEVNIK_PRIV", line, " ".join(map(str, prices[2:])))
            self.map["DNEVNIK_PRIV", line] = ("document_line", line)
            self.line_row(id=line, document_id=me, line_no=position, item_id=r["ARTIKAL_ID"], direction="NONE", quantity=sum(done[line]),
                          list_price_net=prices[0], list_price_gross=prices[1], net_amount=prices[2], vat_amount=prices[3],
                          gross_amount=prices[4], tax_category_id=self.order_tax(entry, r), note=text(r["NAPOMENA"]))
            if done[line][0]:
                self.out["order_opening"].append({"document_line_id": line, "delivered_quantity": done[line][0]})
            for step in range(1, 6):
                percent, amount = number(r[f"PROC_RAB{step}"]), number(r[f"VRED_RAB{step}"])
                if percent or amount:
                    self.out["document_line_discount"].append(
                        {"document_line_id": line, "step_no": step, "percent": percent, "amount": amount})

    def shown(self, row):
        """The number as people see it."""
        return "".join(text(str(row[c])) or "" for c in ("PREFIKS", "BROJ_DOKUMENTA", "SUFIKS") if row[c] is not None) or f"ACIS-{row['ID']}"

    # -- what partners owe and are owed ------------------------------------------------------------
    def balances(self):
        """Every booked row on the listed accounts belongs to one open amount, or is held back. Paid amounts disappear."""
        accounts, codes = {}, {}
        for r in self.source.table("KONTO", "ID, OZNAKA"):
            code = codes[r["ID"]] = text(r["OZNAKA"]) or ""
            fits = [p for p in self.crosswalk["balance_accounts"] if code.startswith(p)]
            if fits:
                accounts[r["ID"]] = self.crosswalk["balance_accounts"][max(fits, key=len)]
        owners = defaultdict(set)
        for r in self.source.table("POSLOVNI_PARTNER", "ID, KONTO_KUP, KONTO_DOB"):
            for column in ("KONTO_KUP", "KONTO_DOB"):
                owners[r[column]].add(r["ID"])
        journals = {r["ID"]: r["DATUM"] for r in self.source.table("FIN_NALOG", "ID, DATUM")}
        rows, elsewhere = {}, defaultdict(Decimal)
        self.booked, self.booked_later, self.dates = set(), set(), {}  # documents, with the side: True is a debit
        for r in self.source.table("FIN_NALOG_DNEVNIK", (
                "ID, FIN_NALOG_ID, DATUM, KONTO_ID, OPIS, ZAGLAVLJE_ID, DUGUJE, POTRAZUJE, STORNO, ID_REDA_ZA_ZATVARANJE, "
                "VALUTA_ID, KONTAKT_ID, DUGUJE_DRUGA_VALUTA, POTRAZUJE_DRUGA_VALUTA")):
            r["DATUM"] = self.dates[r["ID"]] = r["DATUM"] or journals.get(r["FIN_NALOG_ID"])
            if r["KONTO_ID"] not in accounts:
                if r["DATUM"] is None or r["DATUM"] < self.day:
                    if r["KONTO_ID"] in codes:
                        elsewhere[r["KONTO_ID"]] += number(r["DUGUJE"]) - number(r["POTRAZUJE"])
                    else:
                        self.hold("FIN_NALOG_DNEVNIK", r["ID"], "BALANCE_WITHOUT_ACCOUNT", f"{r['DUGUJE']} {r['POTRAZUJE']}, account {r['KONTO_ID']}")
                continue
            if r["DATUM"] is None:
                self.hold("FIN_NALOG_DNEVNIK", r["ID"], "BALANCE_WITHOUT_DATE", f"{r['DUGUJE']} {r['POTRAZUJE']}")
            elif r["DATUM"] >= self.day:
                self.left_out["booked rows dated on or after the day"] += 1
                self.mark(self.booked_later, accounts, r)
            else:
                rows[r["ID"]] = r
                self.mark(self.booked, accounts, r)
        for account, amount in elsewhere.items():  # the ledger is not taken over, but nobody may owe money without being listed
            if account in owners:
                self.issue("BLOCK", "PARTNER_ACCOUNT_NOT_LISTED", "KONTO", account, f"{codes[account]}, balance {amount}")
            elif amount:
                self.issue("INFO", "ACCOUNT_NOT_TAKEN_OVER", "KONTO", account, f"{codes[account]}, balance {amount}")
        groups, nobody = defaultdict(list), defaultdict(list)
        for me, r in rows.items():
            root = self.root(rows, r)
            mine, only = self.document_partner(r), owners[r["KONTO_ID"]]
            if mine and len(only) == 1 and mine not in only:
                self.hold("FIN_NALOG_DNEVNIK", me, "BALANCE_PARTNER_UNCLEAR", f"document {mine}, account {min(only)}")
                continue
            partner = mine or (min(only) if len(only) == 1 else None) or self.document_partner(root)
            place = ("document", root["ZAGLAVLJE_ID"]) if key(root["ZAGLAVLJE_ID"]) else ("row", root["ID"])
            if not partner or not self.known("POSLOVNI_PARTNER", partner):
                nobody[accounts[r["KONTO_ID"]], place].append(r)
                continue
            if r["STORNO"] == 1:
                self.issue("REVIEW", "BALANCE_ROW_REVERSED", "FIN_NALOG_DNEVNIK", me, "counted, as in the sums of ACIS")
            groups[accounts[r["KONTO_ID"]], partner, place].append((root, r))
        for members in nobody.values():
            if sum(number(r["DUGUJE"]) - number(r["POTRAZUJE"]) for r in members):
                for r in members:
                    self.hold("FIN_NALOG_DNEVNIK", r["ID"], "BALANCE_WITHOUT_PARTNER",
                              f"{r['DUGUJE']} {r['POTRAZUJE']}, contact {r['KONTAKT_ID'] or 0}")
            else:
                self.settled(members, "without a partner")
        tied = defaultdict(Decimal)
        for (kind, partner, _), members in groups.items():
            side = 1 if kind in ("RECEIVABLE", "ADVANCE_PAID") else -1  # the invoice rather than an older payment of the same document
            first = min((root for root, _ in members), key=lambda r: (
                side * (number(r["DUGUJE"]) - number(r["POTRAZUJE"])) <= 0, r["DATUM"], r["ID"]))
            self.open_item(kind, partner, first, [r for _, r in members], tied)
        sums = defaultdict(Decimal)
        for item in self.out["open_item"]:
            sums[item["kind"], item["partner_id"]] += item["amount"]
        if not any(sums.values()):
            self.issue("BLOCK", "LEDGER_HAS_NOTHING_OPEN", "FIN_NALOG_DNEVNIK", None,
                       f"{len(rows)} rows before the day, no partner owes or is owed anything; perhaps the year was closed or is in another database")
        for terms in self.out["order_terms"]:
            if terms["advance_amount"] and terms["advance_amount"] != tied[terms["document_id"]]:
                self.issue("REVIEW", "ADVANCE_DIFFERS_FROM_ORDER", "ZAGLAVLJE", terms["document_id"],
                           f"agreed {terms['advance_amount']}, booked {tied[terms['document_id']]}")

    def document_partner(self, row):
        document = self.headers.get(key(row["ZAGLAVLJE_ID"]))
        return key(document["POSLOVNI_PARTNER_ID"]) if document else None

    def root(self, rows, row):
        """Follow the closing links to the first row; in a circle, to the lowest number in it."""
        path = [row["ID"]]
        while target := key(rows[path[-1]]["ID_REDA_ZA_ZATVARANJE"]):
            if target not in rows:
                later = self.dates.get(target) and self.dates[target] >= self.day
                self.said_once("BALANCE_CLOSES_LATER_ROW" if later else "BALANCE_CLOSES_UNKNOWN_ROW", path[-1], str(target))
                break
            if target in path:
                if target != path[-1]:
                    self.issue("REVIEW", "BALANCE_LINKS_IN_A_CIRCLE", "FIN_NALOG_DNEVNIK", row["ID"], str(target))
                return rows[min(path[path.index(target):])]
            path.append(target)
        return rows[path[-1]]

    def said_once(self, code, row, detail):
        if (code, row) not in self.said:
            self.said.add((code, row))
            self.issue("REVIEW", code, "FIN_NALOG_DNEVNIK", row, detail)

    @staticmethod
    def mark(booked, accounts, row):
        """An advance is not the booking of an invoice, and neither is a row without an amount."""
        amount = number(row["DUGUJE"]) - number(row["POTRAZUJE"])
        if amount and accounts[row["KONTO_ID"]] in ("RECEIVABLE", "PAYABLE"):
            booked.add((row["ZAGLAVLJE_ID"], amount > 0))

    def settled(self, members, whose):
        self.left_out["booked rows of settled amounts"] += len(members)
        if rest := sum(number(r["DUGUJE_DRUGA_VALUTA"]) - number(r["POTRAZUJE_DRUGA_VALUTA"]) for r in members):
            self.issue("REVIEW", "BALANCE_FOREIGN_REST", "FIN_NALOG_DNEVNIK", min(r["ID"] for r in members), f"{whose}, debit less credit {rest}")

    def not_booked(self):
        """Goods of these documents are in the opening stock, but what is owed for them is not in the ledger of the day.
        A document that takes goods out is booked by a debit, one that brings them in by a credit; a payment is on the other side.
        ACIS writes a return as a negative quantity on the side of the sale or purchase."""
        waiting = defaultdict(list)
        for r in self.old("SELECT d.id, d.document_kind_id AS kind, d.partner_id, SUM(ABS(l.gross_amount)) AS gross, "
                          "SUM(CASE l.direction WHEN 'OUT' THEN 1 WHEN 'IN' THEN -1 ELSE 0 END * SIGN(l.quantity) * ABS(l.gross_amount)) AS net FROM document d JOIN document_kind k ON "
                          "k.id = d.document_kind_id JOIN document_line l ON l.document_id = d.id WHERE k.flow IN ('SALE', 'PURCHASE') AND "
                          "d.document_date < %(day)s GROUP BY 1, 2, 3 HAVING SUM(ABS(l.gross_amount)) <> 0 ORDER BY 1"):
            sides = {(r["id"], side) for side in (True, False) if r["net"] == 0 or side == (r["net"] > 0)}
            if self.booked & sides:
                continue
            if not r["partner_id"]:
                waiting["DOCUMENTS_WITHOUT_PARTNER", r["kind"]].append(r)
            elif self.booked_later & sides:
                self.issue("REVIEW", "DOCUMENT_BOOKED_LATER", "ZAGLAVLJE", r["id"], f"gross {r['gross']}")
            else:
                waiting["DOCUMENTS_NOT_BOOKED", r["kind"]].append(r)
        for (code, kind), found in waiting.items():
            contacts = sum(1 for r in found if key(self.headers[r["id"]]["KONTAKT_ID"]))
            self.issue("REVIEW", code, "VRSTA_DOKUMENTA", kind, f"{len(found)} documents, gross {sum(r['gross'] for r in found)}, {contacts} name a contact")

    def open_item(self, kind, partner, first, members, tied):
        sign = 1 if kind in ("RECEIVABLE", "ADVANCE_PAID") else -1
        amount = sign * sum(number(r["DUGUJE"]) - number(r["POTRAZUJE"]) for r in members)
        if not amount:
            self.settled(members, f"partner {partner}")
            return
        me = min(r["ID"] for r in members)
        if amount < 0:
            self.issue("REVIEW", "BALANCE_ON_OTHER_SIDE", "FIN_NALOG_DNEVNIK", me, f"{kind} {amount}")
        currencies = {self.crosswalk["valuta"].get(str(r["VALUTA_ID"] or 0)) for r in members}
        foreign = foreign_amount = None
        if currencies != {self.base}:
            self.issue("REVIEW", "BALANCE_IN_FOREIGN_CURRENCY", "FIN_NALOG_DNEVNIK", me, " ".join(sorted(map(str, currencies))))
            if len(currencies) == 1 and None not in currencies:
                foreign = min(currencies)
                foreign_amount = sign * sum(number(r["DUGUJE_DRUGA_VALUTA"]) - number(r["POTRAZUJE_DRUGA_VALUTA"]) for r in members)
        document = self.headers.get(key(first["ZAGLAVLJE_ID"]))
        due = None
        if document and document["DATUM_DOKUMENTA"] and 0 < (document["ROK_PLACANJA"] or 0) < 3660:
            due = document["DATUM_DOKUMENTA"] + dt.timedelta(days=document["ROK_PLACANJA"])
        order = None
        if kind.startswith("ADVANCE"):
            sources = {key(r["ZAGLAVLJE_ID"]) for r in members} - {None}
            sources |= {parent for s in sources for parent in self.parents.get(s, ())}
            side = "SALE" if kind == "ADVANCE_RECEIVED" else "PURCHASE"
            orders = {s for s in sources if ("ZAGLAVLJE", s) in self.map
                      and self.crosswalk["order_kinds"][str(self.headers[s]["VRSTA_DOKUMENTA_ID"])]["side"] == side}
            if len(orders) == 1:
                order = min(orders)
                tied[order] += amount
            else:
                self.issue("REVIEW", "ADVANCE_WITHOUT_ORDER", "FIN_NALOG_DNEVNIK", me, f"partner {partner}, {amount}")
        for r in members:
            self.map["FIN_NALOG_DNEVNIK", r["ID"]] = ("open_item", me)
        self.out["open_item"].append({
            "id": me, "partner_id": partner, "kind": kind, "order_document_id": order,
            "reference": self.shown(document) if document else text(first["OPIS"]) or f"ACIS-{me}", "item_date": first["DATUM"],
            "due_date": due, "amount": amount, "foreign_currency": foreign, "foreign_amount": foreign_amount})


def write(opening, target, crosswalk_hash):
    cursor = target.cursor()
    cursor.execute("SELECT COUNT(*) FROM pg_class WHERE relnamespace = 'public'::regnamespace")
    if cursor.fetchone()[0]:
        raise SystemExit("the target database is not empty")
    for name in ("core", "import"):
        cursor.execute((HERE / "schema" / f"{name}.sql").read_text())
    for table in (*COPIED, *NEW):
        if rows := opening.out[table]:
            copy(cursor, table, list(rows[0]), (list(row.values()) for row in rows))
    cursor.execute(BALANCE)
    source = opening.source
    cursor.execute("INSERT INTO import_run (source_name, posting_set, started_at, crosswalk_sha256, opening_day) "
                   "VALUES ('invented sample', %s, now(), %s, %s)", (source.set, crosswalk_hash, opening.day))
    kept = {t: {r["id"] for r in opening.out[t]} for t in COPIED if not opening.out[t] or "id" in opening.out[t][0]}
    copy(cursor, "import_map", ("source_table", "source_id", "target_table", "target_id"),
         ((source.name(t), i, where, id_) for (t, i), (where, id_) in opening.map.items() if where not in kept or id_ in kept[where] or where in NEW))
    copy(cursor, "import_quarantine", ("source_table", "source_id", "code"),
         ((source.name(t), i, code) for (t, i), code in opening.held.items()))
    copy(cursor, "import_issue", ("severity", "code", "source_table", "source_id", "detail"), opening.issues)
    for table in (*COPIED, *NEW):
        cursor.execute("SELECT pg_get_serial_sequence(%s, 'id') FROM pg_attribute WHERE attrelid = %s::regclass AND attname = 'id'",
                       (table, table))
        if (found := cursor.fetchone()) and found[0]:
            cursor.execute(f"SELECT setval(%s, (SELECT COALESCE(MAX(id), 0) + 1 FROM {table}), false)", found)
    cursor.execute((HERE / "schema" / "postgres.sql").read_text())
    target.commit()


def make(source_path, staging_name, target_name, day, port, crosswalk_path):
    raw = crosswalk_path.read_bytes()
    if wrong := reconcile.reconcile(source_path, staging_name, port, crosswalk_path)["count"]["LOAD"]:
        raise SystemExit(f"the staging database is not a correct load of this source: {wrong} differences, see reconcile.py")
    source = Source(source_path)
    try:
        with open_target(port, staging_name) as staging, open_target(port, target_name) as target:
            run = staging.execute("SELECT posting_set, crosswalk_sha256, opening_day FROM import_run").fetchall()
            if run != [(source.set, hashlib.sha256(raw).hexdigest(), None)]:
                raise SystemExit("the staging database was not filled from this source with this crosswalk")
            opening = Opening(source, staging, day, json.loads(raw))
            opening.convert()
            try:
                write(opening, target, hashlib.sha256(raw).hexdigest())
            except Exception as error:
                error.add_note("nothing was written; messages so far: " + str(Counter(code for _, code, *_ in opening.issues)))
                raise
    finally:
        source.close()
    return opening


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("source")
    parser.add_argument("staging")
    parser.add_argument("target")
    parser.add_argument("--day", type=dt.date.fromisoformat, required=True)
    parser.add_argument("--port", type=int, default=5490)
    parser.add_argument("--crosswalk", type=Path, default=HERE / "mapping" / "crosswalk.sample.json")
    options = parser.parse_args()
    done = make(options.source, options.staging, options.target, options.day, options.port, options.crosswalk)
    for table in (*COPIED, *NEW):
        if done.out[table]:
            print(f"{len(done.out[table]):8} {table}")
    for what, count in sorted(done.left_out.items()):
        print(f"{count:8} left out: {what}")
    for (severity, code), count in sorted(Counter((s, c) for s, c, *_ in done.issues).items()):
        print(f"{severity:6} {code}: {count}")
    raise SystemExit(1 if any(severity == "BLOCK" for severity, *_ in done.issues) else 0)
