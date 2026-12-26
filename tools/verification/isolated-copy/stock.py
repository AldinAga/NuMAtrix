"""TASK-0002-013: documents in use, and stock balances against the sum of their lines.

The rules are docs/business-rules/stock-valuation BR-INV-001, 002, 003 and 005. They were read from
the legacy procedure and are repeated here as arithmetic; the procedure itself is not called.
"""
from __future__ import annotations

import functools
from collections import Counter, defaultdict
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

import privacy
from engine import QueryError

ZERO = Decimal(0)
CENT, UNIT = Decimal("0.01"), Decimal("0.0001")
PRICES = ("FAK_CENA_BEZ_P", "FAK_CENA_SA_P", "NAB_CENA_BEZ_P", "NAB_CENA_SA_P", "PROD_CENA_BEZ_P", "PROD_CENA_SA_P")
CORRECTIONS = {p: p.replace("CENA", "VRED") for p in PRICES if not p.startswith("PROD")}
VALUE_CORRECTION_KIND = 875
LAST_PRICES = {p: p.replace("FAK_", "FAKTURNA_").replace("NAB_", "NABAVNA_") for p in PRICES}
EXPECTED_LABELS = ("jednako", "nema reda, a zbir ulaza i izlaza je 0", "prazno stanje bez stavki",
                   "samo rezervacija, stari obračun ne pravi red")
MISSING_ROW, NO_LINES = "nema reda, a ima prometa", "stanje bez ijedne stavke"
SEVERAL_ROWS = "više redova za isti par"
EXACT_LIMIT = 90_000_000_000  # an exact product keeps 8 decimals in 64 bits, so it ends at 92 billion
MAX_LARGE_PAIRS = 300


def number(text: str | None) -> Decimal:
    return Decimal(text) if text else ZERO


@functools.lru_cache(maxsize=200_000)
def optional(text: str | None) -> Decimal | None:
    return None if text is None else Decimal(text)


def rounded(value: Decimal, step: Decimal) -> Decimal:
    return value.quantize(step, ROUND_HALF_UP)


def divided(numerator: Decimal, denominator: Decimal, scale: int) -> Decimal:
    """Firebird division of exact numbers: extra digits are cut off, then the result is stored with 4."""
    return rounded((numerator / denominator).quantize(Decimal(1).scaleb(-scale), ROUND_DOWN), UNIT)


def expected_prices(sums: dict[str, Decimal | None], corrections: dict[str, Decimal], last: dict[str, Decimal],
                    initial: bool) -> dict[str, tuple[Decimal, ...]]:
    """Accepted average prices by BR-INV-002, 003 and 005. `last` holds the last prices stored in the same row."""
    quantity, received, issued = sums["KOLICINA"], sums["ULAZ"], sums["IZLAZ"]
    result = {}
    for price in PRICES:
        correction = corrections.get(price, ZERO)
        value: Decimal | None = ZERO
        if rounded(quantity, CENT) > 0:
            value = sums["S_" + price]
            if value is not None:
                value = divided(rounded(rounded(value, CENT) + correction, CENT), quantity, 6)
        elif price.startswith("PROD"):
            sold = sums["P_" + price]
            if rounded(issued, CENT) != 0:
                value = None if sold is None else divided(rounded(sold, CENT), issued, 6)
            elif initial and issued == 0 and rounded(received, CENT) != 0 and sold:
                # Only the update of an existing row in the initial set divides sales by receipts.
                result[price] = (divided(rounded(sold, CENT), received, 6), ZERO)
                continue
        elif rounded(received, CENT) != 0:
            value = sums["D_" + price]
            if value is not None:
                value = divided(rounded(rounded(value, CENT) + correction, CENT) - correction, received, 8)
        if value is None:  # Every price is NULL: only the invoice average falls back to the last price.
            value = last[price] if price.startswith("FAK") else ZERO
        result[price] = (last[price] if value < 0 else value,)
    return result


def classify(difference: Decimal) -> str:
    """The legacy arithmetic is repeated to the last digit, so even a small difference is a real one."""
    if difference == 0:
        return "jednako"
    return "razlika do 0,01" if abs(difference) <= CENT else "razlika"


