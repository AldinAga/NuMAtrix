# eOtpremnica: duties, contract, states and failures

TASK-0005-005. Read 2026-12-23 in the original public documents (section 14). A technical reading, not legal advice.

**What a developer must not get wrong**

1. The note must be registered **before** the goods move. Its issue date must be today in Serbia, and a start time in the past is refused. Only a paper note entered later may carry past dates.
2. An own transfer between factory, warehouses and shops needs an internal note from 2027-10-01, and then the full cycle: start, physical receipt, receipt advice, acceptance.
3. `POST` returns no result, and no document says what a repeated `requestId` does. Ask O2 for **every** `requestId` ever used for the note. One success wins over any later failure.
4. Silence of a private buyer creates an automatic receipt advice with **zero accepted**. Accepting it closes the note for good at zero. Never accept it automatically and never move stock on it.
5. In an outage the paper note needs a hologram set **and** a recording of the hologram through MAKS or the separate offline service before departure. That recording needs some internet, so plan a phone on mobile data.

**Marks.** Facts with a source letter below are `VERIFIED` in that document. Everything else carries its own label.
L = Act, R = Rulebook (article.paragraph), T = technical instruction 1.6.0 (page), AF = API FAQ (q = question, e = error), F = FAQ (section.question), E = practical example, RN = release note, M = portal manual, MK = MAKS manual, H = hologram instruction, X = guide to the XML examples, SEF = SEF documents, FA = Fiscalization Act.

## 1. Versions

| Item | State |
|---|---|
| Act | Sl. glasnik RS 94/2024, 109/2025, 80/2026 (in force 2026-09-08) |
| Rulebook | 21/2025, 120/2025. No later change on the official portal or in two publishers' consolidated texts (Paragraf, NeoBilten). Issue 129/2026 contains the **e-invoicing** rulebook (its official file), not this one |
| By-law on "small quantity" for representation goods | Due within 30 days of 2026-09-08 (80/2026 art. 7). Not found: `UNKNOWN` |
| System | 1.8.0: demo 2026-11-09, production 2026-11-17 |
| Technical instruction | 1.6.0 (file of 2026-07-02, 97 pages); all examples use `CustomizationID` ending `2025.12` |

## 2. Who, and from when

"Private" means a **VAT payer** outside the public sector. A company or entrepreneur that is not a VAT payer counts only for excise goods or as a voluntary user (L 2.1 pt. 4, 5). Partner data therefore need the VAT status.

| Direction | Duty | From | Source |
|---|---|---|---|
| Private to public | Private sends, public receives | **2026-01-01** | L 16.2, 16.5 |
| Public to private | Public sends | 2026-01-01 | L 16.6 |
| Public to private | Private receives | **Conflict:** the Act says 2027-10-01. The FAQ says a private recipient "must act" on a note it gets, but need not register before 2027-10-01 | L 16.7; F 2.1 |
| Public to public | Both | 2026-01-01 | L 16.2 |
| Excise goods, private | Sends and receives | 2026-01-01 | L 16.3, 16.4 |
| Private to private | Sends and receives; allowed earlier | **2027-10-01** | L 16.7, 16.8; F 2.2 |
| Private to itself (internal) | Same | **2027-10-01** | L 16.8; F 5.7 |
| Carrier | Presents the note at a control | With the direction concerned | L 16 |
| Paper note rules | | 2026-04-01 | 109/2025 art. 6, 7 |

- **Active today:** wholesale to schools, municipalities and other public bodies. Whether the company has such buyers is `UNKNOWN` (Q1).
- **Tolerance.** Errors *in the data* of sent notes and receipt advices were ignored in supervision from 2026-01-01 to 2026-06-30, and are ignored again from 2026-09-08 to 2027-01-01 inclusive (109/2025 art. 5; 80/2026 art. 6). A note that was never sent is not covered, and the time between is not mentioned.
- **Fines** for a company: RSD 200,000 to 2,000,000, responsible person 50,000 to 150,000, for: not sending; not presenting; paper data entered late; signed or external view not attached; physical receipt late (L 13). Blocking inspection or showing a false note: RSD 300,000 and 50,000 (L 14). No fine for a missing receipt advice was found.

## 3. Which movements count

The duty follows each movement of goods over which the entity has the right of disposal (L 3.1). Ext = to another party. Int = sender and recipient are the same. For a private company all "Yes" rows apply from 2027-10-01, except to public buyers.

