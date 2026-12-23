# eOtpremnica: duties, contract, states and failures

Task TASK-0005-005. All sources read 2026-12-23. This is a technical reading, not legal advice.

**What a developer must not get wrong**

1. The note must be in the system **before** the goods move, and its issue date must be today. It cannot be issued afterwards.
2. Moves between our own factory, warehouses and shops need an internal note too (private firms: from 2027-10-01). Only a single *public-sector* entity is exempt from this.
3. `POST` returns no result. A timeout is an unknown outcome: ask with the stored `requestId`. The SEF rule "the same ID returns the original answer" was **not** found here and must not be assumed.
4. If a private buyer sends no receipt advice in time, the note is deemed **fully rejected**, although the goods are in his hands. Never move stock on that status alone.
5. The only fallback found for an outage is a paper note in three copies with security holograms. The stickers must be in the building before the outage.

## 0. How to read this document

| Mark | Meaning |
|---|---|
| Z | Official: Ministry of Finance portal |
| T | Consolidated text on paragraf.rs, not official |
| S | Secondary: adviser |
| [n] | Source list, section 14 |

Statements with a Z or T source are `VERIFIED` in substance only. The fetch tool returns a summary, not the original wording, and most documents were read once. The reviewer must compare quantities, dates and paths with the originals. **The API part of the technical instruction 1.6.0 could be read only to page 49 of about 91.** Section 13 lists what is missing.

## 1. Versions

| Item | State | Source |
|---|---|---|
| Law | Sl. glasnik RS 94/2024, 109/2025, 80/2026 | T [1], Z [2] |
| Rulebook | 21/2025, 120/2025 | Z [3] |
| Rulebook on "small quantity" for representation goods | Ordered by 80/2026 within 30 days of entry into force; not found. `UNKNOWN` | Z [2], T [4] |
| System | 1.8.0, demo 2026-11-09, production 2026-11-17 | Z [5], [6] |
| Technical instruction | 1.6.0, older than the system; `CustomizationID` stamp 2025.12 | Z [7] |

## 2. Who, and from when

| Sender to recipient | Sending duty | Source |
|---|---|---|
| Private to public | **since 2026-01-01** | T [1] art. 16, Z [8] 2.2 |
| Public to private | since 2026-01-01; the private recipient must act on a note it receives | Z [8] 2.1 |
| Excise goods, any | since 2026-01-01 (not expected for furniture) | T [1] art. 16 |
| Private to private | **from 2027-10-01**; optional before | T [1] art. 16, Z [8] 2.2 |
| Private, internal note | from 2027-10-01 | Z [8] 5.7 |

- **Active today.** A wholesale delivery to a school, municipality or other public body already needs a note. Whether the company has such buyers, and how it handles them, is `UNKNOWN` (owner, accountant).
- **Tolerance ends.** Errors *in the data* of sent notes and receipts are not counted in supervision until 2027-01-01 (T [4] art. 6, Z [2]). This does not cover a note that was never sent.
- **Fines.** Private legal entity RSD 200,000 to 2,000,000; responsible person 50,000 to 150,000. Grounds include not sending, not presenting, not entering paper data after an outage, and late confirmation of physical receipt (T [1] art. 13).
- **Conflict.** The transitional article puts private *receiving* at 2027-10-01, while the FAQ says a private recipient must act on a public sender's note now. Lawyer to confirm.

## 3. Which movements count

Basic rule: an entity sends a note for each movement of goods it has the right to dispose of (T [1] art. 3). "Ext" is a note to another party, "Int" an internal one.

