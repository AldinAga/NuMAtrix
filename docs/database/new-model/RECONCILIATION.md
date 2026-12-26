# Reconciling migrated data with ACIS

BATCH-0012, 2026-12-26. Status: `PROPOSED` ([ADR-0023](../../adr/0023-migration-and-reconciliation.md)). Program: [reconcile.py](../../../prototypes/data-model/reconcile.py). It shares the crosswalk, the mapping file and the opening of databases with the loader, but no conversion code. It checks the staging load of the history; the opening state has [its own check](OPENING-STATE.md#check). An error in the crosswalk or the mapping is therefore **not** found by it; people confirm those two files.

## Classes

| Class | Meaning | Who acts |
|---|---|---|
| `LOAD` | The new database is not what the ACIS rows say | The project. Must be 0 |
| `ACIS` | An ACIS table disagrees with ACIS's own documents | Accountant or administrator explains it; corrected in ACIS, not in the copy |
| `HELD` | Rows held back, with their effect on stock and on net, VAT and gross measured | Whoever knows the missing meaning |
| `REVIEW` | Loaded, but a person must decide | Owner or accountant |

## Checks

| Check | Compares |
|---|---|
| R1 | Every source row is either loaded or held, never both; every held row has a message; the target has no other rows |
| R2 | Quantity for each item and site, three ways: ACIS stock table, ACIS documents by ACIS's rule, new balance. Also reservations, and receipts, issues and free quantity of the ACIS stock table |
| R3 | Stock value from documents against the new balance, and the average cost with ACIS's rounding against the stock table |
| R4 | Lines, net, VAT, gross, cost and retail value by month, site and document kind, for loaded and for held documents |
| R5 | Every mapped field of every loaded row, and what each line did to stock |
| R6 | Every price with its date and currency, for sites and partners, and every special offer with its discounts. The newest one also against the ACIS stock table |
| R7 | The new database against itself: balance, line numbers, dates |
| R8 | Messages of the loader: the program works out again which rows need one and with what weight, and reports a message that is missing or not true. For a loaded row it checks the row, the code and the weight, not the wording. For a held row it checks that a message exists and, for reasons that block nothing, that the reason is true; a wrong blocking reason is not found, but the row stays on the list of held rows. Also columns with data that are not carried over |

Sums alone are not enough: two lines that exchange a cent of VAT, a wrong partner or a date moved by a day leave every sum equal. R5 finds them. One test changes a value in every column of the new database, one at a time, and requires a `LOAD` finding for each. Another takes away one message of every kind, changes its weight, and adds a false one to a loaded row.

Prices are also tested against ACIS itself: for 20 partners, 3 sites, 60 items and 3 dates the test calls the ACIS procedure that prices a sale and compares the result with the new model. Where the list has no price, the test only confirms that ACIS uses its stock table. A second test does the same for special offers, for 8 partners, 2 sites, 2 payment methods and 5 days.

R2 does the ACIS division inside Firebird, because Firebird cuts and PostgreSQL rounds.

## Tolerance

None for quantity, price and amounts between ACIS and the new database. Net plus VAT against gross inside one line is listed only above 0.05; how many lines differ by less is in the figures. Stock value may differ by at most 0.00005 for each line, because a movement is rounded once to four decimals. Average cost is compared to the fourth decimal. A wider tolerance would need the accountant's decision.

## During the pilot

1. Load a fresh copy every night into an empty database, reconcile it, and only then show it to users. If `LOAD` is not 0, users keep yesterday's copy with its date on the screen.
2. A finding of class `ACIS`, `HELD` or `REVIEW` that somebody explained is written in a list with name, date and reason, as in the parity tool. It returns when the value changes. This list is not built yet.
3. The pilot passes after 30 consecutive days without an unexplained difference, as [ROADMAP.md](../../../ROADMAP.md) asks for phase 3.
4. Before real data, the accountant takes ten items and ten documents, chosen by the accountant, and compares screens of ACIS and the new system by hand.

A nightly full load is simpler and safer than copying changes: copying by highest key misses corrections of old rows ([BATCH-0004](../../batches/BATCH-0004-REPORT.md)).

## Limits

- Amounts of a held document whose kind is unknown are not known either, because the kind decides which columns count. Such a document and its lines are listed, without a sum.
- Quantities near the limit of the column (18 digits) can overflow when they are added up. The run then stops; it does not give a wrong sum.
- A place where goods are set aside for another site differs by that quantity: ACIS counts them on both sites. The figures name these places.
- The check of average cost skips items with a negative average, for which ACIS writes the last purchase price instead, and items with neither stock nor receipts.
- ACIS's stock table is written by the client program at moments we do not know. In the sample it was recalculated after each document, which real data may not show.
- Documents are counted by the ACIS mark for booked and reversed. All of them are loaded as posted, so turnover must not be read from the new database before the accountant explains the marks (question 7).
- The reconciliation repeats ACIS's stock rule as we read it. The first review found that the loader and the check had both misread the rule for reservations, and the error looked like a fault of ACIS. Explain an `ACIS` finding on a few cases by hand before correcting anything in ACIS.
- The reconciliation proves equality with ACIS, not that ACIS is right.