| Movement | Note? | Source or label |
|---|---|---|
| Wholesale, own truck or hired carrier | Ext, we send (method 1 or 2) | E 4, E 1 |
| **Delivery to a consumer**, also advance first and delivery weeks later, also direct from the warehouse | **No.** Two grounds: retail sale, and a recipient who is neither public nor private entity | L 3.2 pt. 2, 6; R 11a.2 pt. 1 |
| Return of goods from a consumer | No; the same ground covers a *supplier* who is neither | L 3.2 pt. 6 |
| Consumer not at home, goods go back | `UNKNOWN`; the same-vehicle exemption requires a receipt advice, which a consumer cannot send | Q3 |
| Sale to a public body or company in a shop | No | L 3.2 pt. 2; F 2.5 |
| Retailer delivers to a company's address, fiscal receipt with its tax ID | No (FAQ case: online order of coffee) | F 3.5 |
| **Company pays an advance in a shop, delivery later from the warehouse** | `UNKNOWN`. A sale *outside* a retail outlet to a legal entity is not retail, also for advances. Whether delivery from the warehouse keeps the shop sale "retail" is not answered | FA art. 3; Q3 |
| **Own transfer between warehouse, factory, shop** | Int. The exemption covers one *public* entity only | F 2.3; E 12 |
| Shop or warehouse stock moved closer for a later consumer delivery | Int until the delivery itself starts | `HYPOTHESIS`, Q3 |
| **Move inside one factory complex** with change of address and use of a public road | Int, "regardless" of the complex | F 5.7 |
| Same without a public road | `UNKNOWN`; the Act says only "from one place to another" | L 2.1 pt. 2; Q5 |
| Goods to a subcontractor and back | Int, because any dispatch that is not a VAT supply is Int. That this fits our case is `HYPOTHESIS` | R 11a.1 pt. 1 |
| Business samples, small gifts, advertising material | Int | R 11a.1 pt. 2, 3 |
| Import, from the border or customs | Int; loading place is where we gained the right of disposal | F 4.1, 4.2; R 12.7 |
| **Buyer collects** | **Conflict**, see below | F 3.6; R 13.1 pt. 3 |
| Return, recipient brings it | Ext with return mark, recipient sends | E 6 |
| Return, original sender fetches it | Int with return mark, original sender sends | E 7 |
| Part refused, same vehicle returns at once | None, **if** the receipt advice listing the goods was sent; otherwise Int return before driving back | L 3.2 pt. 5a; E 4, 5 |
| Exact quantity per stop unknown | Ext per recipient with an estimate; the recipient sends the receipt advice at once with the exact quantity | R 12.4, 12.5; E 8 |
| Supplier delivers direct to our customer | Goods ours before dispatch: our Ext plus the supplier's linked Int. Ours on arrival: two Ext notes, the second with equal loading and delivery address, sent before physical receipt | E 13, E 14 |
| Fitter's tools, fuel in the tank | No | R 11a.2 pt. 3 |

**Buyer collects.** For a wholesale sale the FAQ says the buyer sends an Int note and the seller none, because the seller moves nothing. The rulebook and the official XML example (X, case 1) have a seller's note with method 3, recipient's transport. Make it a setting per case, not code (Q4).

**Mixed trucks.** One truck may carry consumer deliveries (none), a public buyer's goods (Ext) and a shop transfer (Int). Decide per movement and recipient, never per truck.

## 4. Carrier and driver

| Method | Meaning | Required (R 13; T 7, 13-15) |
|---|---|---|
| 1 | Own transport | Carrier group (ourselves), plate |
| 2 | Carrier | Carrier name, registration number, tax ID, address, plate |
| 3 | Recipient's transport | Same group for the recipient |
| 4, 5 | Personal pickup, personal delivery, **without a vehicle** | Name and ID card number |

Collect ID card numbers only for methods 4 and 5, restrict access and keep them out of logs.

- Own transport needs "carrier status" in the settings, and drivers need the Carrier role for the MATP app (F 1.0.7, 1.1.4). Without it a start by API fails with `SenderNotActiveCarrier` (AF e13). MATP lists a note only if the driver's eID e-mail is in it (T 15).
- The start of the trip must be recorded: an example calls it the sender's duty when the driver did not do it (E 4).

