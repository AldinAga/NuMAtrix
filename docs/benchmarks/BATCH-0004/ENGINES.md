# Firebird 3, Firebird 5 and PostgreSQL 18

Scenarios B-01 to B-08 of the [plan](../../plans/BENCHMARK-PLAN.md) on invented data. Every cell is `p50 (p95)` in milliseconds. Each of the two values is the higher one of two complete runs, so they can come from different runs. The last column divides the p95 of Firebird 5 by that of PostgreSQL 18, computed for each run separately (lower to higher); the plan treats a difference under 20% (below 1.2×) as unimportant. All values: [`results/summary.csv`](results/summary.csv), every sample: [`results/raw.csv`](results/raw.csv).

## Result

**PostgreSQL 18 is the stronger candidate for reports and for saving, and Firebird 5 would also be fast enough for daily work.** For one user on ten years of data, PostgreSQL's p95 for the longer reports is about 2 to 6 times lower and for saving a document 2 to 4 times lower. Item search, the item card and numbering with 20 users are also faster, though most of these take only milliseconds on both.

With twenty users at once the picture is closer. PostgreSQL's typical times (p50) are still lower. In the slower cases (p95) saving takes about the same time, and Firebird 5 is ahead for lists and balance lookups. By the plan's rule PostgreSQL wins reports, single-user saving and search, and Firebird 5 wins lists and balances under load and the first list after a restart. Where the difference is under 20% or changes between runs, maintenance and risk decide.

## Ten years of documents, new design

1.3 million documents with 2.74 million lines. Single user, warm cache, 30 repetitions.

| Question | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 | FB5 / PG18 |
|---|---|---|---|---|
| B-01 Document list, one location, one month | 6.6 (11.8) | 3.7 (5.9) | 2.3 (5.9) | 0.8 to 2.4× |
| B-04 Stock at one location, all items | 72.3 (111) | 72.9 (142) | 27.7 (78.3) | 1.6 to 1.9× |
| B-03 Balance of one item summed from history | 0.5 (1.2) | 0.4 (0.7) | 0.3 (0.8) | 0.9 to 1.0× |
| Item card, one year, running balance | 0.9 (1.9) | 0.9 (3.4) | 0.3 (0.9) | 1.7 to 3.6× |
| B-07 VAT book, one month | 1.9 (2.3) | 3.0 (3.7) | 1.5 (1.8) | 2.0 to 2.3× |
| B-07 VAT book, one year | 17.2 (26.7) | 20.8 (25.8) | 11.7 (13.9) | 1.9× |
| B-07 Account card, one month | 36.6 (52.7) | 48.3 (89.2) | 10.3 (15.0) | 4.0 to 5.9× |
| Trial balance, one year | 434 (696) | 385 (586) | 125 (152) | 2.8 to 4.3× |
| Sales analysis, one year | 1,181 (1,472) | 1,033 (1,561) | 405 (507) | 3.0 to 3.4× |
| Item search by part of the name | 16.5 (24.7) | 15.9 (24.1) | 3.7 (4.6) | 5.0 to 5.3× |

After a restart with an empty disk cache, 10 repetitions:

| Question | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 | FB5 / PG18 |
|---|---|---|---|---|
| Document list | 92.4 (260) | 23.6 (61.0) | 36.5 (126) | 0.5× |
| Stock at one location | 158 (307) | 142 (204) | 57.6 (78.0) | 2.6 to 2.8× |
| Account card | 59.7 (390) | 70.3 (87.4) | 36.6 (42.2) | 1.9 to 2.2× |
| Sales analysis | 1,925 (3,137) | 1,321 (1,489) | 413 (455) | 3.0 to 3.3× |

## Saving a document (B-02)

One transaction writes the document, its lines, stock movements, balances, ledger entries and the VAT book. Client on the same machine.

| Document | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 | FB5 / PG18 |
|---|---|---|---|---|
| 1 line, one statement at a time | 12.2 (16.2) | 10.7 (15.2) | 4.9 (6.4) | 2.4× |
| 50 lines, one statement at a time | 122 (141) | 115 (140) | 37.6 (48.0) | 2.1 to 3.0× |
| 50 lines, batched | – | 52.5 (65.2) | 13.0 (20.9) | 2.4 to 3.8× |
| 200 lines, one statement at a time | 226 (297) | 190 (239) | 77.0 (107) | 2.2 to 2.4× |
| 200 lines, batched | – | 99.8 (121) | 26.7 (31.6) | 3.8× |

The Firebird 3 protocol has no batch call.

## A mixed day (B-08)

