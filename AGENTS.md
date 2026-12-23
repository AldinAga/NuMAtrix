# AGENTS.md

Shared rules for every automated agent and contributor.

## Hard limits
1. Never connect to, or change, the production server, network or databases.
2. Never execute the legacy DDL exports against anything except a disposable, isolated instance.
3. No production application code until the owner approves the exit of Phase 2 (`ROADMAP.md`).
4. Never invent business rules, legal requirements, relations, measurements or finished work.
5. Never commit legacy SQL, database files, personal data, credentials, certificates or API keys (`SECURITY.md`).
6. Do not copy legacy source text into new code. Specify behaviour, then implement from the specification (ADR-0007).

## Evidence labels
| Label | Meaning |
|---|---|
| `VERIFIED` | Reproduced from the DDL export or an official source, with a reference |
| `REPORTED` | Stated by the owner or an inherited document, not independently checked |
| `HYPOTHESIS` | Inferred; names the evidence that would settle it |
| `PROPOSED` | A design choice waiting for validation or approval |
| `UNKNOWN` | Missing; has an entry in `UNKNOWN-DATA.md` |

## Batches
- Work is delivered in numbered batches (`BATCH-NNNN`), one branch and one pull request each: `batch/NNNN-short-name`.
- A batch defines inputs, outputs, acceptance criteria, risks and the next step, and ends with `docs/batches/BATCH-NNNN-REPORT.md`.
- Update `PROJECT-STATUS.md`, `UNKNOWN-DATA.md` and `RISK-REGISTER.md` in the same pull request.

## Commits
Conventional Commits in English with the batch in the footer:

```
docs(discovery): map stock valuation procedures

Batch: BATCH-0002
```

## Decisions
Significant choices need an ADR in `docs/adr` and a row in `DECISIONS.md`. Only the owner moves an ADR from `Proposed` to `Accepted`. Accepted ADRs are superseded, not rewritten.

## Numbers
Quote a number only with its source. Generator values are upper bounds for inserted IDs, not row counts.