| Situation | Driver shows | We do before the truck leaves | Source |
|---|---|---|---|
| Carrier uses the system | Note in MATP | Send the note | L 7.2; R 25 |
| Carrier does not use it | Signed printed view | Attach the scan of the signed view (event 7) | L 4.8, 7.3; T 36 |
| Carrier does not meet the conditions to use it | QR code or signed view | With the QR code: attach the external view | L 4.10, 7.4 |
| Postal operator | Address label with the note's unique ID | Send the note first, then print the label | L 4.11 |
| Outage | Paper note with hologram | Section 9 | L 5 |

The scan is optional in the format (T 37, AF q3). That does not lift the duty in the second row. Whether a courier is a postal operator depends on its licence (Q9).

## 5. Data

The law's list is in L 6.1, the minimum for processing in R 12.1. The instruction shows the original UBL cardinality struck through, and the stricter one applies.

| Element | UBL field | Rule (T 6-18) |
|---|---|---|
| Number | `cbc:ID` | Unique per tax ID, max 500 characters. Whether a cancelled number is free again is not stated: never reuse |
| Type | `DespatchAdviceTypeCode` | `Int`, `Ext` |
| Issue date | `cbc:IssueDate` | Today, Serbian time zone (AF e11) |
| Actual start | `ActualDespatchDate`, `Time` | Required; error `SHIPMENT-25` if in the past (T 88) |
| Planned end | `EstimatedDeliveryPeriod/EndDate`, `EndTime` | Required; after the start |
| Planned start | `EstimatedDespatchDate`, `Time` | Required by the system for tobacco only, but listed in L 6.1 pt. 6: always send |
| Time offset | all times | **A missing offset is read as 00:00.** Always send `+01:00` or `+02:00` |
| Loading and delivery address | `DespatchAddress`, `DeliveryAddress` | If omitted, the registered seat is used. For our sites always send them; street and city required; optional site code |
| Parties | supplier, customer, carrier | Name, registration number, tax ID with `RS`, `EndpointID` (scheme 9948), seat address; public body `JBKJS:` and five digits |
| Stages | `ShipmentStage` | One carrier and plate each; loading and unloading place required if more than one stage |
| Lines | `DespatchLine/ID` | 1, 2, 3 without gaps; name, **own item code**, quantity and unit all required |
| Unit | `@unitCode` | Closed list of 24, among them H87 piece, XKI set, KT kit, PR pair, KGM, MTR, MTK, MTQ |
| GTIN | `StandardItemIdentification/ID` | Optional, digits, max 14; never an empty tag |
| Weight, volume, packages | `Gross...Measure`, `TotalTransportHandlingUnitQuantity` | Optional; a wrong unit is silently ignored |
| Return, hologram | `sbt:GoodsReturn`, `sbt:OfflineZinNumber` | 1; two letters and nine digits. The extension has a fixed element order (T 37) |

"Basis of the movement" (L 6.1 pt. 5) has **no field** in the format. Put it in the note text (`PROPOSED`).

A receipt advice carries per line: received (counted, may exceed the note), rejected (returned by the same transport), and accepted as the difference (T 28-29).

## 6. Documents, states and actors

Three UBL 2.1 messages: DespatchAdvice, ReceiptAdvice, ApplicationResponse (event, not signed). Each has its own unique number.

| Code | Event | Actor | Allowed when | Source |
|---|---|---|---|---|
| 1 | Cancel, reason required | Sender; system | Until physical receipt, also after the start | L 7.8; M 3.2.3; E 8 |
| 2 | Seizure | Authority | | X |
| 3, 4 | Accept, reject a receipt advice | Note sender; system rejects after 30 days | Receipt advice in Received; irreversible | M 3.2.20 |
| 5 | Unplanned transshipment: replaces, adds or deletes stages | Sender | Until physical receipt; not for methods 4, 5 | R 16.5; M 3.2.11 |
| 6 | Physical receipt | Recipient | Once; irreversible | M 3.2.12 |
| 7 | Start of trip | Carrier, otherwise sender | Once per note | X; AF e30 |
| 8 | Vehicle and driver change, same carrier | Sender | Before the start | RN 1.0.0; T 35 |

**Note:** Sent (recipient sees Received), Delivered, Fulfilled, Cancelled, Seized (T 38). Draft, sending and invalid are legally **not sent** (R 20). "In transport" is an event, not a state (F 1.1.7).

**Receipt advice:** the note sender sees Received, the recipient Sent; then Accepted, Rejected or Cancelled. A new one replaces the old until acceptance. Acceptance makes the note Fulfilled, after which nothing can be changed (R 22, 23; F 5.4). If it stays rejected, the note keeps its last state (R 23.5).