Twenty connections work at the same time for 40 seconds: twelve post three-line documents, six open lists and look up balances, two run the yearly sales analysis without stopping. The first eighteen pause 0.1 to 0.3 seconds between actions.

| Action | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 | FB5 / PG18 |
|---|---|---|---|---|
| Post a document with 3 lines | 21.9 (44.7) | 9.9 (23.8) | 6.5 (24.3) | 0.9 to 1.2× |
| Look up a balance | 1.1 (9.1) | 1.1 (4.6) | 0.6 (7.3) | 0.6 to 0.7× |
| Open a document list | 8.1 (21.1) | 3.6 (9.1) | 3.0 (11.0) | 0.7 to 0.8× |
| Yearly sales analysis | 1,672 (2,144) | 1,146 (1,730) | 526 (639) | 2.4 to 2.7× |

The two report users never pause, so a faster engine also gets more reports to run: PostgreSQL finished 141 to 144 of them and Firebird 5 finished 61 to 66. PostgreSQL's p95 for the short actions was therefore measured under a heavier load. In the first run 18 short actions on Firebird 5 waited 1.2 to 1.6 seconds; this did not happen in the second run or on the other engines, and the cause is unknown.

## The effect of the design

The same facts, one year of data, stored in a legacy-shaped design (wide rows, indexes only from keys, balance recalculated from history) and in the new one (narrow rows, indexes for the questions asked, balance kept with every movement).

| Action | Design | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 |
|---|---|---|---|---|
| Document list, one month | legacy-shaped | 90.0 (131) | 84.0 (127) | 16.2 (19.3) |
| Document list, one month | new | 4.6 (6.9) | 4.6 (7.0) | 1.8 (2.3) |
| Balance of the busiest item | legacy-shaped | 263 (351) | 256 (338) | 134 (185) |
| Balance of the busiest item | new | 0.5 (1.6) | 0.5 (1.6) | 0.3 (1.5) |
| VAT book, one year | legacy-shaped | 27.1 (30.9) | 20.4 (27.7) | 14.5 (16.0) |
| VAT book, one year | new | 27.0 (31.4) | 18.4 (27.7) | 9.4 (13.1) |
| Trial balance, one year | legacy-shaped | 416 (548) | 378 (579) | 92.2 (106) |
| Trial balance, one year | new | 487 (570) | 309 (445) | 119 (149) |
| Sales analysis, one year | legacy-shaped | 1,034 (1,540) | 1,128 (1,688) | 408 (498) |
| Sales analysis, one year | new | 1,012 (1,374) | 943 (1,406) | 707 (956) |
| Save 50 lines | legacy-shaped | 3,050 (3,426) | 2,788 (3,096) | 822 (1,014) |
| Save 50 lines | new | 74.1 (89.9) | 53.8 (80.8) | 25.4 (31.4) |
| Change one item (B-05) | legacy-shaped | 264 (398) | 230 (371) | 23.6 (26.1) |
| Change one item (B-05) | new | 1.3 (3.3) | 1.2 (2.0) | 0.4 (0.8) |

The new design changes lists, balances, saves and item changes by roughly 5 to 500 times, on every engine. It does not reliably help reports that read a whole year. The VAT book and trial balance stay close on Firebird, while on PostgreSQL the trial balance and the sales analysis are slower in the new design. The cause was not isolated: the same one-year analysis runs faster on the ten-year database, so the design alone does not explain it (`HYPOTHESIS`: a different plan or table statistics). `PROPOSED`: prepare totals for such reports.

**The legacy-shaped times are not the speed of ACIS.** The table widths, missing indexes and recalculation were read in the structure export. The number of lookups per line and the order of the client's calls are a `HYPOTHESIS` until a session is traced on the copy ([U-01](../../../UNKNOWN-DATA.md)).

## Document numbers with simultaneous users (B-06)

Fifty documents per user.

| Users | Engine | Highest + 1: duplicates | Locked counter: duplicates | Locked counter, ms |
|---|---|---|---|---|
| 1 | Firebird 3.0.14 | 0 of 50 | 0 of 50 | 2.6 (4.4) |
| 1 | Firebird 5.0.4 | 0 of 50 | 0 of 50 | 2.2 (4.8) |
| 1 | PostgreSQL 18.7 | 0 of 50 | 0 of 50 | 0.5 (1.0) |
| 5 | Firebird 3.0.14 | 163 to 165 of 250 | 0 of 250 | 8.0 (24.7) |
| 5 | Firebird 5.0.4 | 179 to 181 of 250 | 0 of 250 | 7.2 (21.0) |
| 5 | PostgreSQL 18.7 | 156 to 179 of 250 | 0 of 250 | 2.2 (7.6) |
| 20 | Firebird 3.0.14 | 876 to 879 of 1000 | 0 of 1000 | 12.5 (166) |
| 20 | Firebird 5.0.4 | 898 to 899 of 1000 | 0 of 1000 | 30.2 (149) |
| 20 | PostgreSQL 18.7 | 867 to 879 of 1000 | 0 of 1000 | 10.1 (46.7) |

