# ADR-0019: Second server switched by a person, change log, offline copy, tested restore

- Status: Accepted
- Date: 2026-12-26
- Decider: owner (approved 2026-12-26; buying equipment and going live are separate decisions)

## Context
A central server is critical for all sites (ADR-0003). The owner accepted at most 5 minutes of lost office work, more only if the link between the locations had failed, and entry again within 1 hour in working time (U-16). The Accounting Act asks for a reserve database at another location for documents kept electronically (Art. 28, `VERIFIED`). Prototype on PostgreSQL 18.7: with two servers and synchronous confirmation, the failure of the second server stopped saving; a restore with one missing log file, and one with a damaged data file, started normally.

## Decision
1. Nightly full copy, change log at most 5 minutes behind on a separate backup machine that fetches, and an asynchronous second server. Both are at another location; at least one current copy must be.
2. A person switches over, and first makes sure that the old server is off.
3. One copy every day is offline or unchangeable; copies are encrypted.
4. Weekly automatic trial restore up to a named mark, reading all data and comparing totals taken exactly at that mark. A real restore replays to the end of the log and is compared with the last time and log file known outside.
5. After every restore and every switch, except a planned one with equal log positions, the system starts in recovery mode: nothing goes outside or to the shops, and office documents continue in a new number series, until reconciled.

## Consequences
- Office work of the last seconds can be lost, and everything since the link between the two locations failed. Shop sales are not lost (ADR-0020).
- If the backup machine is unreachable for long, the main server's disk can fill; this needs a limit and an alert.
- A second server, a backup machine and a second location cost money and need a responsible person.
- Night-time failures wait for a person.

## Alternatives
Nightly copy only; log archive without a second server; synchronous cluster of three machines. See `docs/architecture/BACKUP-AND-RECOVERY.md`.

## Validation
A full rehearsal on the real hardware with a copy of real size, done by a person who did not write the procedure. Depends on ADR-0005.
