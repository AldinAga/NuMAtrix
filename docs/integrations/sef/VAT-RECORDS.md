# SEF VAT records, input VAT and preliminary return

TASK-0005-004. Read 2026-12-23 in the originals listed below. Labels as in [API.md](API.md); a row without a label is `VERIFIED` in the source beside it.

**A developer must not get wrong:**

1. From 2027 SEF builds the preliminary return from what it holds. Nobody can edit it; errors are corrected at the source.
2. Shop turnover enters only through the collective record. The fiscalization data in SEF covers corporate cards and public bodies only.
3. A reduction or storno of an S20 or S10 **e-invoice** does not lower the return by itself. It must be entered in the collective record.
4. There is one collective record per period, only for a finished period, with a number of at least two characters.
5. `0` is an amount, `null` means "not used". "Recorded" is `10` in VAT records and `20` in input VAT.
6. **An annulled individual record of an invoice or advance still counts in the return.** Annulling it and making a new one doubles the VAT, unless the reversal is entered in the storno block of the collective record. Records of increases and reductions never enter the return directly.

Rules of the 2027 regime are in [VAT-2027.md](../../compliance/VAT-2027.md), rows V-01 to V-22.

## Deadlines and hours

| Action | When | Source |
|---|---|---|
| Collective record | After the period ends, to the **12th** of the next month | [3] Art. 4, [4] Art. 18 |
| Individual record | Also during the period, to the 12th | [4] Art. 18 |
| Input VAT, first recording | To the 12th, 09:00 to 24:00. Later only updating or correction | [4] Art. 28a, 28d, 28đ |
| Automatic input VAT values, start | From the day the **previous** period was recorded. From the 11th of the month after that period if it was not recorded, or its tax return was not filed on time | [4] Art. 28v |
| Automatic input VAT values, end | The day before the entry; after the 10th, the state of the 10th | [4] Art. 28v |
| Preliminary return | Within the time for the tax return, 09:00 to 24:00, with data of the day before | [4] Art. 29, 29a |
| Outage on the **last day** that prevented recording | At the latest the next working day after restoration. From 2027 this covers input VAT too, by the definition of the term | [4] Art. 30, [3] Art. 2(5a) |

The outage rule speaks of "електронско евидентирање ПДВ". From 1 January 2027 the Act defines that term as the VAT calculation, **input VAT** and their corrections; purchases from farmers follow from 1 July 2027 ([3] Art. 2(5a); 80/2026, Art. 7). The rule does not mention the preliminary return, and an outage on an earlier day moves nothing. The return takes the collective record "најкасније закључно са 12. даном" ([4] Art. 29a), and Art. 28d(2)(1) forbids a first recording of input VAT when the return is prepared after the deadline, without naming an outage. So whether a record entered later under the outage rule reaches the return is an open question. `PROPOSED`: finish by the 10th.

## Collective and individual records

### Which record, and when

| Our event | Record | Source |
|---|---|---|
| Supply or advance received, **for consideration**, buyer is a company or entrepreneur, we owe the VAT, no e-invoice showing VAT | **Individual**, supply. In practice: buyers who are not VAT payers, because VAT payers get an e-invoice | [3] Art. 4(4)(2), 4(6); [4] Art. 20a |
| The same, but a retail sale under the Fiscalization Act | Collective | [3] Art. 4(5); [4] Art. 20a |
| Purchase or advance paid where **we owe the VAT**, for example services from abroad | **Individual**, internal invoice; feeds section 2 of the return | [3] Art. 4(4)(1); [4] Art. 20, 29a |
| First transfer of new buildings, retail or not | **Individual** | [3] Art. 4(4)(3); [4] Art. 20a |
| Consumers, supplies without consideration, tourist and used goods schemes | Collective | [4] Art. 19, 20a |
| E-invoice showing VAT was issued, also without a duty to issue it | None, with the exception in the next row | [3] Art. 4(2), 4(6) |
| The same, where the e-invoice was mandatory and we use **cash accounting** ("систем наплате") | A record is still due for the VAT on the e-invoice whose liability does not arise in the period of that e-invoice. How to enter it: accountant | [3] Art. 4(2)(1); [4] Art. 17 |

**Increases and reductions** of both individual kinds are made as individual records and **also** entered in the collective record. Only the collective record carries them into the return: 1.5, 1.6 and 1.9 for supplies, 2.4, 2.5 and 2.8 for purchases ([4] Art. 22, 24, 29a; [6]). From the individual records the return takes only invoices and advances.

### Annulling an individual record

The return takes individual records of **invoices and advances** in status "евидентирано" **and "сторнирано"** ([4] Art. 29a). So the amounts of such a record stay in it after annulment, and the reversal goes into the storno block of the collective record of the corresponding period:

| Annulled record | Block | Certainty |
|---|---|---|
| Purchase (internal invoice) | `stornoReceiverTaxDebtorTurnover` | Expressly: [4] Art. 19, on item 10 |
| Supply | `stornoSupplierTaxDebtorTurnover` | Follows from [4] Art. 19(1)(9), 29a and [6]; no express sentence. Accountant confirms |

