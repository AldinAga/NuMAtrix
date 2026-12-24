# Rounding, one-way copy and recovery

Evidence for [ADR-0010](../../adr/0010-money-and-rounding.md), [ADR-0006](../../adr/0006-incremental-replacement.md) and the restore condition of [ADR-0005](../../adr/0005-database-engine.md). Output: [`results/checks.txt`](results/checks.txt) and [`results/recovery.txt`](results/recovery.txt).

## Rounding

The engines agree when a value is rounded to two decimals: 2.345 becomes 2.35 and −2.345 becomes −2.35 on all three. They disagree in the middle of a calculation:

| Expression | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 |
|---|---|---|---|
| 20 / 3, `numeric(18,4)` | 6.66666666 | 6.66666666 | 6.6666666666666667 |
| 2 / 3, `numeric(18,2)` | 0.6666 | 0.6666 | 0.66666666666666666667 |
| 12345678.1234 × 9876.5432, `numeric(18,4)` | error, overflow | 121932623319.05503088 | 121932623319.05503088 |

Firebird cuts off the remainder of a division, PostgreSQL rounds it. The same formula moved from ACIS to another engine can therefore differ by a cent.

One million invented lines (quantity × price, less a rebate, VAT added), rounded to cents:

| Compared with decimal, half away from zero | Lines that differ |
|---|---|
| Banker's rounding, the .NET default | 15,390 (1.5%) |
| Binary floating point (`double`) | 3,713 (0.4%) |
| Price entered with VAT instead of without | 656,055 (65.6%) |

In 34,789 of 50,000 invented documents with 20 lines, VAT rounded on each line does not add up to VAT calculated on the total. Which of the two is right is an accounting question, not a technical one ([ADR-0010](../../adr/0010-money-and-rounding.md)). The shares depend on the invented prices and are not a forecast for real documents.

`decimal` is 12 to 15 times slower than `double`, which means 81 to 91 ms instead of 5 to 8 ms for a million lines. That is no reason to use `double`.

Consequence: calculate money in one place, in `decimal`, with the rounding rule written out at every step, and never leave it to a division in the database.

## One-way copy from Firebird 3 to PostgreSQL

| Step | Result |
|---|---|
| First full copy, about 277,000 lines | 3.3 to 4.0 s |
| Copy 300 new lines by ID | 26 to 28 ms, no differences |
| Change 3 old lines, copy by ID again | 0 rows copied, all 3 changes missed |
| Compare sums per item and location | 1.7 to 1.8 s, all 3 differences found |

Copying "everything with a higher ID than last time" is quick and misses every correction of an old row. Comparing sums per item and location finds them. So the copy needs either a reliable record of changes in ACIS or a daily comparison, and preferably both. Whether ACIS keeps such a record is not known from the export.

The comparison of sums has a blind spot: two errors on the same item and location that cancel out stay hidden. It does not find deleted and re-entered rows with equal sums either.

## Recovery

Ten years of data were restored once on each engine. **All three passed.** Row counts and sums in ten tables are the same in the source and in the restored copy, and so is the number of indexes.

| | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 |
|---|---|---|---|
| Full backup (`gbak`, `pg_dump`) | 26.6 s | 15.8 s | 44.9 s |
| Restore | 107.7 s | 54.8 s | 13.9 s |
| Database / backup size | 1,327 / 581 MB | 1,550 / 583 MB | 1,348 / 185 MB |
| File-level copy (`nbackup` level 0, `pg_basebackup`) | 1.0 s | 0.9 s | 4.7 s |
| After a deliberate mistake, return to | the last incremental copy | the last incremental copy | a chosen moment before the mistake |
| Time for that return | 0.7 s | 0.8 s | 0.2 s |

The deliberate mistake emptied the table with document counters. On Firebird, work done after the last incremental copy is lost. PostgreSQL also replays the log of changes, so the loss can be limited to the mistake itself. This difference matters more than the times, which are single measurements: `pg_dump` compresses and `gbak` does not, PostgreSQL copies the whole server and not one database, and the files were small and already in memory.

`gbak` ran inside the server (`-se`). Run as an ordinary client it makes a network call for each row, and a first attempt that way was stopped after four minutes with about a fifth of the file restored.

## Limits

- Rounding was tested on the engines, not on ACIS's own formulas. Those need documents from the copy.
- The feed read an invented database with nobody else using it. Its load on a working ACIS was not measured, and reading from production needs the owner's approval.
- Recovery ran on one machine with local disks. Time to detect a failure, copy files between sites and point clients to another server is not included.
