# eOtpremnica: duties, contract, states and failures

TASK-0005-005. Read 2026-12-23 in the original public documents (section 14). A technical reading, not legal advice.

**What a developer must not get wrong**

1. The note must be registered **before** the goods move. Its issue date must be today in Serbia, and a start time in the past is refused. Only a paper note entered later may carry past dates. If the carrier does not use the system, or cannot confirm the takeover in it for a technical reason, the signed or external view must be attached before departure too.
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

- **Active today, both `UNKNOWN` for this company (Q1):**
  - wholesale to schools, municipalities and other public bodies;
  - **excise goods**: tobacco, nicotine products, coffee, alcohol, petroleum products (R 15.1). A private company that receives them "on any ground" must receive the note since 2026-01-01 (L 16.4), and one that takes part in their movement must be registered (F 2.1). Example: heating oil or coffee bought wholesale. If the buyer collects them itself, the buyer sends an Int note (F 3.6). Not covered: a retail purchase, also delivered to the company, and fuel filled into the tank (F 3.5, 3.2).
- **Tolerance.** Errors *in the data* of sent notes and receipt advices were ignored in supervision from 2026-01-01 to 2026-06-30, and are ignored again from 2026-09-08 to 2027-01-01 inclusive (109/2025 art. 5; 80/2026 art. 6). A note that was never sent is not covered, and the time between is not mentioned.
- **Fines** for a company: RSD 200,000 to 2,000,000, responsible person 50,000 to 150,000, for: not sending; not presenting; paper data entered late; signed or external view not attached; physical receipt late (L 13). Blocking inspection or showing a false note: RSD 300,000 and 50,000 (L 14). No fine for a missing receipt advice was found.

## 3. Which movements count

The duty follows each movement of goods over which the entity has the right of disposal (L 3.1). Ext = to another party. Int = sender and recipient are the same. For a private company all rows with a note apply from 2027-10-01; to public buyers and for excise goods they apply now.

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
| Carrier uses the system | Note in MATP | Send the note. If the carrier cannot confirm the takeover in MATP for a technical reason: treat as row 2 | L 7.2; R 25; M 3.2.24.1 |
| Carrier does not use it | Signed printed view | Attach the scan of the signed view (event 7) and wait for its success in O2 | L 4.8, 7.3; T 36 |
| Carrier does not meet the conditions to use it | QR code or signed view | With the QR code: attach the external view. How to do that by API is `UNKNOWN` (Q6) | L 4.10, 7.4 |
| Postal operator | Address label with the note's unique ID | Send the note first, then print the label | L 4.11 |
| Outage | Paper note with hologram | Section 9 | L 5 |

- **A registered note alone does not release rows 2 and 3.** A missing signed or external view is an offence of its own (L 13.1 pt. 4, 4a).
- The technical-reason case of row 1 stands in the manual only; the Act names only carriers that are not users (L 7.3).
- **Outage after `REGISTERED` but before event 7 succeeded**, where event 7 is required: the truck waits (`PROPOSED`). A paper note would be a second note for the same load, and the documents do not cover the case (Q7).
- The scan is optional in the format (T 37, AF q3). That does not lift the duty.
- The only field for a view attached after sending is the *signed* document in event 7 (T 36). Until Q6 is answered, let a row 3 driver sign the print, which L 4.10 allows, and use row 2 (`PROPOSED`).
- Event 7 can be sent once, its attachment cannot be replaced (M 3.2.24), and event 8 is refused after it (AF e1). Send it only when vehicle and driver are final.
- Whether a courier is a postal operator depends on its licence (Q9).

## 5. Data

The law's list is in L 6.1, the minimum for processing in R 12.1. The instruction shows the original UBL cardinality struck through, and the stricter one applies.

**All three messages:** the exact `cbc:CustomizationID` `urn:fdc:mfin.gov.rs:logistics:trns:<type>:1:2025.12`, with `<type>` = `despatch_advice`, `receipt_advice` or `application_response` (T 5-6); country code `RS` in every address (T 8-14, 21-27, 34); elements in the order of the examples (T 37); public bodies also with their JBKJS identifier.

