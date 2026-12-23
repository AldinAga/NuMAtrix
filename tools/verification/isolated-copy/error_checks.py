"""TASK-0002-012, second half: counts from the ERR_* views, with corrected queries where the view fails.

The meaning of the views and the notes N1 to N24 are in docs/database/err-views.md. Only counts are
read: several views return names, personal numbers and tax numbers.
"""
from __future__ import annotations

import time

import privacy
from engine import QueryError, QueryTimeout

INTERNAL_TYPES = "5, 6, 36, 37, 57, 58"


def without(all_ids: str, excluded_ids: str) -> str:
    """Count IDs of the first query that the second one does not return. NULL does no harm."""
    return (f"SELECT COUNT(*) AS N FROM (SELECT ID FROM (SELECT X.ID, 1 AS A, 0 AS B FROM ({all_ids}) X "
            f"UNION ALL SELECT Y.ID, 0, 1 FROM ({excluded_ids}) Y) GROUP BY ID HAVING SUM(A) > 0 AND SUM(B) = 0)")


def repeated(expression: str, table: str, having: str = "COUNT(*) > 1", where: str = "1 = 1") -> str:
    return (f"SELECT COALESCE(SUM(C), 0) AS N FROM (SELECT COUNT(*) AS C FROM {table} "
            f"WHERE {where} GROUP BY {expression} HAVING {having})")


NO_BARCODE = ("SELECT A.ID FROM ARTIKAL A", "SELECT ARTIKAL_ID AS ID FROM ARTIKAL_BARKOD")


def per_set(prefix: str) -> dict[str, tuple[str, str]]:
    """Corrected queries that exist for both the initial (RM_) and the final set."""
    tag = "RM" if prefix else "KON"
    lines, header, order = f"{prefix}FIN_NALOG_DNEVNIK", f"{prefix}ZAGLAVLJE", f"{prefix}FIN_NALOG"
    return {
        f"PROKNJIZEN_BEZ_REDOVA_{tag}": (
            "proknjižen dokument bez ijednog reda naloga",
            without(f"SELECT Z.ID FROM {header} Z WHERE Z.PROKNJIZEN = 1", f"SELECT ZAGLAVLJE_ID AS ID FROM {lines}")),
        f"NALOG_PRAZAN_{tag}": (
            "nalog bez ijednog reda",
            without(f"SELECT N.ID FROM {order} N WHERE N.ID <> 0", f"SELECT FIN_NALOG_ID AS ID FROM {lines}")),
        f"NEPOZNAT_NALOG_BEZ_NULE_{tag}": (
            "dokument pokazuje na nalog koji ne postoji, bez vrednosti 0",
            f"SELECT COUNT(*) AS N FROM {header} Z LEFT JOIN {order} N ON N.ID = Z.NALOG_ID "
            "WHERE Z.NALOG_ID <> 0 AND N.ID IS NULL"),
        f"NEGATIVNA_KOLICINA_{tag}": (
            "stanje sa količinom manjom od 0",
            f"SELECT COUNT(*) AS N FROM {prefix}TRENUTNO_STANJE WHERE KOLICINA < 0"),
        f"DUPLO_STANJE_{tag}": (
            "redovi stanja za par objekat i artikal koji postoji više puta",
            repeated("OBJEKAT_ID, ARTIKAL_ID", f"{prefix}TRENUTNO_STANJE")),
        f"ZAGLAVLJE_BEZ_OBJEKTA_{tag}": (
            "dokument čiji objekat ne postoji",
            f"SELECT COUNT(*) AS N FROM {header} Z LEFT JOIN OBJEKAT O ON O.ID = Z.OBJEKAT_ID WHERE O.ID IS NULL"),
        f"NEGATIVAN_RUC_POSLE_RABATA_{tag}": (
            "izlaz čija je prodajna vrednost posle rabata manja od nabavne, svi tipovi dokumenata",
            f"SELECT COUNT(*) AS N FROM {prefix}DNEVNIK WHERE IZLAZ > 0 AND NAB_VRED_BEZ_P > 0 "
            "AND PROD_V_BEZRAB_BEZP < NAB_VRED_BEZ_P"),
    }


