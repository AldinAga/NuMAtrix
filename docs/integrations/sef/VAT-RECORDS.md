# SEF VAT records, input VAT and preliminary return

TASK-0005-004. Read 2026-12-23. Contract details of the preliminary return and the fiscalization data are **not** here, because their sections could not be read. Labels and `VERIFIED*` as in [API.md](API.md).

**A developer must not get wrong:**

1. From 2027 SEF builds the preliminary return from what it holds. A missing or wrong record becomes a wrong return.
2. Shop turnover enters only through the collective record. Nothing found so far says that fiscal receipts fill it automatically.
3. No `requestId` was seen on any VAT record operation. After an unclear outcome, look for the record before sending again.
4. `0` is an amount and `null` means "not used". They are not interchangeable.
5. "Recorded" is `10` in VAT records and `20` in input VAT records. Use two separate types.

Deadlines and rules of the 2027 regime are in `docs/compliance/VAT-2027.md` (branch `claude/project-thread-rmqkuv`), rows V-01 to V-22. They are not repeated here.

## Overview

| Record | Purpose | Interface | Read? |
|---|---|---|---|
| Collective (group) | Output VAT by totals, including retail | `/api/v2/publicApi/vat-recording/group` | Yes [2] |
| Individual | Output VAT per document outside e-invoices, such as internal invoices | `/api/v2/publicApi/vat-recording/individual` | Yes [1][2] |
| Input VAT | Deductible VAT per period | Separate host, `/api/v1/public-api/...` | Endpoints yes, amount fields no [3] |
| Notice to the recipient about input VAT | | Section 1.89 of [1] | Title only |
| Preliminary return | Built by SEF | Section 1.90 of [1] | Title only |
| Fiscalization data | | Section 1.87 of [1] | Title only |

## Collective and individual records

Prefix `/api/v2/publicApi`, header `ApiKey`. `VERIFIED*` [2].

| Operation | Group | Individual |
|---|---|---|
| List | GET `/vat-recording/group` | GET `/vat-recording/individual` |
| Read | GET `/vat-recording/group/{groupVatId}` | GET `/vatrecording/individual/{individualVatId}` |
| Create | POST `/vat-recording/group` | POST `/vat-recording/individual` |
| Correct | POST `/vat-recording/group/correction/{groupVatId}` | POST `/vat-recording/individual/correction/{individualVatId}` |
| Cancel | POST `/vat-recording/group/cancel/{groupVatId}` | POST `/vatrecording/individual/cancel/{individualVatId}` |

- Two individual paths are written `vatrecording` without the hyphen. This is probably a misprint, but only demo can settle it. Keep paths in configuration.
- Lists take optional `dateFrom` and `dateTo`, which filter by change date and not by tax period [1].
- Without `v2`, sections 1.29 to 1.36 of [1] describe the older interface. Section 1.29 is titled "until 1 September". Do not use it.
- A correction makes a new version. Cancelling cancels **all versions** of the record.
- The tables mark every field as optional, so the real mandatory fields are `UNKNOWN`.

### Group fields

| Group of fields | Names |
|---|---|
| Header | `year`, `vatPeriod`, `calculationNumber`, `relatedPartyIdentifier`, `recordingDate`, `statusChangeDate`, `vatRecordingStatus` |
| Supplies with consideration | `baseAmount20/10`, `calculatedVat20/10` |
| Supplies without consideration | `noChargeBaseAmount20/10`, `noChargeCalculatedVat20/10` |
| Advances | `prepaymentAmount20/10`, `prepaymentBaseAmount20/10`, `prepaymentCalculatedVat20/10` |
| Tourist services | `touristServicesBaseAmount20`, `touristServicesCalculatedVat20`, and advance versions |
| Used goods, art, antiques | `artAntiquesCollectibleGoods...20/10`, and advance versions. Table and example disagree on the names |
| Increases and reductions | `supplierTaxDebtorTurnover`, `receiverTaxDebtorTurnover`, `stornoSupplierTaxDebtorTurnover`, `stornoReceiverTaxDebtorTurnover` |

Each object in the last row has `increaseBaseAmount`, `increaseVat`, `reductionBaseAmount`, `reductionVat`, `prepaymentReductionBaseAmount` and `prepaymentReductionVat`, each for 20 and 10. `20/10` means two fields with those endings.