### Note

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
| Excise goods | `AdditionalItemProperty` | Category, plus grams for coffee, litres for alcohol, density for petroleum products; more for tobacco and nicotine (R 15; T 17-18) |
| Weight, volume, packages | `Gross...Measure`, `TotalTransportHandlingUnitQuantity` | Optional; a wrong unit is silently ignored |
| Return, hologram | `sbt:GoodsReturn`, `sbt:OfflineZinNumber` | 1; two letters and nine digits. The extension has a fixed element order (T 37) |

"Basis of the movement" (L 6.1 pt. 5) has **no field** in the format. Put it in the note text (`PROPOSED`).

### Receipt advice

| Element | UBL field | Rule (T 19-31) |
|---|---|---|
| Number | `cbc:ID` | Our own, unique per tax ID, max 500 characters |
| Issue date, type | `cbc:IssueDate`, `ReceiptAdviceTypeCode` | Required; `Int` or `Ext` |
| Shipment method | `sbt:ShipmentMethod` | Required, 1 to 5; carrier and plate, or person, as on the note |
| Note | `DespatchDocumentReference`: `ID`, `IssueDate`, `IssuerParty/EndpointID` | Number, issue date and issuer, all required and exact |
| Actual receipt | `Shipment/Delivery/ActualDeliveryDate`, `ActualDeliveryTime` | Both required, with offset. T 19 prints the date path twice; the time field is taken from example 5458 |
| Parties | supplier, customer | As on the note |
| Line | `ReceiptLine/ID`, `Item/Name`, `SellersItemIdentification/ID` | Required; the item code is the **seller's**, as on the note |
| Received quantity | `ReceivedQuantity/@unitCode` | Required; as counted, may exceed the note |
| Rejected quantity | `RejectedQuantity/@unitCode` | Required, also when 0; goes back with the same transport; not above received |
| Accepted | none | Received minus rejected |
| Note line | `DespatchLineReference/LineID` | Optional; always send (`PROPOSED`) |

### Event

| Element | UBL field | Rule (T 31-37) |
|---|---|---|
| Number | `cbc:ID` | Our own, unique per sender of events, max 500 characters |
| Issue date, code | `cbc:IssueDate`, `Response/ResponseCode` | Required; codes in section 6 |
| Sender, receiver | `SenderParty`, `ReceiverParty`: `EndpointID` | Required |
| Referenced document | `DocumentReference`: `ID`, `IssueDate`, `IssuerParty/EndpointID` | Required; the note, for codes 3 and 4 the receipt advice |
| Code 1 | `cbc:Note` | Reason for cancelling (example 5580) |
| Code 5 | `sbt:TransShipment/ShipmentStage` | Per stage: carrier with address, plate, loading and unloading place |
| Code 7 | `sbt:TransportationStart`: `StartDate`, `StartTime` | Both required, with offset; signed view in `SignedDocumentDA` |
| Code 8 | `sbt:VehicleChange`: `LicensePlateID` | Plate required, driver optional |

## 6. Documents, states and actors

Three UBL 2.1 messages: DespatchAdvice, ReceiptAdvice, ApplicationResponse (event, not signed). Each has its own unique number.

| Code | Event | Actor | Allowed when | Source |
|---|---|---|---|---|
| 1 | Cancel, reason required | Sender; system | Until physical receipt, also after the start | L 7.8; M 3.2.8; E 8 |
| 2 | Seizure | Authority | | X |
| 3, 4 | Accept, reject a receipt advice | Note sender; system rejects after 30 days | Receipt advice in Received; irreversible | M 3.2.20 |
| 5 | Unplanned transshipment: replaces, adds or deletes stages | Sender | Until physical receipt; not for methods 4, 5 | R 16.5; M 3.2.11 |
| 6 | Physical receipt | Recipient | Once; irreversible | M 3.2.12 |
| 7 | Start of trip | Carrier, otherwise sender | Once per note | X; AF e30 |
| 8 | Vehicle and driver change, same carrier | Sender | Before the start | RN 1.0.0; T 35 |

