# SEF API: contract, states and failures

TASK-0005-004. Read 2026-12-23 in the complete originals: API document of 31.07.2026, internal technical instruction of 01.10.2026, Act (to 80/2026), rulebook (to 129/2026), release notes 4.0.0 to 4.3.0. Nothing was sent to any SEF system. No adapter before the phase gate.

**A developer must not get wrong:**

1. Store `requestId` and the exact bytes before the first call. After an unclear outcome: wait, search SEF, and only then repeat the same bytes with the same `requestId`.
2. A refusal of a repeat does not prove that the first attempt failed, and an empty search does not prove it either. After any unclear attempt the document is never REFUSED: found means ACKNOWLEDGED, not found means a person decides.
3. Only the uploads take a `requestId`. Cancel, storno, accept and VAT records must read the state before they are repeated.
4. SEF is closed every night from 01:00 to 06:00, and changes of the current day are visible only through callbacks or by reading an invoice. Both are normal.
5. No operation finds an outgoing invoice by its number, and the short answer does not contain it. The number must be read from the UBL.

Labels are those of `AGENTS.md`. A row without a label is `VERIFIED` in the source named beside it. Section 1.x of [1] is 2.x in [2].

## Environments and access

| Item | Value | Source |
|---|---|---|
| Production | `https://efaktura.mfin.gov.rs/api/publicApi`; VAT records `/api/v2/publicApi` | [1] 1.7, 1.38 |
| Demo user interface | `https://demoefaktura.mfin.gov.rs/login` | [8] |
| Demo API base | Same demo host with the same paths: `HYPOTHESIS`; no document states it. Some examples use two other internal-looking hosts; do not use them | |
| Input VAT and preliminary return | `https://ppppdv.mfin.gov.rs`, demo `https://demoppppdv.mfin.gov.rs` | [1] 1.88, [2] 2.90 |
| Authentication | Header `ApiKey` | [1] |
| Opening hours | Every day except regular maintenance **01:00 to 06:00** | [4] Art. 30 |
| Input VAT recording, preparing the return | Only **09:00 to 24:00** | [4] Art. 28đ, 29 |
| Attachments | At most 3 PDF files of at most 25 MB, or a link | [2] 3.4.5, user interface; that the API is the same is `HYPOTHESIS` |
| Messages | At most 500 characters | [1] 1.79 |
| Rate limit, body size, HTTP code for a limit | `UNKNOWN`: searched [1], [2]. Only the names `InvoicesSendingLimitReached`, `FileTooBig` and `TooManyAttachments` exist | |

- The documents' examples use the production host and contain real-looking keys. **Never paste them into a tool.** Mock and tests accept only loopback (`PROPOSED`).
- Some tables mark `ApiKey` optional. Treat it as required except for the two company lookups below (`PROPOSED`).
- One key per company and environment, in the secret store only, never in logs, archives or tables (`PROPOSED`).

## Errors

The documents describe **no error body and no HTTP codes** for the general API; they show 200, and 200, 204, 400, 401, 404 and 500 only for input VAT and the preliminary return. Section 1.79 lists code names. The ones that matter:

| Code | Meaning for us |
|---|---|
| `InvoiceNumberNotUnique`, `EInvoiceNumberDublicate` (sic) | Number already used: search, never renumber |
| `InvoiceAlreadySent` | Read the state |
| `InvoiceForCancellationNotInSpecificStatus`, `InvoiceCannotBeStornoCancelled` | Cancel or storno not allowed now: read the state |
| `AllAttachedInvoicesToThisInvoiceMustBeCancelledFirst` | Linked documents first |
| `InvoiceDeliveryDateMissing`, `InvoicePeriodDescriptionCodeNotDefined`, `...NotNeeded` | Mapping error |
| `ErrorAmountDeltaExceedAmountTolerance` | Totals; the tolerance is not published |
| `IssueDateCannotBeDifferentFromTodays` | Named in 1.79, effect not documented. It could refuse frozen bytes that are repeated after midnight; the first attempt may still have succeeded, so sending rule 7 applies |
| `SearchDateBiggerThanYesterday` | `changes` asked for today |
| `UBLFiscalInvoiceImportFiscalBillsAlreadyInvoiced`, `NotAllFiscalBillsInDateRangeAddedToInvoice` | Corporate cards, below |