def pieces_join(enabled: bool) -> tuple[str, str]:
    """Join and divisor for issues that are recorded in pieces (BR-INV-001)."""
    if not enabled:
        return "", "1"
    return ("LEFT JOIN (SELECT ARTIKAL_ID, MAX(CAST(U_JEDINICI_MERE AS INTEGER)) AS N FROM ARTIKAL_PAKOVANJA "
            "GROUP BY ARTIKAL_ID) K ON K.ARTIKAL_ID = D.ARTIKAL_ID AND O.VRSTA_OBJEKTA_ID = 1 AND K.N > 1", "COALESCE(K.N, 1)")


def line_sums(context, prefix: str, pieces_enabled: bool) -> tuple[dict, set, bool]:
    """Sums per object and item, pairs too large for exact arithmetic, and whether the rest is exact."""
    pieces, per_unit = pieces_join(pieces_enabled)
    source = (f"FROM {prefix}DNEVNIK D JOIN {prefix}ZAGLAVLJE Z ON Z.ID = D.ZAGLAVLJE_ID "
              f"LEFT JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID {pieces} "
              "WHERE (COALESCE(O.OBJEKAT_ID_01_ZA_REZERVACIJE, 0) <= 0 "
              "OR Z.INT_OBJEKAT_ID <> O.OBJEKAT_ID_01_ZA_REZERVACIJE) {extra} GROUP BY 1, 2")
    keys = {"O": "Z.OBJEKAT_ID", "A": "D.ARTIKAL_ID"}

    def columns(cast: str) -> dict[str, str]:
        result = dict(keys, ULAZ="SUM(D.ULAZ)", IZLAZ=f"SUM(D.IZLAZ / {per_unit})")
        for p in PRICES:
            incoming, outgoing = f"{cast.format('D.ULAZ')} * D.{p}", f"{cast.format('D.IZLAZ')} * D.{p}"
            result["S_" + p] = f"SUM(({incoming}) - ({outgoing}))"
            result["D_" + p] = f"SUM({incoming})"
            if p.startswith("PROD"):
                result["P_" + p] = f"SUM({outgoing})"
        return result

    database, exact, large = context.databases["MAIN"], True, set()
    try:
        rows = context.engine.select(database, columns("{}"), source.format(extra=""))
    except QueryError as error:
        # One absurd line overflows the exact sum. Find such pairs, so that all the others stay exact.
        context.note(prefix + "DNEVNIK zbir", error, unfinished=False)
        size = "SUM(ABS(CAST({} AS DOUBLE PRECISION) * D.{}))"
        # Receipts and issues are added up, because their difference must fit too.
        largest = "MAXVALUE(" + ", ".join(
            " + ".join(f"COALESCE({size.format(q, p)}, 0)" for q in ("D.ULAZ", "D.IZLAZ")) for p in PRICES) + ")"
        large = {(r["O"], r["A"]) for r in context.engine.select(
            database, keys, source.format(extra="") + f" HAVING {largest} > {EXACT_LIMIT}")}
        skip = " ".join(f"AND NOT (Z.OBJEKAT_ID IS NOT DISTINCT FROM {o or 'NULL'} AND D.ARTIKAL_ID IS NOT DISTINCT FROM {a or 'NULL'})"
                        for o, a in sorted(large, key=str)[:MAX_LARGE_PAIRS])
        try:
            rows = context.engine.select(database, columns("{}"), source.format(extra=skip))
        except QueryError as second:
            context.note(prefix + "DNEVNIK zbir bez velikih", second, unfinished=False)
            exact = False  # The large pairs stay out: their amounts would only blur the total.
            rows = context.engine.select(database, columns("CAST({} AS DOUBLE PRECISION)"), source.format(extra=""))
    found = {}
    for r in rows:
        sums = {k: optional(v) for k, v in r.items() if k not in keys}
        # The legacy code sets a missing sum to 0, and the quantity too when either sum is missing.
        sums["NULL"] = sums["ULAZ"] is None or sums["IZLAZ"] is None
        sums["KOLICINA"] = ZERO if sums["NULL"] else sums["ULAZ"] - sums["IZLAZ"]
        sums["ULAZ"], sums["IZLAZ"] = sums["ULAZ"] or ZERO, sums["IZLAZ"] or ZERO
        found[r["O"], r["A"]] = (sums, {})
    extra = f"AND D.ULAZ = 0 AND D.IZLAZ = 0 AND Z.VRSTA_DOKUMENTA_ID = {VALUE_CORRECTION_KIND}"
    for r in context.engine.select(database, dict(keys, **{p: f"SUM(D.{c})" for p, c in CORRECTIONS.items()}),
                                   source.format(extra=extra)):
        if (r["O"], r["A"]) in found:
            found[r["O"], r["A"]][1].update({p: number(r[p]) for p in CORRECTIONS})
    return found, large, exact