| Movement | Note? | Type and sender | Label, source |
|---|---|---|---|
| Wholesale delivery, own truck | Yes | Ext, we send, method 1 | `VERIFIED` Z [7], [9] ex. 4 |
| Wholesale delivery, hired carrier | Yes | Ext, we send, method 2, carrier named | `VERIFIED` Z [7], [9] ex. 1 |
| Retail sale delivered to a consumer | No. Movements based on retail sale under the fiscalization law are exempt | none | `VERIFIED` T [1] art. 3 para. 2 pt. 2; Z [8] 3.5 (web shop with fiscal receipt) |
| Retail sale to a public body or company in a shop | No for a public buyer. A company buyer is `HYPOTHESIS`: the exemption follows the retail sale, not the buyer | none | Z [8] 2.5; accountant confirms |
| Retail sale with advance, delivered weeks later from a warehouse | `HYPOTHESIS`: still a retail sale, so exempt. The document must refer to the fiscal receipt | none | Accountant, Ministry |
| **Own transfer: warehouse, factory, shop** | **Yes** for a private entity, from 2027-10-01. The exemption covers only a single public entity | Int, we are sender and recipient | `VERIFIED` Z [8] 2.3, 5.7 |
| Transfer inside one complex without using a public road | Open. The FAQ answers only the case *with* a public road | ? | `UNKNOWN`, Ministry |
| Shop stock moved to a shop to serve a later retail delivery | It is an own transfer until the retail delivery starts | Int | `HYPOTHESIS`, accountant |
| Return to supplier, we transport | Yes | Ext marked as return, we send | `VERIFIED` Z [9] ex. 6 |
| Return to supplier, supplier collects | Yes | Int return, supplier sends | `VERIFIED` Z [9] ex. 7 |
| Customer refuses part, same vehicle takes it back at once | No second note, if the customer's receipt advice lists the returned goods | none | `VERIFIED` T [1] art. 3 pt. 5a; Z [9] ex. 4 |
| Goods return later or by another trip | Yes | We fetch them: Int return, we send. The customer brings them: Ext return, he sends | `VERIFIED` Z [9] ex. 5, 6, 7 |
| Buyer collects at our door | The FAQ says the **buyer** issues an internal note and the seller none, because the seller moves nothing | Int, buyer sends | `VERIFIED` for the FAQ case (coffee), Z [8] 3.6; see below |
| Several stops, exact quantity not known | Yes, with an estimated quantity; the recipient's receipt advice states the exact one | Ext per recipient | `VERIFIED` Z [8] 5.9, S [10], Z [9] ex. 8 |
| Shipment from supplier direct to our customer | Two Ext notes: supplier to us, we to customer; the second may have equal loading and delivery place | Ext | `VERIFIED` Z [11] ex. 14 |
| Free samples, low-value promotional gifts, other movement that is not a VAT supply | Yes | Int | S [10], Z [3] art. 11a |
| Material or parts to a subcontractor and back | Probably Int (not a VAT supply) | ? | `HYPOTHESIS`, Ministry |
| Import from the border or customs place | Yes | Int; loading place is where we took the goods over | `VERIFIED` Z [8] 4.1, 4.2 |
| Fitter's tools, fuel in the tank | No | none | `VERIFIED` Z [8] 5.8 |