### Deadlines and automatic steps

| Clock | If missed | Source |
|---|---|---|
| Before the goods move: sender sends | No later issue; fine | L 7.1; F 5.6 |
| Day of takeover, at most 3 working days from the start of unloading: recipient confirms physical receipt | Fine | L 7.5, 13 |
| 30 days from the actual start without physical receipt | System **cancels** on day 31: state Cancelled, `IsAutogenerated` true | L 7.6; RN 1.4.0 |
| 8 calendar days from physical receipt: recipient sends the receipt advice | System creates one, once per note. **Public: everything accepted. Private: everything returned, accepted = 0.** It still waits for the note sender's answer | L 8; M 3.2.18 |
| 30 days: note sender answers the receipt advice | The *receipt advice* is deemed rejected | L 8.4; M 3.2.20 |
| First working day after reconnection: paper note entered, late receipt advice sent | Fine for the sender | L 5.5, 5.6, 13 |

- Start of the last 30 days differs: arrival of the receipt advice (Act), sending (R 22.9), its `IssueDate` (manual). Use the earliest.
- After a rejection the recipient has to send a new receipt advice (M 3.2.20).
- **Own transfers run the same clocks against us.** The official examples finish Int notes with physical receipt and an Int receipt advice (E 5, 7, 12) and with its acceptance (E 13). That makes five submissions per transfer.
- Nothing has to be done on a note for goods that never came (F 5.5).

## 7. API contract

Production host `api.eotpremnica.mfin.gov.rs`, demo `api.demoeotpremnica.mfin.gov.rs`, HTTPS 443. Header `Api-key`; one key per company, and another sender in the XML gives `CannotSendDocumentOnBehalfOfOtherCompany`. Renewing the key in the administrator module invalidates the old one at once. Keep it in the secret store, never in logs or archives. UTF-8.

| # | Operation | Call | Result |
|---|---|---|---|
| O1 | Submit note, receipt advice or event | `POST /public/documents/requests`, multipart `RequestId`, `File` | Taken for processing; no response body described (T 41) |
| O2 | Result of a request | `GET /public/documents/requests/changes?date=&requestId=&page=` | `DocumentRequest.Pending`, `.Succeeded`, `.Failed` with `businessMessages` (T 42-44) |
| O3 | Partner registered? | `GET /public/companies/status?VatIdentifier=&Jbkjs=`; full list `GET /public/companies` | `eOtpremnicaRegisteredCompany` true or false (T 94-96) |
| O4 | Changes per day and role | `GET /public/documents/{suppliers, customers, carriers}/changes?date=&page=&requestId=` | Events with IDs, own `requestId`, `isAutogenerated` |
| O5 | One note | `GET .../{role}/despatch-advices/{id}`, `/xml/download`, `/pdf/download`, `/qr/download` (PNG); `/signature/download` not for carriers | State, cancel reason, start, receipt time |
| O6 | One receipt advice | `GET .../{suppliers, customers}/receipt-advices/{id}` and downloads | State |
| O7 | One event | `GET .../{role}/application-response/{id}/xml/download` | XML, for the start also the signed scan |
| O8 | Check without registering | `POST /public/xml-validator/validate-document`; all codes: `GET /public/xml-validator/validation-messages?documentType=` | `isValid`, messages with `Error` or `Warning`; a warning does not block (T 87-89) |
| O9 | Webhook subscription | `POST /public/webhook-notifications/subscribe` | Key and validity; 409 `WebhookNotConfigured` without a URL (RN 1.8.0) |
| O10 | Record a hologram | `POST https://offline.eotpremnica.mfin.gov.rs/public/offline`, one PDF up to 10 MB, hologram QR on page 1 | 200 (T 90-91) |

Documents contradict themselves here; the adapter must accept both forms, and the demo must settle them:

| Point | Variants |
|---|---|
| Document ID in O2 | AF q4 says `documentId` is returned; T 43 shows only `"status": "Success"`. If missing, take it from O4 with the same `requestId` |
| State after receipt | `Delivered` (T 38) or `DeliveryConfirmed` (T 50, 57) |
| Path of O7 | `application-response` or, in the curl lines, `application-responses` |
| Path of O5 QR for carriers | `carriers` or `carrier` (T 96) |
| Field names | Pull camelCase, push PascalCase; `bugetCompanyNumber` is their spelling |
| Time stamps | Samples such as `...Z+01:00` are not valid ISO 8601 (T 80, 86) |
| Carrier feed | Lists `DespatchAdviceFulfilled` (T 74), but says nothing arrives after physical receipt (T 86) |

