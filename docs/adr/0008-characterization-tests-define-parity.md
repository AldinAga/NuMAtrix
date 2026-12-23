# ADR-0008: Characterization tests define parity

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
There is no specification of ACIS. Comments and code sometimes disagree, and part of the logic is in the client.

## Decision
Expected behaviour is captured as versioned test cases: input document, configuration, and the resulting lines, stock, statutory books and ledger entries recorded from ACIS on an isolated copy. The new implementation must reproduce them. A deliberate difference needs a written reason approved by the owner, and by the accountant for financial effects.

## Consequences
- Parity is measurable and repeatable.
- Test data must be pseudonymized and cases need maintenance when regulations change.
- Legacy defects become visible and are decided one by one instead of being copied silently.

## Alternatives
Manual acceptance testing only: cannot cover the combinations of document type, discount, tax and currency.

## Validation
In BATCH-0002, 20 recorded documents replay with identical results twice in a row.
