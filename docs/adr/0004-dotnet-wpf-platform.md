# ADR-0004: C# on .NET 10 LTS with WPF

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
The client needs dense keyboard-driven grids, printing and smart card access. .NET 10 is an LTS release supported until 14 November 2028; .NET 11 (STS) has the same end date, so it brings no longer support ([Microsoft policy](https://dotnet.microsoft.com/en-us/platform/support/policy)). An official Firebird ADO.NET provider exists, which matters for reading the legacy database.

## Decision
C# on .NET 10 for backend, worker and client; WPF for the client. Plan the move to the next LTS before November 2028.

## Consequences
- One language and one decimal type (`System.Decimal`) across client, backend and tests.
- WPF is Windows-only, which is acceptable under ADR-0002.
- A commercial grid component may be needed; its licence cost must be included in the evaluation.

## Alternatives
See `docs/plans/TECH-STACK-EVALUATION.md`: WinUI 3, Avalonia, Delphi, Rust.

## Validation
Prototype: 128-column document lines, 5,000 rows, keyboard-only entry, on the oldest supported workstation (U-17).
