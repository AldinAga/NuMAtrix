# SEF VAT records, input VAT and preliminary return

TASK-0005-004. Read 2026-12-23 in the originals listed below. Labels as in [API.md](API.md); a row without a label is `VERIFIED` in the source beside it.

**A developer must not get wrong:**

1. From 2027 SEF builds the preliminary return from what it holds. Nobody can edit it; errors are corrected at the source.
2. Shop turnover enters only through the collective record. The fiscalization data in SEF covers corporate cards and public bodies only.
3. A reduction or storno of an S20 or S10 **e-invoice** does not lower the return by itself. It must be entered in the collective record.
4. There is one collective record per period, only for a finished period, with a number of at least two characters.
5. `0` is an amount, `null` means "not used". "Recorded" is `10` in VAT records and `20` in input VAT.

Rules of the 2027 regime are in `docs/compliance/VAT-2027.md` (branch `claude/project-thread-rmqkuv`), rows V-01 to V-22.

## Deadlines and hours

| Action | When | Source |
|---|---|---|
| Collective record | After the period ends, to the **12th** of the next month | [3] Art. 4, [4] Art. 18 |
| Individual record | Also during the period, to the 12th | [4] Art. 18 |
| Input VAT, first recording | To the 12th, 09:00 to 24:00. Automatic values are those of the day before, after the 10th those of the 10th. Later only correction | [4] Art. 28a, 28d, 28đ |
| Preliminary return | Within the time for the tax return, 09:00 to 24:00, with data of the day before | [4] Art. 29, 29a |
| Deadline falls in an outage | Next working day after restoration | [4] Art. 30 |

## Collective and individual records

Prefix `/api/v2/publicApi`, header `ApiKey` ([1] 1.37 to 1.57).

| Operation | Group | Individual |
|---|---|---|
| List | GET `/vat-recording/group` | GET `/vat-recording/individual` |
| Read | GET `/vat-recording/group/{id}` | GET `/vatrecording/individual/{id}` |
| Create | POST `/vat-recording/group` | POST `/vat-recording/individual` |
| Correct | POST `/vat-recording/group/correction/{id}` | POST `/vat-recording/individual/correction/{id}` |
| Storno | POST `/vat-recording/group/cancel/{id}` | POST `/vatrecording/individual/cancel/{id}` |
| PDF | GET `/vat-recording/group/{id}/pdf` | GET `/vat-recording/individual/{id}/pdf` |

- Two paths are written `vatrecording`, but their own examples use `vat-recording`. Use the hyphen, keep paths in configuration, check in demo.
- `dateFrom` and `dateTo` are mandatory for the group list and filter by **change date**, not by period.
- The schema names answer fields `groupVatId`, the example `GroupVatId`. Read names without regard to case.
- A correction makes a new version; storno annuls all versions. An individual record is corrected only for party, number and links; for wrong amounts storno it ([4] Art. 21).
- No `requestId` on any of these operations.
- Ignore sections 1.29 to 1.36: the interface before September 2024.

### Checks by SEF

| Check | Code | Source |
|---|---|---|
| A recorded collective record already exists for the period; the message names its number | `GroupVatRecordAlreadyExistsForTaxPeriod` | [2] 2.44, 2.46, since 01.04.2026 |
| Future period | `GroupVatRecordCannotSelectFutureTaxPeriod` | same |
| Current period | `GroupVatRecordCannotSelectCurrentTaxPeriod` | [5] 4.1.0 |
| Period in which VAT activity began or ended | `CannotSelectTaxPeriodForVatActivityStartDate`, `...EndDate` | [5] 4.1.0 |
| Record number shorter than two characters, both kinds | No code published | [5] 4.3.0 |

**Number:** all records under one tax number must have different numbers, also when several SEF users share it ([4] Art. 20b). Whether SEF refuses a repeated number is `UNKNOWN`: searched [1], [2], [4], [5].

### Group fields