"Highest number plus one" without a lock is the method read in `P_DODELI_BROJ_DOKUMENTA`. It fails on every engine, so changing the database does not fix it. A counter row locked inside the transaction does.

## Why the times differ

Plans are in [`results/checks.txt`](results/checks.txt).

- PostgreSQL spreads the trial balance and sales analysis over several processes. Firebird does not run ordinary queries in parallel; its parallel workers cover backup, restore and index creation.
- An index that starts with the date made the sales analysis faster on Firebird 3 and changed little on the other two. The schema has none, which looked unfair to Firebird, so it was added in an extra test on fresh data, run once and always without the index first. Its samples are not in `raw.csv`. Times without and with it: Firebird 3 1,119 (1,653) and 850 (1,010), Firebird 5 945 (1,195) and 934 (1,190), PostgreSQL 328 (390) and 382 (423) ms. Output: [`date-index.txt`](results/date-index.txt).
- Item search reads all items on every engine, PostgreSQL straight through the table and Firebird by the primary key. PostgreSQL has a trigram index that could avoid this; it was not used here.
- The balance from history and the item card are index lookups on every engine.
- The account card has the largest gap, with an index on both engines. The cause was not isolated (`HYPOTHESIS`: about 6,500 rows are fetched per question, so the .NET driver's share may be large). The tests time engine and driver together.
- Batched saves avoid network calls and statement overhead. At 50 and 200 lines they are about 2 times faster on Firebird 5 and 3 times on PostgreSQL.

## Correctness

- Ten questions on two data sizes returned the same rows in each run, compared value by value, on all engines ([`compare.txt`](results/compare.txt)). On the one-year data that includes both designs.
- After the concurrent load the stock balance equals the sum of movements, debit equals credit in every document, and document numbers have no gaps or duplicates in the new design. These three checks found nothing on any engine at either size. They do not compare ledger entries with document totals, lines with the header, or the VAT book with documents.
- No save failed or was repeated during the mixed day.

## Repeatability

The plan asks for two runs that differ by less than 10% at p50. **This is only partly met.** Over the delayed link 131 of 132 measurements meet it. Of the other 236 (local work and loading) 127 do, and 190 are within 20%. The largest differences are in actions of a few milliseconds, in PostgreSQL's parallel reports and in the cold tests. The machine is shared with other customers, and the engines ran in reverse order in the second run.

Where the ranges in the last column of the tables above are wide or cross 1.0×, the difference should not be relied on.

## Settings

2 GB page cache per engine, only one engine running, durable commits, 8 KB pages on PostgreSQL and 16 KB on Firebird, no encryption between client and server. The full settings are in [`engines.sh`](../../../prototypes/architecture-bench/engines.sh). PostgreSQL also has `work_mem`, `max_wal_size`, `random_page_cost` and `jit` set, Firebird its sort memory and, in version 5, parallel workers. These were common starting values. Nobody spent the equal tuning time on each engine that the plan asks for. The driver versions are FirebirdClient 10.3.4 and Npgsql 10.0.4.

## Limits

- Data is invented. Real skew, old row versions, bad data and file size are unknown until the copy is available.
- Percentiles from 30 samples say little about rare slow cases: p99 is almost the maximum. Cold tests have 10 samples and slow legacy saves 3 to 10, where the plan asks for 30.
- The machine is a shared cloud server with 4 processors. Absolute times will differ on the owner's hardware.
- Pauses in the mixed day are far shorter than a clerk's, so it is heavier than twenty people at work and is not a forecast for a number of users.
- Firebird keeps 27 indexes in the new design and PostgreSQL 20, because Firebird needs descending indexes for lists and creates one for every foreign key. This costs Firebird time when saving.
- Firebird locks the counter row with an extra call before changing it, which was needed on version 3. Whether version 5 can do without it was not tested.
- The invented VAT book puts every document under the 20% rate, although some items have 10%. The times are valid, the amounts by rate are not.
- Only one schema and one set of queries were tried for each engine. A specialist could improve either.
