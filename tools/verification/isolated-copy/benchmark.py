"""TASK-0002-015: first round of measurements, scenarios B-01, B-03, B-04 and B-06.

B-01 and B-04 only read. B-03 and B-06 write, so they run on a second file that is made for them
and deleted afterwards. Times are measured inside the engine: no network and no client is included.
"""
from __future__ import annotations

import math
import shutil
import statistics
import subprocess
import time
from datetime import datetime, timedelta

import guard
import privacy
from engine import ROW, QueryError, QueryTimeout, check_output, literal, parse_rows, quote

SAMPLES = 30
ROUNDS = 2
SPREAD_LIMIT = 10  # percent, from the acceptance criteria of BENCHMARK-PLAN.md
MIN_SAMPLE_MS = 200  # the Windows clock moves in steps of up to 16 ms
CLIENTS = (1, 5, 20)
DOCUMENTS_PER_CLIENT = 30
START_DELAY_S = 10


def timed_block(declare: str, operation: str, samples: int, repeats: int) -> str:
    return f"""SET TERM ^;
EXECUTE BLOCK RETURNS (MS NUMERIC(18,3), N INTEGER, "@" VARCHAR(5)) AS
DECLARE S INTEGER = 0; DECLARE R INTEGER; DECLARE T TIMESTAMP;
{declare}
BEGIN
  WHILE (S < {samples}) DO
  BEGIN
    S = S + 1; R = 0; T = CAST('NOW' AS TIMESTAMP);
    WHILE (R < {repeats}) DO
    BEGIN
      R = R + 1; N = 0;
      {operation}
    END
    MS = CAST(DATEDIFF(MILLISECOND FROM T TO CAST('NOW' AS TIMESTAMP)) AS NUMERIC(18,3)) / {repeats};
    "@" = '{ROW}'; SUSPEND;
  END
END^
SET TERM ;^
"""


def percentile(values: list[float], percent: int) -> float:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(percent / 100 * len(ordered)) - 1)]


def run_block(context, database, declare: str, operation: str, samples: int, repeats: int, writes: bool) -> list[dict]:
    """Every block runs in a new process, so its first operation starts with an empty Firebird cache."""
    start = "SET TRANSACTION READ WRITE ISOLATION LEVEL SNAPSHOT;\n" if writes else \
        "SET TRANSACTION READ ONLY ISOLATION LEVEL SNAPSHOT;\n"
    block = timed_block(declare, operation, samples, repeats)
    text = context.engine.script(database, start + "SET LIST ON;\n" + block + "ROLLBACK;\n", context.timeout * 6)
    return parse_rows(text, ["MS", "N"])


def measure(context, database, scenario: str, declare: str, operation: str, writes: bool, raw: list, summary: list) -> None:
    try:
        first = run_block(context, database, declare, operation, 1, 1, writes)[0]
        warm = float(run_block(context, database, declare, operation, 3, 1, writes)[-1]["MS"])
        repeats = max(1, math.ceil(MIN_SAMPLE_MS / max(warm, 0.5)))
        medians = []
        for round_number in range(1, ROUNDS + 1):
            values = [float(r["MS"]) for r in
                      run_block(context, database, declare, operation, SAMPLES, repeats, writes)]
            raw += [[scenario, round_number, i, repeats, v] for i, v in enumerate(values, 1)]
            medians.append(statistics.median(values))
            summary.append([scenario, round_number, len(values), repeats, first["N"], first["MS"], f"{medians[-1]:.3f}",
                            f"{percentile(values, 95):.3f}", f"{percentile(values, 99):.3f}", f"{max(values):.3f}", ""])
        spread = 100 * abs(medians[0] - medians[1]) / max(min(medians), 0.001)
        summary[-1][-1] = f"{spread:.1f}" + ("" if spread < SPREAD_LIMIT else " (previše, ponoviti)")
    except (QueryError, QueryTimeout, IndexError) as error:
        context.note(scenario, error)
        summary.append([scenario, "", "", "", "", "", "nije izmereno", "", "", "", ""])


