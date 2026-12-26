# ADR-0020: A small node in every shop, one writer for every fact

- Status: Accepted
- Date: 2026-12-26
- Decider: owner (approved 2026-12-26; buying equipment and going live are separate decisions)

## Context
A shop should sell when the VPN or the centre fails (R-10). Each premises needs its own local fiscal processor (`VERIFIED`, PR 7), and the fiscal specification already proposes one local issuing service with a durable store per shop. What a shop may do alone, and for how long, was decided by the owner on 2026-12-26 (U-14); how shops work today is still open (U-13).

## Decision
1. All retail work of a shop goes through its node, with and without a link to the centre.
2. The node writes a numbered journal and the centre collects it. The shop deletes an event only when every copy of the centre that may still be restored contains it, and not before 90 days.
3. Every fact has one writer: a shop writes its own sales, stock and held orders; the centre sends requests. The right to use an advance or refund a receipt has one holder and is moved explicitly. It is reserved before the request to the L-PFR and stays reserved while the outcome is open.
4. A spare computer takes over by a fixed procedure: former node off, card numbers compared, new series, old rights frozen until the centre has everything. While a card has an unexplained receipt number or an open attempt, the shop issues nothing on any card. After a restore of the centre no right is given out before every shop has reported; a transfer missing at the centre is proven by its receiver.
5. The node stores only what the shop needs. It is not a copy of the company database.
6. Limit without the centre: 24 hours for new sales, then only with an extension by the owner (decided by the owner on 2026-12-26); work that is owed can still be finished, with a manager. Without internet the L-PFR may stop earlier: 5 days by law, 48 hours in one product (`REPORTED`).

## Consequences
- No merging of conflicting changes. A refund in another shop needs a link to the centre and a transfer of the right.
- A node that dies with unsent work can stop its shop until the missing receipts are found.
- Each shop has a computer that must be watched, updated and replaceable.
- ADR-0003 stays, with this addition. Its alternative "a server per site with replication" is not needed.

## Alternatives
Waiting; second internet line only (recommended in addition); entry by hand in the fiscal program; journal per till; full replication. See `docs/architecture/STORE-OFFLINE.md`.

## Validation
A test on shop hardware with a pulled cable, a power cut, a node that dies during an open fiscal attempt, and a takeover by an old spare, together with the L-PFR vendor's test device.