### Paging and days

- A page holds **1000** changes, first page 0, newest first, with `totalCount` (T 41, 85). New events shift the pages: deduplicate by event ID and read again from page 0 until a pass brings nothing new (`PROPOSED`).
- **Which day `date` means is not stated.** `date` in an event is "local time" (T 49), but samples in August carry `+01:00` instead of `+02:00`, and some show the same clock time as the UTC field beside it (T 74, 78). Webhook days are UTC (T 86).
- Rule: for a request sent on Serbian day D, query **D-1, D and D+1** (once begun). If days are counted in UTC, a request sent shortly after midnight is found only under D-1. Poll the feeds with the same overlap.

### Idempotency

- `requestId` is "mandatory and unique" (T 41). What a second call with the same ID does is `UNKNOWN`: instruction, API FAQ, all release notes from 1.0.0 to 1.8.0 and the manuals were searched. Do not carry over the SEF behaviour.
- The usable guard is the document number: a second one gives `DocumentNumberAlreadyExists` (AF e2). **A retry never changes the number.**
- **Success wins.** If a first request is processed late and its repeat fails as a duplicate of ourselves, the note has one `Succeeded` and one later `Failed`. Keep all `requestId`s of a note, query all of them, and call it refused only if none succeeded and none is pending.
- `DocumentNumberAlreadyExists` with no own success: find the note in O4, compare the XML, then take it over or alarm.
- For events look at O4 or O5 before repeating. `TransportationAlreadyStarted` after an unknown outcome means the first call may have worked: check, then count as done. Whether event numbers are guarded as well is `UNKNOWN`.

### Webhook

One subscription covers **only the next day** (sample validity 00:00:00Z to 23:59:59Z), so it must be renewed every day (T 85-86). The URL is set in the administrator module (RN 1.6.0). The body is a list of `{SubscriptionKey, Change}`, and header `X-eOtp-Type` names the types (T 79). No signature, expected answer, repeat or order is described. Compare the key, treat the call as a wake-up signal only, and read the truth through O4.

### Quotas

No limit, `429` or HTTP error other than 409 is documented (same documents searched): `UNKNOWN`. `PROPOSED`: one poller per company, growing pause with jitter, O3 `status` instead of the full list.

### Result per operation

| Operation | Timeout or lost answer | Retry | Duplicate |
|---|---|---|---|
| O1 note, receipt advice | `UNCERTAIN`; O2 for all IDs and three days | Only if O2 shows nothing after the waiting time; same ID, number and bytes | Success wins; take over the ID |
| O1 event | `UNCERTAIN`; O2, then O5 | Same, only if the state still allows it | Target state reached counts as done, after a check |
| O2 to O8 | Nothing changed | Free, with pause | Harmless; dedupe by event ID |
| O9 | Unknown; polling continues | Once, then alarm | `UNKNOWN`; receiver dedupes |
| O10 | Unknown whether the hologram is recorded; check in MAKS or portal | Once with the same PDF | "Already used" after an unknown outcome is probably our own first call: person confirms |

### Business errors

| Group | Codes | Handling |
|---|---|---|
| Our data | `XmlInvalid` with `xmlValidationCode` and `path` | O8 before sending; back to the dispatcher |
| Dates | `IssueDateDoesNotMatchCurrentCalendarDate`, `ActualDespatchDateCannotBeEarlierThanIssueDate`, `SHIPMENT-25` | Rebuild with new times, only if the goods have not moved |
| Partner | `ReceiverCompanyStatusNotActive`, `ReceiverCompanyNotFoundByVatIdentifier`, `...ByJbkjsIdentifier` | F10 |
| State | `InvalidDespatchAdviceStatus`, `TransportationAlreadyStarted` | Refresh by O5, then decide |
| Reference | `ReferencedDocumentNotFound` | Number, issue date and issuer must match exactly. Events 1, 5 to 8 refer to the note, 3 and 4 to the receipt advice |
| Setup | `SenderNotActiveCarrier`, `CannotSendDocumentOnBehalfOfOtherCompany`, `WebhookNotConfigured` | Alarm |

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
| "Vehicle may leave" only in `REGISTERED`, or in `PAPER` with the hologram recorded | L 7.1; R 17 |
| `REGISTERED` needs a success in O2, not a 200 from `POST` | Asynchronous |
| A queued note is rebuilt when its start time has passed or at Serbian midnight: new times, new `requestId`, **same number**, after O2 for all earlier IDs | Date rules; the number still allows one note at most |
| `CLOSED` only after acceptance of a receipt advice that a person or a quantity match approved | Irreversible |
| `isAutogenerated` always leads to `DISPUTED` | Section 6 |
| Stock follows our own loading and return documents, never a deemed state | Section 6 |