def plan_and_reads(context, database, query: str) -> tuple[str, str, str]:
    """Access plan and page counts of one execution in a new process."""
    text = context.engine.script(
        database, f"SET TRANSACTION READ ONLY ISOLATION LEVEL SNAPSHOT;\nSET PLAN ON;\nSET STATS ON;\n"
                  f"SELECT COUNT(*) FROM ({query});\n", context.timeout)
    plan = " ".join(line.strip() for line in text.split("\n") if line.strip().startswith(("PLAN", "JOIN", "SORT")))
    numbers = {k: v for k, _, v in (line.partition(" = ") for line in text.split("\n")) if v}
    return plan, numbers.get("Reads", ""), numbers.get("Fetches", "")


def concurrent_numbering(context, database, clients: int, columns: list[str], template: str) -> list:
    """B-06: every client saves copies of one document header, each in its own transaction."""
    before = context.engine.select(database, {"M": "MAX(ID)"}, "FROM RM_ZAGLAVLJE")[0]["M"]
    begin = datetime.now() + timedelta(seconds=START_DELAY_S if clients > 1 else 2)
    names = ", ".join(quote(c) for c in columns)
    script = f"""SET LIST ON;
SET TERM ^;
EXECUTE BLOCK RETURNS (MS INTEGER, G INTEGER, B TIMESTAMP, E TIMESTAMP, "@" VARCHAR(5)) AS
DECLARE S INTEGER = 0; DECLARE START_AT TIMESTAMP = '{begin:%Y-%m-%d %H:%M:%S}';
BEGIN
  "@" = '{ROW}';
  WHILE (CAST('NOW' AS TIMESTAMP) < START_AT) DO G = 0;
  WHILE (S < {DOCUMENTS_PER_CLIENT}) DO
  BEGIN
    S = S + 1; G = 0; B = CAST('NOW' AS TIMESTAMP);
    BEGIN
      IN AUTONOMOUS TRANSACTION DO
        INSERT INTO RM_ZAGLAVLJE ({names}) SELECT {names} FROM RM_ZAGLAVLJE WHERE ID = {template};
      WHEN ANY DO G = GDSCODE;
    END
    E = CAST('NOW' AS TIMESTAMP); MS = DATEDIFF(MILLISECOND FROM B TO E);
    SUSPEND;
  END
END^
SET TERM ;^
"""
    running = []
    try:
        for number in range(clients):
            output = open(context.engine.temporary / f"klijent{number}.txt", "w+b")
            running.append((*context.engine.start_script(database, script, output), output))
        deadline = time.monotonic() + START_DELAY_S + context.timeout * 2
        rows = []
        for process, _, output in running:
            process.wait(timeout=max(1, deadline - time.monotonic()))
            output.seek(0)
            text = output.read().decode("utf-8", errors="replace").replace("\r\n", "\n")
            check_output(text, process.returncode)
            rows += parse_rows(text, ["MS", "G", "B", "E"])
    except subprocess.TimeoutExpired:
        raise QueryTimeout() from None
    finally:
        for process, path, output in running:
            if process.poll() is None:
                process.kill()
                process.wait()
            output.close()
            path.unlink(missing_ok=True)
    late = min(r["B"] for r in rows)[:19] > f"{begin + timedelta(seconds=1):%Y-%m-%d %H:%M:%S}"
    saved = [float(r["MS"]) for r in rows if r["G"] == "0"]
    repeated = context.engine.select(
        database, {"N": "COUNT(*)", "D": "COALESCE(SUM(C - 1), 0)"},
        f"FROM (SELECT COUNT(*) AS C FROM RM_ZAGLAVLJE WHERE ID > {before} GROUP BY BROJ_DOKUMENTA HAVING COUNT(*) > 1)")[0]
    times = [f"{statistics.median(saved):.0f}", f"{percentile(saved, 95):.0f}", f"{max(saved):.0f}"] if saved else ["", "", ""]
    errors = sorted({r["G"] for r in rows} - {"0"})
    return [clients, len(rows), len(saved), len(rows) - len(saved), " ".join(errors), *times, repeated["D"],
            "klijenti nisu krenuli istovremeno" if late else ""]


