# ADR-0013: One database per company, separate installation first

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
Several independent companies will use the product. The owner prefers isolated databases, subject to validation. NUMANOVIĆ runs on its own servers.

## Decision
1. One database and one database login per company. No shared tables with a tenant column.
2. The first deployment model is a separate installation per customer.
3. The code is tenant-aware from the start: session, database, cache, files and jobs require a tenant by type. A shared application can then be added without a redesign.
4. The database stores the id of its owner, and the application checks it on opening.
5. No shared service, broker or tenant directory is built before a second hosted customer exists.

## Consequences
- Backup, restore, move and deletion work per company.
- Updates and migrations run once per company and need automation before there are many customers.
- Reports across companies are not possible in the product. A group of related companies would need a separate decision.

## Alternatives
See the table in `docs/architecture/TENANT-ISOLATION.md`. A shared database is cheaper to operate, but one missing filter exposes financial data.

## Validation
The isolation tests of the prototype repeated on the chosen database (ADR-0005), and measured time for migration and restore with 1, 10 and 50 databases.