| Block | Names |
|---|---|
| Header | `year`, `vatPeriod`, `calculationNumber`, `vatRecordingStatus`, dates. `relatedPartyIdentifier` is in the schema but not in the request |
| Supplies with consideration | `baseAmount20/10`, `calculatedVat20/10` |
| Supplies without consideration | `noChargeBaseAmount20/10`, `noChargeCalculatedVat20/10` |
| Advances | `prepaymentAmount20/10`, `prepaymentBaseAmount20/10`, `prepaymentCalculatedVat20/10` |
| Tourist services | `touristServicesBaseAmount20`, `touristServicesCalculatedVat20`, and advance versions |
| Used goods, art, antiques | `artAntiquesCollectibleGoods...20/10`, and advance versions. Schema and example disagree on the names |
| Increases and reductions | `supplierTaxDebtorTurnover`, `receiverTaxDebtorTurnover`: `increase`, `reduction`, `prepaymentReduction`, each `BaseAmount` and `Vat`, 20 and 10 |
| Storno | `stornoSupplierTaxDebtorTurnover`, `stornoReceiverTaxDebtorTurnover`: the same, and since 4.1.0 also `prepaymentIncrease` |

`20/10` means two fields with those endings.

### Individual fields

| Block | Names |
|---|---|
| Header | `year`, `vatPeriod`, `calculationNumber`, `documentNumber`, `documentDirection`, `documentType`, `internalInvoiceOption`, `relatedPartyIdentifier` |
| Amounts for 10 and 20 | `noRealEstate`, `noChargeNoRealEstate`, `realEstate`, `noChargeRealEstate`; a used block needs description, base and VAT |
| Advance | `prepaymentDate`, `basisForPrepayment` |
| Links | `relatedInvoiceOption`, `relatedInternalInvoiceOption`, `relatedVatRecords`, `relatedVatRecordOutOfSystem`, `relatedInvoiceIssueDateFrom/To`, `internalInvoiceNumber` |

Links use the document number, not the record number. A record that another one refers to cannot be annulled. New buildings and other supplies never share a record ([1] 1.37).

### Enumerations

| Type | Values |
|---|---|
| VatPeriod | 1 to 12 months, 13 to 16 quarters |
| VatRecordingStatus | Draft 0, Recorded 10, Replaced 20, Cancelled 30 |
| DocumentDirection | Inbound 0, Outbound 1 |
| DocumentType | 380, 381, 383, 386, InternalAccountForTurnoverOfForeigner 400, OtherInternalStatement 401 |
| InternalInvoiceOption | None 0, Turnover 1, Prepayment 2, Increase 3, Reduction 4 |
| RelatedInvoiceOption | None 0, Invoice 1, Period 2, PrepaymentInvoice 3 |
| RelatedInternalInvoiceOption | None 0, InternalInvoiceForTurnover 1, InternalInvoiceForPrepayment 2 |

## What feeds section 1 of the preliminary return

From the official source list [6] and [4] Art. 29a. E-invoices count **regardless of status**.

| Our event | E-invoice feeds it | Collective record needed |
|---|---|---|
| S20 or S10 invoice, increase | Yes: 1.2, 1.5 | No |
| S20 or S10 advance invoice | Yes: 1.8 | No |
| VAT on a final invoice after an advance | Yes, VAT **reduced by the advance** | No |
| S20 or S10 credit note, base and VAT | **No** | **Yes**, reduction: 1.6 |
| Reduction of an S20 or S10 advance | **No** | **Yes**, advance reduction: 1.9 |
| Storno of an S20 or S10 invoice or advance | **No** | **Yes**, storno block: 1.6, 1.9 |
| AE20 or AE10, also reductions and storno | Yes: 1.3 to 1.9 | No |
| Shop sale on a fiscal receipt | No e-invoice | Yes: 1.2 |
| Shop advance; its reduction or use | No e-invoice | Yes: 1.8; exact entry at final sale: accountant |

VAT may be reduced only in the period in which the seller holds the buyer's notice or proof ([4] Art. 22). So base and VAT of one credit note can fall in different periods.

## Input VAT record

