# ADR-0018: Audit row in the same transaction, sealed in blocks, seals kept elsewhere

- Status: Proposed
- Date: 2026-12-26
- Decider: owner

## Context
The Accounting Act requires software that prevents deletion of posted changes (Art. 8) and an unchangeable record (Art. 13), `VERIFIED`. A database administrator can switch off any protection inside the database. In the prototype, linking each row to the previous one cut postings from 1,099 to 152 per second.

## Decision
1. A business change and its audit row are one transaction. Security events are written separately, so that a rollback does not remove them.
2. The application account may only add audit rows. Posted documents are protected in the database as well.
3. A separate process seals finished transactions every 5 minutes. Seals are copied to the backup machine and sent daily by e-mail to two people.
4. No secrets and no full identity numbers in the trail; people appear by ID.

## Consequences
- Changes to sealed rows are noticed, also by an administrator, as long as one copy of the seals is out of their reach.
- Rows of the last minutes can be removed unnoticed by a person with full database rights.
- Seals do not show false entries made by an authorised user.

## Alternatives
A chain over every row; database log only; history tables filled by triggers; event sourcing for the whole system. The first is too slow, the second does not know the business reason, the third does not know the user and the approval without help, the fourth is a much larger change than needed.

## Validation
The same attacks against the real schema, and the cost measured on the chosen server.
