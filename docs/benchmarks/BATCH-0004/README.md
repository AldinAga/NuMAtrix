# BATCH-0004: architecture measurements

Invented data, one cloud machine, two complete runs on 23 and 24 December 2026, recovery on 26 December. Summary for the owner, in Serbian: [batch report](../../batches/BATCH-0004-REPORT.md).

| Document | Question | Decision |
|---|---|---|
| [ENGINES.md](ENGINES.md) | Firebird 3, Firebird 5 or PostgreSQL 18 | ADR-0005 |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Client straight to the database, or through a backend over a slow link | ADR-0003 |
| [CLIENT.md](CLIENT.md) | Can the standard WPF grid carry 128 columns and 5,000 rows | ADR-0004 |
| [MONEY-FEED-RECOVERY.md](MONEY-FEED-RECOVERY.md) | Rounding, one-way copy from Firebird, restore from backup | ADR-0005, 0006, 0010 |

## Environment

| | |
|---|---|
| Machine | Shared cloud server, 4 virtual processors (Intel Xeon, 2.1 GHz), 16 GB of memory, Ubuntu 24.04, kernel 6.18 |
| Engines | Firebird 3.0.14, Firebird 5.0.4, PostgreSQL 18.7, each with 2 GB of page cache |
| Program | .NET 10 on the same machine, FirebirdClient 10.3.4, Npgsql 10.0.4 |
| Windows grid | GitHub `windows-latest`, 4 processors |

## Data

A generator with a fixed seed invents a company with 13,000 items, 9,500 partners, 29 locations and 68 document kinds. The numbers of items, partners, locations, documents and lines are close to ACIS generator values ([central objects](../../discovery/CENTRAL-OBJECTS.md)), which are upper bounds and not row counts. That they describe one year is an assumption, and the invented lines exceed the upper bound by 8%. The number of kinds, the other volumes and the distribution of traffic are assumptions. Row counts: [`rows-s1.csv`](results/rows-s1.csv), [`rows-s10.csv`](results/rows-s10.csv).

| Name | Documents | Lines | Period |
|---|---|---|---|
| `s1` | 130,000 | 274,033 | 1 year |
| `s10` | 1.3 million | 2.74 million | 10 years |

## Results files

| File | Content |
|---|---|
| [`summary.csv`](results/summary.csv) | One line per run, engine, action and variant: count, minimum, p50, p95, p99, maximum, round trips |
| [`raw.csv`](results/raw.csv) | Every sample behind `summary.csv` |
| [`checks.txt`](results/checks.txt) | Query plans, integrity checks, lost replies (first version of the test), rounding, feed |
| [`recovery.txt`](results/recovery.txt) | Backup, restore and return to a moment |
| [`date-index.txt`](results/date-index.txt) | Repeated lost-reply test, and the sales analysis with and without a date index |
| [`compare.txt`](results/compare.txt) | Whether all engines gave the same answers |
| [`grid-windows.txt`](results/grid-windows.txt) | Output of six runs of the grid test |

How to repeat it: [`prototypes/architecture-bench`](../../../prototypes/architecture-bench/README.md).
