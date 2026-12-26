# Working in a shop without the centre

**TASK-0010-003. Status: PROPOSED.** Decision record: [ADR-0020](../adr/0020-store-node-and-single-writer.md). Which work a shop needs, and for how long, is the owner's decision ([U-14](../../UNKNOWN-DATA.md)). Shops, tills and links are unknown (U-12, U-13).

`F-` rows and sections of `PFR-PROTOCOL.md`, `RULES.md` and `SECURITY-ELEMENT.md` are on the branch of [PR 7](https://github.com/AldinAga/NuMAtrix/pull/7), not yet merged.

## Recommendation

1. **Every shop has a small local service, the shop node.** All retail work of the shop goes through it, always, not only during an outage. A path that is used every day is a tested path.
2. **Every fact has one writer at a time.** The shop writes its own sales, its own stock and the orders it holds. The centre never changes them; it sends a request that the shop carries out. Two places then cannot change the same thing, so nothing has to be merged afterwards.
3. **A shop without the centre may do what concerns only itself** (table below). Everything else waits.
4. **First add a second internet line** with automatic switching. It removes most link failures without software, but not a failure of the central server, so it does not replace the node.

The node is not an additional burden invented here: the fiscal specification already requires one local issuing service per shop, with its own durable store (PFR-PROTOCOL.md section 2). This design gives that service the rest of the retail work.

## Four different failures

| Failure | Tills | Receipts to the Tax Administration | What ends the work |
|---|---|---|---|
| VPN or central server down, shop internet works | Work | Continue, if the L-PFR has its own way to the internet | Our own limit, proposed 72 h |
| Shop internet down as well | Work; bank card terminals depend on their own line | Stored in the L-PFR | The first of: 5 days per receipt (law), the amount limit of the card, the clock check: one product stops after 48 h (REPORTED), storage |
| Shop node down | **No new receipts through the ERP** | Not affected | Spare node, below |
| One till down | Others work | Not affected | |

**The L-PFR must reach the internet directly, not through the VPN and the central server.** Otherwise a failure of the centre also starts the 5-day and 48-hour clocks. Whether it is so today is a question for the administrator.

## Options

| | Option | Sales continue | New risk | Judgement |
|---|---|---|---|---|
| 0 | Nothing; the shop waits | No | None | Not acceptable for retail (R-10) |
| 1 | Second internet line only | If only the line fails | None | Do it, but not enough |
| 2 | Type into the ESIR by hand, enter into the ERP later | Yes | Double entry, missing links to advances, receipts that the ERP cannot explain | Emergency procedure only, when the node is dead |
| 3 | Journal on each till | Yes | Two tills cannot see the same sale, order or last piece; contradicts the one operation store per shop | Rejected |
| **4** | **Shop node: small store with a journal and one-way upload** | **Yes** | A computer per shop that must be watched and replaceable | **Recommended** |
| 5 | Full database copy in each shop, changes in both directions | Yes, everything | Conflicts between places, whole company data in each shop, heavy updates | Rejected; the legacy schema contains such a design ([ARCHITECTURE.md](../../ARCHITECTURE.md)) |

These are judgements, not measurements. What was tested is at the end.

## What the shop may do alone

`PROPOSED`; the owner confirms or changes each row.

| Work | Without the centre | Reason or condition |
|---|---|---|
| Sale of goods that stand in the shop | Yes | Own stock, one writer |
| Card payment | Yes, if the terminal works | Separate device and line |
| New customer order with an advance | Yes | Money received needs a receipt at once (FR-01, FR-06) |
| Another advance, or delivery and final receipt, for an order **held by this shop** | Yes | The whole chain is in the node |
| The same for an order held elsewhere | No | The open balance is not known here |
| Refund of a receipt **issued here** | Yes, with a manager | The right to refund it is held here |
| Refund of another shop's receipt | No | It could be refunded in both |
| Copy of a receipt issued here | Yes | |
| Sale from the central warehouse | Order only, "delivery date to be confirmed" | Stock elsewhere is not known |
| Discount above the cashier's limit | Yes, with a manager of this shop | Approval is recorded ([IDENTITY-ACCESS-AUDIT.md](IDENTITY-ACCESS-AUDIT.md)) |
| Day's cash count, goods received against an announced transfer | Yes | |
| Price, item or promotion changes, new users, customer credit, wholesale invoices, SEF, statutory books, payroll | No | Belong to the centre |

Refunds and copies of a sale that had an advance stay stopped, online too, until the accountant answers (question R16 in PR 7).

**Prices** are sent in advance with the moment from which they apply, so a planned change also happens in a shop without a link. A shop whose price data is older than one day shows a warning (PROPOSED).

## How it works

```mermaid
flowchart LR
  T1[Till] --> N
  T2[Till] --> N
  N["Shop node: journal, own stock, held orders"] --> P["L-PFR"]
  N -- "journal, in order" --> C["Centre"]
  C -- "prices, items, users, requests" --> N
  N -. "second copy" .-> M["Spare computer in the shop"]
  P -- "own internet path" --> S["Tax Administration"]
```

**Journal.** Each event gets the next number of the shop, a unique ID and a hash, in the same local transaction as the business change. The write must reach the disk before the till continues (for SQLite in WAL mode: `synchronous=FULL`; with `NORMAL` a power cut may undo committed work, [documentation](https://www.sqlite.org/wal.html)).

**Upload.** The centre says up to which number it has the journal, and the shop sends what follows, in order. The shop does not remember "sent": so a lost reply, a repeated upload and a centre restored from a backup are the same simple case.

**Deletion.** A shop may drop an event only when the centre confirms that it is in a **checked copy outside the central server**, not when the centre has received it. Then a failure of the centre loses no shop sale. See [BACKUP-AND-RECOVERY.md](BACKUP-AND-RECOVERY.md).

**Rights.** The balance of an advance chain and the unrefunded part of a receipt each have one holder. Moving a right to another shop: the holder releases it in its journal, the centre passes it on, the new shop receives it. This needs both shops online at some moment, not at the same time. Between release and receipt nobody can use it.

**Document numbers.** Each shop has its own series, given by the node. No number waits for the centre. This agrees with the proposal of BATCH-0002 to number by kind, premises and year. The accountant confirms the form and whether gaps are allowed.

**Requests from the centre.** A transfer out of a shop, a stock correction or a cancelled reservation is a request. It changes stock only when the shop has carried it out. In the ERP it is shown as "waiting for the shop".

**What the node stores.** Items, retail prices, its own stock, orders and receipts that it holds, and the users of that shop. Not purchase prices, payroll, or customers of other shops. The disk is encrypted, and the node has its own key that the centre can block.

## After the link returns

| Situation | Reaction |
|---|---|
| Normal | The journal is sent without anybody's action. The till shows how many events wait and since when |
| Item sold, but blocked or repriced by the centre meanwhile | The sale stands: the receipt was issued. It appears on a list for the office |
| Order promised, warehouse has no goods | The order is marked "date to be confirmed"; the shop calls the customer |
| User was blocked during the outage | Their work is listed for the manager |
| Same number with other content (store restored from an old copy) | The shop is blocked. A person decides, and the shop continues under a new series mark. Nothing is overwritten |
| Gap or damaged event | Upload stops at that point and raises an alert; earlier events stay |
| Event uses a right that the centre has not passed on yet | It waits. This happens only after the centre was restored |

## Time limits

| Limit | Value | Label |
|---|---|---|
| First alert to manager and administrator | 15 minutes | PROPOSED |
| Daily reconciliation of the shop | Runs locally; the central part runs after reconnection | PROPOSED |
| Longest work without the centre | **72 hours**: covers a failure on Saturday until Tuesday. After that, sign-in without the centre is refused | PROPOSED, owner |
| Longest work without **internet** | Plan for 48 hours, until the L-PFR vendor denies the clock stop | REPORTED for one product |

## When the node itself fails

- A second computer in the shop keeps a copy of the journal, written with every event. If that computer is away, the shop works with one copy and shows a warning.
- The spare takes over only after a person has confirmed that the first node is off. Two active nodes would break the rule of one writer. The centre and the L-PFR numbers show whether something is missing (F-21).
- If the L-PFR runs on the same computer, both fail together. Prefer separate devices.
- A small shop with one computer and no copy can lose the sales since the last upload. The receipts remain in the L-PFR or at the Tax Administration, but links to orders and stock must be typed again.
- A power cut needs a UPS for node, L-PFR and router.

## What was tested

Prototype and output: [`prototypes/resilience`](../../prototypes/resilience/README.md). Invented data, one machine, simulated failures.

| Question | Result |
|---|---|
| Three shops, 150 random sequences of 80 steps with cut links, lost replies and a centre restored to an older copy | No event lost or doubled, no right used beyond its balance |
| The same, but the shop deletes events when the centre has **received** them | Events lost after the centre is restored |
| The same, but without a holder of the right | The same advance used in two shops |
| Shop store restored from an old copy | Noticed at the first contact. A sale made before that contact has a number that already exists; it was stopped, not merged |

Not tested: real power cuts, the copy on a second computer, a restored shop **and** a restored centre at once, fiscal states (those are tested in PR 7), speed, the size of the journal, real links.

## Effect on other decisions

- **ADR-0003** can stay: one central backend with one database. The addition is a node per shop, which is the third alternative in that ADR in a much smaller form.
- The client for shops talks to the node; office and warehouse clients talk to the centre and stop without it. If a warehouse must also work alone, it needs a node too (U-14).
- SQLite is a candidate for the node's store, `PROPOSED`; it needs its own measurement on shop hardware.
