"""TASK-0002-013: documents in use, and stock balances against the sum of their lines.

The rules are docs/business-rules/stock-valuation BR-INV-001, 002, 003 and 005. They were read from
the legacy procedure and are repeated here as arithmetic; the procedure itself is not called.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

import privacy
from engine import QueryError

ZERO = Decimal(0)
CENT, UNIT = Decimal("0.01"), Decimal("0.0001")
PRICES = ("FAK_CENA_BEZ_P", "FAK_CENA_SA_P", "NAB_CENA_BEZ_P", "NAB_CENA_SA_P", "PROD_CENA_BEZ_P", "PROD_CENA_SA_P")
CORRECTIONS = {p: p.replace("CENA", "VRED") for p in PRICES if not p.startswith("PROD")}
VALUE_CORRECTION_KIND = 875
ROUNDING_LIMIT = CENT


def number(text: str | None) -> Decimal:
    return Decimal(text) if text else ZERO


def rounded(value: Decimal, step: Decimal) -> Decimal:
    return value.quantize(step, ROUND_HALF_UP)


def divided(numerator: Decimal, denominator: Decimal, scale: int) -> Decimal:
    """Firebird division of exact numbers: extra digits are cut off, then the result is stored with 4."""
    return rounded((numerator / denominator).quantize(Decimal(1).scaleb(-scale), ROUND_DOWN), UNIT)


def expected_prices(sums: dict[str, Decimal], corrections: dict[str, Decimal]) -> dict[str, Decimal | None]:
    """Average prices by BR-INV-002, 003 and 005. None: the legacy code takes the last price instead."""
    quantity, received, issued = sums["KOLICINA"], sums["ULAZ"], sums["IZLAZ"]
    result: dict[str, Decimal | None] = {}
    for price in PRICES:
        correction = corrections.get(price, ZERO)
        value = ZERO
        if rounded(quantity, CENT) > 0:
            balance = rounded(rounded(sums["S_" + price], CENT) + correction, CENT)
            value = divided(balance, quantity, 6)
        elif price.startswith("PROD"):
            if rounded(issued, CENT) != 0:
                value = divided(rounded(sums["P_" + price], CENT), issued, 6)
        elif rounded(received, CENT) != 0:
            total = rounded(rounded(sums["D_" + price], CENT) + correction, CENT) - correction
            value = divided(total, received, 8)
        result[price] = None if value < 0 else value
    return result


def classify(difference: Decimal) -> str:
    if difference == 0:
        return "jednako"
    return "zaokruživanje" if abs(difference) <= ROUNDING_LIMIT else "razlika"


def line_sums(context, prefix: str, pieces_enabled: bool) -> tuple[dict, bool]:
    """Sums per object and item. Returns also whether exact arithmetic was possible."""
    pieces = ("LEFT JOIN (SELECT ARTIKAL_ID, MAX(CAST(U_JEDINICI_MERE AS INTEGER)) AS N FROM ARTIKAL_PAKOVANJA "
              "GROUP BY ARTIKAL_ID) K ON K.ARTIKAL_ID = D.ARTIKAL_ID AND O.VRSTA_OBJEKTA_ID = 1 AND K.N > 1"
              if pieces_enabled else "")
    per_unit = "COALESCE(K.N, 1)" if pieces_enabled else "1"
    source = (f"FROM {prefix}DNEVNIK D JOIN {prefix}ZAGLAVLJE Z ON Z.ID = D.ZAGLAVLJE_ID "
              f"JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID {pieces} "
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

    database, exact = context.databases["MAIN"], True
    try:
        rows = context.engine.select(database, columns("{}"), source.format(extra=""))
    except QueryError as error:
        # One absurd line can overflow the exact sum of a whole database.
        context.note(prefix + "DNEVNIK zbir", error)
        exact = False
        rows = context.engine.select(database, columns("CAST({} AS DOUBLE PRECISION)"), source.format(extra=""))
    found = {}
    for r in rows:
        sums = {k: number(v) for k, v in r.items() if k not in keys}
        sums["KOLICINA"] = sums["ULAZ"] - sums["IZLAZ"]
        found[r["O"], r["A"]] = (sums, {})
    extra = f"AND D.ULAZ = 0 AND D.IZLAZ = 0 AND Z.VRSTA_DOKUMENTA_ID = {VALUE_CORRECTION_KIND}"
    for r in context.engine.select(database, dict(keys, **{p: f"SUM(D.{c})" for p, c in CORRECTIONS.items()}),
                                   source.format(extra=extra)):
        found[r["O"], r["A"]][1].update({p: number(r[p]) for p in CORRECTIONS})
    return found, exact


def reservations(context, prefix: str, pieces_enabled: bool) -> dict:
    pieces = ("LEFT JOIN (SELECT ARTIKAL_ID, MAX(CAST(U_JEDINICI_MERE AS INTEGER)) AS N FROM ARTIKAL_PAKOVANJA "
              "GROUP BY ARTIKAL_ID) K ON K.ARTIKAL_ID = D.ARTIKAL_ID AND O.VRSTA_OBJEKTA_ID = 1 AND K.N > 1"
              if pieces_enabled else "")
    per_unit = "COALESCE(K.N, 1)" if pieces_enabled else "1"
    rows = context.engine.select(
        context.databases["MAIN"],
        {"O": "O.ID", "A": "D.ARTIKAL_ID", "Q": f"SUM(D.ULAZ) - SUM(D.IZLAZ / {per_unit})"},
        f"FROM OBJEKAT O JOIN {prefix}ZAGLAVLJE Z ON Z.OBJEKAT_ID = O.OBJEKAT_ID_01_ZA_REZERVACIJE "
        f"AND Z.INT_OBJEKAT_ID = O.ID JOIN {prefix}DNEVNIK D ON D.ZAGLAVLJE_ID = Z.ID {pieces} "
        "WHERE O.OBJEKAT_ID_01_ZA_REZERVACIJE > 0 GROUP BY 1, 2")
    return {(r["O"], r["A"]): number(r["Q"]) for r in rows}


def balances(context, prefix: str) -> dict:
    fields = ["KOLICINA", "UKUPAN_ULAZ", "UKUPAN_IZLAZ", "REZERVISANO"] + ["PROSECNA_" + p for p in PRICES]
    rows = context.engine.select(
        context.databases["MAIN"], dict({"O": "OBJEKAT_ID", "A": "ARTIKAL_ID"}, **{f: f for f in fields}),
        f"FROM {prefix}TRENUTNO_STANJE ORDER BY ID")
    found = defaultdict(list)
    for r in rows:
        found[r["O"], r["A"]].append({f: number(r[f]) for f in fields})
    return found


def compare_set(context, prefix: str, kinds: dict[str, str], pieces_enabled: bool):
    """Return (summary counter, sum of differences, difference rows, value difference, exact)."""
    lines, exact = line_sums(context, prefix, pieces_enabled)
    reserved, table = reservations(context, prefix, pieces_enabled), balances(context, prefix)
    counts, totals, differences, value = Counter(), Counter(), [], ZERO

    def record(pair, check: str, label: str, difference: Decimal = ZERO) -> None:
        kind = kinds.get(pair[0], "nema objekta")
        counts[kind, check, label] += 1
        totals[kind, check, label] += abs(difference)
        if label not in ("jednako", "nema reda, a nema ni količine"):
            differences.append([context.pseudonyms.label("OBJ", pair[0] or ""), kind,
                                context.pseudonyms.label("ART", pair[1] or ""), check, label,
                                f"{difference.normalize():f}"])

    for pair in sorted(lines.keys() | table.keys(), key=str):
        rows = table.get(pair, [])
        if len(rows) > 1:
            record(pair, "red stanja", "više redova za isti par", Decimal(len(rows) - 1))
        if pair not in lines:
            quantity = sum((r["KOLICINA"] for r in rows), ZERO)
            record(pair, "red stanja", "stanje bez ijedne stavke" if quantity else "prazno stanje bez stavki", quantity)
            value += sum((r["KOLICINA"] * r["PROSECNA_NAB_CENA_BEZ_P"] for r in rows), ZERO)
            continue
        sums, corrections = lines[pair]
        prices = expected_prices(sums, corrections)
        purchase = prices["NAB_CENA_BEZ_P"]
        if not rows:
            quantity = sums["KOLICINA"]
            moved = sums["ULAZ"] != 0 or sums["IZLAZ"] != 0
            record(pair, "red stanja", "nema reda, a ima prometa" if moved else "nema reda, a nema ni količine", quantity)
            value -= quantity * (purchase or ZERO)
            continue
        # Every row of a duplicated pair is checked: the legacy procedure writes them all.
        for row in rows:
            pairs = {"količina": (row["KOLICINA"], sums["KOLICINA"]),
                     "ukupan ulaz": (row["UKUPAN_ULAZ"], sums["ULAZ"]),
                     "ukupan izlaz": (row["UKUPAN_IZLAZ"], sums["IZLAZ"]),
                     "rezervisano": (row["REZERVISANO"], reserved.get(pair, ZERO))}
            for check, (stored, computed) in pairs.items():
                difference = stored - computed
                record(pair, check, classify(difference), difference)
            for price, computed in prices.items():
                check = "prosek " + price
                if computed is None:
                    record(pair, check, "nije poređeno: negativan prosek se menja poslednjom cenom")
                else:
                    difference = row["PROSECNA_" + price] - computed
                    record(pair, check, classify(difference), difference)
            if purchase is not None:
                value += row["KOLICINA"] * row["PROSECNA_NAB_CENA_BEZ_P"]
        if purchase is not None:
            value -= sums["KOLICINA"] * purchase
    return counts, totals, differences, value, exact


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


def run(context) -> str:
    database = context.databases["MAIN"]
    documents = document_matrix(context)
    kinds = {r["ID"]: r["V"] or "" for r in context.engine.select(database, {"ID": "ID", "V": "VRSTA_OBJEKTA_ID"}, "FROM OBJEKAT")}
    parameter = context.engine.select(database, {"V": "VREDNOST"}, "FROM PARAMETAR WHERE ID = 22")
    pieces_enabled = bool(parameter) and parameter[0]["V"] == "1"
    packages = context.engine.select(database, {"N": "COUNT(*)"},
                                     "FROM (SELECT ARTIKAL_ID FROM ARTIKAL_PAKOVANJA GROUP BY 1 HAVING COUNT(*) > 1)")[0]["N"]
    summary, differences, notes, messages = [], [], [], []
    for label, prefix in (("početni", "RM_"), ("konačni", "")):
        counts, totals, rows, value, exact = compare_set(context, prefix, kinds, pieces_enabled)
        summary += [[label, *key, n, f"{totals[key].normalize():f}"] for key, n in sorted(counts.items())]
        differences += [[label, *row] for row in rows]
        wrong = counts_where(counts, "količina", "razlika")
        notes.append([label, "razlika vrednosti zalihe, tabela minus stavke", f"{rounded(value, CENT):f}"])
        notes.append([label, "tačna aritmetika", "da" if exact else "ne, zbog prekoračenja je korišćen približan zbir"])
        messages.append(f"{label}: količina se razlikuje u {wrong} redova")
    notes.append(["oba", "izlaz se deli brojem komada (parametar 22)", "da" if pieces_enabled else "ne"])
    notes.append(["oba", "artikala sa više redova pakovanja", packages])
    privacy.write_csv(context.out / "zalihe-zbir.csv", ["skup", "vrsta objekta", "provera", "rezultat", "broj", "zbir razlika"], summary)
    privacy.write_csv(context.out / "zalihe-razlike.csv",
                      ["skup", "objekat", "vrsta objekta", "artikal", "provera", "rezultat", "razlika"], differences)
    privacy.write_csv(context.out / "zalihe-napomene.csv", ["skup", "stavka", "vrednost"], notes)
    context.pseudonyms.save("oznake.csv")
    return f"vrsta dokumenata u {context.reference_date[:4]}. godini: {documents}; " + "; ".join(messages)


def counts_where(counts: Counter, check: str, label: str) -> int:
    return sum(n for (_, c, l), n in counts.items() if (c, l) == (check, label))
