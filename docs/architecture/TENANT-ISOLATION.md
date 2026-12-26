# Tenant isolation

Decision: [ADR-0013](../adr/0013-tenant-isolation.md), proposed. A tenant is one independent company. Several stores of one company are locations, not tenants. A branding profile is not a security boundary.

## Options

| Option | Isolation | Cost of operation | Judgement |
|---|---|---|---|
| Separate installation per customer (on-premises or private cloud), own database | Strongest: nothing shared | One server and one update per customer | **Start here.** NUMANOVIĆ needs exactly this |
| Shared application, one database per company | Strong if every layer resolves the tenant correctly | Lower with many customers | Prepared in the design, built when several customers want hosting |
| Shared database, tenant column | One missing filter exposes everyone | Lowest | Rejected for financial data |
| Hybrid: shared application plus local node at a site | As above, plus synchronization | Highest | Only if offline work requires it (U-14) |

The judgement is professional opinion, not a measurement.

## Rules per layer

| Layer | Rule | Prototype |
|---|---|---|
| Session | The server sets the tenant at sign-in. It is never read from a request body, parameter or header | `TenantSession` |
| Database | One database and one database login per company. The database stores the id of its owner, checked when it is opened | `TenantDatabases` |
| Cache | The key contains the tenant by type, so a key without it cannot be built | `TenantCache` |
| Files and reports | Every company has its own folder; a name that leaves it is refused | `TenantFiles` |
| Background work | A job carries one tenant and gets a connection for that company only. No job works across companies | `TenantJobRunner` |
| Integrations | Fiscal and SEF credentials are resolved per company; no shared fallback | Not built |
| Backups | Separate file and key per company; a restore checks the owner id | Not built |
| Logs and audit | Audit in the company's own database; technical logs carry the tenant id and no business data | Not built |
| Support access | Named person, time limit, approval by the company, recorded | Not built |

An unknown tenant is an error. There is no default company.

## Tests

`NexORIS.Prototype.Tests/TenantIsolationTests.cs` runs on SQLite files as a stand-in. It covers: own rows only, database mapped to the wrong company, unknown company, same cache key, file name outside the folder, 100 parallel jobs, malformed and missing ids, links to another company's file, a second owner record, and permissions of a job.

It does **not** show the following:

- a separate database login. SQLite has none: a connection of company A could attach the file of company B. Only the login of the real database closes this path;
- isolation inside a connection pool: jobs run without pooling;
- isolation of report content: only the file path is tested;
- several companies in one installation with their own logos: all profiles share one asset folder. A hosted version needs a folder per company.

This proves the pattern, not a product. The real backend must pass the same cases against the chosen database, and also:

1. Each API operation called with the identifiers of another company returns "not found".
2. A database login of company A cannot connect to the database of company B.
3. Two companies exchange requests over the same connection pool without mixing.
4. A report, an e-mail and an export contain data of one company only.
5. Restoring a backup into the wrong company is refused.
6. A penetration test before the first shared installation.
