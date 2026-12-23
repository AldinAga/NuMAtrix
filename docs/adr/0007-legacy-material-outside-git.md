# ADR-0007: Legacy SQL, data and secrets stay outside Git

- Status: Proposed (applied provisionally)
- Date: 2026-12-23
- Decider: owner, after legal review

## Context
The exports contain third-party source text (Art Computer), and one of them contains server credentials. The contract has not been reviewed (U-09). Git history is hard to clean.

## Decision
The repository holds only derived facts: object names, counts, relations, and behaviour specifications in our own words. Exports stay in the project folder and are identified by SHA-256 in `data/catalog/summary.json`. New code is written from specifications, not from copied procedures.

## Consequences
- The repository can be shared with a contractor without exposing vendor code or secrets.
- Rebuilding the catalogue requires separate access to the exports.

## Alternatives
Committing the exports to a private repository: convenient, but it spreads credentials and unclear rights.

## Validation
Legal opinion on the contract and on Serbian copyright rules for computer programs. The rules on decompilation for interoperability are narrow and exclude building a competing program; see `docs/compliance/REGULATORY-BASELINE.md`.