Store the raw answer and the code. **Only a recognised SEF validation code in the body is an orderly failure.** An unknown code, an empty body, and every other 4xx (404, 408, 409, 413) may come from a proxy after SEF did the work: treat it as unclear, alert once, continue with sending rule 5 (`PROPOSED`).

## Reliable transfer

Section 1.4 of [1] distinguishes three outcomes: success; **orderly failure**, an answer that says it failed, after which "можемо рачунати да операција заиста није успела"; and an **unclear** outcome without an orderly answer. For the last it defines the "јединствени идентификатор захтева који одређује страна која иницира позив":

| Rule | Source text |
|---|---|
| Unclear outcome: repeat with the same ID | "понавља позив са истим идентификатором захтева" |
| Otherwise the ID is never used again | "а иначе се исти идентификатор захтева више не користи" |
| SEF checks whether that ID was processed | "проверава да ли је раније већ обрађен позив са истим идентификатором захтева" |
| If so, it returns the first answer | "враћа се исти одговор који је враћен или је требало да буде враћен приликом првобитног позива" |

Not stated in [1] or [2] (`UNKNOWN`): how long an ID is remembered, its format, the same ID with other content, a repeat while the first call is still running, and survival across a key change. The chapter calls itself an outline. **We therefore do not rely on `requestId` alone**; the search is the second protection.

An orderly failure applies to the call that was answered. If an earlier call for the same document was unclear, that one may still have succeeded.

Upload returns the invoice ID at once, before issuing is finished (1.1). A successful upload is not delivery: follow the status to Sent.

## Operations

Paths follow `/api/publicApi`, unless a full path is given.

### Outgoing invoices (1.7 to 1.21, 1.75, 1.77)

| Operation | Method and path | Notes |
|---|---|---|
| Upload XML | POST `/sales-invoice/ubl?requestId=` | `requestId` "Mandatory and unique"; body is UBL. `PROPOSED`: use this one only |
| Upload file | POST `/sales-invoice/ubl/upload` | Same, multipart field `ublFile` |
| Read | GET `/sales-invoice?invoiceId=` | `Status`, `InvoiceId`, `GlobUniqId`, CRF fields, comments, `Version`, `LastModifiedUtc`. **No number, buyer or total** |
| UBL, signed file, PDF | GET `/sales-invoice/xml`, `/signature`, `/pdf` | PDF may answer that creation has only started; ask again |
| Status history | GET `/sales-invoice/status-history/{invoiceId}/pdf` | Release note 4.0.0 writes the path without the ID |
| Delete | DELETE `/sales-invoice/{invoiceId}`, or `/sales-invoice` with IDs | Draft only |
| Cancel | POST `/sales-invoice/cancel` | `invoiceId`, `cancelComments`, both mandatory |
| Storno | POST `/sales-invoice/storno` | `invoiceId`, `stornoComment` mandatory; `stornoNumber` optional |
| Changes | POST `/sales-invoice/changes?date=` | Past dates only, history of the last month. Rows: `EventId`, `Date`, `NewInvoiceStatus`, `SalesInvoiceId`, `Comment` |
| Find IDs | POST `/sales-invoice/ids` | `status`, `dateFrom`, `dateTo` **all mandatory**; IDs only |
| Exemption reasons, units | GET `/sales-invoice/getValueAddedTaxExemptionReasonList`, `/get-unit-measures` | Code lists |

- Upload returns `InvoiceId`, `PurchaseInvoiceId` and `SalesInvoiceId`. In the examples `InvoiceId` equals the **purchase** ID. Use `SalesInvoiceId` for every later sales call; store all three.
- `sendToCir` is mandatory for budget users. `executeValidation=true` runs a full UBL validation first and returns its errors ([2] 3.4.3).