**Note:** Sent (recipient sees Received), Delivered, Fulfilled, Cancelled, Seized (T 38). Draft, sending and invalid are legally **not sent** (R 20). "In transport" is an event, not a state (F 1.1.7).

**Receipt advice:** the note sender sees Received, the recipient Sent; then Accepted, Rejected (by a person, or "automatically rejected" after 30 days, R 22.7 pt. 4) or Cancelled. One sent before physical receipt is refused (AF e1; R 21.4). A new one replaces the old until acceptance. Acceptance makes the note Fulfilled, after which nothing can be changed (R 22, 23; F 5.4). If it stays rejected, the note keeps its last state (R 23.5).

### Deadlines and automatic steps

| Clock | If missed | Source |
|---|---|---|
| Before the goods move: sender sends | No later issue; fine | L 7.1; F 5.6 |
| Day of takeover, at most 3 working days from the start of unloading: recipient confirms physical receipt | Fine | L 7.5, 13 |
| 30 days without physical receipt, counted from `ActualDespatchDate` in the note, not from event 7 | System **cancels** on day 31: state Cancelled, `IsAutogenerated` true | L 7.6; RN 1.4.0, 2.3 |
| 8 calendar days from physical receipt: recipient sends the receipt advice | System creates one, once per note. **Public: everything accepted. Private: everything returned, accepted = 0.** It still waits for the note sender's answer | L 8; M 3.2.18 |
| 30 days: note sender answers the receipt advice | The *receipt advice* is deemed rejected | L 8.4; M 3.2.20 |
| First working day after reconnection: paper note entered, late receipt advice sent | Fine for the sender | L 5.5, 5.6, 13 |

- Start of the last 30 days differs: arrival of the receipt advice (Act), sending (R 22.9), its `IssueDate` (manual). Use the earliest.
- After a rejection the recipient has to send a new receipt advice, or the system creates one (M 3.2.20). But the system creates one only once per note (M 3.2.18.2). Whether a correct one can still arrive after we reject an *automatic* one is a `HYPOTHESIS` (Q6); otherwise the note stays Delivered and is settled outside the system.
- **Own transfers run the same clocks against us.** The official examples finish Int notes with physical receipt and an Int receipt advice (E 5, 7, 12) and with its acceptance (E 13). That makes five submissions per transfer.
- Nothing has to be done on a note for goods that never came (F 5.5).

## 7. API contract

Production host `api.eotpremnica.mfin.gov.rs`, demo `api.demoeotpremnica.mfin.gov.rs`, HTTPS 443. Header `Api-key`; one key per company, and another sender in the XML gives `CannotSendDocumentOnBehalfOfOtherCompany`. Renewing the key in the administrator module ends the old one (6127, "API keys"). Keep it in the secret store, never in logs or archives. UTF-8.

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
| O9 | Webhook subscription, **not used in version 1** | `POST /public/webhook-notifications/subscribe` | Key and validity; 409 `WebhookNotConfigured` without a URL (RN 1.8.0) |
| O10 | Record a hologram | `POST https://offline.eotpremnica.mfin.gov.rs/public/offline`, one PDF up to 10 MB, hologram QR on page 1 | 200 (T 90-91) |

Documents contradict themselves here; the adapter must accept both forms, and the demo must settle them:

| Point | Variants |
|---|---|
| Document ID in O2 | AF q4 says `documentId` is returned; T 43 shows only `"status": "Success"`. If missing, take it from O4 with the same `requestId` |
| State after receipt | `Delivered` (T 38) or `DeliveryConfirmed` (T 50, 57) |
| Path of O7 | `application-response` or, in the curl lines, `application-responses` |
| Path of the full list in O3 | `/public/companies` or, in one curl line, `/public/documents/companies` (T 94) |
| Path of O5 QR for carriers | `carriers` or `carrier` (T 96) |
| Field names | Pull camelCase, push PascalCase; `bugetCompanyNumber` is their spelling |
| Time stamps | Samples such as `...Z+01:00` are not valid ISO 8601 (T 80, 86) |
| Carrier feed | Lists `DespatchAdviceFulfilled` (T 74), but says nothing arrives after physical receipt (T 86). It has no `DespatchAdviceCancelled` (T 74): when we cancel, tell the carrier ourselves |

### Paging and days

- A page holds **1000** changes, first page 0, newest first, with `totalCount` (T 41, 85). New events shift the pages: deduplicate by event ID and read again from page 0 until a pass brings nothing new (`PROPOSED`).
- **Which day `date` means is not stated.** `date` in an event is "local time" (T 49), but samples in August carry `+01:00` instead of `+02:00`, and some show the same clock time as the UTC field beside it (T 74, 78). Webhook days are UTC (T 86).
- `date` is the day of the **change**, not of sending (T 42, 49). A request sent on day D can finish days later.
- Rule: for every `requestId` without a final result, query **every day from D-1 to today** (Serbian calendar), on each pass. D-1 is needed because a request sent shortly after midnight falls under the day before if days are counted in UTC. Tomorrow is not needed: neither UTC nor Serbian time is ever ahead of the Serbian date. "Today" is taken again for every read. "Nothing found" counts only from a pass that began after the waiting time. The search in O4 uses the same days. The feeds are read from the day before the last fully read day to today.

### Idempotency

- `requestId` is "mandatory and unique" (T 41). What a second call with the same ID does is `UNKNOWN`: instruction, API FAQ, all release notes from 1.0.0 to 1.8.0 and the manuals were searched. Do not carry over the SEF behaviour.
- The usable guard is the document number: a second one gives `DocumentNumberAlreadyExists` (AF e2). **A retry never changes the number.**
- **Success wins.** If a first request is processed late and its repeat fails as a duplicate of ourselves, the note has one `Succeeded` and one later `Failed`. Keep all `requestId`s of a note, query all of them, and call it refused only if none succeeded, none is pending and **every submission has its own Failed result**. A lost first attempt shows neither success nor pending: then a person decides. After the success, download the registered XML (O5) and store it with the winning `requestId`: a rebuilt note may differ from the one that won.
- `DocumentNumberAlreadyExists` with no own success: find the note in O4 and download its XML (O5). Identical to one we sent: `REGISTERED`. Anything else, or not found: `DISPUTED`.
- For events look at O4 or O5 before repeating. `TransportationAlreadyStarted` after an unknown outcome means the first call may have worked: check, then count as done. Whether event numbers are guarded as well is `UNKNOWN`.

### Webhook

**Version 1 polls O2 and O4 and does not subscribe** (`PROPOSED`, the same rule as for SEF). Nothing is lost: polling is the truth anyway.

What the documents say: a subscription covers **only the next day** (sample validity 00:00:00Z to 23:59:59Z) and must be renewed daily (T 85-86). The URL is set in the administrator module (RN 1.6.0). The body is a list of `{SubscriptionKey, Change}`, and header `X-eOtp-Type` names the types (T 79). No signature, expected answer, repeat or order is described, so a call proves nothing.

A later webhook would need a separate receiver outside the ERP network, HTTPS, limits on size and rate, a check of the key, and no payload or key in logs. Its only effect may be to queue a read through O4.

### Quotas

No limit, `429` or HTTP error other than 409 is documented (same documents searched): `UNKNOWN`. `PROPOSED`: one poller per company, growing pause with jitter, O3 `status` instead of the full list.

### Result per operation

