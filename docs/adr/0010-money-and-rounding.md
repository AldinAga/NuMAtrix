# ADR-0010: Decimal money and explicit rounding

- Status: Proposed
- Date: 2026-12-23
- Decider: owner, with the accountant

## Context
ACIS stores prices as `NUMERIC(17,4)`, amounts as `NUMERIC(18,4)` and percentages as `NUMERIC(5,2)`, while `P_AZURIRAJ_TRENUTNO_STANJE` holds balances in `DECIMAL(15,2)` variables. SEF tables use `DOUBLE PRECISION` in 26 columns. In document lines, the calculation direction depends on which field changed, so the same line can end with different last digits. `VERIFIED`

## Decision
- No binary floating point for money, quantity, rate or percentage.
- Every calculation names its inputs, its direction, the scale and the rounding mode.
- Rounding happens at defined points only. The difference between line totals and the document total is handled by one documented rule.
- The user-entered value is stored as entered, with a flag that says which value was entered.

## Consequences
- Results are reproducible and explainable.
- Exact parity with ACIS may require a compatibility mode for historical documents.

## Alternatives
Storing only totals: loses the explanation of how they were produced.

## Validation
Replay of recorded documents for each entry field (price, value, discount, margin, with and without VAT) with zero unexplained differences.