[2] dates from August 2024. Whether the group model changed for 2027 is `UNKNOWN`; the 4.x release notes must be checked.

### Individual fields

| Group of fields | Names |
|---|---|
| Header | `year`, `vatPeriod`, `calculationNumber`, `documentNumber`, `documentDirection`, `documentType`, `internalInvoiceOption`, `relatedPartyIdentifier` |
| Amount blocks for 10 and 20 | `noRealEstate`, `noChargeNoRealEstate`, `realEstate`, `noChargeRealEstate`; each has description, base and VAT |
| Advance | `prepaymentDate`, `basisForPrepayment` |
| Links | `relatedInvoiceOption`, `relatedInternalInvoiceOption`, `relatedVatRecords` (`documentNumber`, `internalInvoiceNumber`), `relatedVatRecordOutOfSystem`, `relatedInvoiceIssueDateFrom`, `relatedInvoiceIssueDateTo`, `internalInvoiceNumber` |
| Answer adds | `individualVatId`, `vatRecordingStatus`, `statusChangeDate`, `recordingDate`, `registrationCode`, `vatRegistrationCode`, `totalCalculatedVat`, `createdUtc` |

Rules `VERIFIED*` [1]: a used block needs all three of its fields; real estate and other supplies cannot be mixed in one record; links use the document number, not the record number.

### Enumerations

| Type | Values |
|---|---|
| VatPeriod | 1 to 12 months, 13 to 16 quarters |
| VatRecordingStatus | Draft 0, Recorded 10, Replaced 20, Cancelled 30 |
| DocumentDirection | Inbound 0, Outbound 1 |
| DocumentType | Invoice 380, CreditNote 381, DebitNote 383, PrepaymentInvoice 386, InternalAccountForTurnoverOfForeigner 400, OtherInternalStatement 401 |
| InternalInvoiceOption | None 0, Turnover 1, Prepayment 2, Increase 3, Reduction 4 |
| RelatedInvoiceOption | None 0, Invoice 1, Period 2, PrepaymentInvoice 3 |
| RelatedInternalInvoiceOption | None 0, InternalInvoiceForTurnover 1, InternalInvoiceForPrepayment 2 |

## Input VAT record

