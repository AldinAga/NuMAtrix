# ADR-0006: Incremental replacement with one writer per business fact

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
A big-bang switch of an ERP with unknown client-side logic cannot be validated or rolled back safely.

## Decision
Replace ACIS flow by flow. For every business fact (for example "goods receipt in warehouse X") exactly one system is the writer at any time. The other receives a one-way copy. No bidirectional synchronization of the same record.

## Consequences
- Each step has a bounded blast radius and its own rollback.
- ACIS and the new system run in parallel for a long period, and staff see two applications.
- Moving a writing flow requires a supported way for ACIS to receive the result. This must be agreed with Art Computer or solved by moving whole closed processes together.

## Alternatives
Big-bang replacement; upgrade of ACIS by the vendor. The second remains a valid business option and should be priced by the owner.

## Validation
Reconciliation criteria per phase in `ROADMAP.md`.
