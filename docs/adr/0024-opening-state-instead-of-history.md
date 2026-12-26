# ADR-0024: Start from an opening state, not from migrated history

- Status: Proposed
- Date: 2026-12-26
- Decider: owner; the accountant for amounts, accounts and retail value

## Context
The owner decided on 2026-12-26 that the new system starts blank in 2027 and that everything else stays in ACIS. Stock, open orders and unpaid amounts still have to be there on the first day. ACIS keeps no list of unpaid invoices in the database and its stock table can disagree with its documents (`VERIFIED` on invented data).

## Decision
1. No old document is moved. For a chosen day the new database gets master data, prices that are still valid, one stock document for each site, open orders, and one open item for each unpaid amount or unused advance.
2. The day is a parameter. ACIS documents dated before it count, later ones do not.
3. Stock is added up from ACIS documents in a staging database. The program repeats ADR-0023's reconciliation first and stops at a difference; what the staging load held back blocks the opening. The staging database is dropped.
4. Balances come from the ledger, so their sum for each partner equals the ledger even where payments were never matched to invoices.
5. What is unclear is held back or listed, never guessed. A separate program works out every row again from ACIS and compares.

## Consequences
- ADR-0023 stays: it describes the staging load, and the nightly load of a read-only pilot. Its open point about the final switch is answered here, except for the way back.
- Reports over the starting day need both systems. Old invoices, returns and complaints are looked up in ACIS, which must stay readable for as long as the law requires.
- A return of goods sold before the day has no original document in the new system. The sales module has to allow that.
- Errors in ACIS that nobody corrected before the day become the opening state.

## Alternatives
Moving the history: rejected by the owner. Taking stock from the ACIS stock table: simpler, but it can be stale or doubled. Only a physical count: right quantities, but no cost. One balance for each partner: the invoice and due date are lost.

## Validation
On an isolated copy: a trial opening without a `LOAD` difference, account balances equal to a printout from ACIS, and ten items, orders and partners chosen and compared by the accountant.