`DISPUTED` covers partial, rejected, automatic and automatically cancelled cases and always needs a person.

## 9. Failure matrix

Each row is also a mock scenario for `prototypes/mock-sef/`; this task ran none.

| ID | Failure | What the rules allow | System reaction | Mock scenario |
|---|---|---|---|---|
| F1 | Truck ready, **eOtpremnica** down | Paper, 3 copies, one hologram number on all; 1 stays, 2 go with the carrier, 1 of them to the recipient. Hologram recorded before departure (L 5; R 17) | `PAPER`: print, record by O10 or MAKS photo, allow departure, open "enter by the first working day after reconnection" | 503 on the main host, offline host up; entry later |
| F2 | Truck ready, **our internet** down | Same; the Act names a broken connection too | Phone data first: portal or MAKS may still work, then no paper is needed | No route |
| F2a | No connection at all, or offline host down | Recording before departure is required but impossible: not answered (Q7) | Truck waits; manager decides on written legal advice | Both hosts down |
| F3 | Truck ready, **only our ERP** down | `HYPOTHESIS`: no case for paper, the state system is reachable | Portal or MAKS by hand; import later by number, do not send again | Note exists remotely |
| F4 | No holograms left | No alternative found | Truck waits; warn early | Stock 0 |
| F5 | Timeout after `POST` | | `UNCERTAIN`; O2; truck waits | Register, drop the answer |
| F6 | F5, then the system goes down | Danger of a paper and an electronic note for one load | Paper with the **same number**; after reconnection query first. If the first succeeded, a person decides | F5 then 503 |
| F7 | Stays `Pending` | | Alarm; truck waits; no second note | Pending forever |
| F8 | Our own duplicate: early request succeeds late, repeat fails | `DocumentNumberAlreadyExists` | Success wins; one note | Succeeded plus later Failed, both orders of reading |
| F9 | Power loss around the call | | On start `QUEUED` is sent, `SUBMITTED` becomes `UNCERTAIN` | Kill at both points |
| F9a | Request sent between 00:00 and 02:00 | Day may be UTC | D-1, D, D+1 | Day counted in UTC |
| F10 | Recipient not registered | Sending is technically impossible; the sender "cannot bear the consequences" (F 3.4, said for excise goods) | O3 at order entry and before loading; archive answer and time; ordinary dispatch note; person decides | False from O3; deleted company |
| F11 | Other vehicle or driver before departure | Event 8. Another **carrier**: event 5 or cancel and resend | Wait for the result, then release | Event 8 after start: `InvalidDespatchAdviceStatus` |
| F12 | Breakdown | One replacement: event 5. Load split over several vehicles: original ends at the breakdown, one new Ext per vehicle from there (E 2, 3) | Guided action | Transshipment, then receipt |
| F13 | Error found after departure | **Quantity:** the receipt advice states the counted quantity, also a larger one (E 4). **Route, carrier, plate:** event 5. **Recipient or item:** cancelling works until physical receipt, but a replacement would have to precede movement: not answered (Q8) | Stop the vehicle, call the office. `PROPOSED`: cancel and send a new note from the place where it stands | Cancel after code 6 must fail |
| F14 | Partial receipt | Rejected may not exceed received | `DISPUTED`; compare with the driver's signed copy; answer within 30 days | 10 sent, 8 accepted |
| F15 | Refused at the door | Section 3 | Ask before the driver leaves; no receipt advice means an Int return note first | Both paths |
| F16 | Never delivered | Recipient need not act (F 5.5); auto-cancel on day 31 | Cancel ourselves; stock back by our own document | Day 31, state Cancelled |
| F17 | Private buyer silent after receipt | Automatic receipt advice, accepted = 0, waiting for us | Reminder on day 2 and 6; then `DISPUTED`: reject it and ask for a correct one | Clock moved; auto-accept must be impossible |
| F18 | Wrong receipt advice accepted | Final (F 5.4) | Second look before accepting differences | Change after matching fails |
| F19 | Webhook lost, doubled, reordered, not renewed | | Polling is the truth | Drop, repeat, reorder, skip a day |
| F20 | Key renewed or revoked | Old key invalid at once | Stop the queue, alarm, portal by hand | 401 (assumed code) |

