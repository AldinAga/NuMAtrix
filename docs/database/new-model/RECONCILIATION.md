# Reconciling migrated data with ACIS

BATCH-0012, 2026-12-26. Status: `PROPOSED` ([ADR-0023](../../adr/0023-migration-and-reconciliation.md)). Program: [reconcile.py](../../../prototypes/data-model/reconcile.py). It shares the crosswalk, the mapping file and the opening of databases with the loader, but no conversion code. An error in the crosswalk or the mapping is therefore **not** found by it; people confirm those two files.

## Classes

| Class | Meaning | Who acts |
|---|---|---|
| `LOAD` | The new database is not what the ACIS rows say | The project. Must be 0 |
| `ACIS` | An ACIS table disagrees with ACIS's own documents | Accountant or administrator explains it; corrected in ACIS, not in the copy |
| `HELD` | Rows held back, with their effect on stock measured | Whoever knows the missing meaning |
| `REVIEW` | Loaded, but a person must decide | Owner or accountant |

## Checks

| Check | Compares |
|---|---|
| R1 | Every source row is either loaded or held, never both, and the target has no other rows |
| R2 | Quantity for each item and site, three ways: ACIS stock table, ACIS documents by ACIS's rule, new balance. Also reservations |
| R3 | Stock value from documents against the new balance, and the average cost with ACIS's rounding against the stock table |
| R4 | Lines, net, VAT, gross, cost and retail value by month, site and document kind |
| R5 | Every mapped field of every loaded row, and what each line did to stock |
| R6 | Newest price of every item and site, three ways: new database, ACIS price lists, ACIS stock table. Also partner prices |
| R7 | The new database against itself: balance, line numbers, dates |
| R8 | What the loader could not decide, and columns with data that are not carried over |

Sums alone are not enough: two lines that exchange a cent of VAT, a wrong partner or a date moved by a day leave every sum equal. R5 finds them.

R2 does the ACIS division inside Firebird, because Firebird cuts and PostgreSQL rounds.

## Tolerance

None for quantity, price and amounts. Stock value may differ by at most 0.00005 for each line, because a movement is rounded once to four decimals. Average cost is compared to the fourth decimal. A wider tolerance would need the accountant's decision.

## During the pilot

1. Load a fresh copy every night into an empty database, reconcile it, and only then show it to users. If `LOAD` is not 0, users keep yesterday's copy with its date on the screen.
2. A finding of class `ACIS`, `HELD` or `REVIEW` that somebody explained is written in a list with name, date and reason, as in the parity tool. It returns when the value changes. This list is not built yet.
3. The pilot passes after 30 consecutive days without an unexplained difference, as [ROADMAP.md](../../../ROADMAP.md) asks for phase 3.
4. Before real data, the accountant takes ten items and ten documents, chosen by the accountant, and compares screens of ACIS and the new system by hand.

A nightly full load is simpler and safer than copying changes: copying by highest key misses corrections of old rows ([BATCH-0004](../../batches/BATCH-0004-REPORT.md)).

## Limits

- The check of average cost skips items with a negative average, for which ACIS writes the last purchase price instead, and items with neither stock nor receipts.
- ACIS's stock table is written by the client program at moments we do not know. In the sample it was recalculated after each document, which real data may not show.
- The reconciliation proves equality with ACIS, not that ACIS is right.