### Incoming invoices (1.15, 1.16, 1.22 to 1.26, 1.72, 1.76, 1.78)

| Operation | Method and path | Notes |
|---|---|---|
| Read, UBL, signed file, PDF | GET `/purchase-invoice`, `/xml`, `/signature`, `/pdf` | `invoiceId` |
| Changes, IDs | POST `/purchase-invoice/changes`, `/ids` | As for sales |
| Overview | GET `/purchase-invoice/overview` | Contains number, supplier and amounts; exists for incoming only |
| Accept or reject | POST `/purchase-invoice/acceptRejectPurchaseInvoice` | `invoiceId`, `accepted`, `comment` (mandatory on rejection). Answer has `Success` and the status |
| VAT amount when we owe the VAT | POST `/purchase-invoice/vatReverseCharge` | `purchaseInvoiceId`, `vatAmount`; category AE |

### Other operations

| Sections | Subject | Use |
|---|---|---|
| 1.70, 1.71 | POST `/Company/CheckIfCompanyRegisteredOnEfaktura`, GET `/getAllCompanies`, no key | Can the buyer receive an e-invoice? |
| 1.28 | POST `/subscribe` | See [Notifications](#notifications-and-polling) |
| 1.58 to 1.69 | Contract signers and CRF: assignment, history, acceptance by CRF ID | Public sector only |
| 1.73 | PUT `/company/update-company` | Refreshes our own company data from the state registers. After a change of address or name, by a person |
| 1.74 | GET `/getEfakturaVersion` | Daily check; a new version alerts the maintainer (`PROPOSED`) |
| 1.81 to 1.86 | Import customs declarations: list, changes, versions, items | Input for import VAT |
| 1.37 to 1.57, 1.87 to 1.90 | VAT records, fiscal receipts, input VAT, notice, preliminary return | [VAT-RECORDS.md](VAT-RECORDS.md) |

## Invoice states

Names are from the enumerations in 1.79; transitions from 1.10 to 1.14 and [2] 3.4.5. H is `HYPOTHESIS`.

| Outgoing: from | To | Who |
|---|---|---|
| none | Draft or New | Upload; which one, and when, is not stated (H) |
| Draft | deleted | We |
| New | Sending, then Sent | SEF. The guide calls New a technical status after a processing error |
| Sending | `Mistake` | SEF, **automatically after three hours** without delivery |
| Mistake | Sending | Repeat of sending, described in the user interface only |
| Draft, New, Mistake | Cancelled | We. Not possible while Sending |
| Sent | Approved or Rejected | Buyer, or by law, see below |
| Rejected | Approved | Buyer, later ([3] Art. 10) |
| Approved | Rejected | Central Information Intermediary, for a **public** buyer whose last day to answer fell in an outage ([4] Art. 30(5) to (7)) |
| Sent, Approved, Rejected | Storno | We |

- **Only Cancelled and Storno are final.** Approved and Rejected can still change, so they are polled further.
- The enumeration also has Paid, OverDue, Archived, Deleted and Unknown, without explanation. "Send error" is `Mistake` in the API.
- Incoming: New, Seen, ReNotified, Approved, Rejected, Storno.
- An unlisted value stops automatic processing of that invoice and alerts. Never map it to the nearest state (`PROPOSED`).

## Cancel, storno, credit note

| | Cancel | Storno | Credit note |
|---|---|---|---|
| Use | Buyer has not received it | The whole document is annulled | Part is reduced; original stays valid |
| Allowed in | Draft, New, Mistake | Sent, Approved, Rejected | New document, type 381 |
| `requestId` | No | No | Yes, it is an upload |
| Limits | | An advance invoice cannot be annulled while a final invoice linked to it is not annulled. Frees a linked dispatch note. Cancels the CRF obligation | Refers to invoices, a period, or **one** advance invoice ([4] Art. 14) |
| VAT | | For S20 and S10 the amounts must also be entered in the collective record, see [VAT-RECORDS.md](VAT-RECORDS.md) | Same |
| Our ledger (`PROPOSED`, accountant) | No sales entry | Reversal, original kept | Separate document linked to the original |

A received invoice can also be annulled by its issuer ([4] Art. 16). Repeating a storno that already happened: answer `UNKNOWN`.

## Statutory times

| Subject | Rule | Source |
|---|---|---|
| Accept or reject | 15 days from receipt | [3] Art. 10 |
| Silence of a public buyer | Accepted after 15 days | [3] Art. 10 |
| Silence of a private buyer | New notice after 15 days, then 5 more days, then **rejected** | [3] Art. 10 |
| Outage | Delivered when service is restored | [4] Art. 30 |
| Outage on the last day for recording VAT, which prevented it | At the latest the next working day after restoration. From 2027 the term includes input VAT by its definition; the preliminary return is not mentioned ([VAT-RECORDS.md](VAT-RECORDS.md#deadlines-and-hours)) | [4] Art. 30; the Act, Art. 2(5a) |
| Keeping, private sector | 10 years from the end of the year of issue, in SEF or at an intermediary | [3] Art. 15(2), (3) |
| Keeping, invoices issued or received by a public body | Permanently, in SEF | [3] Art. 15(1) |
| Fine, legal person | 200,000 to 2,000,000 RSD | [3] Art. 18 |
| Error in a VAT record, corrected before an inspection starts | Not an offence | [3] Art. 18(4) |

Silence therefore turns a sold and delivered invoice into a rejected one after 20 days. Alert sales before day 15 and before day 20 (`PROPOSED`). Deadlines are dated configuration with a legal source, not constants.

## Sending one invoice (`PROPOSED`)

| State | Meaning | Next |
|---|---|---|
| PREPARED | Document posted; outbox row holds `requestId`, bytes and SHA-256, in one transaction | IN_FLIGHT |
| IN_FLIGHT | Attempt number and time stored **before** the call | ACKNOWLEDGED, REFUSED, UNKNOWN |
| UNKNOWN | Timeout, broken connection, 5xx, unreadable answer, any 4xx without a recognised code, or restart found IN_FLIGHT | Rule 5 |
| REFUSED | Orderly failure with a recognised SEF validation code, **and no earlier unclear attempt** | Corrected document, new row, new ID |
| ACKNOWLEDGED | All IDs and the raw answer stored | FOLLOWING |
| FOLLOWING | Status is polled until Cancelled or Storno; old Approved and Rejected invoices less often | CLOSED or MANUAL |
| MANUAL | A person decides, with evidence on screen | any, with an audit entry |

1. Unique key on (company, environment, kind, number, year) for documents not in REFUSED.
2. Unique `requestId`. Bytes and hash cannot change after PREPARED.
3. One worker holds a lease. A worker whose lease expired neither sends nor writes.
4. A new `requestId` for the same document only from REFUSED, or from MANUAL after a person has confirmed in the SEF user interface that no invoice exists. No button bypasses this.
5. **Before every repeat:** wait a configured time, then search. Found and equal: ACKNOWLEDGED. Found but different: MANUAL. Nothing found: repeat the same bytes and ID. Search incomplete or failed: wait again, do not send.
6. **Search:** ask `ids` once per status, from the day before the first attempt to today, in **life-cycle order** (Draft, New, Sending, Mistake, Sent, Approved, Rejected, Cancelled, Storno), so an invoice that moves on during the search is met later and not missed. Read the UBL of each unknown ID and compare number, buyer and total. Remember IDs already read.
7. **Refusal of a repeat:** if any earlier attempt was unclear, or the code reports a duplicate, search first. Found and equal: ACKNOWLEDGED. **Not found: MANUAL, never REFUSED**, because the search may be blind or late. Never renumber.
8. **Age counts from the first attempt**, because repeats do not renew the ID at SEF. Past the limit and not found: MANUAL.
9. 401 or 403 is not REFUSED: the row becomes UNKNOWN, the queue of that system stops, and an alert is raised. No document says that such a call was not processed. **Exception: `subscribe`.** Its header is contradictory, so its 401 is only counted and never stops invoices.
10. ACIS and the new ERP never send for the same series. ACIS invoices are imported as already sent.

**Limits of the search (`UNKNOWN`):** which date `ids` filters (issue, creation or sending), whether it returns invoices in Draft, New, Sending and Mistake, and how soon a new invoice appears. If the search is blind **and** SEF has forgotten the `requestId`, a repeat creates a second invoice; only the daily reconciliation finds it. Settle these points in demo before the adapter is written.

## Failure matrix (`PROPOSED`)

| Case | Action | Second invoice prevented by |
|---|---|---|
| Crash before send | Send | Rule 2 |
| Connection lost, before or after sending; crash before storing; 5xx | UNKNOWN, rule 5 | `requestId` and search |
| First request is processed only after the repeat | SEF returns the first answer, or two exist: reconciliation finds it | `requestId` |
| Duplicate number reported | Rule 7 | Search |
| Too many calls (code assumed 429) | Slow the whole queue, honour `Retry-After`; the row becomes UNKNOWN | Rule 5 |
| Recognised validation code, no earlier unclear attempt | REFUSED, show the raw message | Rule 4 |
| Recognised validation code after an unclear attempt | Rule 7 | Search, then a person |
| 404, 408, 409, 413 or an unknown code | UNKNOWN, alert once, rule 5 | `requestId` and search |
| 01:00 to 06:00 | Pause without an alert; alert if closed after 06:00 | Row unchanged |
| Key replaced | Stop, alert, resume with the new key, old IDs and rule 5 | Search |
| Notification lost, repeated or false | It only triggers a read; polling finds the rest | Not affected |
| Status sync stopped half way | The watermark moves only after a full day; repeating a day is harmless | Not affected |
| Cancel, storno, accept unclear | Read the status; repeat only if unchanged and still allowed; after an age limit, counted from **our request** and not from the first call, MANUAL with an alert. An unreadable invoice may prevent any call | State check |
| Known ID not found, or one invoice unreadable | Go on with the others. Not found: alert at once. Unreadable: alert after an age limit. Never send again because of it | Not affected |

[1] 1.79 asks for unique numbers by code name, and [2] table 1 says the number "мора бити јединствен у оквиру једног ПИБ-а". Whether the API enforces it, and whether cancelled numbers count, is `UNKNOWN`.

## Notifications and polling

- **Version 1 uses polling only** (`PROPOSED`). A callback needs a public address, so it needs a separate receiver outside the ERP network: HTTPS, limits on size and rate, no payload or token in logs, and no other effect than queueing a read. The rest of this section is for a later version.
- `subscribe` covers **the next day** only and returns an identifier. Its table says header `ApiKey`, its example `Token` (1.28). Try in demo.
- Without a callback an ERP "не преузима промене које настају текућег дана" (1.1).
- 1.79 has a payload schema with `authorizationToken`, internal and client invoice numbers, previous and new status. How the callback is delivered, repeated, or how the token is checked is not described (`UNKNOWN`, searched [1], [2], release notes). Before 4.3.0 automatic rejections arrived with `EventId` 0, so **do not deduplicate by `EventId` alone**.
- A notification is an untrusted hint: read the invoice with our own key and never change a state from the payload (`PROPOSED`).
- Daily after 06:00: load `changes`, read open invoices by ID. After an outage longer than the month of history, read every open invoice (`PROPOSED`).

## Clock (`PROPOSED`)

Store UTC; compute document dates in `Europe/Belgrade`. The zone of `date`, `dateFrom` and `dateTo` is `UNKNOWN`, so poll with one day of overlap. Document and VAT dates may not be in the future (1.7): monitor time synchronisation.

## Daily reconciliation (`PROPOSED`)

1. For each day since the last complete one, with overlap, load changes and IDs, outgoing and incoming.
2. Report: only in ERP; only in SEF; different status, total, buyer or number.
3. "Only in SEF" outgoing is the most serious: a second sender or a duplicate. Alert the same day.
4. List rows in UNKNOWN, MANUAL or Mistake with age.
5. Run it for the whole period before the VAT deadline. The preliminary return takes e-invoices regardless of status ([4] Art. 29a).

## Corporate cards and the public sector

- A **corporate card** is issued by the seller itself, under a written contract, with the debt settled per calendar month or a shorter period within it (rulebook on receipt types, Art. 2a). A bank card is not one. SEF shows only receipts paid as "Ваучер", for public bodies also "Остало" ([2] 2.87): a wrong payment type hides the receipt.
- Retail needs no e-invoice, **except** sales and advances to corporate card holders, and sales to public bodies that ask within 7 days ([3] Art. 3). The e-invoice is never issued before the fiscal receipt.
- It is a normal upload with a period (BT-73, BT-74) and **all** receipts of that buyer in the period, each as `FISR:` and the receipt number, see [UBL-MAPPING.md](UBL-MAPPING.md). One period stays within one calendar month in the user interface ([2] 3.9).
- SEF refuses a receipt that is already invoiced: a second protection against duplicates.
- If no e-invoice was issued by the VAT recording deadline, the turnover goes into the collective record ([4] Art. 25a). So each receipt is counted **once**: e-invoice or collective record.
- `PROPOSED`: the shop never waits for SEF. A monthly job builds the invoice per buyer from receipts, compares it with operation 1.87, and leaves time before the 12th.
- Public buyers: JBKJS in the UBL and `sendToCir`.

## Archive

SEF keeps the originals. A private company may print an invoice in a way that secures origin and content, and such a copy stays valid after the period ([3] Art. 15(7), (8)). That the decree [5] requires all elements, the SEF mark, the identifier and the sending time on it (Art. 5) is `REPORTED`: its text was not available in the original. `PROPOSED`: also keep the sent bytes, hash, raw answers, signed file, UBL and status history PDF ourselves for the accounting period.

## Release notes that change the contract

| Version | Production | Change |
|---|---|---|
| 4.0.0 | by 31.07.2026 | Key and notification settings moved to the Admin module; quantity and price only above zero, except category N; unit of measure mandatory; status history PDF |
| 4.1.0 | 02.08.2026 | Collective record for the current period refused; new advance increase fields |
| 4.1.1, 4.2.1 | 21.08., 30.11.2026 | Performance only |
| 4.2.0 | 02.10.2026 | No detail document found |
| 4.3.0 | 14.12.2026 | VAT record number at least two characters; advance invoice without an advance date refused; `EventId` corrected |

[1] is dated before 4.1.0 and does not contain the period checks of [2]. Where they differ, use [2].

## Legacy ACIS

From the DDL export, `VERIFIED` as structure only; all SEF generators are 0 in this database, so nothing shows that it is used ([U-06](../../../UNKNOWN-DATA.md)):

- `RM_ZAGLAVLJE_SEF_ZAHTEV` stores a request ID, success and attempt count per document. Whether ACIS reuses the ID on retry is `UNKNOWN`.
- `RM_ZAGLAVLJE_VEZA_SEF` holds the three SEF IDs, CRF fields and also a login and a software ID: perhaps an intermediary (`HYPOTHESIS`).
- Credentials may be stored in the database, so handle backups as confidential and do not migrate those columns.

## Getting access (listed, not performed)

1. Read the API document (1.80).
2. The company's representative opens the account, demo first: demo and production are separate systems.
3. In the settings, since 4.0.0 in the **SEF Admin module**, open API management and generate the key. The [illustrated guide](https://www.efaktura.gov.rs/tekst/448/generisanje-api-kljuca.php) could not be downloaded.
4. The key goes directly into the secret store, never through chat, e-mail or this repository.
5. Production key only after the phase gate, demo tests and owner approval.

**Never press "Обнови" while ACIS is sending.** In the Admin module of **eOtpremnica**, renewal ends the existing key (`VERIFIED`, guide 6127, which also lists "СЕФ Админ" among the applications). The SEF keys moved to the SEF Admin module in 4.0.0; that renewal works the same there is a `HYPOTHESIS`: assume it. Either the existing key is read and used, or both systems switch together in a planned step. During a parallel run ACIS and the new ERP share one key, so its loss or renewal stops both.

## Open questions

| Question | Who answers |
|---|---|
| `requestId`: lifetime, other content, concurrent repeat, key change | SEF support, then demo |
| Is a duplicate number refused, also after cancel or storno? | SEF support, then demo |
| `ids`: which date, which states, what delay? | SEF support, then demo |
| Which codes appear only when nothing was stored? Effect of `IssueDateCannotBeDifferentFromTodays`? | SEF support, then demo |
| Error body, HTTP codes, rate and size limits, demo API base | Demo |
| Callback delivery, token check, `Token` or `ApiKey` | SEF support |
| Status after upload: Draft or New | Demo |
| Ledger effect of cancel, storno, credit note, silent rejection | Accountant |
| Is an intermediary used, and who holds the key? | Owner, Art Computer |
| Does a new SEF key end the old one? | SEF support |

## Not checked

The 4.2.0 change list, the key guide PDF, CRF operations in detail, and every behaviour in a real environment.

## Sources

Official (Z), read 2026-12-23.

1. [API documentation, 31.07.2026](https://www.efaktura.gov.rs/extfile/sr/8682/API%20dokumentacija_31_07_2026.pdf)
2. [Internal technical instruction, 01.10.2026](https://efaktura.gov.rs/extfile/sr/8679/СЕФ%2001%20okt%202026.pdf)
3. Act on electronic invoicing, consolidated to 80/2026, document 11026 on efaktura.gov.rs
4. [Rulebook on electronic invoicing, consolidated to 129/2026](https://www.efaktura.gov.rs/tekst/11719/pravilnik-o-izmenama-i-dopunama-pef-18122026.php), document 11728
5. [Decree on storing e-invoices](https://efaktura.gov.rs/tekst/429/uredba-o-uslovima-i-nacinu-cuvanja-i-stavljanja-na-uvid-elektronskih-faktura.php), 69/2021 to 46/2022. Only the page was read, not the text of the decree
6. Release notes [4.0.0](https://efaktura.gov.rs/extfile/sr/10702/%D0%A1%D0%95%D0%A4%20%D0%94%D0%B5%D1%82%D0%B0%D1%99%D0%B8%20%D0%BD%D0%BE%D0%B2%D0%B5%20%D0%B2%D0%B5%D1%80%D0%B7%D0%B8%D1%98%D0%B5%204.0.0%20%20.pdf), [4.1.0](https://www.efaktura.gov.rs/extfile/sr/10816/%D0%A1%D0%95%D0%A4%20%D0%B4%D0%B5%D1%82%D0%B0%D1%99%D0%B8%20%D0%BD%D0%BE%D0%B2%D0%B5%20%D0%B2%D0%B5%D1%80%D0%B7%D0%B8%D1%98%D0%B5_%204.1.0.pdf), [4.1.1](https://efaktura.gov.rs/extfile/sr/10960/СЕФ%20детаљи%20нове%20исправке%20%204.1.1.pdf), [4.2.1](https://efaktura.gov.rs/extfile/sr/11467/СЕФ%20детаљи%20нове%20исправке%20%204.2.1.pdf), [4.3.0](https://efaktura.gov.rs/extfile/sr/11704/СЕФ%20детаљи%20нове%20верзије%204.3.0.pdf); versions and dates from [the versions page](https://efaktura.gov.rs/tekst/5421/sef-azuriranja-i-verzije.php)
7. [Preliminary return page](https://www.efaktura.gov.rs/tekst/11500/preliminarna-poreska-prijava-pdv.php): forms, sources and instruction of the preliminary return
8. [SEF home page and questions](https://www.efaktura.gov.rs/): demo address