| Operation | Timeout or lost answer | Retry | Duplicate |
|---|---|---|---|
| O1 note, paper entry, receipt advice | `UNCERTAIN`; O2 for all IDs, D-1 to today | Only if O2 shows nothing after the waiting time; same ID, number and bytes. After a refusal: corrected, new ID, same number | Success wins; take over the ID |
| O1 event | `UNCERTAIN`; O2, then O5 | Same, only if the state still allows it | Target state reached counts as done, after a check |
| O2 to O8 | Nothing changed | Free, with pause | Harmless; dedupe by event ID |
| O9 (not in version 1) | Unknown; polling continues | Once, then alarm | `UNKNOWN`; receiver dedupes |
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

**Our note**

```
DRAFT -> CHECKED -> QUEUED -> SUBMITTED -> REGISTERED -> DEPARTED -> DELIVERED -> CLOSED
DRAFT, CHECKED, QUEUED, SUBMITTED, UNCERTAIN -> PAPER -> ENTRY_SUBMITTED -> PAPER_ENTERED -> DELIVERED
```

The diagram shows the normal paths, the table all other steps. `CHECKED` means that our own local check passed; O8 is an extra and is not waited for in an outage. Final: `CLOSED`, `CANCELLED`, `SETTLED`, and `SEIZED` for the adapter. `DRAFT` and `CHECKED` may be dropped while no own ID succeeded or is open. An ID that stays pending keeps its state and raises an alarm (F7).

| From | To | When |
|---|---|---|
| `SUBMITTED` | `UNCERTAIN` | Answer lost, or crash around the call |
| `UNCERTAIN` | `REGISTERED`, `QUEUED`, `REJECTED`, `DISPUTED` | O2 and O4 for all IDs: success, nothing found after the waiting time, refused, number taken without a success of ours |
| `SUBMITTED` | `REJECTED`, `DISPUTED` | Every submission has its own Failed result; an earlier submission without a result, or number taken without a success of ours |
| `REJECTED` | `DRAFT` | Person corrects the data; same number, new `requestId` |
| `DRAFT`, `CHECKED`, `QUEUED` | `PAPER` | Outage. The local check must have passed. A queued call is withdrawn in the same transaction; earlier IDs stay on the query list |
| `SUBMITTED`, `UNCERTAIN` | `PAPER` | Outage with an open outcome (F6); same number, the old IDs stay on the query list |
| `PAPER` | `ENTRY_SUBMITTED` | The truck has left, and after reconnection O2 shows that no earlier ID succeeded or is pending. The entry is an O1 of its own: new `requestId`, same number, hologram number and paper dates. Deadline: next working day (L 5.5, 13.1 pt. 3). Still pending on the deadline day: alarm in the morning, a person decides before the end of the day |
| `PAPER` | `QUEUED`; `DRAFT` if the load changes or does not go | The truck is still in the yard when the system returns. Only by a person, after O2 shows that no own ID succeeded or is open, and with all three paper copies destroyed. Status of the hologram: Q6 |
| `PAPER` | `DISPUTED` | An earlier ID did succeed: an electronic and a paper note for one load. Or O4 shows an entry made by hand in the portal |
| `ENTRY_SUBMITTED` | `PAPER_ENTERED`, `ENTRY_UNCERTAIN`, `PAPER`, `DISPUTED` | Success; lost answer; refused on data, and no ID succeeded or is pending; number taken without a success of the entry |
| `ENTRY_UNCERTAIN` | `PAPER_ENTERED`, `PAPER`, `DISPUTED` | O2 and O4 for all IDs: success; nothing found after the waiting time, or refused on data; number taken without a success of the entry |
| `REGISTERED` | `DEPARTED` | Start (event 7) succeeded, or seen in O4 from the driver's app |
| `REGISTERED` | `DELIVERED` | Physical receipt without a recorded start; the sample in T 57 has `transportationStartDate` null. Alarm: start missing |
| `REGISTERED`, `DEPARTED`, `PAPER_ENTERED` | `CANCELLED` | Our event 1 succeeded |
| same three | `DISPUTED` | Automatic cancellation, or one we did not send. Also from `REGISTERED`: the start may be missing, not the journey |
| same three, `DELIVERED`, `DISPUTED` | `SEIZED` | State `Seized` (T 38). A person takes over; which steps still follow is `UNKNOWN` |
| `DELIVERED` | `CLOSED`, `DISPUTED` | Receipt advice accepted; partial, rejected or automatic |
| `DISPUTED` | `CLOSED`, `DELIVERED`, `CANCELLED`, `REGISTERED`, `PAPER_ENTERED` | Only by a recorded decision of a person, and only to the state that O5 confirms. `REGISTERED` and `PAPER_ENTERED` only if the registered XML describes **this load**; if the truck is still in the yard, any paper copies are destroyed first. `DELIVERED`: we rejected and wait for a new receipt advice |
| `DISPUTED` | `DRAFT` with a **new number** | By a person, only if the registered note belongs to another load, no own ID succeeded or is open, and the vehicle has not left |
| `DISPUTED` | `SETTLED` | By a person, with the reason recorded: agreed outside the system while the note stays Delivered; or the truck left on paper and its number belongs to another load. How to enter such a paper note is `UNKNOWN` (Q6), and the deadline of section 6 keeps running. A paper note without an entry stays in the daily check even when `SETTLED` |
| `DISPUTED` | `DRAFT`, same number | By a person, only if O2 and O4 show no registered note under this number, no own ID succeeded or is pending, and the vehicle has not left |