**Annulled increase or reduction record:** the return holds its amounts only if the collective record does ([4] Art. 24, 29a(1); [6] fields 1.5, 1.6, 1.9, 2.4, 2.5, 2.8). Purchases: [4] Art. 19(2) and 24 point to entering both the original amount and its reversal. Supplies: both or neither, never the reversal alone. A reversal alone would change the return by an amount that was never in it. The accountant confirms which.

Never annul and enter again without this step. After every annulment compare the system values of the return with our books (`PROPOSED`).

### Operations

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
- A correction makes a new version; storno annuls all versions. An individual record is corrected only for party, number and links; wrong amounts need storno and a new record ([4] Art. 21), **with the reversal in the collective record** as described above.
- No `requestId` on any of these operations.
- Ignore sections 1.29 to 1.36: the interface before September 2024.

### Checks by SEF

| Check | Code | Source |
|---|---|---|
| A recorded collective record already exists for the period; the message names its number | `GroupVatRecordAlreadyExistsForTaxPeriod` | [2] 2.44, 2.46, since 01.04.2026 |
| Future period | `GroupVatRecordCannotSelectFutureTaxPeriod` | same |
| Current period | `GroupVatRecordCannotSelectCurrentTaxPeriod` | [5] 4.1.0 |
| Future period, individual record | `IndividualVatRecordCannotSelectFutureTaxPeriod` | [2] 2.37, 2.40, since 01.04.2026 |
| Period in which VAT activity began or ended | `CannotSelectTaxPeriodForVatActivityStartDate`, `...EndDate` | [5] 4.1.0 |
| Record number shorter than two characters, both kinds | No code published | [5] 4.3.0 |

**Number:** when **several SEF users** share one tax number, all its collective and individual records must have different numbers ([4] Art. 20b). For a single user the article says nothing; always using unique numbers is `PROPOSED`. Whether SEF refuses a repeated number is `UNKNOWN`: searched [1], [2], [4], [5].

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
| Individual record of a supply or advance | No e-invoice; the record feeds 1.2 or 1.8 | Only for increase, reduction, storno |
| S20 or S10 credit note, base and VAT | **No** | **Yes**, reduction: 1.6 |
| Reduction of an S20 or S10 advance | **No** | **Yes**, advance reduction: 1.9 |
| Storno of an S20 or S10 invoice, debit note or advance | **No** | **Yes**, storno block, reduction: 1.6, for an advance 1.9 |
| Storno of an S20 or S10 **credit note** | **No** | **Yes**, storno block, **increase**: 1.5, for an advance 1.8 |
| AE20 or AE10, also reductions and storno | Yes: 1.3 to 1.9 | No |
| Shop sale on a fiscal receipt | No e-invoice | Yes: 1.2 |
| Shop advance | No e-invoice | Yes: 1.8, VAT in the period of payment |
| Final shop sale after an advance | No e-invoice | Yes: 1.2, only the **difference** in VAT, in the period of supply ([4] Art. 25). Which base to enter: accountant |
| Shop advance returned | No e-invoice | Yes, advance reduction: 1.9 |
| Shop sale returned (Refund receipt) | No e-invoice | Yes, reduction: 1.6. Base in the period of the reduction, VAT when its conditions are met ([4] Art. 22) |

For a **reduction**, the base is reduced in the period of the reduction. The VAT is reduced for a period if the conditions are met by the day before the tax return for it is filed, and at the latest by the 10th of the next month (VAT Act, Art. 21(12); [4] Art. 22). So the two can fall in different periods. For a **storno of an invoice**, the same time limit applies to both base and VAT; the VAT also needs a new invoice where one is required, and a notice from a buyer who is a VAT payer or entitled to a VAT refund (VAT Act, Art. 44(2)). Conditions for a reduction:

| Buyer | Condition for reducing VAT |
|---|---|
| VAT payer | The seller holds the buyer's notice about input VAT |
| Not a VAT payer | The document on reduction, **confirmed by the buyer where that is prescribed**. If it went through SEF, acceptance there is the confirmation; otherwise it is confirmed outside SEF (Art. 22(5) to (7)). The seller also needs proof of the reduction and, if the buyer is entitled to a VAT refund, a notice that no refund was or will be claimed (VAT Act, Art. 21(5)) |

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

When a supplier reduces or annuls, **we as buyer** correct our deduction and send this notice; as seller we wait for the notice of a customer who is a VAT payer. The notice **may** go through SEF ([4] Art. 22(3)), so one received outside SEF must be enterable too. POST `/api/publicApi/recipients-notice-on-input-vat/sender/send`; reading by ID, date range and PDF for `sender` and `recipient` ([1] 1.89). Fields: `noticeNumber` (unique), `totalVatAmount` above 0, origin, basis (`CreditNoteIssued`, `Storno`), related document, dates, recipient. A daily job matches received notices to open reductions, and reads GET `.../sender/mistake-status`, which returns our notices in status "Грешка у слању"; each one goes to a person (`PROPOSED`).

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

