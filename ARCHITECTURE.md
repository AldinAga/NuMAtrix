# NexORIS architecture

Status: **proposal**. Nothing here has been benchmarked. ADR states are in `DECISIONS.md`.

## Product and editions

NexORIS is one codebase for several companies; Numatrix is configuration for NUMANOVIĆ (ADR-0012). The logical components, from NexORIS Core to NexORIS Integrations, are boundaries inside the modular monolith and are listed in [WHITE-LABEL-ARCHITECTURE.md](docs/architecture/WHITE-LABEL-ARCHITECTURE.md).

| Concern | Document | Decision |
|---|---|---|
| Branding | [Specification](docs/branding/BRANDING-SPECIFICATION.md) | ADR-0014 |
| Company settings | [Company configuration](docs/architecture/COMPANY-CONFIGURATION.md) | ADR-0014 |
| Isolation of companies | [Tenant isolation](docs/architecture/TENANT-ISOLATION.md) | ADR-0013 |
| Languages and national law | [Localization](docs/architecture/LOCALIZATION-STRATEGY.md) | ADR-0015 |
| Modules and entitlements | [Modules](docs/product/PRODUCT-MODULES.md) | ADR-0016 |

## Legacy system as evidenced by the DDL

- **Fat database.** 1,271 triggers, 199 procedures and 499 views hold about 173,800 lines of SQL. Of the triggers, 904 only assign an ID, so the business logic is concentrated in the remaining 367. `VERIFIED`
- **Fat client.** 594 of 934 tables are not referenced by any procedure, trigger or view body, and a comment records that stock updates were moved "to code" in 2013. Substantial logic therefore runs in the client. `VERIFIED` (counts), `HYPOTHESIS` (extent)
- **Two parallel ledgers.** 102 tables exist twice, as `X` and `RM_X`. The DDL comments call them final ("konačna") and initial ("početna") postings. `VERIFIED`
- **Rows as a calculator.** `DNEVNIK` and `RM_DNEVNIK` have 128 columns, and seven ordered `BEFORE` triggers recompute the line based on which column changed. `VERIFIED`
- **Separate fiscal database.** SUF stores L-PFR responses and links to MAIN only by a header ID, without a foreign key. `VERIFIED`
- **Multi-site replication design.** 189 triggers log master data changes for synchronization. Whether it is still used is unknown. `VERIFIED` (code), `UNKNOWN` (use)

## Target shape

```mermaid
flowchart LR
  subgraph Site["Store or office"]
    C["NexORIS Desktop (WPF)"]
    P["L-PFR and smart card"]
    C --> P
  end
  subgraph HQ["Central server"]
    B["NexORIS backend with Gateway: modular monolith"]
    W["NexORIS Worker: reports, mail, outbox"]
    D[("Database of one company")]
    B --> D
    W --> D
  end
  L[("ACIS Firebird: read-only access")]
  S["SEF and eOtpremnica"]
  C -- "TLS over VPN" --> B
  L -- "one-way feed" --> W
  W --> S
```

The dependence of the store on the central server is the largest open question (U-13, U-14). If a store must sell without a connection, the client needs a local journal with its own number range and one-way upload. That changes ADR-0003, so it must be settled first.

## Module boundaries

Technical modules (how they map to the product modules is in [PRODUCT-MODULES.md](docs/product/PRODUCT-MODULES.md)): Item Master, Partners, Pricing, Trading Documents, Stock Ledger, Finance, Tax and Statutory Books, Fiscalization, E-documents, Production, Payroll and HR, Reporting, Identity and Audit.

Rules:
1. A module owns its tables. Other modules use its public contract, never its tables.
2. Stock and finance are append-only ledgers. Balances are derived and can be rebuilt.
3. Pricing is a pure calculation: same input, same output, no hidden parameter reads.
4. Posting a document and writing its ledger entries happen in one transaction.
5. External calls never run inside that transaction. SEF and eOtpremnica messages go through an outbox. The fiscal receipt does not use the outbox: it is issued synchronously at the point of sale, also outside the transaction, after the request has been saved (ADR-0009, Proposed).
6. No module depends on branding, on a company name or on a country. The tenant comes from the server session only.

The current coupling and the difficult seams are described in `docs/discovery/MODULE-DEPENDENCIES.md`.

## Quality targets

Targets are set after the baseline. Until then, the rule is: no key operation may be slower than in ACIS at p95, measured on the same data and network.

## Rejected for now

| Option | Reason |
|---|---|
| Browser client | Contradicts the owner's requirement (ADR-0002) |
| Microservices | Adds distributed transactions to a domain that needs atomic stock and finance posting, with no measured need |
| Client talking directly to the database | Repeats the legacy weakness: credentials on workstations and chatty SQL over VPN |
| A fork or branch per customer | Every fix would be repeated, and versions would drift apart (ADR-0012) |
| Shared database for all customers | One missing filter exposes financial data (ADR-0013) |
| Porting the triggers line by line | Preserves accidental complexity and carries licensing risk (ADR-0007) |