def not_transferred(by_object: bool) -> str:
    """Numbers run per object, unless the kind of document is numbered for the whole company."""
    place = "IIF(COALESCE(V.NOMENKLATURA_NA_NIVOU_FIRME, 0) = 0, {}.OBJEKAT_ID, 0)" if by_object else "0"
    # One kind can have several final kinds: a document counts once, and only when none of them has its pair.
    return ("SELECT COUNT(*) AS N FROM (SELECT ID FROM (SELECT ID, MAX(Y) OVER (PARTITION BY V, B, O) AS Y FROM ("
            f"SELECT Z.ID, P.KON_DOKUMENT_VRSTA_ID AS V, Z.BROJ_DOKUMENTA AS B, {place.format('Z')} AS O, 0 AS Y "
            "FROM RM_ZAGLAVLJE Z JOIN VRSTA_DOKUMENTA_POC_KON P ON P.POC_VRSTA_DOKUMENTA_ID = Z.VRSTA_DOKUMENTA_ID "
            "AND COALESCE(P.NE_KORISTI_SE, 0) = 0 LEFT JOIN VRSTA_DOKUMENTA V ON V.ID = P.KON_DOKUMENT_VRSTA_ID "
            f"UNION ALL SELECT NULL, K.VRSTA_DOKUMENTA_ID, K.BROJ_DOKUMENTA, {place.format('K')}, IIF(K.BROJ_DOKUMENTA IS NULL, 0, 1) "
            "FROM ZAGLAVLJE K LEFT JOIN VRSTA_DOKUMENTA V ON V.ID = K.VRSTA_DOKUMENTA_ID) "
            ") WHERE ID IS NOT NULL GROUP BY ID HAVING MAX(Y) = 0)")


CORRECTED: dict[str, tuple[str, str]] = {
    **per_set("RM_"), **per_set(""),
    "NEPRENETI_U_KONACNE": (
        "početnih dokumenata bez konačnog para po vrsti, broju i objektu (ključ je HYPOTHESIS; isti broj u dve godine se ne razlikuje)", not_transferred(True)),
    "NEPRENETI_BEZ_OBJEKTA": (
        "početnih dokumenata bez konačnog para po vrsti i broju u bilo kom objektu (ključ je HYPOTHESIS; isti broj u dve godine se ne razlikuje)",
        not_transferred(False)),
    "INTERNI_BEZ_PARA": (
        "interni dokument koji nema drugu stranu",
        without("SELECT Z.ID FROM RM_ZAGLAVLJE Z JOIN VRSTA_DOKUMENTA V ON V.ID = Z.VRSTA_DOKUMENTA_ID "
                "JOIN TIP_DOKUMENTA T ON T.ID = V.TIP_DOKUMENTA "
                f"WHERE COALESCE(Z.ZAGLAVLJE_ID, 0) = 0 AND T.ID IN ({INTERNAL_TYPES})",
                "SELECT ZAGLAVLJE_ID AS ID FROM RM_ZAGLAVLJE")),
    "ARTIKAL_BEZ_BARKODA": ("artikal bez barkoda", without(*NO_BARCODE)),
    "ARTIKAL_BEZ_BARKODA_SA_PROMETOM": (
        "artikal bez barkoda koji ima promet",
        without("SELECT D.ARTIKAL_ID AS ID FROM RM_DNEVNIK D JOIN ARTIKAL A ON A.ID = D.ARTIKAL_ID", NO_BARCODE[1])),
    "ARTIKAL_BEZ_BARKODA_NA_STANJU": (
        "artikal bez barkoda sa količinom različitom od 0",
        without("SELECT S.ARTIKAL_ID AS ID FROM RM_TRENUTNO_STANJE S JOIN ARTIKAL A ON A.ID = S.ARTIKAL_ID "
                "WHERE S.KOLICINA <> 0", NO_BARCODE[1])),
    "DUPLE_SIFRE": ("artikli čija se šifra ponavlja", repeated("SIFRA", "ARTIKAL", where="SIFRA <> ''")),
    "ISTI_NAZIV": ("artikli sa potpuno istim nazivom", repeated("NAZIV", "ARTIKAL", where="NAZIV <> ''")),
    "ISTI_POCETAK_NAZIVA_24": (
        "artikli kojima su prva 24 znaka naziva ista",
        repeated("SUBSTRING(NAZIV FROM 1 FOR 24)", "ARTIKAL",
                 "SUM(IIF(OCTET_LENGTH(NAZIV) > 24, 1, 0)) > 1")),
    "POS_RACUN_PRAZAN": (
        "račun vrste 234 bez stavki",
        without("SELECT Z.ID FROM RM_ZAGLAVLJE Z WHERE Z.VRSTA_DOKUMENTA_ID = 234",
                "SELECT ZAGLAVLJE_ID AS ID FROM RM_DNEVNIK")),
}

