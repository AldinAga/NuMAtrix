# Client straight to the database or through a backend

Evidence for [ADR-0003](../../adr/0003-modular-monolith-central-backend.md). The same database and the same invented documents, reached over a link with added delay. Cells are `p50 (p95)` in milliseconds, the slower of two complete runs. Values and round trips: [`results/summary.csv`](results/summary.csv).

## Result

**A central backend keeps the work usable over a slow link; a client that sends SQL row by row does not.** At a 30 ms round trip, saving 50 lines takes about 5 seconds directly and under 0.1 seconds through the backend. The number of round trips explains it: 169 against 1.

The engine matters little here. Batching the statements helps a direct client a lot, but it stays slower than the backend on the same engine at every delay tested.

## Saving a document with 50 lines

| Way of connecting | Engine | Round trips | 10 ms | 30 ms | 60 ms | 30 ms, 4 Mbit/s |
|---|---|---|---|---|---|---|
| Direct, legacy-shaped | Firebird 3.0.14 | 358 | 7,007 (7,316) | 14,491 (14,746) | 25,369 (25,574) | 14,931 (14,964) |
| Direct, one statement at a time | Firebird 3.0.14 | 168 | 1,850 (1,852) | 5,238 (5,244) | 10,292 (10,310) | 5,274 (5,511) |
| Direct, one statement at a time | Firebird 5.0.4 | 169 | 1,851 (1,857) | 5,262 (5,270) | 10,346 (10,350) | 5,307 (5,315) |
| Direct, one statement at a time | PostgreSQL 18.7 | 160 | 1,734 (1,737) | 4,959 (4,971) | 9,779 (9,789) | 5,009 (5,016) |
| Direct, batched | Firebird 5.0.4 | 24 | 293 (309) | 774 (783) | 1,497 (1,506) | 800 (811) |
| Direct, batched | PostgreSQL 18.7 | 7 | 92.8 (95.9) | 233 (236) | 444 (448) | 275 (278) |
| Through the backend | Firebird 3.0.14 | 1 | 66.0 (80.1) | 91.6 (111) | 121 (130) | 95.9 (102) |
| Through the backend | Firebird 5.0.4 | 1 | 44.8 (52.4) | 68.2 (74.9) | 94.4 (101) | 72.2 (84.2) |
| Through the backend | PostgreSQL 18.7 | 1 | 25.1 (29.7) | 42.7 (46.1) | 72.7 (76.4) | 47.5 (51.4) |

The delays are full round trips; the first three columns have 20 Mbit/s.

## Everyday actions at 30 ms

| Action | Way of connecting | Firebird 3.0.14 | Firebird 5.0.4 | PostgreSQL 18.7 |
|---|---|---|---|---|
| Open a list of 200 documents | direct | 163 (164) | 164 (165) | 72.0 (72.3) |
| Open a list of 200 documents | backend | 38.2 (39.9) | 38.1 (39.9) | 36.0 (36.7) |
| Open a document with 50 lines | direct | 189 (190) | 189 (191) | 96.9 (97.8) |
| Open a document with 50 lines | backend | 36.2 (37.8) | 35.9 (37.0) | 34.2 (34.6) |
| Enter one item: data, stock, last sale | direct | 247 (248) | 247 (248) | 123 (124) |
| Enter one item: data, stock, last sale | backend | 33.3 (34.9) | 33.5 (35.1) | 32.5 (32.9) |

Entering an item costs 8 round trips directly to Firebird, 4 directly to PostgreSQL and 1 through the backend. Without added delay the backend is slightly slower for reading, by a few milliseconds, because there is one more program in the path.

## A lost reply

The link was cut after the server had saved a document and before the client heard about it, 20 times on each engine. The client repeated the request with the same request ID and got the original document back every time. Five simultaneous copies of one request also produced one document, 20 times out of 20 on each engine. The request ID is a unique key in the database, so the protection does not depend on the backend's memory. Output: [`results/checks.txt`](results/checks.txt).

## How the delay was made

A small program between client and server holds every packet for half the round trip and limits the bandwidth, because this machine's kernel has no `tc netem`. It counts a round trip each time the direction of the traffic turns. An echo test before the measurements gave 10.6, 30.6 and 60.7 ms for 10, 30 and 60 ms.

## Limits

- The delays are assumptions. The real delay, bandwidth and loss between the shops and the server are not known ([U-12](../../../UNKNOWN-DATA.md)).
- The simulated link loses no packets, has no jitter, no TCP slow start and no encryption. A real VPN is worse, mostly for whoever makes more round trips.
- The comparison is with a client that sends row-level SQL. A client that calls one stored procedure per document would come close to the backend's times. It would still need database access from every shop and would keep the rules in the database.
- The backend compresses its answers and the direct connection does not. This matters only at 4 Mbit/s.
- One client was measured at a time. The load that many shops put on one backend was not measured.
- Working without a connection ([U-14](../../../UNKNOWN-DATA.md)) was not tested. With a central backend a shop without a link cannot save anything unless offline selling is designed separately.
- Row-by-row saves over the slow link have 5 samples and legacy-shaped saves 3.
