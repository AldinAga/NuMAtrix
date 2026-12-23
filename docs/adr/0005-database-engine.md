# ADR-0005: PostgreSQL as candidate target, Firebird stays the legacy source

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
ACIS runs on Firebird 3.0 (`REPORTED`). Upstream still released 3.0.14 in April 2026 and plans 3.0.15 for Q2 2027, but has not published an end-of-life date ([packages](https://firebirdsql.org/en/server-packages/), [roadmap](https://www.firebirdsql.org/en/roadmap)). PostgreSQL 18 is supported until 14 November 2030; PostgreSQL 19 was released on 19 November 2026 and is too new for this purpose ([versioning](https://www.postgresql.org/support/versioning)).

## Decision
1. ACIS keeps its Firebird database unchanged for as long as ACIS runs.
2. The new system gets its own schema and database. The leading candidate is PostgreSQL 18; the control candidate is Firebird 5.
3. The new schema is designed for the new domain model, not converted table by table.

## Consequences
- The two systems are isolated and can be rolled back separately.
- A feed and daily reconciliation between the databases are required.
- PostgreSQL brings partitioning, exclusion constraints, streaming replication and point-in-time recovery, at the price of a second engine to operate.

## Alternatives
- Firebird 5: smallest operational change. Wins if the benchmark shows no meaningful difference and one-engine operation matters more.
- SQL Server: capable, but licence cost needs a justification that does not exist today.
- Writing into the ACIS schema: rejected, because hidden triggers and client rules make it unsafe.

## Validation
Benchmark B-01 to B-08 in `docs/plans/BENCHMARK-PLAN.md` on identical data and hardware, plus a tested restore on both engines.