# NULL and 0 in the columns on which the views silently depend (step 0 in err-views.md).
EMPTY_VALUES = {
    "FIN_NALOG_DNEVNIK": ["ZAGLAVLJE_ID", "FIN_NALOG_ID", "KONTO_ID"],
    "ZAGLAVLJE": ["NALOG_ID", "POSLOVNI_PARTNER_ID", "OBJEKAT_ID", "BROJ_DOKUMENTA", "PROKNJIZEN", "ZAKLJUCAN",
                  "STORNO", "RELATIVNO", "INT_OBJEKAT_ID"],
    "DNEVNIK": ["ZAGLAVLJE_ID", "ARTIKAL_ID", "ULAZ", "IZLAZ", "RELATIVNO", "NAB_VRED_BEZ_P"],
}
EMPTY_VALUES = {prefix + table: columns for table, columns in EMPTY_VALUES.items() for prefix in ("RM_", "")}
EMPTY_VALUES["ARTIKAL_BARKOD"] = ["ARTIKAL_ID"]

# Document numbers used twice, by the rules of tools/verification/duplicate_numbers.sql (PR 4), as totals.
DUPLICATE_NUMBERS = """FROM (
  SELECT X.S, X.V, COUNT(*) AS C FROM (
    SELECT '{prefix}' AS S, Z.VRSTA_DOKUMENTA_ID AS V, Z.BROJ_DOKUMENTA AS B,
           IIF(V.NOMENKLATURA_NA_NIVOU_FIRME = 0, Z.OBJEKAT_ID, 0) AS O,
           IIF({common}, -1, IIF(Z.NACIN_PLACANJA_ID = 2, 1, 0)) AS G
      FROM {table} Z JOIN VRSTA_DOKUMENTA V ON V.ID = Z.VRSTA_DOKUMENTA_ID
     WHERE Z.BROJ_DOKUMENTA IS NOT NULL) X
  GROUP BY X.S, X.V, X.O, X.G, X.B HAVING COUNT(*) > 1) GROUP BY V ORDER BY V"""


def measure(context, name: str, sql_source: str, columns: dict[str, str]) -> tuple[list[dict] | None, str]:
    started = time.monotonic()
    try:
        rows = context.engine.select(context.databases["MAIN"], columns, sql_source, timeout=context.timeout)
        return rows, f"{time.monotonic() - started:.1f}"
    except QueryTimeout as error:
        context.note(name, error)
        return None, f"prekinuto posle {context.timeout} s"
    except QueryError as error:
        context.note(name, error)
        return None, error.code