def reservations(context, prefix: str, pieces_enabled: bool) -> dict:
    pieces, per_unit = pieces_join(pieces_enabled)
    rows = context.engine.select(
        context.databases["MAIN"],
        {"O": "O.ID", "A": "D.ARTIKAL_ID", "Q": f"SUM(D.ULAZ) - SUM(D.IZLAZ / {per_unit})"},
        f"FROM OBJEKAT O JOIN {prefix}ZAGLAVLJE Z ON Z.OBJEKAT_ID = O.OBJEKAT_ID_01_ZA_REZERVACIJE "
        f"AND Z.INT_OBJEKAT_ID = O.ID JOIN {prefix}DNEVNIK D ON D.ZAGLAVLJE_ID = Z.ID {pieces} "
        "WHERE O.OBJEKAT_ID_01_ZA_REZERVACIJE > 0 GROUP BY 1, 2")
    return {(r["O"], r["A"]): number(r["Q"]) for r in rows}


def balances(context, prefix: str) -> dict:
    fields = ["KOLICINA", "UKUPAN_ULAZ", "UKUPAN_IZLAZ", "REZERVISANO", "RASPOLOZIVO"] + \
        ["PROSECNA_" + p for p in PRICES] + list(LAST_PRICES.values())
    rows = context.engine.select(
        context.databases["MAIN"], dict({"O": "OBJEKAT_ID", "A": "ARTIKAL_ID"}, **{f: f for f in fields}),
        f"FROM {prefix}TRENUTNO_STANJE ORDER BY ID")
    found = defaultdict(list)
    for r in rows:
        found[r["O"], r["A"]].append({f: optional(r[f]) for f in fields})
    return found


def several_packages(context) -> set[str | None]:
    return {r["A"] for r in context.engine.select(
        context.databases["MAIN"], {"A": "ARTIKAL_ID"}, "FROM ARTIKAL_PAKOVANJA GROUP BY 1 HAVING COUNT(*) > 1")}


class Comparison:
    """Result of one set of documents. Amounts of money are kept apart: they do not leave the machine."""

    def __init__(self):
        self.counts, self.totals = Counter(), Counter()
        self.differences: list[tuple] = []  # pair, kind, check, label, difference, computed value or None
        self.table_value = self.line_value = self.value_differences = self.line_size = ZERO
        self.wrong_quantity: set[tuple] = set()
        self.uncounted = 0  # pairs whose value could not be computed
        self.exact = True

    def record(self, pair, kind: str, check: str, label: str, difference: Decimal = ZERO, computed: Decimal | None = None):
        self.counts[kind, check, label] += 1
        if computed is None:
            self.totals[kind, check, label] += abs(difference)
        if label in (MISSING_ROW, NO_LINES, SEVERAL_ROWS) and difference or check == "količina" and label != "jednako":
            self.wrong_quantity.add(pair)
        if label not in EXPECTED_LABELS:
            self.differences.append((pair, kind, check, label, difference, computed))


