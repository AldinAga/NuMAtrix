# ADR-0003: Modular monolith with a central application backend

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
Stock, statutory books and finance must be posted atomically. The owner prefers a modular monolith unless measurements say otherwise. In the legacy design, document code touches 9 of the 13 other candidate modules (`VERIFIED`, heuristic module map).

## Decision
One deployable backend with enforced module boundaries and one database, plus a background worker built from the same code. Clients reach data only through the backend.

## Consequences
- One transaction covers a document and its ledger entries.
- Fewer network round trips over VPN than with row-level SQL from the client.
- The central server becomes critical for all sites, so failover and offline selling must be designed explicitly.

## Alternatives
- Two-tier client and database: repeats existing weaknesses.
- Microservices: distributed transactions without a measured need.
- A server per site with replication: only if U-14 requires long offline operation.

## Validation
A prototype of a 50-line document entry over the real VPN latency profile, and an answer to U-13 and U-14.
