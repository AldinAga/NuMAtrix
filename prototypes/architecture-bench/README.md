# Architecture benchmark

Disposable measurement code for BATCH-0004 ([ADR-0001](../../docs/adr/0001-discovery-before-production-code.md)). It is never promoted to production. All data is invented, all servers run on localhost, and nothing connects to ACIS. Results: [docs/benchmarks/BATCH-0004](../../docs/benchmarks/BATCH-0004/README.md).

## Run

Linux x64, .NET 10 SDK, root (for dropping the disk cache), 16 GB of memory, 30 GB of disk. On Ubuntu 24.04 also `libtommath1 libtomcrypt1 libncurses6 bc`.

```bash
./run.sh run1                               # about 40 minutes on 4 cores
ENGINES="pg18 fb5 fb3" ./run.sh run2        # same work, reversed order
./recovery.sh                               # backup, restore, return to a moment; empties a table in pg18 s10
dotnet run -c Release --project Grid        # Windows only
```

`BENCH_ROOT` (default `/opt/bench`) holds engines, databases and results. `engines.sh install` downloads Firebird from its GitHub releases, with checked hashes, and PostgreSQL from conda-forge. The password is generated there and never enters the repository. Each step of `run.sh` also runs alone, for example `bin/Bench reads --engine pg18 --scale 1`.

## Contents

| File | Purpose |
|---|---|
| `Bench/Generator.cs` | The invented company; the same seed gives the same rows |
| `Bench/Schema.cs` | Two designs over the same facts: legacy-shaped (`l_*`) and new (`n_*`) |
| `Bench/Reads.cs`, `Writes.cs`, `Posting.cs` | Scenarios B-01 to B-08 of the [plan](../../docs/plans/BENCHMARK-PLAN.md) |
| `Bench/DelayProxy.cs`, `Backend.cs`, `Arch.cs` | Client straight to the database against client through a backend, over a delayed link |
| `Bench/Money.cs`, `Feed.cs` | Rounding, and a one-way copy from Firebird 3 to PostgreSQL |
| `Grid/` | WPF grid with 128 columns and 5,000 rows; runs in CI on Windows |

## Where the legacy shape comes from

Read in the structure export, not measured in ACIS. Line numbers refer to `ACIS_MAIN_2026_FULL_METADATA.sql`, which is not in Git ([ADR-0007](../../docs/adr/0007-legacy-material-outside-git.md)).

| In the benchmark | In ACIS | Label |
|---|---|---|
| Rows of 128, 127, 69, 62 and 25 columns | `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `RM_TRENUTNO_STANJE`, `RM_FIN_NALOG_DNEVNIK`, `RM_KIR` | `VERIFIED` |
| Indexes only from keys; none on dates, none on stock by item and location | The export has 8 `CREATE INDEX` statements (from L61845), none on these tables. The final table `TRENUTNO_STANJE` does have keys on item and location | `VERIFIED` |
| 200 lookups when a line is inserted, 22 when it changes | Static count over the triggers of `RM_DNEVNIK` for an outgoing document without a promotion: 141 to 308 and 19 to 25 | `HYPOTHESIS` |
| Balance recalculated in eight passes over the whole history, behind one shared lock row | `P_AZURIRAJ_TRENUTNO_STANJE` (L132704), row in `AZURIRANJE_TABELA` | `VERIFIED` as code |
| Next number = highest + 1, without a lock | `P_DODELI_BROJ_DOKUMENTA` (L135338) | `VERIFIED` as code |
| Search of the unindexed change log at every item change | `P_UPISI_IZMENU_ZA_SINHR` (L210925) | `VERIFIED` as code |
| Client: insert, read, change, read, recalculate, for each line | Unknown; needs a trace on the copy (U-01) | `HYPOTHESIS` |

The times of the legacy shape are therefore not the speed of ACIS.