Hosts are in [API.md](API.md#environments-and-access). Header `apiKey`. `VERIFIED*` [3].

| Operation | Method and path under `/api/v1/public-api` | Parameters |
|---|---|---|
| Create | POST `/vat-deduction-record` | Body |
| Correct | POST `/vat-deduction-record/{id}` | Body; only status Recorded (20) |
| Read | GET `/vat-deduction-record/{id}` | |
| Find | GET `/vat-deduction-record` | `taxId`, and one of: `year`; `year` and `month`; `dateFrom` and `dateTo`; `vatDeductionRecordNumber`. Not before 2024 |
| Record analytics | GET `/vat-deduction-record/analytics` | `id`; CSV |
| System calculation | GET `/input-vat/system-calculation` | `TaxId`, `Year`, `VatPeriodRange`, `VatPeriod` |
| Period analytics | GET `/input-vat/analytics` | Same; CSV |
| Delete | DELETE `/vat-deduction-record/{id}` | **Demo only.** The adapter must not contain it |

Body: `VatDeductionRecordNumber`, `TaxId`, `Year`, `VatPeriodRange` (Monthly 1, Quarterly 4), `VatPeriod` (1 to 16), and five objects, all marked mandatory: `TurnoverAsSupplier`, `TurnoverAsRecipient`, `VatForImport`, `VatPaidToFarmer`, `CorrectionOfDeductibleVat`. Optional `GetAnalyticalBreakdown` works only from certain days of the month. Fields inside the five objects were not read.

For periods after 01.07.2025 SEF calculates the `Invoice_Base` fields in parts 1.4 and 1.6 itself and ignores values sent by us.

`PROPOSED` use: get the system calculation, compare it with our incoming invoice book, show differences to the accountant, and send only after approval. Never copy the system values without comparison.

## Preliminary return

**Resolved:** `VAT-2027.md` says no API specification was found. The general API document of 31.07.2026 does contain one: section 1.90, "Preparing a new preliminary tax return". The same section is 2.90 in the technical instruction of 01.10.2026 (`VERIFIED*` from the tables of contents).

**Not resolved:** method, path, fields, states, errors, and whether *delivery* to the Tax Administration is possible through the API or only preparation. The title mentions only preparation.

The rules the adapter must respect are V-01 and V-04 to V-09. Consequences (`PROPOSED`):

- Preparing cancels the previous version, so it is never retried automatically after an unclear outcome. Read first.
- Preparing and delivering are deliberate actions of an authorised person, never a scheduled job.
- Data is as of the previous day. Corrections must finish a day earlier, except input VAT (see `VAT-2027.md`).
- Store every prepared version with its time, and compare it with our books.

## Fiscalization data

Section 1.87 is titled "API for direct access to fiscalization management system data". Contents not read. It could provide an independent check of shop turnover against the collective record (`HYPOTHESIS`). Do not design on it yet.

## Preventing duplicate records (`PROPOSED`)

1. `calculationNumber` and `VatDeductionRecordNumber` come from one company-wide series, stored before sending. Numbers must be unique across all SEF users under one tax number (V-16).
2. After an unclear create: list or find, match by number, year and period. If found, store its ID and compare amounts. If a complete successful search finds nothing, send again. If the search fails, wait.
3. After an unclear correction or cancellation: read the status and amounts before repeating. A repeated correction may create another version.
4. At most one active collective record per period unless the accountant decides otherwise.

| Failure | Action |
|---|---|
| Timeout on create | Rule 2 |
| Night window close to a deadline | Aim to finish well before; alert if a period has no confirmed record |
| Amounts in SEF differ from ours | Block preparation of the return, inform the accountant |
| Shop data incomplete because a VPN link is down | Do not send a partial total; show the missing shops |
| Two people send for the same period | Lock per company, period and record type |

## Where the data comes from (`PROPOSED`, accountant confirms)

| Business event | SEF record |
|---|---|
| Shop sale with fiscal receipt | Collective |
| Shop sale to a corporate card holder | E-invoice; must be left out of the collective total if the accountant confirms |
| Wholesale invoice | E-invoice, no VAT record |
| Shop advance and its later final receipt | Collective: advance fields, then supply and reduction. **Exact fields must be confirmed; advances are common here** |
| Return in a shop | Collective, reduction fields |
| Purchase where we owe the VAT | Individual |

Legacy ACIS has tables for collective and individual records (`SEF_ZBIRNA_EVID`, `SEF_POJEDIN_EVIDENCIJA`) and for recipient notices (`SEF_OBAVESTENJE_OPP`). No table for input VAT records or the preliminary return is evident among the SEF tables in the catalogue. The separate SEF database was not delivered (U-06), so this proves nothing about ACIS as a whole.

## Open questions

| Question | Who answers |
|---|---|
| Is delivery of the preliminary return possible through the API? | Read 1.90; SEF support |
| Advance, final receipt and return: which fields? | Accountant |
| Corporate card sales and the collective total | Accountant, Tax Administration |
| Mandatory fields, changes for 2027 | SEF support, release notes |
| Are records sent by ACIS today, or typed in? | Owner, Art Computer |

## Not checked

Sections 1.41 to 1.90 of [1]; nested input VAT fields; release notes 4.0 to 4.3; the [form instruction](https://www.efaktura.gov.rs/extfile/sr/11548/Упутство_ППП%20ПДВ_310726_.pdf) and [sources of Annex 1](https://www.efaktura.gov.rs/extfile/sr/11512/ППП%20ПДВ_Прилог%201%20_Извори.pdf), both linked from [the official page](https://www.efaktura.gov.rs/tekst/11500/preliminarna-poreska-prijava-pdv.php); the [JSON examples](https://efaktura.gov.rs/tekst/4092/primeri-json-fajlova-za-pojedinacne-evidencije-obracuna-pdv.php). The official Annex 1 sources should be the first of these to read: they decide the mapping.

## Sources

Official (Z), read 2026-12-23.

1. [API documentation, 31.07.2026](https://www.efaktura.gov.rs/extfile/sr/8682/API%20dokumentacija_31_07_2026.pdf)
2. [API for VAT records, 11.08.2024](https://www.efaktura.gov.rs/extfile/sr/6342/API%20EEO%20PDV%2011082024.pdf)
3. [API for input VAT, 30.04.2026](https://www.efaktura.gov.rs/extfile/sr/8685/API%20EPP%20verzija%2030.04.2026.pdf)