**A repeated paper entry** keeps number, hologram number and paper dates and never goes through `QUEUED`, which would give it new times. After "nothing found" it repeats the same `requestId` and bytes; after a refusal it is corrected and gets a new `requestId`.

**Our events and our receipt advices** (each its own O1, `requestId` and number)

```
QUEUED -> SUBMITTED -> DONE | REFUSED (person)
          SUBMITTED -> UNCERTAIN -> (O2, then O5 or O6) -> DONE | QUEUED | REFUSED
```

`DONE` and `REFUSED` are final; a corrected message is a new action. One open action per note at a time. Order: event 8 before 7; event 6 before the receipt advice. `QUEUED` again only if the state still allows the action.

**Notes we receive**, also our own Int notes, which run in both machines

| From | To | When |
|---|---|---|
| `ARRIVED` | `CONFIRMED` | Goods counted in, our event 6 `DONE`. Never before the goods are there |
| `ARRIVED` | `CANCELLED`, `SEIZED` | By the sender, automatically on day 31, or by the authority. If the goods are here: person |
| `CONFIRMED`, `ADVISED`, `DISPUTED` | `SEIZED` | State `Seized`: person |
| `CONFIRMED` | `ADVISED` | Our receipt advice `DONE`, within 8 days |
| `CONFIRMED` | `DISPUTED` | The system created one for us (accepted = 0) |
| `ADVISED` | `CLOSED` | The sender accepted |
| `ADVISED` | `DISPUTED` | Rejected, also automatically |
| `DISPUTED` | `ADVISED`, `CLOSED`, `SETTLED` | Person: new receipt advice; accepted after all; agreed outside the system |

Final: `CLOSED`, `CANCELLED`, `SETTLED`, `SEIZED`.

| Rule | Reason |
|---|---|
| Document, XML, `requestId` and number are stored in one transaction before any call; the call runs outside it | ADR-0009 |
| "Vehicle may leave" only in one of three cases. (a) `REGISTERED` or `DEPARTED`, unless (b) applies. (b) For carriers of rows 2 and 3 in section 4, and of row 1 who cannot confirm in MATP for a technical reason: only `DEPARTED` by our event 7 with the attachment, confirmed by O2. (c) `PAPER` with the hologram recorded, only while the outage lasts. **In every case no event 1, 5 or 8 for this note is `QUEUED`, `SUBMITTED` or `UNCERTAIN`** | L 5.2, 7.1, 7.3, 7.4; M 3.2.24.1; R 17 |
| `REGISTERED` needs a success in O2, not a 200 from `POST` | Asynchronous |
| A queued note is rebuilt when its start time has passed or at Serbian midnight: new times, new `requestId`, **same number**, after O2 for all earlier IDs | Date rules; the number still allows one note at most |
| Our note is `CLOSED` only after acceptance of a receipt advice that a person or a quantity match approved | Irreversible |
| `isAutogenerated` always leads to `DISPUTED` | Section 6 |
| Stock follows our own loading and return documents, never a deemed state | Section 6 |