def reading(context, raw, summary) -> None:
    database, select = context.databases["MAIN"], context.engine.select
    busiest = select(database, {"O": "OBJEKAT_ID", "Y": "EXTRACT(YEAR FROM DATUM_DOKUMENTA)",
                                "M": "EXTRACT(MONTH FROM DATUM_DOKUMENTA)", "N": "COUNT(*)"},
                     "FROM RM_ZAGLAVLJE WHERE OBJEKAT_ID > 0 AND DATUM_DOKUMENTA IS NOT NULL "
                     "GROUP BY 1, 2, 3 ORDER BY 4 DESC ROWS 1")
    stock = select(database, {"O": "OBJEKAT_ID", "N": "COUNT(*)"},
                   "FROM RM_TRENUTNO_STANJE WHERE OBJEKAT_ID > 0 GROUP BY 1 ORDER BY 2 DESC ROWS 1")
    plans = []
    if busiest:
        b = busiest[0]
        first = f"DATE '{int(b['Y']):04d}-{int(b['M']):02d}-01'"
        query = ("SELECT Z.ID, Z.BROJ_DOKUMENTA, Z.DATUM_DOKUMENTA, V.NAZIV, Z.POSLOVNI_PARTNER_ID FROM RM_ZAGLAVLJE Z "
                 "LEFT JOIN VRSTA_DOKUMENTA V ON V.ID = Z.VRSTA_DOKUMENTA_ID "
                 f"WHERE Z.OBJEKAT_ID = {b['O']} AND Z.DATUM_DOKUMENTA >= {first} "
                 f"AND Z.DATUM_DOKUMENTA < DATEADD(1 MONTH TO {first}) ORDER BY Z.DATUM_DOKUMENTA, Z.ID")
        measure(context, database, "B-01 lista dokumenata, objekat i mesec sa najviše dokumenata",
                "DECLARE A1 INTEGER; DECLARE A2 INTEGER; DECLARE A3 DATE; DECLARE A4 VARCHAR(100); DECLARE A5 INTEGER;",
                f"FOR {query} INTO A1, A2, A3, A4, A5 DO N = N + 1;", False, raw, summary)
        plans.append(["B-01", *plan_and_reads(context, database, query)])
    if stock:
        query = ("SELECT A.SIFRA, A.NAZIV, S.KOLICINA, S.PROSECNA_NAB_CENA_BEZ_P, S.PROD_CENA_SA_P FROM RM_TRENUTNO_STANJE S "
                 f"JOIN ARTIKAL A ON A.ID = S.ARTIKAL_ID WHERE S.OBJEKAT_ID = {stock[0]['O']} ORDER BY A.NAZIV")
        measure(context, database, "B-04 zalihe objekta sa najviše artikala",
                "DECLARE A1 VARCHAR(100); DECLARE A2 VARCHAR(500); DECLARE A3 NUMERIC(17,4); DECLARE A4 NUMERIC(17,4); "
                "DECLARE A5 NUMERIC(17,4);",
                f"FOR {query} INTO A1, A2, A3, A4, A5 DO N = N + 1;", False, raw, summary)
        plans.append(["B-04", *plan_and_reads(context, database, query)])
    privacy.write_csv(context.out / "brzina-planovi.csv", ["scenario", "plan", "stranica sa diska", "pristupa stranici"], plans)


