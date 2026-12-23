# ADR-0014: Versioned configuration with a separate branding engine

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
Name, look and operating rules differ per company. Ordinary changes must not need a new build, and accounting settings must not be changed freely.

## Decision
- Two documents per company: branding and company configuration, each with a JSON Schema.
- A branding profile stores only differences from the product defaults (JSON Merge Patch, RFC 7396).
- Versions are append-only. Rollback creates a new version. Publication needs validation without errors, a permission and a reason.
- The schema classifies each company setting as `standard`, `approval` or `locked`; the server enforces it.
- Business code never references the branding library.
- Secrets are references, never values.

## Consequences
- Product updates do not overwrite customer settings.
- The schema becomes a contract: a breaking change needs a new `schemaVersion` and a migration.
- The structure is described twice, in the schema and in C# types. Tests load every profile through both.

## Alternatives
- Settings as key and value rows, as in the ACIS parameter tables: flexible, but without types, dependencies or a visible meaning.
- Generating the schema from C# types: one source, but the rules for patterns and change classes would be lost.
- A resource file per brand compiled into the client: needs a build per customer.

## Validation
Prototype `prototypes/white-label`: both brands from one executable, bad profiles refused, rollback tested. Open: use by a real administrator, and the accountant's review of the change classes.