def compare_set(context, prefix: str, kinds: dict[str, str], pieces_enabled: bool) -> Comparison:
    lines, large, exact = line_sums(context, prefix, pieces_enabled)
    reserved, table = reservations(context, prefix, pieces_enabled), balances(context, prefix)
    packages = several_packages(context) if pieces_enabled else set()
    result = Comparison()
    result.exact = exact

    for pair in sorted(lines.keys() | table.keys() | large | reserved.keys(), key=str):
        kind, rows = kinds.get(pair[0], "nema objekta"), table.get(pair, [])

        def record(check, label, difference=ZERO, computed=None):
            result.record(pair, kind, check, label, difference, computed)

        if len(rows) > 1:
            record("red stanja", SEVERAL_ROWS, Decimal(len(rows) - 1))
        stored = sum(((r["KOLICINA"] or ZERO) * (r["PROSECNA_NAB_CENA_BEZ_P"] or ZERO) for r in rows), ZERO)
        if None in pair:
            record("red stanja", "stavke ili stanje bez artikla ili objekta")
            result.uncounted += 1
            continue
        if pair in large:
            record("red stanja", "prevelik iznos: stari obračun može da pukne")
            result.uncounted += 1
            continue
        if pair in lines and kind == "1" and pair[1] in packages:
            record("red stanja", "više pakovanja: stari obračun puca")
            result.uncounted += 1
            continue
        if pair not in lines:
            for r in rows:
                rest = [r["KOLICINA"], r["UKUPAN_ULAZ"], r["UKUPAN_IZLAZ"], (r["REZERVISANO"] or ZERO) - reserved.get(pair, ZERO),
                        ZERO if r["RASPOLOZIVO"] is None else r["RASPOLOZIVO"] - (r["KOLICINA"] or ZERO) + (r["REZERVISANO"] or ZERO)]
                record("red stanja", NO_LINES if any(rest) else "prazno stanje bez stavki", r["KOLICINA"] or ZERO)
            if not rows and reserved.get(pair):
                record("red stanja", "samo rezervacija, stari obračun ne pravi red", reserved[pair])
            result.table_value += stored
            result.value_differences += abs(stored)
            continue
        sums, corrections = lines[pair]
        if sums["NULL"]:
            record("stavke", "svi ulazi ili svi izlazi su NULL, stari obračun daje količinu 0")
        if not rows:
            received, issued = sums["ULAZ"], sums["IZLAZ"]
            if not prefix:  # The final set creates a row only for quantities that are not 0 on two decimals.
                received, issued = rounded(received, CENT), rounded(issued, CENT)
            if received or issued:
                record("red stanja", MISSING_ROW, sums["KOLICINA"])
                nothing = dict.fromkeys(PRICES, ZERO)
                purchase = expected_prices(sums, corrections, nothing, False)["NAB_CENA_BEZ_P"][0]
                result.line_value += sums["KOLICINA"] * purchase
                result.line_size += abs(sums["KOLICINA"] * purchase)
                result.value_differences += abs(sums["KOLICINA"] * purchase)
                result.uncounted += sums["KOLICINA"] > 0 and purchase == 0
            else:
                record("red stanja", "nema reda, a zbir ulaza i izlaza je 0")
            continue
        # Every row of a duplicated pair is checked: the legacy procedure writes them all.
        for row in rows:
            if row["KOLICINA"] is None:
                record("količina", "količina u tabeli je NULL")
            quantity, booked = row["KOLICINA"] or ZERO, row["REZERVISANO"] or ZERO
            if row["RASPOLOZIVO"] is not None and row["RASPOLOZIVO"] != quantity - booked:
                record("red stanja", "red nije potpuno preračunat (raspoloživo nije količina minus rezervisano)")
            for check, value, computed in (("količina", quantity, sums["KOLICINA"]),
                                           ("ukupan ulaz", row["UKUPAN_ULAZ"] or ZERO, sums["ULAZ"]),
                                           ("ukupan izlaz", row["UKUPAN_IZLAZ"] or ZERO, sums["IZLAZ"]),
                                           ("rezervisano", booked, reserved.get(pair, ZERO))):
                record(check, classify(value - computed), value - computed)
            last = {p: row[LAST_PRICES[p]] or ZERO for p in PRICES}
            prices = expected_prices(sums, corrections, last, bool(prefix))
            for price, accepted in prices.items():
                value = row["PROSECNA_" + price] or ZERO
                computed = value if value in accepted else accepted[0]
                record("prosek " + price, classify(value - computed), value - computed, computed)
        result.table_value += stored
        value = sums["KOLICINA"] * prices["NAB_CENA_BEZ_P"][0]
        result.line_value += value
        result.line_size += abs(value)
        result.value_differences += abs(stored - value)
    return result