def writing(context, database, raw, summary) -> list:
    select = context.engine.select
    busiest = select(database, {"O": "Z.OBJEKAT_ID", "A": "D.ARTIKAL_ID", "N": "COUNT(*)"},
                     "FROM RM_DNEVNIK D JOIN RM_ZAGLAVLJE Z ON Z.ID = D.ZAGLAVLJE_ID WHERE Z.OBJEKAT_ID > 0 "
                     "GROUP BY 1, 2 ORDER BY 3 DESC ROWS 1")
    if busiest:
        b = busiest[0]
        measure(context, database, f"B-03 preračun stanja artikla sa najviše prometa ({b['N']} stavki)", "",
                f"EXECUTE PROCEDURE P_AZURIRAJ_TRENUTNO_STANJE (1, {b['O']}, {b['A']}, 1); N = 1;", True, raw, summary)
    template = select(database, {"ID": "MAX(ID)"},
                      "FROM RM_ZAGLAVLJE WHERE OBJEKAT_ID > 0 AND BROJ_DOKUMENTA > 0 AND VRSTA_DOKUMENTA_ID = "
                      "(SELECT FIRST 1 VRSTA_DOKUMENTA_ID FROM RM_ZAGLAVLJE WHERE OBJEKAT_ID > 0 "
                      "AND BROJ_DOKUMENTA > 0 GROUP BY 1 ORDER BY COUNT(*) DESC)")[0]["ID"]
    if template is None:
        return []
    columns = [r["N"] for r in select(
        database, {"N": "TRIM(R.RDB$FIELD_NAME)"},
        "FROM RDB$RELATION_FIELDS R JOIN RDB$FIELDS F ON F.RDB$FIELD_NAME = R.RDB$FIELD_SOURCE "
        f"WHERE R.RDB$RELATION_NAME = {literal('RM_ZAGLAVLJE')} AND F.RDB$COMPUTED_BLR IS NULL "
        "AND R.RDB$FIELD_NAME NOT IN ('ID', 'BROJ_DOKUMENTA') ORDER BY R.RDB$FIELD_POSITION")]
    rows = []
    for clients in CLIENTS:
        try:
            rows.append(concurrent_numbering(context, database, clients, columns, template))
        except (QueryError, QueryTimeout) as error:
            context.note(f"B-06, klijenata {clients}", error)
            rows.append([clients, "", "", "", "", "", "", "", "", "nije izmereno"])
    return rows


def run(context) -> str:
    raw, summary, numbering = [], [], []
    source, work = context.databases["MAIN"], context.engine.databases / "MERENJE.fdb"
    reading(context, raw, summary)
    skipped = ""
    if shutil.disk_usage(work.parent).free < source.stat().st_size * 1.5:
        skipped = "; B-03 i B-06 preskočeni, nema dovoljno mesta na disku"
    else:
        try:
            shutil.copyfile(source, work)
            guard.check_copy_path(work, work.parent)
            context.engine.tool("gfix", "-mode", "read_write", str(work))
            numbering = writing(context, work, raw, summary)
        finally:
            work.unlink(missing_ok=True)
    privacy.write_csv(context.out / "brzina-zbir.csv",
                      ["scenario", "krug", "uzoraka", "operacija po uzorku", "redova", "prvo izvršenje ms", "p50 ms", "p95 ms",
                       "p99 ms", "najduže ms", "razlika p50 između krugova %"], summary)
    privacy.write_csv(context.out / "brzina-uzorci.csv", ["scenario", "krug", "uzorak", "operacija po uzorku", "ms"], raw)
    privacy.write_csv(context.out / "brzina-numeracija.csv",
                      ["klijenata", "pokušaja", "sačuvano", "odbijeno", "kodovi grešaka", "p50 ms", "p95 ms", "najduže ms",
                       "ponovljenih brojeva", "napomena"], numbering)
    failed = sum(row[6] == "nije izmereno" for row in summary)
    return f"merenja {len(summary) // ROUNDS - failed}, numeracija za {len(numbering)} broja klijenata" + skipped