def run(context) -> str:
    done = failed = 0
    rows = []
    views = privacy.read_csv(context.expected / "err_views.csv")
    for number, view in enumerate(views, 1):
        if number % 10 == 0:
            print(f"   pogled {number} od {len(views)}", flush=True)
        name = view["pogled"]
        row = [name, view["tezina"], view["skup"], view["napomene"]]
        if view["pokretanje"] != "da":
            rows.append(row + ["", "", "nije pokrenut: " + view["pokretanje"]])
            continue
        result, duration = measure(context, name, f"FROM {name}", {"N": "COUNT(*)"})
        rows.append(row + ([result[0]["N"], duration, "izmereno"] if result else ["", duration, "nije izmereno"]))
        done, failed = done + bool(result), failed + (not result)
    privacy.write_csv(context.out / "err-pogledi.csv",
                      ["pogled", "težina", "skup", "napomene", "redova", "sekundi", "stanje"], rows)

    rows = []
    for name, (meaning, query) in CORRECTED.items():
        result, duration = measure(context, name, f"FROM ({query})", {"N": "N"})
        rows.append([name, meaning] + ([result[0]["N"], duration, "izmereno"] if result else ["", duration, "nije izmereno"]))
        done, failed = done + bool(result), failed + (not result)
    privacy.write_csv(context.out / "err-zamene.csv", ["provera", "značenje", "broj", "sekundi", "stanje"], rows)

    rows = []
    for label, prefix in (("početni", "RM_"), ("konačni", "")):
        # Internal issues have no sales value, so the total above is not a list of losses.
        result, duration = measure(
            context, "razlika u ceni po tipu " + label,
            f"FROM {prefix}DNEVNIK D JOIN {prefix}ZAGLAVLJE Z ON Z.ID = D.ZAGLAVLJE_ID "
            "LEFT JOIN VRSTA_DOKUMENTA V ON V.ID = Z.VRSTA_DOKUMENTA_ID "
            "WHERE D.IZLAZ > 0 AND D.NAB_VRED_BEZ_P > 0 GROUP BY 1 ORDER BY 1",
            {"T": "V.TIP_DOKUMENTA", "N": "COUNT(*)", "M": "SUM(IIF(D.PROD_V_BEZRAB_BEZP < D.NAB_VRED_BEZ_P, 1, 0))",
             "P": "SUM(IIF(D.PROD_V_BEZRAB_BEZP IS NULL, 1, 0))"})
        rows += [[label, r["T"], r["N"], r["M"], r["P"]] for r in result] if result is not None else \
            [[label, "nije izmereno", "", "", ""]]
        done, failed = done + (result is not None), failed + (result is None)
    privacy.write_csv(context.out / "err-razlika-u-ceni.csv",
                      ["skup", "tip dokumenta", "izlaznih stavki", "prodajna manja od nabavne", "prodajna je NULL"], rows)

    rows = []
    for table, columns in EMPTY_VALUES.items():
        fields = {"N": "COUNT(*)"}
        for index, column in enumerate(columns):
            fields[f"P{index}"] = f"COALESCE(SUM(IIF({column} IS NULL, 1, 0)), 0)"
            fields[f"Z{index}"] = f"COALESCE(SUM(IIF({column} = 0, 1, 0)), 0)"
        result, duration = measure(context, table, f"FROM {table}", fields)
        for index, column in enumerate(columns):
            rows.append([table, column] + ([result[0]["N"], result[0][f"P{index}"], result[0][f"Z{index}"]]
                                           if result else ["nije izmereno", "", ""]))
        done, failed = done + bool(result), failed + (not result)
    privacy.write_csv(context.out / "err-prazne-vrednosti.csv", ["tabela", "kolona", "redova", "NULL", "nula"], rows)

    rows = []
    for table in ("RM_ZAGLAVLJE", "ZAGLAVLJE", "RM_ZAGLAVLJE_LIKVIDATURA", "ZAGLAVLJE_LIKVIDATURA"):
        # The initial set of liquidation documents always counts cash as other (suspicion D-2).
        common = "1 = 1" if table == "RM_ZAGLAVLJE_LIKVIDATURA" else "V.NOMENKLATURA_ZA_KES_PLACANJE = 0"
        result, duration = measure(context, "duplikati " + table,
                                   DUPLICATE_NUMBERS.format(prefix=table, table=table, common=common),
                                   {"V": "V", "N": "COUNT(*)", "D": "SUM(C)"})
        rows += [[table, r["V"], r["N"], r["D"]] for r in result] if result is not None else [[table, "nije izmereno", "", ""]]
        done, failed = done + (result is not None), failed + (result is None)
    privacy.write_csv(context.out / "dupli-brojevi.csv",
                      ["tabela", "vrsta dokumenta", "brojeva koji se ponavljaju", "dokumenata sa njima"], rows)
    return f"upita izmereno {done}, nije izmereno {failed}"
