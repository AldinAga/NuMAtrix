# Data model and trial migration

Disposable prototype for BATCH-0012 ([ADR-0001](../../docs/adr/0001-discovery-before-production-code.md)). It is never promoted to production. All data is invented. The source must be a local file built by the [parity tool](../../parity/README.md) and marked as the invented sample. The target must be an empty PostgreSQL database on this computer, recognised only by its name `nxr_bench_...`. Running it on real data needs the owner's approval and a change of code.

Design: [DATA-MODEL](../../docs/database/new-model/DATA-MODEL.md), [MIGRATION-MAPPING](../../docs/database/new-model/MIGRATION-MAPPING.md), [RECONCILIATION](../../docs/database/new-model/RECONCILIATION.md), [OPENING-STATE](../../docs/database/new-model/OPENING-STATE.md).

| File | Purpose |
|---|---|
| `schema/` | The model: `core.sql` and `import.sql` for both engines, `postgres.sql` for PostgreSQL, which closes posted documents and therefore runs after the data |
| `mapping/acis-to-nexoris.csv` | Every column of 28 ACIS tables and what happens to it |
| `mapping/crosswalk.sample.json` | Meaning of the codes in the invented sample |
| `sample.py` | Fills an empty ACIS structure through ACIS's own triggers and procedures; `--defects` adds damage and unusual rows, `--opening` adds orders and a ledger |
| `migrate.py` | Loads the sample with its history into an empty model, the staging database |
| `reconcile.py` | Compares the result with the source |
| `opening.py` | Makes a new database without history for a chosen day |
| `opening_check.py` | Compares that database with the source |
| `results/` | Output of the runs described in the [report](../../docs/batches/BATCH-0012-REPORT.md) |

## Run

Needs Linux, Firebird 3 (embedded is enough), PostgreSQL 18, Python 3.13 with `fdb==2.0.4` and `psycopg[binary]`, and the MAIN export, which is not in this repository.

```bash
python parity/parity.py build --help          # makes bench.fdb from the export
initdb -D data -U admin -A trust -E UTF8 --locale=C      # throwaway server, loopback only
pg_ctl -D data -o "-p 5490 -c listen_addresses=127.0.0.1" start
cd prototypes/data-model
python sample.py bench.fdb sample.fdb
createdb -h 127.0.0.1 -p 5490 -U admin nxr_bench_sample
python migrate.py sample.fdb nxr_bench_sample
python reconcile.py sample.fdb nxr_bench_sample --report result.json   # exit code 0 or 1

python sample.py bench.fdb opening.fdb --opening          # opening state: load as above into nxr_bench_staging, then
createdb -h 127.0.0.1 -p 5490 -U admin nxr_bench_new
python reconcile.py opening.fdb nxr_bench_staging          # opening.py repeats this and stops at a difference
python opening.py opening.fdb nxr_bench_staging nxr_bench_new --day 2026-06-15
python opening_check.py opening.fdb nxr_bench_staging nxr_bench_new
```

## Tests

```bash
python -m unittest discover -s prototypes/data-model/tests
```

Without engines only `test_static.py` runs. `NXR_BENCH` (the bench) and `NXR_PG_PORT` turn on `test_engines.py` and `test_opening.py`; the first also needs `pg_dump` in `PGBIN`. `NXR_FB5` (an unpacked Firebird 5) turns on `test_firebird.py`. GitHub runs only the static checks, because the bench needs the MAIN export. The engine tests take about eight minutes; separate runs of single tests can share the server, but each needs its own copy of the bench.
