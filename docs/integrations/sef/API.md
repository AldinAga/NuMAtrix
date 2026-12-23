# SEF API: contract, states and failures

TASK-0005-004. Read 2026-12-23. **Draft with known gaps:** sections 1.41 to 1.90 of the official API document and the 4.x release notes were not read (see [Not read](#not-read)). Do not build an adapter from this version.

**A developer must not get wrong:**

1. Store `requestId` and the exact bytes before the first call. After an unclear outcome repeat the same bytes with the same `requestId`; never make a new one while the outcome is unknown.
2. Only the two upload operations were seen to take a `requestId`. Every other write (cancel, storno, accept, VAT records) must read the current state before it is repeated.
3. The status subscription covers only the next day. Renew it daily and poll as well; a missed notification must not matter.
4. SEF is unavailable for some hours at night and publishes no exact hours in the text read. Treat that as normal, not as an error.
5. Cancel, storno and credit note are three different things, allowed in different states.

Labels are those of `AGENTS.md`. `VERIFIED*` means: taken from the official document, but read **once through an automatic summary**. The reviewer must compare it with the PDF. Anything without a source is `PROPOSED`, `HYPOTHESIS` or `UNKNOWN`.

## Environments and access

| Item | Value | Label |
|---|---|---|
| General API, production | `https://efaktura.mfin.gov.rs/api/publicApi`, VAT records under `/api/v2/publicApi` | VERIFIED* [1][2] |
| General API, demo | Not named in the part read | UNKNOWN |
| Input VAT, production | `https://ppppdv.mfin.gov.rs` | VERIFIED* [3] |
| Input VAT, demo | `https://demoppppdv.mfin.gov.rs` | VERIFIED* [3] |
| Authentication | Header `ApiKey`; the input VAT document writes `apiKey` | VERIFIED* [1][3] |
| Rate limit, quota, request size, attachment size and types | No passage found in the parts read | UNKNOWN |
| Night window | "неколико сати у току ноћи" (some hours at night); no hours or time zone | VERIFIED* [1] |

- The document's own examples use the production host. **Never paste them into a tool.** The mock and tests must refuse both production hosts by name (`PROPOSED`).
- The schema marks `ApiKey` as optional in the VAT operations. Treat it as required everywhere (`PROPOSED`).
- One key belongs to one company and environment, lives in the secret store, and never enters logs, archives or tables (`PROPOSED`).

## Reliable transfer

Section 1.4 [1], repeated as 2.4 in the technical instruction [4], `VERIFIED*`:

| Rule | Source text |
|---|---|
| Caller repeats an unclear call with the same ID | "страна која иницира позив понавља позив са истим идентификатором захтева" |
| Otherwise the ID is not used again | "а иначе се исти идентификатор захтева више не користи" |
| SEF checks whether the ID was processed | "проверава да ли је раније већ обрађен позив са истим идентификатором захтева" |
| If so, it returns the original answer | "враћа се исти одговор који је враћен или је требало да буде враћен" |

Not stated in the text read (`UNKNOWN`): how long SEF remembers an ID, its format and length, what happens when the same ID arrives with different content, and what a repeat gets while the first call is still running. Section 1.4 speaks of duplication-sensitive operations in general, but the parameter was seen only on uploads.

Upload "одмах враћа идентификатор фактуре" (returns the invoice ID immediately) without waiting for issuing to finish [4], `VERIFIED*`. Therefore **a successful upload is not proof of delivery**: the status must be followed until it is Sent or later.

## Operations

Paths follow `/api/publicApi`. All `VERIFIED*` from [1]. The document lists only the 200 answer for the VAT operations; no error codes or error format were found anywhere in the part read.

### Outgoing invoices

| Operation | Method and path | Parameters | Notes |
|---|---|---|---|
| Upload file | POST `/sales-invoice/ubl/upload` | `requestId` mandatory and unique; `sendToCir`; `executeValidation`; multipart file | Returns `InvoiceId`, `PurchaseInvoiceId`, `SalesInvoiceId` |
| Upload XML | POST `/sales-invoice/ubl` | Same; body is raw UBL | Same answer. `PROPOSED`: use this one only |
| Read one | GET `/sales-invoice` | `invoiceId` | Status and details |
| Signed document | GET `/sales-invoice/signature` | `invoiceId` | File stream |
| UBL | GET `/sales-invoice/xml` | `invoiceId` | File stream |
| Delete one | DELETE `/sales-invoice/{invoiceId}` | | Draft only |
| Delete several | DELETE `/sales-invoice` | Array of IDs | Draft only |
| Cancel | POST `/sales-invoice/cancel` | `invoiceId`, `cancelComments`, both mandatory | Draft, New or send error |
| Storno | POST `/sales-invoice/storno` | `invoiceId`, `stornoComment` mandatory; `stornoNumber` optional | Sent, Approved or Rejected |
| Changes | POST `/sales-invoice/changes` | `date`, a **past** date | Status changes of that day |
| Find IDs | POST `/sales-invoice/ids` | `status`, `dateFrom`, `dateTo` | IDs only; no search by invoice number was seen |
| Exemption reasons | GET `/sales-invoice/getValueAddedTaxExemptionReasonList` | | Code list |
| Units | GET `/get-unit-measures` | | Code list |

`sendToCir` is mandatory for budget users, optional otherwise. Which of the three returned IDs is the `invoiceId` of later calls is not stated clearly: `UNKNOWN`, so store all three.

### Incoming invoices

| Operation | Method and path | Parameters |
|---|---|---|
| Read one | GET `/purchase-invoice` | `invoiceId` |
| Signed document, UBL | GET `/purchase-invoice/signature`, `/purchase-invoice/xml` | `invoiceId` |
| Changes | POST `/purchase-invoice/changes` | `date`, a past date |
| Find IDs | POST `/purchase-invoice/ids` | `status`, `dateFrom`, `dateTo` |
| Overview | GET `/purchase-invoice/overview` | `status` optional, `dateFrom`, `dateTo` |
| Accept or reject | POST `/purchase-invoice/acceptRejectPurchaseInvoice` | `invoiceId`, `accepted`, `comment` (mandatory on rejection) |

### Subscription

POST `/subscribe` registers for status notifications **for the next day** (section 1.28). The example uses a header `Token` while its table says `ApiKey`: a contradiction in the document that must be settled in demo.

### Sections known only by title

| Sections | Subject |
|---|---|
| 1.41 to 1.57 | Remaining VAT record operations and schemas; mostly covered by [2], see [VAT-RECORDS.md](VAT-RECORDS.md) |
| 1.58 to 1.60 | Invoices for public procurement contract signers |
| 1.61 to 1.69 | CRF: assignment, history, acceptance by CRF ID |
| 1.70, 1.71, 1.73 | Company has an account; list of users; refresh company data |
| 1.72, 1.89 | VAT amount when the recipient calculates VAT; notice to the recipient about input VAT |
| 1.74 | Current SEF version |
| 1.75 to 1.78 | PDF of an invoice and of a status change |
| 1.80 | Steps for connecting an ERP |
| 1.81 to 1.86 | Import customs declarations |
| 1.87 | Data of the fiscalization management system |
| 1.88, 1.90 | Input VAT; **preparing a new preliminary tax return** |

## Invoice states

State names are `VERIFIED*` [1]. The transition tables are partly derived: rows marked H are `HYPOTHESIS`.

### Outgoing

| From | To | Who | Label |
|---|---|---|---|
| none | Draft or New | We upload | H: which one, and on what it depends, was not read |
| Draft | deleted | We | VERIFIED* |
| New | Sending | SEF | H |
| Sending | Sent | SEF | H |
| Sending | send error | SEF | H |
| Draft, New, send error | Cancelled | We | VERIFIED* |
| Sent | Approved or Rejected | Buyer | H; the matching buyer operation is VERIFIED* |
| Sent, Approved, Rejected | Storno | We | VERIFIED* |

Cancelled and Storno are treated as final. The exact name of the send-error status must be copied from the PDF.

### Incoming

States: New, Seen, ReNotified, Approved, Rejected, Storno. We approve or reject; the seller makes a storno; SEF or viewing sets Seen and ReNotified (H).

An unknown status value must stop automatic processing of that invoice and raise an alert. It must never be mapped to the nearest known state (`PROPOSED`).

## Cancel, storno, credit note

| | Cancel | Storno | Credit note |
|---|---|---|---|
| Use | Document has not reached the buyer | Whole document is annulled after sending | Amount is reduced, original stays valid (H) |
| Allowed states | Draft, New, send error | Sent, Approved, Rejected | A new document, type 381 |
| Comment | Mandatory | Mandatory | Not applicable |
| Own `requestId` | Not seen | Not seen | Yes, it is an upload |
| Our ledger | No sales entry remains | Reversal entry, original kept | Separate document linked to the original |

The ledger row is `PROPOSED` and needs the accountant. Storno has its own VAT record from 2027 (V-15 in `docs/compliance/VAT-2027.md`, branch `claude/project-thread-rmqkuv`).

## Statutory times

| Subject | Status |
|---|---|
| Acceptance period of 15 days, reminder, effect of silence | REPORTED in the task brief; the law and rulebook were **not read**. Do not code a number. |
| VAT record and preliminary return deadlines | See V-09 to V-12 and V-22 in `VAT-2027.md`; not restated here |
| Retention and presentation of e-invoices | UNKNOWN. A separate regulation exists [5], not read |

Deadlines are configuration with a validity date and a legal source, not constants (`PROPOSED`).

## Sending one invoice (`PROPOSED`)

| State | Meaning | Next |
|---|---|---|
| PREPARED | Document posted; outbox row holds `requestId`, UBL bytes, SHA-256 hash, all in one transaction | IN_FLIGHT |
| IN_FLIGHT | Attempt number and time stored **before** the network call | ACKNOWLEDGED, REFUSED, UNKNOWN |
| UNKNOWN | Timeout, broken connection, 5xx, unreadable answer, or restart found IN_FLIGHT | IN_FLIGHT with the same ID and bytes, or MANUAL |
| REFUSED | A definite negative answer | Corrected document gets a new outbox row and a new ID |
| ACKNOWLEDGED | All returned IDs and the raw answer stored | FOLLOWING |
| FOLLOWING | Status is polled until final | CLOSED or MANUAL |
| MANUAL | Operator decides, with evidence on screen | any, with an audit entry |

Rules that prevent a second invoice:

1. Unique key on (company, environment, document kind, document number, year) for documents not in REFUSED.
2. Unique key on `requestId`. The row's bytes and hash cannot change after PREPARED.
3. One worker holds a lease on the row. A worker whose lease expired must not write a result.
4. A new `requestId` for the same document is allowed only from REFUSED. No button or script bypasses this.
5. The ID's lifetime at SEF is unknown. If the last attempt is older than a configured limit, do not resend: search SEF by date, read the candidates, compare number, buyer and total. A match becomes ACKNOWLEDGED; no match goes to MANUAL.
6. Cutover: ACIS and the new ERP must never both send for the same series. ACIS invoices are imported as already sent.

An authentication failure (401 or 403) is not REFUSED: stop the whole queue and alert.

## Failure matrix (`PROPOSED`)

| Case | What we know | Action | Second invoice prevented by |
|---|---|---|---|
| Crash before send | Row is PREPARED | Send | Rule 2 |
| Connection lost before the request left | Usually indistinguishable from the next case | UNKNOWN, repeat same ID | `requestId` |
| Connection lost after send | SEF may have the invoice | UNKNOWN, repeat same ID; SEF returns the original answer | `requestId` |
| Answer received, crash before storing | Row is IN_FLIGHT at restart | As above | `requestId` |
| Duplicate invoice number reported | Whether SEF checks this is UNKNOWN | Search SEF, compare hash or fields, then MANUAL. Never renumber automatically | Rules 1 and 5 |
| Error 5xx | Outcome unknown | Repeat with growing delay and random spread | `requestId` |
| Error 429 | Too many calls (assumed code) | Slow the whole queue, honour `Retry-After` if present | `requestId` |
| Validation error | Invoice not accepted | REFUSED, show the raw message | Rule 4 |
| Night window or maintenance | No service | Pause queue; alert only after a configured length | Row unchanged |
| Key replaced or revoked | 401 or 403 | Stop queue, alert, resume with the new key and old IDs. Whether an ID survives a key change is UNKNOWN: use rule 5 first | Rule 5 |
| Notification lost or repeated | Nothing reliable | Notification only triggers a read; polling finds the rest | Not affected |
| Subscription not renewed | No notifications that day | Next day's `changes` query | Not affected |
| Status sync stopped half way | Some IDs updated | Move the watermark only after a full day is stored; repeating a day is harmless | Not affected |
| Cancel or storno outcome unknown | May have happened | Read status first; repeat only if unchanged and still allowed | State check |
| Accept or reject outcome unknown | May have happened | Same | State check |

## Notifications and polling

- The technical instruction says an ERP without a callback "не преузима промене које настају текућег дана" (does not pick up changes of the current day) [4]. The `changes` query takes a past date [1].
- Status-change history is kept for one month (`VERIFIED*` [1]). After a longer outage `changes` is not enough; read every open invoice by ID.
- Payload, retry policy, signature or other proof of origin: `UNKNOWN`. Until known, a notification is an **untrusted hint**: read the invoice with our own key, and never change a state from the payload (`PROPOSED`).
- Daily job (`PROPOSED`): renew the subscription, and alert if it fails twice.
- Same-day safety net (`PROPOSED`): read open invoices by ID at a modest interval, set after the rate limit is known.

## Clock (`PROPOSED`)

- Store instants in UTC. Fields such as `createdUtc` say UTC; the zone of `date`, `dateFrom` and `dateTo` is `UNKNOWN`.
- Compute document dates in `Europe/Belgrade`. SEF refuses document and VAT dates in the future since version 3.14 [1], so a server clock running ahead near midnight can cause refusals. Monitor time synchronisation.
- Poll with one day of overlap until the zone is confirmed.

## Daily reconciliation (`PROPOSED`)

1. For each day since the last completed one, with overlap, load changes and IDs, outgoing and incoming.
2. Compare: in ERP but not in SEF; in SEF but not in ERP; different status; different total, buyer or number.
3. "In SEF but not in ERP" outgoing is the most serious: a second sender or a duplicate. Alert the same day.
4. List rows in UNKNOWN, MANUAL or send error, with age.
5. Before the VAT deadlines run it for the whole tax period, because the preliminary return is built from what SEF holds.

## Corporate cards and the public sector

- An e-invoice is required for retail sales to holders of a corporate card (`VAT-2027.md`, law article 3). The fiscal receipt comes first (secondary source, in the [baseline](../../compliance/REGULATORY-BASELINE.md)). How the receipt is referenced in UBL is `UNKNOWN`, and so is how double counting with the collective record is avoided. **Both must be answered before shops use it.**
- `PROPOSED`: the shop never waits for SEF. The receipt is issued, and the e-invoice goes to the outbox with the receipt number.
- Public buyers: `sendToCir` controls registration in the CRF, and JBKJS identifies the budget user. Operations 1.61 to 1.69 work by CRF ID. Rules for when it is mandatory: `UNKNOWN`.

## Archive (`PROPOSED`)

Keep the sent bytes, hash, raw answers, the signed document and UBL downloaded from SEF, and the status history. Never the key. Retention follows the regulation in [5], the accounting law and the accountant.

## Legacy ACIS

From the DDL export, `VERIFIED` as structure only; all SEF generators are 0 in this database, so nothing shows that it is used ([U-06](../../../UNKNOWN-DATA.md)):

- `RM_ZAGLAVLJE_SEF_ZAHTEV` stores a request ID (`SEF_ZAHTEV_ID`), success and attempt count per document, so ACIS has a place for the same idea. Whether it reuses the ID on retry is `UNKNOWN`.
- `RM_ZAGLAVLJE_VEZA_SEF` holds the three SEF IDs, CRF fields and also `ELECTRONICID`, `USERNAME`, `PASSWORD`, `SOFTWAREID`. This may mean an intermediary service was or is used (`HYPOTHESIS`; the owner or Art Computer can say).
- `SEF_DOKUMENT` and `SEF_ZBIRNA_EVID` have an `APIKEY` text column on every row. If filled, database backups contain keys. Do not migrate it.

## Getting access (listed, not performed)

1. Owner names the person who administers the company's SEF account.
2. That person follows the official pages on the SEF Admin module and [generating a key](https://www.efaktura.gov.rs/tekst/448/generisanje-api-kljuca.php). The detailed instruction is an attached file that was not read.
3. Demo first: a separate account and key. How to register for demo is `UNKNOWN`.
4. Key goes directly into the secret store, never through chat, e-mail or this repository.
5. Production key only after the phase gate, demo tests and owner approval. Before replacing a key that ACIS uses, check whether a new key cancels the old one (`UNKNOWN`); otherwise ACIS could stop sending.

## Mock (for the later task)

Implement the operations above, the state tables, and these faults: drop before processing, drop after processing, delay, 5xx, 401, 429, night window, lost and repeated notification, unknown status. Each `UNKNOWN` is a switch with both behaviours, for example duplicate number accepted or refused, and `requestId` forgotten after a set time.

Acceptance tests: for every fault, one document gives **exactly one** invoice in the mock; the same ID gives a byte-identical answer; two workers on one row send one invoice; a repeated day changes nothing.

## Open questions

| Question | Who answers |
|---|---|
| Lifetime and format of `requestId`; same ID with other content; survival across a key change | SEF support, then demo |
| Does SEF refuse a duplicate invoice number? | SEF support, then demo |
| Rate limits, sizes, night hours, error format | SEF support |
| Notification payload and proof of origin; `Token` or `ApiKey` | Unread sections, then SEF support |
| Acceptance period, reminders, silence, retention | Lawyer |
| Ledger effect of storno and credit note | Accountant |
| Corporate card: receipt reference and double counting | Accountant, SEF support |
| Is an intermediary used? Who holds the key? Does a new key end the old one? | Owner, Art Computer, administrator |

## Not read

The tool returns at most 120000 characters of a PDF, which ends inside section 1.40. The session's fetch budget then ran out. In order of value:

1. Release notes [4.3.0](https://efaktura.gov.rs/extfile/sr/11704/СЕФ%20детаљи%20нове%20верзије%204.3.0.pdf), 4.2.1, 4.2.0, 4.1.1, 4.1.0, 4.0.0: linked from [the versions page](https://efaktura.gov.rs/tekst/5421/sef-azuriranja-i-verzije.php).
2. Sections 1.41 to 1.90 of [1], from **the PDF opened by a person**; more fetching will not reach them.
3. [Connection guide](https://www.efaktura.gov.rs/tekst/382/uputstvo-za-povezivanje-na-sef-putem-api-a.php) (failed to load), the older [API steps](https://www.efaktura.gov.rs/extfile/en/5429/eFaktura_Koraci_API-cr.pdf) and [presentation](https://www.efaktura.gov.rs/extfile/sr/1470/Rad%20sa%20SEF-om%20preko%20API%20servisa_prezentacija.pdf).
4. The law, the rulebook with 129/2026, and the storage regulation.

**Is [1] current?** The specifications page still listed 31.07.2026, but the copy read was stored on 2026-10-24. A search on 2026-12-23 found nothing newer. Versions 4.2.0, 4.2.1 and 4.3.0 came later, so changes since July are possible and unchecked.

Nothing was sent to any SEF system.

## Sources

All official (Z), read 2026-12-23.

1. [API documentation, 31.07.2026](https://www.efaktura.gov.rs/extfile/sr/8682/API%20dokumentacija_31_07_2026.pdf), linked from the [specifications page](https://www.efaktura.gov.rs/tekst/368/specifikacija-aplikativnog-interfejsa-za-neposredan-pristup-sistemu-elektronskih-faktura.php)
2. [API for VAT records, 11.08.2024](https://www.efaktura.gov.rs/extfile/sr/6342/API%20EEO%20PDV%2011082024.pdf)
3. [API for input VAT, 30.04.2026](https://www.efaktura.gov.rs/extfile/sr/8685/API%20EPP%20verzija%2030.04.2026.pdf)
4. [Internal technical instruction, 01.10.2026](https://efaktura.gov.rs/extfile/sr/8679/СЕФ%2001%20okt%202026.pdf), first 100000 characters only; chapter 2 is the API document
5. [Regulation on storing e-invoices](https://efaktura.gov.rs/tekst/429/uredba-o-uslovima-i-nacinu-cuvanja-i-stavljanja-na-uvid-elektronskih-faktura.php), found, not read