**Entering a paper note later:** same data and number as on paper, the hologram number, the offline mark, a scan attached. Past dates are then allowed. The number must be assigned to the company and unused (R 18, 19; M 3.2.25). Whether recording by O10 already makes it "used" for this entry is `UNKNOWN` (Q6).

**Outage kit per site (`PROPOSED`):** hologram sets, a printer and a note template that work without the ERP server, MAKS on a phone with mobile data, two people with the role and ConsentID (MAKS accepts no password login, F 1.1.2), a one-page instruction.

## 10. Link to the SEF invoice

- **Optional**, also for public buyers (F 2.6).
- Fields: note number in `cac:DespatchDocumentReference/cbc:ID` (BT-16), receipt advice number in `cac:ReceiptDocumentReference/cbc:ID` (BT-15), both 0..n, on invoice and credit note (SEF instruction p. 8).
- A note can be linked once its actual start time has passed; no need to wait for the receipt (F 5.2). A receipt advice can be linked only when Accepted (RN 1.0.0).
- Since SEF 4.0.0 one note or receipt advice may be linked to several invoices and credit notes, but not to **advance invoices** or debit notes (SEF 4.0.0, 2.3 and 2.4). The eOtpremnica manual still says one invoice only. Store the relation many-to-many, by line and quantity.
- A linked note can be cancelled since 1.7.0 and the link stays (RN 1.7.0; the manual still says the link must be removed first). So a cancelled note can hang on a valid invoice: check it daily. Cancelling the invoice frees the note.
- The Act does not change VAT, excise or accounting rules (L 6.5). That an automatic rejection alone is no reason for a credit note is `HYPOTHESIS` (Q10).

## 11. Reconciliation and archive (`PROPOSED`)

| Check, daily | Difference means |
|---|---|
| Released vehicles against `REGISTERED` or `PAPER` notes | Goods left without a note: highest alarm |
| O4 for all roles with overlap, and O5 for every open note | Missed event, or a note made by hand in the portal |
| `UNCERTAIN` or `Pending` beyond the limit; paper notes without entry | Person decides; legal deadline running |
| Received and internal notes without physical receipt, receipt advice or answer | Our own deadline running |
| Automatic documents; cancelled notes linked to invoices | Person decides |
| Accepted quantities against stock issue and invoice lines | Claim, return or invoice correction |

Archive unchanged: sent XML, answers, final XML with envelope, signature, PDF. In the system, notes and receipt advices are kept permanently if a public body is involved, otherwise 10 years after the end of the year. The sender keeps signed prints and paper notes 10 years too (L 11).

## 12. Gaps and registration

The legacy side is in [regulatory-schema.md](../../database/regulatory-schema.md). This list names only the need.

| Need | Action |
|---|---|
| Movement kind that decides Ext, Int, none, return | Table of section 3 as data with validity dates |
| Partner: street, city, registration number, tax ID, JBKJS, **VAT status**, active flag | Clean-up before 2027-10-01; refresh by O3 |
| Our sites with full address and code; delivery place other than the seat | Registers, never free text |
| Vehicles, carriers, drivers with eID e-mail | Registers |
| Planned arrival and real start with time | Recorded at the gate |
| Units on the closed list; item code on every line | Mapping; items without one cannot be dispatched |
| Sets and packages: one wardrobe, several boxes | Line in H87, XKI or KT, boxes as package count; one rule for partial receipt |
| Fiscal receipt number on retail deliveries | Keep as proof of exemption |
| Hologram numbers per site | Small register |

**Registration (listed, not performed)**

1. The legal representative needs an eID account with a qualified certificate or ConsentID, then registers the company by type and registration number (F 1.0.1).
2. Rights are given separately for the administrator module and eOtpremnica; at least two administrators are advised. Invitations are confirmed by e-mail (F 1.0.1, 1.0.4).
3. Roles: advanced user, sales, purchasing, warehouse, transport clerk, carrier (driver) (F 1.0.6). Documents cannot be filtered by site: everyone with the role sees the whole company (F 1.0.10).
4. Switch on carrier status for own trucks.
5. Holograms: sets of three, packs of 100 or 1,000 sets, RSD 140 per set without VAT. E-mail request, pro-forma payment, pick-up in Belgrade with a written authorisation (H).
6. API key only when the adapter exists; first on demo.