`DISPUTED` covers partial, rejected, automatic, automatically cancelled and doubled cases and a taken number, and always needs a person.

## 9. Failure matrix

Each row describes a mock scenario. "Built" names the test in `prototypes/mock-sef/test_eotpremnica.py` that runs it, or says no. A built test shows only how the mock behaves, not the real system.

| ID | Failure | What the rules allow | System reaction | Mock scenario | Built |
|---|---|---|---|---|---|
| F1 | Truck ready, **eOtpremnica** down | Paper, 3 copies, one hologram number on all; 1 stays, 2 go with the carrier, 1 of them to the recipient. Hologram recorded before departure (L 5; R 17) | `PAPER`: print, record by O10 or MAKS photo, allow departure, open "enter by the first working day after reconnection" | 503 on the main host, offline host up; entry later | no |
| F2 | Truck ready, **our internet** down | Same; the Act names a broken connection too | Phone data first: portal or MAKS may still work, then no paper is needed | No route | no |
| F2a | No connection at all, or offline host down | Recording before departure is required but impossible: not answered (Q7) | Truck waits; manager decides on written legal advice | Both hosts down | no |
| F2b | Outage between `REGISTERED` and event 7, where event 7 is required (section 4) | Not answered (Q7) | Truck waits; no paper note, it would double the registered one | Note registered, then 503 before event 7 | no |
| F3 | Truck ready, **only our ERP** down | `HYPOTHESIS`: no case for paper, the state system is reachable | Portal or MAKS by hand; import later by number, do not send again | Note exists remotely | no |
| F4 | No holograms left | No alternative found | Truck waits; warn early | Stock 0 | no |
| F5 | Timeout after `POST` | | `UNCERTAIN`; O2; truck waits | Register, drop the answer | `test_every_fault_and_crash` |
| F6 | F5, then the system goes down | Danger of a paper and an electronic note for one load | Paper with the **same number**; after reconnection query first. If the first succeeded: `DISPUTED`, a person decides | F5 then 503 | `test_lost_answer_and_then_an_outage`, without the paper note |
| F7 | Stays `Pending` | | Alarm; truck waits; no second note | Pending forever | `test_pending_for_ever` |
| F8 | Our own duplicate: early request succeeds late, repeat fails | `DocumentNumberAlreadyExists` | Success wins; one note | Succeeded plus later Failed, both orders of reading | `test_success_wins_over_later_duplicate_failure`, `test_own_duplicate_failure_read_before_the_success` |
| F9 | Power loss around the call | | On start `QUEUED` is sent, `SUBMITTED` becomes `UNCERTAIN` | Kill at both points | `test_every_fault_and_crash` |
| F9a | Request sent between 00:00 and 02:00 | Day may be UTC | O2 from D-1 to today | Day counted in UTC; result days later | `test_request_after_midnight_with_days_in_utc`, `test_result_that_comes_days_later` |
| F10 | Recipient not registered | Sending is technically impossible; the sender "cannot bear the consequences" (F 3.4, said for excise goods) | O3 at order entry and before loading; archive answer and time; ordinary dispatch note; person decides | False from O3; deleted company | no |
| F11 | Other vehicle or driver before departure | Event 8. Another **carrier**: event 5 or cancel and resend | Wait for the result, then release | Event 8 after start: `InvalidDespatchAdviceStatus` | no |
| F12 | Breakdown | One replacement: event 5. Load split over several vehicles: original ends at the breakdown, one new Ext per vehicle from there (E 2, 3) | Guided action | Transshipment, then receipt | no |
| F13 | Error found after departure | **Quantity:** the receipt advice states the counted quantity, also a larger one (E 4). **Route, carrier, plate:** event 5. **Recipient or item:** cancelling works until physical receipt, but a replacement would have to precede movement: not answered (Q8) | Stop the vehicle, call the office. `PROPOSED`: cancel and send a new note from the place where it stands | Cancel after code 6 must fail | no |
| F14 | Partial receipt | Rejected may not exceed received | `DISPUTED`; compare with the driver's signed copy; answer within 30 days | 10 sent, 8 accepted | no |
| F15 | Refused at the door | Section 3 | Ask before the driver leaves; no receipt advice means an Int return note first | Both paths | no |
| F16 | Never delivered | Recipient need not act (F 5.5); auto-cancel on day 31 | Cancel ourselves; stock back by our own document | Day 31, state Cancelled | `test_automatic_cancellation_does_not_move_stock` |
| F17 | Private buyer silent after receipt | Automatic receipt advice, accepted = 0, waiting for us | Reminder on day 2 and 6; then `DISPUTED`: reject it and ask for a correct one. That a correct one can still come is a `HYPOTHESIS` (section 6, Q6) | Clock moved; auto-accept must be impossible | `test_automatic_receipt_advice_needs_a_person_and_moves_no_stock`, without the reminders |
| F18 | Wrong receipt advice accepted | Final (F 5.4) | Second look before accepting differences | Change after matching fails | no |
| F19 | Webhook lost, doubled, reordered, not renewed | Not in version 1 | Polling is the truth | Drop, repeat, reorder, skip a day | no |
| F20 | Key renewed or revoked | Old key invalid at once | Stop the queue, alarm, portal by hand | 401 (assumed code) | `test_wrong_key_stops_only_this_authority` |

