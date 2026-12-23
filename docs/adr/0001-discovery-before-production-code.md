# ADR-0001: Discovery and architecture validation before production code

- Status: Accepted
- Date: 2026-12-23
- Decider: owner (explicit instruction for BATCH-0001)

## Context
The legacy system holds logic in the database and in a client whose source is not available. Writing modules now would encode guesses.

## Decision
No production application code is written until the owner approves the exit of Phase 2 in `ROADMAP.md`. Analysis tools, test harnesses and disposable prototypes are allowed; prototypes live under `prototypes/` and are never promoted to production.

## Consequences
- Lower risk of rebuilding the wrong behaviour.
- No user-visible feature for some time. Progress is visible through batch reports.

## Alternatives
Start with a "simple" module such as items. Rejected: 60 foreign keys and 132 database routines point at `ARTIKAL`, so it is the least isolated table to start writing to.

## Validation
Phase exit criteria in `ROADMAP.md`.