def document_matrix(context) -> int:
    """Kinds of documents used in the reference year and their effect on stock."""
    database, year = context.databases["MAIN"], context.reference_date[:4]
    public, private = [], []
    for label, prefix in (("početni", "RM_"), ("konačni", "")):
        headers = context.engine.select(
            database, {"V": "Z.VRSTA_DOKUMENTA_ID", "T": "MAX(V.TIP_DOKUMENTA)", "N": "COUNT(*)",
                       "S": "COALESCE(SUM(IIF(Z.STORNO = 1, 1, 0)), 0)"},
            f"FROM {prefix}ZAGLAVLJE Z LEFT JOIN VRSTA_DOKUMENTA V ON V.ID = Z.VRSTA_DOKUMENTA_ID "
            f"WHERE EXTRACT(YEAR FROM Z.DATUM_DOKUMENTA) = {year} GROUP BY 1 ORDER BY 1")
        lines = {r["V"]: r for r in context.engine.select(
            database, {"V": "Z.VRSTA_DOKUMENTA_ID", "N": "COUNT(*)",
                       "UP": "SUM(IIF(D.ULAZ > 0, 1, 0))", "UN": "SUM(IIF(D.ULAZ < 0, 1, 0))",
                       "IP": "SUM(IIF(D.IZLAZ > 0, 1, 0))", "IN": "SUM(IIF(D.IZLAZ < 0, 1, 0))",
                       "NAB": "CAST(SUM(CAST(D.NAB_VRED_BEZ_P AS DOUBLE PRECISION)) AS NUMERIC(18,2))",
                       "PROD": "CAST(SUM(CAST(D.PROD_V_BEZRAB_BEZP AS DOUBLE PRECISION)) AS NUMERIC(18,2))"},
            f"FROM {prefix}ZAGLAVLJE Z JOIN {prefix}DNEVNIK D ON D.ZAGLAVLJE_ID = Z.ID "
            f"WHERE EXTRACT(YEAR FROM Z.DATUM_DOKUMENTA) = {year} GROUP BY 1")}
        total = {c: sum((abs(number(r[c])) for r in lines.values()), ZERO) for c in ("NAB", "PROD")}
        for h in headers:
            r = lines.get(h["V"], {})
            share = [f"{100 * abs(number(r.get(c))) / total[c]:.1f}" if total[c] else "0.0" for c in ("NAB", "PROD")]
            effect = [r.get(c) or 0 for c in ("N", "UP", "UN", "IP", "IN")]
            public.append([label, h["V"], h["T"], h["N"], h["S"], *effect, *share])
            private.append([label, h["V"], h["T"], h["N"], r.get("NAB") or 0, r.get("PROD") or 0])
    privacy.write_csv(context.out / "dokumenta-u-upotrebi.csv",
                      ["skup", "vrsta", "tip", "dokumenata", "storno", "stavki", "ulaz veći od 0", "ulaz manji od 0",
                       "izlaz veći od 0", "izlaz manji od 0", "udeo nabavne vrednosti %", "udeo prodajne vrednosti %"], public)
    # Turnover is confidential. The amounts stay on the machine, the shares leave it.
    privacy.write_csv(context.private / "dokumenta-iznosi.csv",
                      ["skup", "vrsta", "tip", "dokumenata", "nabavna vrednost", "prodajna vrednost posle rabata"], private)
    return len(public)


def percent(difference: Decimal, base: Decimal) -> str:
    return f"{100 * difference / abs(base):+.4f}" if base else "bez osnove"


def excluded_lines(context, prefix: str) -> dict:
    """Lines that neither the legacy code nor this comparison sees, because INT_OBJEKAT_ID is NULL."""
    return context.engine.select(
        context.databases["MAIN"], {"N": "COUNT(*)", "Q": "COALESCE(SUM(D.ULAZ), 0) - COALESCE(SUM(D.IZLAZ), 0)"},
        f"FROM {prefix}DNEVNIK D JOIN {prefix}ZAGLAVLJE Z ON Z.ID = D.ZAGLAVLJE_ID JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID "
        "WHERE O.OBJEKAT_ID_01_ZA_REZERVACIJE > 0 AND Z.INT_OBJEKAT_ID IS NULL")[0]


