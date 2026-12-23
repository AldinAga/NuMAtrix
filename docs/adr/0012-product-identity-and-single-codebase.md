# ADR-0012: NexORIS as an independent product with one codebase

- Status: Accepted
- Date: 2026-12-23
- Decider: owner (explicit instruction of 2026-12-23)

## Context
The project started as a replacement of ACIS for one company under the working name "ACIS Next Gen". The owner decided that it is an independent platform for several companies.

## Decision
- The product is NexORIS. Numatrix is its first edition, NUMANOVIĆ the first company, ACIS the legacy system.
- One canonical codebase. No customer forks, customer branches or conditions on a company in the code.
- .NET namespaces start with `NexORIS`. `Numatrix` appears only in configuration and assets.
- NexORIS is not presented as a product of, or affiliated with, Art Computer.
- Legacy object names, exports and earlier records keep their names.

## Consequences
- Every customer gets the same release, so a fix is made once.
- A request that fits no extension point costs more, because the general solution must be found.
- Phases, blockers and parity rules of the ACIS replacement do not change.

## Alternatives
A single-company application: faster at first, but it contradicts the stated product strategy. A copy per customer: rejected by the owner.

## Validation
Milestone K2 in `docs/product/COMMERCIALIZATION-ROADMAP.md`: a second, invented company is set up without a new build.