Host `ppppdv` ([API.md](API.md#environments-and-access)), header `apiKey`, answers 200, 204, 400, 401 ([1] 1.88).

| Operation | Method and path under `/api/v1/public-api` | Parameters |
|---|---|---|
| Create | POST `/vat-deduction-record` | Body |
| Correct | POST `/vat-deduction-record/{id}` | Only status Recorded (20). Same day: the record changes. Later: the old one becomes Corrected (30), a new one gets a new ID and `ParentId` |
| Read, find | GET `/vat-deduction-record/{id}`, `/vat-deduction-record` | `taxId`, and `year`, `year` with `month`, dates, or `vatDeductionRecordNumber` |
| System values | GET `/input-vat/system-calculation` | `TaxId`, `Year`, `VatPeriodRange`, `VatPeriod`; nothing after the 12th |
| Analytics | GET `/vat-deduction-record/analytics`, `/input-vat/analytics` | CSV |
| Delete | DELETE `/vat-deduction-record/{id}` | **Demo only.** The adapter must not contain it |

Body: `VatDeductionRecordNumber`, `TaxId`, `Year`, `VatPeriodRange` (Monthly 1, Quarterly 4), `VatPeriod` and five objects:

| Object | Parts |
|---|---|
| `TurnoverAsSupplier` | 1.1 to 1.6, each split into `Invoice`, `FiscalInvoice`, `OtherInvoice` (reductions: other documents), `Total`, with `_Base` and `_Vat`, and `Deduction_Vat` |
| `TurnoverAsRecipient` | 2.1 to 2.6: internal invoices for foreigners and for VAT payers, total, deduction |
| `VatForImport`, `VatPaidToFarmer` | 3 and 4: paid and deductible VAT |
| `CorrectionOfDeductibleVat` | 5.1 increases, 5.2 reductions |

SEF fills `Invoice_*` in 1.1 and 1.2, and `Invoice_Base` in 1.4 and 1.6 for periods after 01.07.2025. In 1.3 and 1.5 our `Invoice_Vat` wins if sent. `PROPOSED`: compare the system values with our purchase book, show differences to the accountant, send only after approval.

## Notice to the supplier about input VAT

When a supplier reduces or annuls, **we as buyer** correct our deduction and send this notice; as seller we wait for the customer's notice before reducing VAT. POST `/api/publicApi/recipients-notice-on-input-vat/sender/send`; reading by ID, date range and PDF for `sender` and `recipient` ([1] 1.89). Fields: `noticeNumber` (unique), `totalVatAmount` above 0, origin, basis (`CreditNoteIssued`, `Storno`), related document, dates, recipient. A daily job matches received notices to open reductions (`PROPOSED`).

## Preliminary return

[1] 1.90 and [2] 2.90, path `/api/v1/public-api/pre-filed-vat-return`, host `ppppdv`:

| Operation | Method and path | Notes |
|---|---|---|
| Prepare | POST `?taxId=` | Body `Appendix2`: `EquipmentAmount`, `BuildingsAmount`, `InvestmentInBuildingsAmount` may be null; `TotalAmount` never null. Always the **previous** period |
| Find | GET `?TaxId=` and `Id`, dates, `Month`, `Year` | No status field |
| System values | GET `/system-calculation`, `/{id}/system-calculation` | Without preparing |
| Analytics | GET `/analytics`, `/analytics/position`, `/{id}/analytics`, `/{id}/analytics/position` | CSV with document number, SEF ID, source and amounts |

- **No operation delivers the return to the Tax Administration**, and the user guide shows no delivery step either. The rulebook requires delivery by an action in SEF (Art. 29b). `HYPOTHESIS`: user interface only.
- After delivery nothing new can be prepared that day; after filing or the deadline not at all (Art. 29b).
- Amounts are whole dinars, so compare with rounding.

`PROPOSED`: preparing and delivering are deliberate actions of an authorised person, never a scheduled job and never repeated blindly. Read `system-calculation` daily from the 1st, match the analytics to our books by SEF ID, and store each prepared version. Corrections of e-invoices must finish a day earlier; corrected VAT records count only if corrected **by the 12th** ([4] Art. 29a).

## Fiscalization data

[1] 1.87: GET `/api/publicApi/efiscalization/sales/fiscal-bill/{number}` or `/{yyyy-mm-dd}`; `purchase` instead of `sales` for receipts we received. It holds **only** receipts to corporate card holders and to public bodies, with status 0 available or 1 already on an e-invoice. It checks that corporate card receipts were invoiced. It **cannot** check shop turnover.

## Preventing duplicate records (`PROPOSED`)

1. `calculationNumber` and `VatDeductionRecordNumber` come from one company-wide series, stored before sending.
2. Before the **first** call and before every repeat: search by change date and compare number and period. Found and equal: store its ID. Another record for the period: MANUAL, a person decides on correction. Search failed: wait.
3. A first request that SEF processes late is harmless for the collective record: the second one is refused with `GroupVatRecordAlreadyExistsForTaxPeriod`. After that refusal search again and adopt our own record.
4. For **individual** records no such check exists. A late first request can double a record; only the daily comparison finds it.
5. Correction or storno unclear: read status and amounts first.

| Failure | Action |
|---|---|
| Amounts in SEF differ from ours | Block preparing, inform the accountant |
| A shop's data is missing because its link is down | Do not send a partial total; show the missing shops |
| Two people work on one period | Lock per company, period and record type |

## Corporate cards: count once

A receipt goes into the e-invoice, or into the collective record if no e-invoice was issued by the deadline ([4] Art. 25a). The collective total therefore excludes receipts already on an e-invoice. An e-invoice issued later for the same receipts counts twice unless the collective record is corrected (`HYPOTHESIS`, accountant).

## Legacy ACIS

Tables exist for collective and individual records (`SEF_ZBIRNA_EVID`, `SEF_POJEDIN_EVIDENCIJA`) and notices (`SEF_OBAVESTENJE_OPP`). None is evident for input VAT or the preliminary return. The separate SEF database was not delivered (U-06), so this proves nothing about ACIS as a whole.

## Open questions

| Question | Who answers |
|---|---|
| Delivery of the return: only in the user interface? | SEF support |
| Shop advance, final receipt and return: which collective fields? | Accountant |
| Is a repeated record number refused? Mandatory fields? | Demo |
| Late corporate card e-invoice after the collective record | Accountant, Tax Administration |
| Does ACIS send records today, or are they typed in? | Owner, Art Computer |

## Not checked

The VAT Act and VAT rulebook (not in the corpus); the [JSON examples](https://efaktura.gov.rs/tekst/4092/primeri-json-fajlova-za-pojedinacne-evidencije-obracuna-pdv.php); any behaviour in demo.

## Sources

Official (Z), read 2026-12-23.

1. [API documentation, 31.07.2026](https://www.efaktura.gov.rs/extfile/sr/8682/API%20dokumentacija_31_07_2026.pdf); it repeats the [VAT record API](https://www.efaktura.gov.rs/extfile/sr/6342/API%20EEO%20PDV%2011082024.pdf) and the [input VAT API](https://www.efaktura.gov.rs/extfile/sr/8685/API%20EPP%20verzija%2030.04.2026.pdf)
2. [Internal technical instruction, 01.10.2026](https://efaktura.gov.rs/extfile/sr/8679/СЕФ%2001%20okt%202026.pdf)
3. Act on electronic invoicing, to 80/2026, document 11026 on efaktura.gov.rs
4. [Rulebook on electronic invoicing, to 129/2026](https://www.efaktura.gov.rs/tekst/11719/pravilnik-o-izmenama-i-dopunama-pef-18122026.php)
5. Release notes 4.1.0 and 4.3.0, listed in [API.md](API.md#sources)
6. [Sources of Annex 1](https://www.efaktura.gov.rs/extfile/sr/11512/ППП%20ПДВ_Прилог%201%20_Извори.pdf), from [the official page](https://www.efaktura.gov.rs/tekst/11500/preliminarna-poreska-prijava-pdv.php)
