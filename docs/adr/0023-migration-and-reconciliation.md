# ADR-0023: Full reload, nothing guessed, independent reconciliation

- Status: Proposed
- Date: 2026-12-26
- Decider: owner, with the accountant for accepted differences

## Context
The meaning of most ACIS codes is `UNKNOWN` until a copy arrives. Copying changes by highest key misses corrections of old rows, and sums hide errors that cancel each other (`VERIFIED` on invented data). R-06 warns of silent differences after migration.

## Decision
1. During the pilot every load is a full load from one read-only snapshot into an empty database, in one transaction. ACIS stays the only writer (ADR-0006).
2. Code meanings are in a crosswalk that people confirm. A code that is not there holds the row back. A document is loaded whole or not at all.
3. Every source row is recorded as loaded or held. Values are not repaired silently.
4. A separate program compares the result with ACIS, field by field and by ACIS's own stock rule. An unexplained difference stops the use of that load.
5. Differences between ACIS's own tables are reported apart from errors of the migration, and are corrected in ACIS.
6. Every column of the source tables has a stated fate, and columns with data that are not carried over are listed at each run.

## Consequences
- A load is repeatable and needs no undo.
- The first runs on real data will hold back much. That is the list of questions.
- Two programs must be kept in step with the mapping.
- The final switch needs its own plan: documents written during the switch, number series, and the way back. See [ADR-0024](0024-opening-state-instead-of-history.md): the owner decided on 2026-12-26 that no history is moved, so this load fills a staging database and may feed a pilot.

## Alternatives
Triggers in ACIS that record changes: changes the production database. Copying changes by date: ACIS's date columns do not prove completeness. Loading with defaults for unknown codes: fast and wrong. Comparing sums only: tested, misses errors.

## Validation
On an isolated copy: no `LOAD` difference, every other class explained by a named person, and a load with reconciliation that fits into the night.
