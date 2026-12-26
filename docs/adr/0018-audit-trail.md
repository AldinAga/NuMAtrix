# ADR-0018: Audit row in the same transaction, sealed in blocks, seals kept elsewhere

- Status: Accepted
- Date: 2026-12-26
- Decider: owner (approved 2026-12-26; buying equipment and going live are separate decisions)

## Context
The Accounting Act requires software that prevents deletion of posted changes (Art. 8) and an unchangeable record (Art. 13), `VERIFIED`. A database administrator can switch off any protection inside the database. In the prototype the seals were useful against an administrator only when a copy was kept outside the database. A chain over every row was as fast as separate rows when written last, and about seven times slower when written early in the transaction.

## Decision
1. A business change and its audit row are one transaction. Security events are written separately, so that a rollback does not remove them.
2. The application account may only add audit rows and cannot set their time or transaction. The database refuses to post a document without an audit row, and to change a posted one.
3. A separate process seals finished transactions every 5 minutes, also when empty. Series, number, borders, count, digest and previous digest of each seal go to the backup machine, which has a different administrator, and daily by e-mail to two people.
4. A new series of seals starts after every restore, unplanned switch or move of the database.
5. No secrets and no full identity numbers in the trail; people appear by ID, and personal values are kept in an erasable record, with a salted digest in the sealed row. Company bank accounts stay in the trail.
6. Each keeping period has its own table and series of seals; only whole expired blocks are deleted.

## Consequences
- Changes to sealed rows are noticed, also by an administrator, as long as one copy of the seals is out of their reach.
- Rows of the last minutes can be removed unnoticed by a person with full database rights. If the same person also controls the backup machine, this becomes up to a day.
- The database trusts the backend about who acted.
- Seals do not show false entries made by an authorised user.

## Alternatives
A chain over every row; database log only; history tables filled by triggers; event sourcing for the whole system. The first gives no better protection against an administrator and puts one common lock into every posting; the second does not know the business reason, the third does not know the user and the approval without help, the fourth is a much larger change than needed.

## Validation
The same attacks against the real schema, and the cost measured on the chosen server.
