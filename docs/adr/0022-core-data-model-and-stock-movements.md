# ADR-0022: Core data model with stock movements as the only source of stock

- Status: Proposed
- Date: 2026-12-26
- Decider: owner, with the accountant for cost and corrections

## Context
The read-only pilot needs a place for items, prices, partners, stock and documents. ACIS keeps two sets of tables that differ in rules and defaults, a stock table that can disagree with the documents, and numbers that can repeat (`VERIFIED` on an empty structure). The engine is not chosen (ADR-0005). The product must serve other companies (ADR-0012, ADR-0013).

## Decision
1. One document with states instead of two sets of tables.
2. `stock_movement` is append-only and is the only source of stock. The balance is derived in the same transaction and can be rebuilt. A posted document is corrected by a new document.
3. The document kind says in data what posting does.
4. Site and item of a movement are tied by keys to the document and the line.
5. Prices have a date from which they are valid; nothing copies the current price into stock.
6. Properties that differ between companies are rows, not columns.
7. The core uses only SQL that PostgreSQL 18 and Firebird 5 both accept. What one engine needs is in its own file.

## Consequences
- Stock can always be explained by adding up movements.
- Users can no longer correct an old document directly. They need a quick way to make a correcting one.
- Portable SQL gives up some checks until the engine is chosen.
- A small item table means that some searches join `item_attribute`.

## Alternatives
Copying the ACIS structure: simplest migration, but keeps its faults, and copies the design of another vendor's product. Two sets in the new system: only if the accountant shows that both are needed. Stock from documents only, without movements: slower, and the effect of a document stays hidden in code. Event sourcing for everything: no measured need.

## Validation
The model accepts a real copy without `BLOCK` rows that nobody can explain, the accountant agrees with correction by a new document, and the pilot screens stay within the times of ROADMAP phase 3.
