# Working in a shop without the centre

**TASK-0010-003. Status: accepted by the owner on 2026-12-26**, except details marked `PROPOSED`. Decision record: [ADR-0020](../adr/0020-store-node-and-single-writer.md). Which work a shop needs, and for how long, is the owner's decision ([U-14](../../UNKNOWN-DATA.md)). Shops, tills and links are unknown (U-12, U-13).

`F-` rows and sections of `PFR-PROTOCOL.md`, `RULES.md` and `SECURITY-ELEMENT.md` are on the branch of [PR 7](https://github.com/AldinAga/NuMAtrix/pull/7), not yet merged.

## Recommendation

1. **Every shop has a small local service, the shop node.** All retail work of the shop goes through it, always, not only during an outage. A path that is used every day is a tested path.
2. **Every fact has one writer at a time.** The shop writes its own sales, its own stock and the orders it holds. The centre never changes them; it sends a request that the shop carries out. Two places then cannot change the same thing, so nothing has to be merged afterwards.
3. **A shop without the centre may do what concerns only itself** (table below). Everything else waits.
4. **First add a second internet line** with automatic switching. It removes most link failures without software, but not a failure of the central server, so it does not replace the node.

The fiscal specification already proposes one local issuing service per shop with its own durable store (PFR-PROTOCOL.md section 2, PROPOSED). This design gives that service the rest of the retail work.

## Four different failures

| Failure | Tills | Receipts to the Tax Administration | What ends the work |
|---|---|---|---|
| VPN or central server down, shop internet works | Work | Continue, if the L-PFR has its own way to the internet | Our own limit, 24 h (owner's decision) |
| Shop internet down as well | Work; bank card terminals depend on their own line | Stored in the L-PFR | The first of: 5 days per receipt (law), the amount limit of the card, the clock check: one product stops after 48 h (REPORTED), storage |
| Shop node down | **No new receipts through the ERP** | Not affected | Spare node, below |
| One till down | Others work | Not affected | |
| L-PFR or its card fails | Tills on another L-PFR work. The open sale stays in `HUMAN_REVIEW`; the **same** card goes into a spare device (F-10, F-24) | Unsent receipts stay in the dead device: vendor | A spare L-PFR with its own card is only proposed (RULES.md section 10) |

**The L-PFR should reach the internet directly, not through the VPN and the central server (PROPOSED).** Otherwise a failure of the centre also starts the 5-day and 48-hour clocks. Whether it is so today is a question for the administrator.

## Options

| | Option | Sales continue | New risk | Judgement |
|---|---|---|---|---|
| 0 | Nothing; the shop waits | No | None | Not acceptable for retail (R-10) |
| 1 | Second internet line only | If only the line fails | None | Do it, but not enough |
| 2 | Type into the ESIR by hand, enter into the ERP later | Yes | Double entry, missing links to advances, receipts that the ERP cannot explain | Last resort when the node is dead, with the limits below |
| 3 | Journal on each till | Yes | Two tills cannot see the same sale, order or last piece; contradicts the one operation store per shop | Rejected |
| **4** | **Shop node: small store with a journal and one-way upload** | **Yes** | A computer per shop that must be watched and replaceable | **Recommended** |
| 5 | Full database copy in each shop, changes in both directions | Yes, everything | Conflicts between places, whole company data in each shop, heavy updates | Rejected; the legacy schema contains such a design ([ARCHITECTURE.md](../../ARCHITECTURE.md)) |

These are judgements, not measurements. What was tested is at the end.

## What the shop may do alone

Accepted by the owner on 2026-12-26 ([questions](PITANJA-BATCH-0010.md)). The fiscal conditions still depend on the open questions of PR 7.

| Work | Without the centre | Reason or condition |
|---|---|---|
| Sale of goods that stand in the shop | Yes | Own stock, one writer |
| Card payment | Yes, if the terminal works | Separate device and line |
| New customer order with an advance | Yes | Money received needs a receipt at once (FR-01, FR-06) |
| Another advance for an order **held by this shop** | Yes, for the plain case | The whole chain is in the node. Stops when a newer group of tax rates applies (PFR-PROTOCOL.md section 5) |
| Delivery and final receipt for such an order | Yes, for the plain case | Stops, online too: order fully prepaid, tax rate changed since the advance, partial delivery, an advance refunded earlier in the chain, old advances without evidence (PFR-PROTOCOL.md section 5, RULES.md section 6) |
| Advance paid by bank transfer | Only when the centre reports it by telephone | The receipt is due the next working day (RULES.md section 6). The centre sees the money, the shop does not: the centre raises an alert and somebody calls the shop |
| Any of this for an order held elsewhere, or from ACIS and not yet assigned to a shop | No | The open balance is not known here |
| Refund of a receipt **whose right this shop holds**: its own, unless it was passed on | Yes, when the director or a deputy approves (by telephone code, `PROPOSED`) | One holder; [approval](IDENTITY-ACCESS-AUDIT.md#refunds-and-discounts) |
| Refund of any other receipt | No | It could be refunded in both shops |
| Return of an advance to the customer | As the order: only where it is held, with the same approval | The stops for advances apply |
| Copy of a receipt issued here | Yes | |
| Sale from the central warehouse | Order only, "delivery date to be confirmed" | Stock elsewhere is not known |
| Discount | Up to the limit by the shop manager or retail manager; otherwise director or deputy (telephone code, `PROPOSED`) | The limit is open (U-46); this reading of the owner's answers is a `HYPOTHESIS`. Approval is recorded |
| Day's cash count, goods received against an announced transfer | Yes | |
| Price, item or promotion changes, new users, customer credit, wholesale invoices, SEF, statutory books, payroll | No | Belong to the centre |

Refunds and copies of a sale that had an advance stay stopped, online too, until the Tax Administration and the accountant answer (question R16 in PR 7).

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

**Deletion.** A shop keeps an event until **every copy of the centre that may still be restored** contains it, including the offline one. Being in the newest copy is not enough: when an older copy had to be restored, the prototype lost events. In practice the node keeps at least 90 days (PROPOSED), longer than the 35 days of daily copies in [BACKUP-AND-RECOVERY.md](BACKUP-AND-RECOVERY.md). Restoring anything older, such as a month-end copy, brings back a centre whose gap the shops can no longer fill, because they have deleted those events. Such a copy is for reading old data, not for continuing work; if it is the only one left, the loss is accepted or typed from paper. Open operations and data needed for refunds are never deleted by this rule.

**Rights.** The balance of an advance chain and the unrefunded part of a receipt each have one holder. Moving a right to another shop: the holder releases it in its journal, the centre passes it on, the new shop receives it. This needs both shops online at some moment, not at the same time. Between release and receipt nobody can use it. After the centre was restored it gives out no right until **every** shop has reported: another shop may have used it meanwhile. A transfer can also be in no copy at all. Then the receiver proves it, by holding the right or by an event with its later version, and the centre accepts this with an alert. The proof is kept even when the sale itself is still missing. When an older copy of the centre was restored, all newer copies are withdrawn and never restored: they would bring back transfers of a history that no longer holds. Receipts and advances from ACIS have no holder until one is assigned.

**Open fiscal attempts.** Before a request goes to the L-PFR, the node writes the intent and reserves the right, also on the second computer when it is connected. The reservation ends when the receipt is `SIGNED`, or with `NOT_SIGNED`, `REJECTED` or `CANCELLED` (PFR-PROTOCOL.md section 9). Until then, also in `UNKNOWN`, `HUMAN_REVIEW` and `SIGNED_NOT_RECOVERED`, the right cannot be used again or moved. The same holds while a final receipt is owed after a signed Advance-Refund. `NOT_SIGNED` and `REJECTED` can still turn out to be signed later (PFR-PROTOCOL.md section 9). So a right with such an attempt is moved only when the last number was read from the card again and every number is explained. If an unexplained number appears afterwards, the right is frozen at its present holder until it is settled.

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
| Same number with other content: somebody sold on an old copy without the takeover below | The shop is blocked until a person carries out the takeover. The sales made on the old copy are sent again under the new series and nothing is overwritten. If a right was used twice, both uses are stored and an alert names it: the money has already moved. **This contact shows only work that had been uploaded.** For the rest see the card check below |
| Gap or damaged event | Upload stops at that point and raises an alert; earlier events stay |
| Event uses a right that the centre has not passed on yet | After a restore of the centre it is accepted with an alert, because it proves the transfer; it waits only while the sale itself is missing. At any other time it waits and raises an alert |

## Time limits

| Limit | Value | Label |
|---|---|---|
| First alert to manager and administrator | 15 minutes | PROPOSED |
| Daily reconciliation of the shop | Runs locally; the central part runs after reconnection | PROPOSED |
| Longest work without the centre | **24 hours**, then **new** sales and orders stop until the owner extends the time. **Nobody else can extend it.** If the owner cannot be reached, the shop stops new sales until the link or the owner is back. A failure on Saturday therefore needs the owner on Sunday, so the alert goes to the owner 4 hours before the end, and to the director and deputies so that they can reach the owner (alert PROPOSED). Finishing an owed receipt, recovery, printing, refund of an open mistake (with the approval above) and readout stay possible. Finishing work then needs a manager. The extension is a code given by telephone (PROPOSED) | Owner's decision, 2026-12-26 |
| Longest work without **internet** | Plan for 48 hours, until the L-PFR vendor denies the clock stop | REPORTED for one product |

## When the node itself fails

A second computer in the shop keeps a copy of the journal, written with every event. If it is away, the shop works with one copy and shows a warning. That copy may be old when it is needed, so taking over is a fixed procedure:

1. A person confirms that the former node is off. Two active nodes would break the rule of one writer, and nothing technical prevents them completely.
2. The spare compares the last receipt number on each card with its own. This is not left to memory: the same check stands before **every** receipt (PFR-PROTOCOL.md section 9, Issuing, step 2), so a spare started without this procedure is stopped at its first receipt. An attempt newer than the spare's copy may still be on its way: the number is read again after the settling time (R3).
3. **It opens a new series** with a mark of this computer and a takeover number that never returns to an earlier value, so that two takeovers cannot choose the same one.
4. **All rights it held before are frozen**, and rights arriving from the centre wait too. The card cannot show that a right was passed to another shop, because that issues no receipt.
5. After contact with the centre it fetches the events that it lacks. That explains the numbers which had been uploaded.
6. An open fiscal attempt becomes `UNKNOWN`. It is settled **only after step 5**, because the former node may have finished it. The lock was broken, so counter proof is not valid (PFR-PROTOCOL.md section 9, R4).
7. Every number still missing is looked up in the L-PFR or at the Tax Administration and recorded **under its own sale** (F-21), in the order of the numbers, so that a sale comes before its refund.
8. When the centre has everything, and after a restore of the centre also every other shop has reported, the centre's list of rights replaces the frozen ones.
9. The former node returns only as an empty computer with a fresh copy.

**When may it sell again?** New sales and new advances: at once after step 4, if the card shows no unknown number and no attempt is open. Otherwise **the shop issues nothing, on any of its cards, until steps 5 to 7 are done**: the cashier could type a signed sale again, also on another card, and no counter would show the second receipt. Without a link to the centre this is a standstill of the shop. A manager may not release sales earlier (owner's answer, 2026-12-26). Users sign in on the spare with check values prepared for it in advance ([IDENTITY-ACCESS-AUDIT.md](IDENTITY-ACCESS-AUDIT.md)).

Further points:

- If the L-PFR runs on the same computer, both fail together, and **receipts not yet sent to the Tax Administration may be lost as well**. Prefer separate devices.
- A shop with one computer and no copy loses the links to orders and stock for everything since the last upload; they are typed again from the receipts.
- **No node and no spare:** typing into the approved ESIR by hand is allowed only for new sales without an advance, never for a sale that was in progress, a refund, a closing or a copy. The last number on the card is written down before the first such receipt, and a card that may have an open attempt is not used. Each PFR number is written down and entered before the node issues again (F-17, F-21). Otherwise the shop stops selling. Lawyer and vendor confirm this procedure.
- After a restart of the L-PFR somebody must enter the PIN, so each shift needs a person who has it.
- A power cut needs a UPS for node, L-PFR and router.

## What was tested

Prototype and output: [`prototypes/resilience`](../../prototypes/resilience/README.md). A model with invented data on one machine; failures are simulated.

| Question | Result |
|---|---|
| Three shops, 150 random sequences of 100 steps: cut links, lost replies, rights moved, a centre restored to any of three kept copies, a node that dies with unsent work and is replaced by an old spare, both together | No event lost or doubled, no right used beyond its balance, provided that people found every missing receipt (438 in these runs). 2,600 more sequences, run once: the same |
| Shops delete events once the **newest** copy has them, then an older copy is restored | Events lost |
| Two tills start to use the same advance at the same moment | One succeeds, the others are refused |
| Old spare started without the procedure, first use of an advance **already uploaded** | The advance was used twice. Noticed at the first contact; both sales are stored |
| The same, first use **not uploaded** | **Nothing at the centre showed it.** Only the card number does; with that check the spare was stopped |
| Shop and centre fail together, and the transfer of a right is in no copy | The receiver keeps the right, the former holder does not get it back, an alert appears |
| Each of 27 rules removed, one at a time | A test failed each time |

Three rounds of independent review changed this design. The first version was wrong about when a shop may delete events, what a spare may do, and who holds rights after a takeover. The second allowed new sales while a receipt number was unexplained, trusted an old open attempt, and released rights before every shop had reported. The third found that a transfer known only to the receiver gave the right two holders.

Not tested: real power cuts and disks, the writing of the second copy, two nodes active at the same time, fiscal states in detail (PR 7 tests them), several cards in one shop, the receiver of a right lost together with the former holder and the centre, missing receipts entered wrongly by a person, speed, journal size, real links.

## Effect on other decisions

- **ADR-0003** can stay: one central backend with one database. The addition is a node per shop, which is the third alternative in that ADR in a much smaller form.
- The client for shops talks to the node; office and warehouse clients talk to the centre and stop without it. If a warehouse must also work alone, it needs a node too (U-14).
- SQLite is a candidate for the node's store, `PROPOSED`; it needs its own measurement on shop hardware.
