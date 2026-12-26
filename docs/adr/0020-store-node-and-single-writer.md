# ADR-0020: A small node in every shop, one writer for every fact

- Status: Proposed
- Date: 2026-12-26
- Decider: owner

## Context
A shop should sell when the VPN or the centre fails (R-10). Each premises needs its own local fiscal processor (`VERIFIED`, PR 7), and the fiscal specification already proposes one local issuing service with a durable store per shop. What a shop must do alone, and for how long, is `UNKNOWN` (U-13, U-14).

## Decision
1. All retail work of a shop goes through its node, with and without a link to the centre.
2. The node writes a numbered journal and the centre collects it. The shop deletes an event only when it is in a checked copy outside the central server.
3. Every fact has one writer: a shop writes its own sales, stock and held orders; the centre sends requests. The right to use an advance or refund a receipt has one holder and is moved explicitly.
4. The node stores only what the shop needs. It is not a copy of the company database.
5. Proposed limit without the centre: 72 hours.

## Consequences
- No merging of conflicting changes. A refund in another shop needs a link to the centre and a transfer of the right.
- Each shop has a computer that must be watched, updated and replaceable.
- ADR-0003 stays, with this addition. Its alternative "a server per site with replication" is not needed.

## Alternatives
Waiting; second internet line only (recommended in addition); entry by hand in the fiscal program; journal per till; full replication. See `docs/architecture/STORE-OFFLINE.md`.

## Validation
The owner's answer to U-14, and a test on shop hardware with a pulled cable, a power cut and a replaced node, together with the L-PFR vendor's test device.