`PROPOSED`: preparing and delivering are deliberate actions of an authorised person, never a scheduled job and never repeated blindly. Read `system-calculation` daily from the 1st, match the analytics to our books by SEF ID, and store each prepared version. E-invoices must be issued or annulled at least a day earlier. Input VAT is the exception: on the day of preparing it is recorded, updated or corrected, after the 12th only updated or corrected ([4] Art. 28d). This holds only **before the return is delivered**: after delivery neither is possible that day. From the day after the tax return was filed, or after its deadline passed without filing, only correction remains (Art. 28d(2), points 2 to 4). Corrected VAT records count only if corrected **by the 12th** ([4] Art. 29a).

## Fiscalization data

[1] 1.87: GET `/api/publicApi/efiscalization/sales/fiscal-bill/{number}` or `/{yyyy-mm-dd}`; `purchase` instead of `sales` for receipts we received. It holds **only** receipts to corporate card holders paid as "Ваучер", and to public bodies paid as "Ваучер" or "Остало" ([2] 2.87), with status 0 available or 1 already on an e-invoice. **A wrong payment type on the receipt hides it here**, so compare the list with our own card sales. It checks that corporate card receipts were invoiced. It **cannot** check shop turnover.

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

A **corporate card** is issued by the seller itself under a written contract with the holder, and the debt is settled per calendar month or a shorter period within it ([7] Art. 2a). A bank card, also one in a company's name, is not issued by the seller and is an ordinary payment.

A receipt goes into the e-invoice, or into the collective record if no e-invoice was issued by the deadline ([4] Art. 25a). The collective total therefore excludes receipts already on an e-invoice. An e-invoice issued later for the same receipts counts twice unless the collective record is corrected (`HYPOTHESIS`, accountant).

## Legacy ACIS

Tables exist for collective and individual records (`SEF_ZBIRNA_EVID`, `SEF_POJEDIN_EVIDENCIJA`) and notices (`SEF_OBAVESTENJE_OPP`). None is evident for input VAT or the preliminary return. The separate SEF database was not delivered (U-06), so this proves nothing about ACIS as a whole.

## Open questions

| Question | Who answers |
|---|---|
| Delivery of the return: only in the user interface? | SEF support |
| Final shop sale after an advance: which base goes beside the VAT difference? | Accountant |
| Reversal of an annulled individual **supply** record in the storno block | Accountant |
| Annulled increase or reduction record: original and reversal in the collective record, or neither? | Accountant |
| Does the company use cash accounting? If so, which record takes the VAT whose liability has not arisen, and when? | Accountant |
| Does a collective record entered under the outage rule after the 12th enter the preliminary return? Does the same hold for input VAT, against Art. 28d(2)(1)? Does the time for the return move? | Ministry of Finance |
| Is a repeated record number refused? Mandatory fields? | Demo |
| Late corporate card e-invoice after the collective record | Accountant, Tax Administration |
| Does ACIS send records today, or are they typed in? | Owner, Art Computer |

## Not checked

The VAT Act and VAT rulebook, except VAT Act Art. 21 and 44, read 2026-12-26 at the publisher ([VAT-2027.md](../../compliance/VAT-2027.md), source 1); the [JSON examples](https://efaktura.gov.rs/tekst/4092/primeri-json-fajlova-za-pojedinacne-evidencije-obracuna-pdv.php); any behaviour in demo.

## Sources

Official (Z), read 2026-12-23.

1. [API documentation, 31.07.2026](https://www.efaktura.gov.rs/extfile/sr/8682/API%20dokumentacija_31_07_2026.pdf); it repeats the [VAT record API](https://www.efaktura.gov.rs/extfile/sr/6342/API%20EEO%20PDV%2011082024.pdf) and the [input VAT API](https://www.efaktura.gov.rs/extfile/sr/8685/API%20EPP%20verzija%2030.04.2026.pdf)
2. [Internal technical instruction, 01.10.2026](https://efaktura.gov.rs/extfile/sr/8679/СЕФ%2001%20okt%202026.pdf)
3. Act on electronic invoicing, to 80/2026, document 11026 on efaktura.gov.rs
4. [Rulebook on electronic invoicing, to 129/2026](https://www.efaktura.gov.rs/tekst/11719/pravilnik-o-izmenama-i-dopunama-pef-18122026.php)
5. Release notes 4.1.0 and 4.3.0, listed in [API.md](API.md#sources)
6. [Sources of Annex 1](https://www.efaktura.gov.rs/extfile/sr/11512/ППП%20ПДВ_Прилог%201%20_Извори.pdf), from [the official page](https://www.efaktura.gov.rs/tekst/11500/preliminarna-poreska-prijava-pdv.php)
7. [Rulebook on receipt and transaction types](https://www.purs.gov.rs/upload/media/2025/2/4/376528/Pravilnikovrstamafiskalnihraunatipovimatransakcija.pdf)