def run(context) -> str:
    database = context.databases["MAIN"]
    documents = document_matrix(context)
    kinds = {r["ID"]: r["V"] or "" for r in context.engine.select(database, {"ID": "ID", "V": "VRSTA_OBJEKTA_ID"}, "FROM OBJEKAT")}
    parameter = context.engine.select(database, {"V": "VREDNOST"}, "FROM PARAMETAR WHERE ID = 22")
    pieces_enabled = bool(parameter) and parameter[0]["V"] == "1"
    summary, public, private, notes, amounts, messages = [], [], [], [], [], []
    for label, prefix in (("početni", "RM_"), ("konačni", "")):
        result = compare_set(context, prefix, kinds, pieces_enabled)
        for key, count in sorted(result.counts.items()):
            is_price = key[1].startswith("prosek")
            summary.append([label, *key, count, "" if is_price else privacy.figure(f"{result.totals[key].normalize():f}")])
        for (place, item), kind, check, what, difference, computed in result.differences:
            # The difference of a price can be the price itself, so only its share leaves.
            figure = percent(difference, computed) + (" %" if computed else "") if computed is not None else privacy.figure(f"{difference.normalize():f}")
            public.append([label, context.pseudonyms.label("OBJ", place or ""), kind,
                           context.pseudonyms.label("ART", item or ""), check, what, figure])
            private.append([label, place, kind, item, check, what, difference, computed])
        value = result.table_value - result.line_value
        amounts.append([label, rounded(result.table_value, CENT), rounded(result.line_value, CENT), rounded(value, CENT)])
        excluded = excluded_lines(context, prefix)
        notes += [[label, "vrednost zaliha u tabeli prema stavkama, %", percent(value, result.line_value)],
                  [label, "zbir apsolutnih razlika vrednosti po parovima, %", percent(result.value_differences, result.line_size).lstrip("+")],
                  [label, "parova čija vrednost nije uračunata", result.uncounted],
                  [label, "tačna aritmetika", "da" if result.exact else "ne, svi zbirovi su približni i male razlike nisu pouzdane"],
                  [label, "stavki koje stari obračun preskače jer je INT_OBJEKAT_ID prazan", excluded["N"]],
                  [label, "količina u tim stavkama", privacy.figure(excluded["Q"])]]
        messages.append(f"{label}: količina ne odgovara stavkama za {len(result.wrong_quantity)} parova objekat i artikal, "
                        f"vrednost nije uračunata za {result.uncounted}")
    notes += [["oba", "izlaz se deli brojem komada (parametar 22)", "da" if pieces_enabled else "ne"],
              ["oba", "artikala sa više redova pakovanja", len(several_packages(context))],
              ["oba", "nije poređeno", "raspoloživo samo prema količini i rezervaciji; poslednje cene i marže nisu računate, a red koji nedostaje "
               "uz zbir ulaza i izlaza 0 nije greška ni kad stari obračun pravi red zbog poslednje cene"],
              ["oba", "vrlo velike vrednosti", "preko oko 9 milijardi prosek može da odstupi za 0,0001 zbog deljenja u Firebirdu"]]
    privacy.write_csv(context.out / "zalihe-zbir.csv", ["skup", "vrsta objekta", "provera", "rezultat", "broj", "zbir razlika količine"], summary)
    header = ["skup", "objekat", "vrsta objekta", "artikal", "provera", "rezultat"]
    privacy.write_csv(context.out / "zalihe-razlike.csv", header + ["razlika"], public)
    privacy.write_csv(context.private / "zalihe-razlike-iznosi.csv", header + ["razlika", "obračunata vrednost"], private)
    privacy.write_csv(context.private / "zalihe-vrednost.csv", ["skup", "u tabeli", "po stavkama", "razlika"], amounts)
    privacy.write_csv(context.out / "zalihe-napomene.csv", ["skup", "stavka", "vrednost"], notes)
    return f"vrsta dokumenata u {context.reference_date[:4]}. godini: {documents}; " + "; ".join(messages)