If the company supplies public bodies, steps 1 to 5 are due now, independent of the new ERP.

## 13. Open questions and limits

| # | Question | Who answers |
|---|---|---|
| Q1 | Do we supply public bodies, and have notes been sent since 2026-01-01? | Owner, accountant |
| Q2 | Is the company registered, with roles, carrier status and holograms? | Owner |
| Q3 | Company buyer with an advance in the shop and later delivery from the warehouse; stock moved for a consumer order; undelivered consumer goods going back | Accountant, Ministry of Finance |
| Q4 | Buyer collects: FAQ 3.6 or a seller's note with method 3? | Ministry of Finance |
| Q5 | Move inside one complex without a public road; goods to subcontractors | Ministry of Finance |
| Q6 | Same `requestId` twice; day and time zone of `date`; quotas; HTTP errors; webhook answer and repeats; number of a cancelled note; hologram "used" by O10 and then by entry | Technical support of the system |
| Q7 | Paper note when nothing can be recorded before departure; failure of only our own ERP | Lawyer, Ministry |
| Q8 | Replacement of a wrong note while the vehicle is on the road | Lawyer, Ministry |
| Q9 | Is each courier a postal operator, and can it print the note ID? | Courier, lawyer |
| Q10 | Effect of an automatic rejection on invoice and VAT | Accountant |
| Q11 | Must we act before 2027-10-01 on a note from a public body? | Lawyer |
| Q12 | Does ACIS support any of this before 2027-10-01? | Art Computer |

**Not checked**

- Real behaviour: nothing was sent to any system, demo included. Rows marked as contradictions need a demo test.
- Examples 9 to 11 (transport operators) were not worked through; screenshots, videos and webinars were not reviewed.
- The UBL examples were compared for structure of events, times and `CustomizationID`, not validated.
- Paragraf's page for item 45 of issue 129/2026 does not open, so its subject is unknown. The consolidated rulebook shows no change from it.

## 14. Sources

Official (Ministry of Finance), read 2026-12-23. Files are under `https://eotpremnica.efaktura.gov.rs/extfile/sr/<number>/`.

| Mark | Document | Number |
|---|---|---|
| L | Act, consolidated to 80/2026, with transitional articles of 109/2025 and 80/2026 | 6760 |
| R | Rulebook, consolidated to 120/2025 | 6256 |
| T | Technical instruction, API documentation 1.6.0 | 5377 |
| AF | API FAQ and error list | 6578 |
| F | General FAQ | 6583 |
| E | Practical examples 1 to 12; supplement 13 and 14 | 5734; 5767 |
| RN | Release notes 1.0.0, 1.1.0, 1.1.1, 1.2.0, 1.3.0, 1.4.0, 1.5.0, 1.6.0, 1.6.1, 1.6.3, 1.7.0, 1.8.0 | 6058, 6109, 6154, 6374, 6441, 6499, 6598, 6676, 6706, 6796, 6829, 6874 |
| M, MK | Portal manual 1.7.0; MAKS manual 1.6.1 (also read in part: MATP manual 5821, administrator module 6127, access 6229) | 6061; 5836 |
| H | Hologram instruction | 6540 |
| X | Guide to the XML examples; examples 5452 to 5460, 5580 to 5610, 6070 | 5409 |

Other:

1. Version list: https://eotpremnica.efaktura.gov.rs/tekst/6088/seo-azuriranja-i-verzije.php
2. SEF internal technical instruction, 2026-10-01: `https://www.efaktura.gov.rs/extfile/sr/8679/`; SEF 4.0.0 release note, 2026-07-31: `.../10702/`; e-invoicing rulebook to 129/2026: `.../11728/`
3. Publisher texts, not official: Fiscalization Act and Rulebook on dispatch notes, https://www.paragraf.rs/propisi/pravilnik-o-elektronskim-otpremnicama.html; https://www.neobilten.com/pravilnik-o-elektronskim-otpremnicama-2/
4. Could not be opened: https://www.paragraf.rs/glasila/rs/Old/reg/rs_2026/r26129_045.htm