**Collection by the buyer is not settled.** The FAQ gives the duty to the buyer, but the format also has method 3 (recipient's transport) and method 4 (personal pickup), which make sense when the *seller* sends. Until the Ministry answers, the rule must be a setting per case, not code. A public buyer who collects has its own duty.

**Mixed trucks.** A truck can carry consumer deliveries (no note), a wholesale delivery (Ext) and a shop transfer (Int). The duty is decided per movement and recipient, never per truck.

## 4. Carrier and driver

| Method (`ShipmentMethodType`) | Meaning | Data required |
|---|---|---|
| 1 | Own transport | Carrier party (ourselves), vehicle plate |
| 2 | Carrier | Carrier name, registration number, tax ID, address, plate |
| 3 | Recipient's transport | Same group, for the recipient |
| 4 | Personal pickup | Person's name and ID card number |
| 5 | Personal delivery | Person's name and ID card number |

Sources: Z [7], [3] art. 13, [12]. Methods 4 and 5 store ID card numbers: collect only then, restrict access, keep them out of logs.

- **Own transport also needs "carrier status"** switched on in the settings, otherwise starting a trip by API fails with `SenderNotActiveCarrier`. Each driver needs the Driver role for the MATP mobile app (Z [8] 1.0.7, [12]).
- **What the driver shows at a control:**

| Situation | Driver shows | Our duty before the truck leaves | Source |
|---|---|---|---|
| Carrier uses the system | Note in MATP | Send the note, name the carrier | Z [3] art. 25 |
| Carrier does not use it | Signed printed view | Attach that signed view through the system | T [1] art. 7 para. 3 |
| Carrier cannot access or use it | The QR code created at sending (since 2026-09-08) | Attach the external view through the system | T [4] art. 2, 3 |
| Postal item | Address label with the unique ID of the note | Send the note; print its ID on the label | T [4] art. 2 |
| Outage | Paper note with hologram | Section 9 | T [1] art. 5 |

The API FAQ says a trip can be started by API *without* a scanned document (Z [12]). That is a technical statement; it does not remove the attachment duty above. Whether a parcel courier counts as a postal operator depends on its licence: ask the courier and the lawyer. The label then has to carry the note ID, so the ID must exist before the label is printed.

## 5. Mandatory data

The law lists (T [1] art. 6): sender and recipient with name, address, tax ID and registration number; every carrier; number and date; basis of the movement; planned start; actual start; planned end; place of dispatch and of receipt; type and quantity of goods; vehicle or person; QR code.

| Element | UBL field | Rule | Our data needed |
|---|---|---|---|
| Number | `cbc:ID` | 1..1, unique per company, max 500 | Dispatch number, never reused |
| Type | `DespatchAdviceTypeCode` | `Int` or `Ext` | Movement kind |
| Issue date | `cbc:IssueDate` | 1..1; must be today in Serbia | Set at sending |
| Actual start | `ActualDespatchDate/Time` | 1..1; not before issue date | Departure time |
| Planned end | `EstimatedDeliveryPeriod/EndDate, EndTime` | 1..1; after the start | Planned arrival |
| Planned start | `EstimatedDespatchDate/Time` | Optional in the format except tobacco, though the law lists it: always send | Plan |
| Method | `ShipmentMethodType` | 1..1, codes in section 4 | Delivery method |
| Parties | supplier, customer, carrier groups | Tax ID, registration number, name, `EndpointID` (scheme 9948), street, city, country `RS`; public body also `JBKJS:` and five digits | Structured partner data |
| Vehicle | `LicensePlateID` | Required for methods 1 to 3 | Vehicle register |
| Lines | `DespatchLine/ID` | 1, 2, 3 without gaps | Position |
| Quantity | delivered quantity and `unitCode` | Unit required, closed list: H87 piece, KT set, PR pair, KGM, MTR, MTK, MTQ and others | Unit mapping |
| GTIN | `StandardItemIdentification/ID` | Optional; digits only, max 14; never an empty tag | Barcode |
| Weight, volume, packages | `GrossWeightMeasure`, `GrossVolumeMeasure`, `TotalTransportHandlingUnitQuantity` | Optional; a wrong unit is silently ignored | Logistics data |
| Return | `sbt:GoodsReturn` | 1 means return | Movement kind |
| Third-party goods | `sbt:ThirdPartyGoods/ID` | GUID of the parent note | Operator case |
| Hologram | `sbt:OfflineZinNumber/ID` | 11 characters: 2 letters, 9 digits | Paper case |

Sources: Z [7], [12]. Two or more vehicles or carriers also require loading and unloading places (Z [3] art. 12). The reading found no "basis of movement" field although the law asks for that element: `UNKNOWN`, check against the original table.

## 6. Documents, states and actors

Three UBL 2.1 messages: **DespatchAdvice** (note), **ReceiptAdvice** (receipt), **ApplicationResponse** (event). Events are not signed (Z [7]).

| Code | Event | Actor | Allowed when |
|---|---|---|---|
| 1 | Cancel (storno), with reason | Sender | Until physical receipt |
| 7 | Start of transport, time, optional signed document | Sender with carrier status, or carrier | Once per note |
| 8 | Vehicle change | Sender or carrier | Before the trip starts |
| 5 | Transshipment, new carrier or vehicle | Sender or carrier | Not for methods 4 and 5; "only after start" is `HYPOTHESIS` |
| 6 | Physical receipt | Recipient | After sending |
| 3, 4 | Receipt advice accepted, rejected | Sender of the note | After a receipt advice |
| 2 | Seizure of goods | Authority | Two documents, to each party |

Codes and the bans for 1, 5, 7 and 8: Z [7], [12]. The instruction says only that sender, carrier or recipient sends them; the actor column combines the law, rulebook and FAQ and is `HYPOTHESIS` for 2, 5 and 8.

### Note

| State (sender / recipient view) | Entered by | Next |
|---|---|---|
| Draft, sending, invalid | Technical, legally **not sent** (Z [3] art. 20) | Sent |
| Sent / Received | System accepts the note | Cancelled, Delivered, Seized, expired |
| Cancelled | Sender, code 1 | End |
| Delivered | Recipient, code 6 | Fulfilled, or stays |
| Fulfilled (matched) | Sender accepts the receipt advice | End, cannot be changed (Z [8] 5.4) |
| Seized | Event 2 | `UNKNOWN` |

"In transport" is **not** a state; it is an event shown on the note (Z [8] 1.1.7). Keep it as our own field.

### Receipt advice

| State (recipient / sender view) | Entered by | Next |
|---|---|---|
| Sent / Received | Recipient, or the system when the deadline passes | Accepted, Rejected, Cancelled |
| Accepted | Note sender, code 3 | End; note becomes Fulfilled |
| Rejected | Note sender, code 4, or automatically after 30 days | New receipt advice |
| Cancelled | A new receipt advice replaces it, until acceptance (Z [3] art. 22) | End |

### Deadlines

| Deadline | Who | If missed | Source |
|---|---|---|---|
| Before the goods move | Sender | Duty broken; no later issue | T [1] art. 7; Z [8] 5.6 |
| Day of pickup, or 3 working days from start of unloading | Recipient confirms physical receipt | Fine; the note expires 30 days after the start | T [1] art. 7 |
| 8 days from physical receipt | Recipient sends the receipt advice | **Public: deemed accepted. Private: deemed fully rejected** | T [1] art. 8 |
| 30 days from the receipt advice | Sender agrees to a partial one | Deemed fully rejected | T [1] art. 8 |
| First working day after reconnection | Sender enters the paper note | Fine | T [1] art. 5, 13 |

The same clocks run against us when we are the recipient, own transfers included: a physical receipt and an internal receipt advice close an Int note in the official examples (Z [9] ex. 7, [11] ex. 13), while example 5 shows an internal return without one. `UNKNOWN` whether every Int note needs one (Ministry). The ERP needs a daily "due" list for both directions.

## 7. API contract

Base address in the instruction's examples is the demo host; production uses `api.eotpremnica.mfin.gov.rs`, port 443 (Z [7], [12]). Header `Api-key` on every call; the key belongs to one company, and a different sender in the XML gives `CannotSendDocumentOnBehalfOfOtherCompany`. Keys are created in the administrator module. Keep them in the secret store, never in configuration, logs or archives.

| # | Operation | Call | Result |
|---|---|---|---|
| O1 | Submit note, receipt advice or event | `POST /public/documents/requests`, multipart `RequestId`, `File` (UBL) | Taken for processing only |
| O2 | Result of a request | `GET /public/documents/requests/changes?date=&requestId=&page=` | `DocumentRequest.Pending`, `.Succeeded` (with document ID), `.Failed` (with `businessMessages`) |
| O3 | Registered companies | `GET /public/companies` | Tax ID, registration number, JBKJS, registration and deletion date |
| O4 | Changes as sender, per day | `GET /public/documents/suppliers/changes?date=&page=&requestId=` | Events such as `DespatchSupplier.ReceiptAdviceCreated`, `.TransportationStarted`, `.Transshipment` |
| O5 | One note as sender | `GET /public/documents/suppliers/despatch-advices/{id}`, and `/xml/download`, `/signature/download`, `/pdf/download` | State, original, signature, printable view |
| O6 | One receipt advice as sender | `GET /public/documents/suppliers/receipt-advices/{id}`, same downloads | As O5 |
| O7 | One event | `GET /public/documents/suppliers/application-response/{id}/xml/download` | XML |
| O8 | Recipient and carrier feeds | `UNKNOWN` paths | Announced in the contents, not readable |
| O9 | Webhook subscription | `POST /public/webhook-notifications/subscribe` | 409 `WebhookNotConfigured` if no URL is set (since 1.8.0, Z [6]). Payload, signature and repeats `UNKNOWN` |

Sources: Z [7], [12]. Pages start at 0 and are sorted newest first, so new events shift the pages while reading: deduplicate by event ID and repeat from page 0 until a pass brings nothing new (`PROPOSED`).

### Idempotency

- `requestId` is mandatory and must be unique. **What a second call with the same ID does is not documented in the part that was read.** ADR-0009 describes the SEF behaviour; do not carry it over.
- The usable guards are O2 by `requestId`, and the document number: a second document with the same number gives `DocumentNumberAlreadyExists`. **So a retry never changes the document number** (`PROPOSED`).
- The document number does not protect events. For these, look at O4 or O5 before repeating; `TransportationAlreadyStarted` after an unknown outcome means the first call worked.

### Quotas

No limit or `429` rule was found in the FAQ or the readable part: **not documented as far as read**. `PROPOSED`: one poller per company, exponential pause with jitter, webhook only as a wake-up signal.

### Result per operation

| Operation | Timeout or lost answer | Retry | Duplicate |
|---|---|---|---|
| O1 note, receipt advice | State `UNCERTAIN`; O2 for the request day and the next | Only if O2 shows nothing after the waiting time; same `requestId`, number and bytes | Already registered: take over the ID through O2, compare the content, never send again under a new number |
| O1 event | `UNCERTAIN`; O2, then O5 | As above, only if the state still allows it | Target state already reached counts as done, after a check |
| O2 to O7 | Nothing changed; repeat | Free, with pause | Harmless; dedupe by event ID |
| O9 | Unknown whether subscribed; polling continues | Once, then alarm | `UNKNOWN`; the receiver dedupes |

### Business errors and handling

| Group | Codes | Handling |
|---|---|---|
| Our data | `XmlInvalid`, `cvc-*`, empty street, city, plate, `EndpointID`, line numbers | Check before sending; back to the dispatcher |
| Dates | `IssueDateDoesNotMatchCurrentCalendarDate`, `ActualDespatchDateCannotBeEarlierThanIssueDate` | Rebuild with today's date, only if the goods have not moved |
| Partner | `ReceiverCompanyStatusNotActive`, `ReceiverCompanyNotFoundByVatIdentifier`, `...ByJbkjsIdentifier` | Section 9, F10 |
| State | `InvalidDespatchAdviceStatus`, `TransportationAlreadyStarted` | Refresh through O5, then decide |
| Reference | `ReferencedDocumentNotFound` | ID, issue date and issuer must match the referenced document exactly |
| Setup | `SenderNotActiveCarrier`, `CannotSendDocumentOnBehalfOfOtherCompany`, 409 `WebhookNotConfigured` | Alarm to the administrator |

Source: Z [12] (stored copy of 2026-10-24), [6]. HTTP codes other than 200 and 409 were not found.

## 8. Sending state machine (`PROPOSED`)

```
DRAFT -> CHECKED -> QUEUED -> SUBMITTED -> REGISTERED -> DEPARTED -> DELIVERED -> CLOSED
                      |           |            |             |            |
                      |           |            +-> CANCELLED <-+          +-> DISPUTED
                      |           +-> UNCERTAIN -> (query) -> REGISTERED | QUEUED | REJECTED
                      |           +-> REJECTED -> DRAFT
                      +-> PAPER -> PAPER_ENTERED -> DELIVERED
```

| Rule | Reason |
|---|---|
| Document, XML, `requestId` and number are stored in one transaction before any call; the call runs outside it | ADR-0009 |
| Printing the loading papers and "vehicle may leave" are allowed only in `REGISTERED` or `PAPER` | Law: note before movement |
| `REGISTERED` needs the document ID from O2, not a 200 from `POST` | Asynchronous processing |
| `QUEUED` stops at midnight, Serbian time; the note is rebuilt with a new date and a new `requestId`, after O2 has shown the old request did not succeed | Issue date must be today |
| `CLOSED` only when the sender has accepted the receipt advice | State Fulfilled |
| Stock follows our own loading and return documents, never a deemed state | Section 6 |

`DISPUTED` covers a partial, rejected, deemed rejected or expired note and always needs a person.

## 9. Failure matrix

Each row is also a mock scenario for `prototypes/mock-sef/` (TASK-0005-008); none has been run by this task.

| ID | Failure | What the rules allow | System reaction | Mock scenario |
|---|---|---|---|---|
| F1 | Truck ready, **eOtpremnica system** down | Paper note, 3 copies with one number, hologram on each; one stays, two go with the carrier, one of them to the recipient (T [1] art. 5, Z [3] art. 17 to 19) | `PAPER`: print, store the hologram number, allow departure, open a task "enter by the first working day after reconnection" | All calls 503; release; back up; entry with hologram number |
| F2 | Truck ready, **our internet** down | Same; the law names a failed internet connection too | As F1. Try a phone connection first | No route |
| F3 | Truck ready, **only our ERP or server** down | `HYPOTHESIS`: not a case for paper, because the state system is reachable. Use the web portal or the MAKS app | Later import by document number, do not send again. Trained people with roles at each site | ERP stopped; note exists remotely |
| F4 | Outage and no hologram stickers | No lawful alternative found | Truck waits. Warn when stock is low | Sticker stock 0 |
| F5 | Timeout after `POST` | none | `UNCERTAIN`; O2. Truck waits | Register, then drop the answer |
| F6 | F5 and then the system goes down | Not described; danger of a paper and an electronic note for one load | Paper with the **same number**; after reconnection query first. If the first is registered, stop and ask a person | F5 followed by 503 |
| F7 | Stays `Pending` | none | Alarm after a set time; truck waits; no second note | Pending forever |
| F8 | Duplicate send | `DocumentNumberAlreadyExists` | Take over the existing ID after comparing content | Same number twice |
| F9 | Power loss after commit, before or after the call | none | On start: `QUEUED` is sent, `SUBMITTED` is treated as `UNCERTAIN` | Kill at both points |
| F10 | Recipient not registered | The system refuses such notes; the FAQ says the sender is not responsible (stated for excise goods, Z [8] 3.4) | Check O3 when the order is accepted; archive the answer with its time; ordinary dispatch note; person decides | Company missing or deleted |
| F11 | Vehicle or driver changed before departure | Event 8 | Send, wait for the result, then release | Event after start: `InvalidDespatchAdviceStatus` |
| F12 | Breakdown on the road | Event 5; if the load is split over several vehicles, the original ends at the breakdown and new Ext notes cover the rest (Z [9] ex. 2, 3) | Guided action | Transshipment, then receipt |
| F13 | Wrong quantity or item found after departure | Cancelling is possible until physical receipt; a new note must precede movement, so a replacement in mid-trip is unclear | Prefer the difference in the receipt advice. Wrong recipient: stop the vehicle, call the office. Lawyer to confirm | Cancel after code 6 must fail |
| F14 | Partial receipt | Recipient reports received and rejected; rejected cannot exceed received. Sender has 30 days | `DISPUTED`; compare with the driver's signed copy and stock; accept or reject | 10 sent, 8 accepted |
| F15 | Refused at the door | Same vehicle back at once: only with a receipt advice listing the goods; otherwise an Int return note sent before he drives back | Ask the driver before he leaves; no receipt advice means a return note | Both paths |
| F16 | Never delivered | FAQ: no further action needed (Z [8] 5.5) | Cancel while still possible, so that nothing hangs; goods back to stock through our own document | Expiry after 30 days |
| F17 | Private buyer silent | No physical receipt: expires after 30 days. No receipt advice: deemed rejected | Reminder on day 2 and day 6; `DISPUTED`; stock and invoice stay | Deadlines with a moved clock |
| F18 | Wrong receipt accepted | Cannot be changed once matched | Second look before accepting differences | Change after matching fails |
| F19 | Webhook lost, doubled or out of order | none | Daily polling is the truth; dedupe | Drop, repeat, reorder |
| F20 | Key revoked or expired | none | Stop the queue, alarm, no endless retry; portal by hand | 401 (assumed code) |

**Outage kit per dispatching site (`PROPOSED`):** hologram stickers, printer that works without the ERP server, MAKS on a phone with mobile data, two trained people, a written page of instructions. The rulebook has the hologram use recorded in MAKS (Z [3] art. 17). How that is done offline was not read.

## 10. Link to the SEF invoice

- Linking is **optional**, also for public buyers (Z [8] 2.6).
- An invoice can be made from one or more notes once the actual start time has passed. It does not have to wait for the matched state (Z [8] 5.2).
- The law on dispatch notes does not change the VAT, excise or accounting rules (T [1] art. 6). A deemed rejection is therefore not by itself a reason for a credit note (`HYPOTHESIS`, accountant).
- Store the relation as many-to-many: note lines to invoice lines, with quantities. Which invoice field carries the reference belongs to the [SEF specification](../sef/) and was not checked here.

## 11. Reconciliation and archive (`PROPOSED`)

| Check, daily | Difference means |
|---|---|
| Released vehicles against `REGISTERED` or `PAPER` notes | Goods left without a note: highest alarm |
| Our notes against O4 and O5, today and the previous 45 days | Missed event or note made by hand in the portal |
| `UNCERTAIN` or `Pending` beyond the limit | Person decides |
| Paper notes without entry | Legal deadline running |
| Received and internal notes without physical receipt or receipt advice | Our own deadline running |
| Accepted quantities against stock issue and invoice lines | Claim, return or invoice correction |

Archive unchanged: sent XML, answers, final XML, signature and PDF. Retention: private sender's notes stay in the system for 10 years after the end of the year; the sender keeps signed printouts and paper notes equally long (T [1] art. 11).

## 12. Gaps and registration

### Data a furniture dispatch has, against what is required

The legacy side is in [regulatory-schema.md](../../database/regulatory-schema.md). This list names only the need.

| Need | Typical gap | Action |
|---|---|---|
| Movement kind that decides Ext, Int, none, return | One dispatch type for everything | Decision table from section 3 as data with validity dates |
| Partner street, city, registration number, tax ID, JBKJS, active flag | Free-text address, no registration number | Clean-up before 2027-10-01; refresh by O3 |
| Our sites as full addresses | Only a name | Site register |
| Delivery place other than the partner's seat | In a remark | Structured delivery address |
| Vehicles, carriers, drivers | In a remark or on paper | Registers; ID card number only for methods 4 and 5 |
| Planned arrival, real departure time | Date only | Times; departure recorded at the gate |
| Units on the closed list | Own abbreviations | Mapping; items without one cannot be dispatched |
| Sets and packages: a wardrobe is one item in several boxes | Quantity in sets, driver counts boxes | Line in H87 or KT, boxes as package count; one rule for partial receipt |
| Custom-made items without GTIN | Empty tag is an error | Leave the tag out |
| Fiscal receipt number on retail deliveries | Link missing | Keep on the delivery document as proof of exemption |
| Hologram stock and numbers per site | Does not exist | Small register |

### Registration steps for the owner (listed, not performed)

1. The legal representative needs an account on the eID portal and a qualified certificate or the ConsentID app (Z [13]).
2. Register the company in the system with entity type and registration number (Z [13]).
3. In the administrator module give rights separately for that module and for eOtpremnica. The FAQ advises at least two administrators (Z [13], [8] 1.0.1).
4. Give roles: advanced user, sales, purchasing, warehouse, transport, driver (Z [8] 1.0.6). Users confirm an e-mail invitation.
5. Switch on carrier status for own trucks (Z [8] 1.0.7).
6. Obtain hologram stickers from the state banknote and coin factory (T [1] art. 5); the official instruction exists [14] but was not read.
7. Create the API key only when the adapter exists; first on demo.

If the company delivers to public bodies, steps 1 to 6 are due now, independent of the new ERP.

## 13. Open questions and limits

| # | Question | Who answers |
|---|---|---|
| Q1 | Do we deliver wholesale to public bodies, and have notes been sent since 2026-01-01? | Owner, accountant |
| Q2 | Is the company already registered, with roles, carrier status and stickers? | Owner |
| Q3 | Retail sale with advance and later delivery, also to a company: exempt from warehouse to buyer? | Accountant, Ministry of Finance |
| Q4 | Buyer collects: who sends, and when are methods 3 and 4 used? | Ministry of Finance |
| Q5 | Transfer inside one complex without a public road; goods to subcontractors | Ministry of Finance |
| Q6 | Does every Int note need a physical receipt and a receipt advice? | Ministry of Finance |
| Q7 | Does a failure of only our own ERP permit the paper form? | Lawyer |
| Q8 | Replacement of a wrong note while the vehicle is on the road | Lawyer, Ministry |
| Q9 | Which date and which number does a paper note carry when entered later, given that the issue date must be today? | Ministry of Finance |
| Q10 | Same `requestId` twice; quotas; HTTP errors; webhook payload | Technical support of the system |
| Q11 | Does each courier count as a postal operator, and can it print the note ID on its label? | Courier, lawyer |
| Q12 | Does ACIS support any of this before 2027-10-01? | Art Computer |
| Q13 | Effect of a deemed rejection on invoice and VAT | Accountant |

**Not checked**

- Instruction 1.6.0 after page 49: recipient and carrier operations, webhook, XML validator (from p. 87), offline mode (p. 90), miscellaneous (p. 91). The fetch tool cuts the file at 120,000 characters. The field tables were read by topic, not row by row.
- Release notes 1.0.0 to 1.7.0, UBL examples, user manual, MATP and MAKS manuals and the hologram instruction were found but not read: the shared web-fetch budget ran out.
- Sl. glasnik RS 129/2026, item 45 ([15]) came up in a search for this rulebook, but could not be opened. It may be only the e-invoicing rulebook already listed in the baseline. Check it before relying on section 1.
- Nothing was sent to any system; no login, demo call or validation was made.

## 14. Sources

Read 2026-12-23 unless noted.

1. T: Law, consolidated, 94/2024, 109/2025, 80/2026: https://www.paragraf.rs/propisi/zakon-o-elektronskim-otpremnicama.html
2. Z: Law with 80/2026, PDF, linked from https://eotpremnica.efaktura.gov.rs/vest/6766/zakon-o-izmenama-i-dopunama-zakona-o-elektronskim-otpremnicama.php (the tool did not show arts. 1 to 5 of the amendment; those are from [4])
3. Z: Rulebook 21/2025 and 120/2025, PDF, linked from https://eotpremnica.efaktura.gov.rs/tekst/6247/pravilnik-o-izmenama-i-dopunama-peo.php
4. T: Amending law 80/2026: https://www.paragraf.rs/izmene_i_dopune/31082026-zakon-o-izmenama-i-dopunama-zakona-o-elektronskim-otpremnicama.html
5. Z: Version list: https://eotpremnica.efaktura.gov.rs/tekst/6088/seo-azuriranja-i-verzije.php
6. Z: Release 1.8.0, PDF, linked from https://eotpremnica.efaktura.gov.rs/vest/6862/eotpremnica-verzija-180-na-produkcionom-okruzenju-.php
7. Z: Technical instruction 1.6.0, PDF, linked from https://eotpremnica.efaktura.gov.rs/tekst/5370/tehnicko-uputstvo-api-dokumentacija.php (to p. 49)
8. Z: FAQ, cited by section and question: https://eotpremnica.efaktura.gov.rs/tekst/6563/najcesce-postavljena-pitanja.php
9. Z: Practical examples 1 to 12, second version, PDF, linked from https://eotpremnica.efaktura.gov.rs/tekst/5725/prakticni-primeri-postupanja.php
10. S: KPMG on 120/2025 (stored copy of 2026-12-21): https://kpmg.com/rs/sr/analize-i-istrazivanja/poreske-vesti/2026/02/izmene-i-dopune-pravilnika-o-elektronskim-otpremnicama.html
11. Z: Practical examples 13 and 14, supplement, PDF, same page as [9]
12. Z: API FAQ and error list (stored copy of 2026-10-24): https://eotpremnica.efaktura.gov.rs/tekst/6571/api-korisnici-najcesce-postavljana-pitanja.php
13. Z: Registration: https://eotpremnica.efaktura.gov.rs/vest/6377/registracija-i-dodeljivanje-ovlascenja-na-seo.php
14. Z, not read: Hologram instruction: https://eotpremnica.efaktura.gov.rs/tekst/6529/uputstvo-o-nacinu-pribavljanja-sigurnosnih-hologramskih-nalepnica.php
15. T, could not be opened: https://www.paragraf.rs/glasila/rs/Old/reg/rs_2026/r26129_045.htm