**Entering a paper note later:** same data and number as on paper, the hologram number, a scan attached. Past dates are then allowed. The number must be assigned to the company and unused (R 18, 19; M 3.2.25). The rulebook and the portal have a separate offline mark (R 19.2; M 3.2.25.2), but the UBL format has no field for it, only `OfflineZinNumber`. That this number alone sets the mark is a `HYPOTHESIS` (Q6). Whether recording by O10 already makes it "used" for this entry is `UNKNOWN` (Q6).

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
| Released vehicles against notes that met the release rule of section 8 | Goods left without a note: highest alarm |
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

If the company supplies public bodies, or receives or moves excise goods, steps 1 to 5 are due now, independent of the new ERP.

## 13. Open questions and limits

| # | Question | Who answers |
|---|---|---|
| Q1 | Do we supply public bodies? Do we receive or move excise goods (heating oil, wholesale coffee or alcohol)? Have notes been sent and received since 2026-01-01? | Owner, accountant |
| Q2 | Is the company registered, with roles, carrier status and holograms? | Owner |
| Q3 | Company buyer with an advance in the shop and later delivery from the warehouse; stock moved for a consumer order; undelivered consumer goods going back | Accountant, Ministry of Finance |
| Q4 | Buyer collects: FAQ 3.6 or a seller's note with method 3? | Ministry of Finance |
| Q5 | Move inside one complex without a public road; goods to subcontractors | Ministry of Finance |
| Q6 | How to attach the unsigned external view (L 7.4) by API; new receipt advice after an automatic one was rejected; offline mark without a UBL field; same `requestId` twice; day and time zone of `date`; quotas; HTTP errors; webhook answer and repeats; number of a cancelled note; hologram "used" by O10 and then by entry; status of a recorded hologram whose paper note was destroyed unused; entry of a paper note whose number is taken by another load | Technical support of the system |
| Q7 | Paper note when nothing can be recorded before departure; outage between registration and the attachment of the signed view (event 7); failure of only our own ERP | Lawyer, Ministry |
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
