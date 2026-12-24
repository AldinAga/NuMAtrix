# Rounding, one-way copy and recovery

Evidence for [ADR-0010](../../adr/0010-money-and-rounding.md), [ADR-0006](../../adr/0006-incremental-replacement.md) and the restore condition of [ADR-0005](../../adr/0005-database-engine.md). Output: [`results/checks.txt`](results/checks.txt) and [`results/recovery.txt`](results/recovery.txt).

## Rounding

The engines agree when a value is rounded to two decimals: 2.345 becomes 2.35 and −2.345 becomes −2.35 on all three. They disagree in the middle of a calculation:

| Expression | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 |
|---|---|---|---|
| 20 / 3, `numeric(18,4)` | 6.66666666 | 6.66666666 | 6.6666666666666667 |
| 2 / 3, `numeric(18,2)` | 0.6666 | 0.6666 | 0.66666666666666666667 |
| 12345678.1234 × 9876.5432, `numeric(18,4)` | error, overflow | 121932623319.05503088 | 121932623319.05503088 |

Firebird cuts off the remainder of a division, PostgreSQL rounds it. Rounding such a quotient straight to cents still gives the same result. Multiplying it first can give another cent: 2 / 3 × 100 becomes 66.66 or 66.67 (derived from the table, not run).

One million invented lines (quantity × price, less a rebate, VAT added), rounded to cents:

The comparison base is `decimal`, rounding half away from zero, with prices entered without VAT. That base is an assumption, not a rule.

| Compared with the base | Lines that differ |
|---|---|
| Banker's rounding, the .NET default | 15,390 (1.5%) |
| Binary floating point (`double`) | 3,713 (0.4%) |
| Price entered with VAT, rounded to two decimals, instead of without VAT | 656,055 (65.6%) |

In 34,789 of 50,000 invented documents with 20 lines, VAT rounded on each line does not add up to VAT calculated on the total. An independent recalculation in Python gave the same four counts. It also showed that all `double` differences are exact half-cent cases, each one cent too low, and that no line differs when the price with VAT keeps four decimals. ACIS stores prices with four decimals.

Whether VAT is rounded per line or on the total, and in which mode, is a question for the accountant ([ADR-0010](../../adr/0010-money-and-rounding.md)). The shares depend on the invented prices and are not a forecast for real documents.

`decimal` is 12 to 15 times slower than `double`, which means 81 to 91 ms instead of 5 to 8 ms for a million lines. That is no reason to use `double`.

`PROPOSED`: calculate money in one place, in `decimal`, with the rounding rule written out at every step, and never leave it to a division in the database.

## One-way copy from Firebird 3 to PostgreSQL

| Step | Result |
|---|---|
| First full copy, about 277,000 lines | 3.3 to 4.0 s |
| Copy 300 new lines by ID | 26 to 28 ms, no differences |
| Change 3 old lines, copy by ID again | 0 rows copied, all 3 changes missed |
| Compare sums per item and location | 1.7 to 1.8 s, all 3 differences found |

Copying "everything with a higher ID than last time" is quick and misses every correction of an old row. Comparing sums per item and location shows where quantity or net value has changed. `PROPOSED`: compare daily, and use a reliable record of changes if ACIS has one. Whether ACIS keeps such a record is not known from the export.

The comparison has blind spots. It sees only quantity and net value, so a changed date, partner, price, VAT or document number stays hidden, and so do two errors on the same item and location that cancel out. It names an item and location, not a row. Copying by ID can also skip a row with a lower ID that was committed after the copy (`HYPOTHESIS`, not tested).

## Recovery

**The final check is not finished; work was paused on 24 December 2026.**

- First check, on all three engines: a restored copy of ten years of invented data had the same row counts and sums in ten tables as the source, and the state before a deliberate mistake could be brought back ([`recovery.txt`](results/recovery.txt)). PostgreSQL returned to a chosen moment, Firebird to the last incremental copy.
- Stricter check, comparing every value in every row and every index: Firebird 3 passed ([`recovery-strict-partial.txt`](results/recovery-strict-partial.txt)). Firebird 5 and PostgreSQL 18 remain.

Work done after the last incremental copy is lost on Firebird. On PostgreSQL work after the chosen moment is lost, in every database on that server.

## Limits

- Rounding was tested on the engines, not on ACIS's own formulas. Those need documents from the copy.
- The feed read an invented database with nobody else using it. Its load on a working ACIS was not measured, and reading from production needs the owner's approval.
- Recovery is not proven for production. It was run once, by the author of the script, with nobody working in the database. There was no damaged backup, no copy at another place and no other machine. Users, rights, triggers and constraints were not compared.
- Recovery ran on one machine with local disks. Time to detect a failure, copy files between sites and point clients to another server is not included.
