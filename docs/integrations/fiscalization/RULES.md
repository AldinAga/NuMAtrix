# Fiscal receipt rules and approval paths

**TASK-0005-001. Status: draft, for review.** Checked against the original texts on 2026-12-23. Technical reading, not legal advice.

What a developer must not get wrong:

1. Every retail sale and retail advance gets a fiscal receipt at the moment it happens. Only an advance paid **by bank transfer** may wait until the next working day.
2. At delivery, first issue Advance-Refund for the open balance of the advances (all advances minus what was already refunded, section 6), then Sale-Sale that refers to it. The final receipt shows the full value, but its payment lines hold only what is paid **now**.
3. Ask for the buyer's tax number **before** issuing. A receipt without it can be replaced only immediately after the sale, never later.
4. A wrong receipt is never edited. It is cancelled by a full refund that carries the **seller's own** tax number. Even a reprint is a new signed document (Copy).
5. Each shop needs a **local** processor. Tax rates, tax amounts and the QR code come from the processor and are printed unchanged.

Source marks: **Z** official body, **T** publisher's text, **S** secondary; `[n]` is the source list. `VERIFIED` means read in the original text. Page numbers of [3] and [4] are the printed ones. PP, PR, AP, AR, KP, KR are the official marks: П = Промет, А = Аванс, К = Копија, then П = Продаја or Р = Рефундација.

Related: [PFR-PROTOCOL.md](PFR-PROTOCOL.md) (fields, states, errors), [SECURITY-ELEMENT.md](SECURITY-ELEMENT.md) (card), [regulatory baseline](../../compliance/REGULATORY-BASELINE.md), `../sef/` (e-invoices), VAT from 2027 in `docs/compliance/VAT-2027.md` (another branch).

## 1. Who, when, with what

| ID | Rule | Source | Label |
|---|---|---|---|
| FR-01 | Every single retail sale is recorded, whatever the payment method, including advances | Act 4(2) [1] | VERIFIED |
| FR-02 | Retail is every supply to individuals **and** every supply in a retail object, also to a company | Act 3(2) [1] | VERIFIED |
| FR-03 | So a company buying in a shop gets a fiscal receipt, with its PIB | Act 3(2), 5(2)5 [1] | VERIFIED |
| FR-04 | A supply outside a retail object to a company or sole proprietor, and an advance for it, is not retail | Act 3(3) [1] | VERIFIED |
| FR-05 | A retail object is any premises used **primarily** for individuals, and also the **registered seat of a seller who sells retail online** | Act 3(4) [1] | VERIFIED |
| FR-06 | The receipt is issued at the moment of the supply or advance, with approved components | Act 6(1) [1] | VERIFIED |
| FR-07 | Each premises has at least one working device with its own processor. Exceptions: sellers trading only online, and sale of own used movable assets | Act 6(4) [1] | VERIFIED |
| FR-08 | The seller checks approval before first use and is responsible for use and maintenance | Act 6(5), 6(8) [1] | VERIFIED |
| FR-09 | Exempt activities are listed by decree. A mixed business records everything else | Act 4(3)-(4) [1]; [4] pp. 4-6 | VERIFIED |

- An individual buying at the factory or warehouse is retail; a company supplied from there is not, unless the place primarily serves individuals.
- FR-05 may turn a **company's web order** into retail. HYPOTHESIS, accountant.
- FR-07 puts the L-PFR in each shop, so a VPN failure must not stop issuing (PROPOSED; supports R-10).

## 2. Receipt type x transaction type

| | Sale (Продаја) | Refund (Рефундација) | Fiscal |
|---|---|---|---|
| **Промет** (PP, PR) | Goods or service supplied | Money or goods returned, exchange, or cancelling a mistake | **Yes** |
| **Аванс** (AP, AR) | Money received for a later retail supply | Advance returned, closed at delivery, or cancelled | **Yes** |
| **Копија** (KP, KR) | Copy of an issued receipt | Copy of a refund | No |
| **Предрачун** | Offer before a sale or advance | Reversal of an offer | No |
| **Обука** | Staff training, device test | The same | No |

- Definitions: [2] Art. 2 and 3; combinations: [3] 7.2.3. VERIFIED.
- What may refer to what (help table [5] "Референтни број", read by cell colour): PR only to a PP; Proforma-Refund to Proforma-Sale; Training-Refund to Training-Sale; KP to PP or AP; KR to PR or AR. All mandatory. Sections 6 and 7 cover the rest. VERIFIED.
- Non-fiscal documents carry КОПИЈА, ОБУКА or ПРЕДРАЧУН **and** ОВО НИЈЕ ФИСКАЛНИ РАЧУН, at least twice the size of the other text and not removable. [2] Art. 2(8)-(9), VERIFIED.
- A receipt issued without the security element is not a fiscal receipt. [6] Art. 2(2), VERIFIED.

## 3. Content and order of the receipt

Required data: Act 5(2) [1]. Order of lines: [3] section 7.4.2, questions 16.1 to 16.14 (pp. 25-28), and the complete examples on pp. 41-51. All VERIFIED on the rendered pages.

| # | Line, as printed in the official samples | When | Origin | Source in [3] |
|---|---|---|---|---|
| 0 | Free space (logo, greeting) | Optional | ESIR | 16, intro |
| 1 | `======== ФИСКАЛНИ РАЧУН ========` | Always | ESIR | 16.1 |
| 2 | PIB, seller name, place of sale, address, town: five lines | Always | PFR | 16.2 |
| 3 | `Касир:` | Always in the questionnaire; optional in [5] | ESIR | 16.3 |
| 4 | `ИД купца:` | If the buyer is identified | ESIR | 16.4 |
| 5 | `Опционо поље купца:` | If used, only together with line 4 | ESIR | 16.4 |
| 6 | `ЕСИР број:` approval number/software version | Always | ESIR | 16.5 |
| 7 | `ЕСИР време:` (may be renamed `Уплаћено на дан`) | AP with an earlier payment date | ESIR | 16.5, p. 43 |
| 8 | `Реф. број:` PFR number of the earlier receipt | Section 6 and 7 | ESIR | 16.6 |
| 9 | `Реф. време:` PFR time of that receipt | Optional, only with line 8 | ESIR | pp. 44, 49 |
| 10 | `-------- ПРОМЕТ - ПРОДАЈА --------` | Always | Both | 16.7 |
| 11 | `Артикли`, line of `=` | Always | ESIR | 16.8 |
| 12 | Columns `Назив`, `Цена`, `Кол.`, `Укупно` | Always | ESIR | 16.8 |
| 13 | Item: name `/` unit `(` label `)`; below or beside it price, quantity, value | Always | ESIR | 16.8 |
| 14 | Line of `-`, then `Укупан износ:` | Always | PFR | 16.9, p. 41 |
| 15 | On a final receipt after advances: `Плаћено авансом:` and `ПДВ на аванс` | Printed only, not sent to the PFR | ESIR | p. 41 |
| 16 | One line per payment method, for example `Готовина:` | Always | ESIR | 16.9 |
| 17 | `Повраћај:` (change), or `Преостало за плаћање:` after advances | If any | `Повраћај`: PFR; `Преостало`: ESIR | 16.9, p. 41 |
| 18 | Only on copy, training, proforma: `ОВО НИЈЕ ФИСКАЛНИ РАЧУН` between lines of `=` | Double size | ESIR | 16.10, p. 50 |
| 19 | Line of `=`, columns `Ознака`, `Име`, `Стопа`, `Порез`, one line per label | Always | PFR | 16.9, p. 41 |
| 20 | Line of `-`, then `Укупан износ пореза:` | Always | PFR | 16.9 |
| 21 | Line of `=`, then `ПФР време:` | Always | PFR | 16.11 |
| 22 | `ПФР број рачуна:` | Always | PFR | 16.11 |
| 23 | `Бројач рачуна:` for example `53/60АП`, then line of `=` | Always | PFR | 16.11 |
| 24 | QR code, on an electronic receipt the link instead | Always | PFR | 16.12 |
| 25 | On KR only: `Потпис купца: ____` | Cash refund | ESIR | p. 50 |
| 26 | `======== КРАЈ ФИСКАЛНОГ РАЧУНА ========` | Always | ESIR | 16.13 |
| 27 | Advertising field: remarks, phone, last advance | Mandatory in section 6 | ESIR | 16.14 |

- The samples are "typical": the layout is free if it is clear and holds **all** elements ([3] 16, intro). The questionnaire labels the seller lines (`ПИБ:`, `Обвезник:`, `Место продаје:`, `Адреса:`, `Град:`); the full examples print them bare and centred. Print the PFR's journal text where possible (PROPOSED).
- On copy, training and proforma, lines 1 and 26 also read `ОВО НИЈЕ ФИСКАЛНИ РАЧУН` ([3] p. 50). The sample shows КОПИЈА only in line 10; Rulebook 2(8) wants it as a large remark too.
- The advance samples (p. 41) end without the word КРАЈ; use 16.13. Their tax total 178.273,31 is a misprint for 178.030,31.
- On refunds only the item value is negative. Totals, payments and tax are printed positive ([3] pp. 41, 44, 49).
- Time is `dd.mm.yyyy HH:mm:ss` ([2] Art. 7). QR is square, 40 to 50 mm, with no logo or picture ([2] Art. 10). Text is Serbian, Cyrillic and/or Latin; the receipt is issued in **one** copy ([2] Art. 13(5)-(6)).
- Added text needs a different, **smaller** font ([2] Art. 12). The official sample prints it larger; follow the Rulebook.
- Paper: rolls up to 80 mm and A4 ([3] 13); 58 mm or wider is advised [5].
- The unit is part of the item name. [3] 16.8 lets piece goods omit it, but Act 5(2)6 requires the unit: always print it. Price is after discount [5]. GTIN is optional; whether it must be **printed** is contradictory in the official test instructions [5].

### Tax labels

| Label | Printed name | Rate | Use | Source |
|---|---|---|---|---|
| Ђ | О-ПДВ | 20 % | General rate | [3] pp. 40-41 |
| Е | П-ПДВ | 10 % | Reduced rate | [3] pp. 40-41 |
| Г | not shown | 0 % | Exempt, with or without right of deduction | [3] pp. 40, 54 |
| А | not shown | 0 % | Seller outside VAT | [3] p. 40 |

VERIFIED. SEF also knows only these four, with 20, 10 and 0 ([8] 2.87). The official production list could not be read. Labels and rates come from SUF with their dates ([2] Art. 5); the A, Б, В, Г in [3] 12.2 are only an example. Map product to tax category in the ERP, and category to the processor's current label (PROPOSED).

## 4. Payment methods

[2] Art. 6(1), VERIFIED. Codes from [3] 10.7.

| Method | Code | When |
|---|---|---|
| Готовина | 1 | Notes and coins |
| Инстант плаћање | 6 | Instant credit transfer **at the point of sale** |
| Платна картица | 2 | Payment card |
| Чек | 3 | Cheque |
| Пренос на рачун | 4 | Paid by payment slip or transfer order |
| Ваучер | 5 | Voucher, internal cards; always for corporate cards |
| Друго безготовинско | 0 | Other lawful method, compensation; always for free supply |

- Several methods may be combined, each with its amount ([2] Art. 6(3)). This is **optional** for an ESIR ([3] 10.8), so check it before choosing one.
- **Goods taken now, invoice paid later by bank transfer:** the wording points to "Пренос на рачун", at full value, at the moment of supply. Instalments do not split the receipt ([7] receipts 7). No text names the method for a payment that has not happened yet: HYPOTHESIS, accountant.

## 5. Buyer identification

Complete tables, [3] section 9.8 (pp. 52-53) and the same in [5]. VERIFIED.

| Buyer ID | Content | Buyer ID | Content |
|---|---|---|---|
| `10:` | PIB, domestic legal entity | `22:` | EBS, foreigner resident in Serbia |
| `11:` | JMBG, self-employed individual | `23:` | Passport, domestic |
| `12:` | `PIB:JBKJS`, public funds user | `30:` | Passport, foreign |
| `13:` | Pensioner card code | `31:` | Diplomatic card |
| `14:` | PIB, farm as legal entity | `32:` to `35:` | Identity card MKD, MNE, ALB, BIH |
| `15:` | JMBG, self-employed farmer | `36:` | Identity card EU, CH, NO, IS |
| `16:` | BPG, farm number | `40:` | Foreign tax number (TIN) |
| `20:` / `21:` | Identity card / refugee card | | |

| Optional field | Content | Optional field | Content |
|---|---|---|---|
| `20:` / `21:` | Form number SNPDV / LNPDV (diplomats) | `33:` | IPPO-PDV |
| `30:` | PPO-PDV certificate number | `50:` | Corporate card number, payment always Ваучер |
| `31:` / `32:` | ZPPO-PDV / MPPO-PDV | `60:` | `ddmmyyyy_ddmmyyyy`, summary refund for corporate cards |

| Item name prefix | Meaning |
|---|---|
| `00:` | Free supply |
| `10:` `11:` `12:` `13:` | Advance at Ђ, Е, Г, А |
| `20:` `21:` `22:` `23:` | Single-purpose voucher at Ђ, Е, Г, А |
| `30:` to `34:` | Buildings, not relevant here |

- The PIB of a company or sole proprietor is mandatory on every receipt type. Act 5(2)5 [1]; [7] receipts 4. VERIFIED.
- **Forgotten PIB:** the receipt may be cancelled and reissued only *immediately* after the sale. Later, a new receipt with buyer ID counts as invalid and falls under the fines of Act Art. 15. [3] p. 45, [4] p. 27, VERIFIED. The till must ask "company?" before payment (PROPOSED).
- `10:` with the seller's own PIB marks a cancelled mistake (section 7).
- Cash refund to an individual: identity card or other document number. JMBG is not entered for this ([4] p. 31). Do not copy the number to customer data (PROPOSED). Legal basis and period for keeping it on the receipt and the signed KR: lawyer.

## 6. Advance to final receipt

| Step | Rule | Source | Label |
|---|---|---|---|
| Moment, cash or card | At once | Act 6(1) [1] | VERIFIED |
| Moment, bank transfer | At latest the next working day after the money arrives. The payment date goes into `ЕСИР време` | [2] Art. 11(4)-(5); [3] 9.2 | VERIFIED |
| Item | One line per rate, `10: Аванс (Ђ)` and so on, quantity 1, price = gross advance for that rate | [3] 9.1.1 | VERIFIED |
| Several rates | Split the advance in the proportion of the order | [7] receipts 18 | VERIFIED |
| Next advance | Refers to the previous AP. If the last receipt of the chain is an AR (part of the advance already closed or returned), it refers to that AR: AP1 < AP2 < AR1 < AP3 < AR2 < PP | [3] 9.1.1; [5] "Референтни број", cases 2 and 3 | VERIFIED |
| Order lines on AP | In the advertising field, if the buyer asks | [3] 9.1.1 | VERIFIED |
| Closing, first | One AR for the **open balance**: all AP of the chain minus the AR already issued, cancelled receipts and the receipts that cancel them left out. Without an earlier AR that is the sum of all advances and it refers to the last AP; if an AR is the last receipt of the chain, the reference is open (question 4). Not given to the customer | [3] 9.1.1, 9.1.3, p. 41 | VERIFIED without an earlier AR; subtracting an earlier AR is PROPOSED |
| Closing, second | PP with all goods at full value, refers to the AR. The advertising field **must** show number and date of the last AP | [3] 9.1.1 | VERIFIED |
| Payment on AR | The sample repeats the method of the advances (`Пренос на рачун`) | [3] p. 41 | VERIFIED as example |
| Payment on PP | Only the amount paid now, by its real method. `Плаћено авансом`, `ПДВ на аванс` and `Преостало` are printed but not sent | [3] pp. 40-41 | VERIFIED as example |

Official samples ([3]):

| Sample | Advances | AR | PP value | Paid now |
|---|---|---|---|---|
| p. 41 | 2 x 1,750,000 (each 1,500,000 at Е, 250,000 at Ђ) | 3,500,000, VAT 356,060.60 | 6,800,000, VAT 678,787.88 | 3,300,000 by transfer |
| 9.1.3, p. 42 | 10,000 + 20,000 at Ђ from before e-fiscalization, then 15,000 + 10,000 as AP | 55,000 | 60,000 | 5,000 |

The first two are documents of the old system. The first AP refers to the last of them as `XXXXXXXX-XXXXXXXX-17`, where 17 is that document's number.

**Invented example.** One wardrobe, 120,000.00 RSD gross at 20 %.

| # | Receipt | Item | Gross | VAT | Payment sent | Reference | To customer |
|---|---|---|---|---|---|---|---|
| 0 | Proforma `P-1` | Wardrobe | 120,000.00 | 20,000.00 | | none | Yes, not fiscal |
| 1 | AP `A-1` | 10: Аванс (Ђ) | 30,000.00 | 5,000.00 | Card 30,000 | `P-1` (**open**, see below) | Yes |
| 2 | AP `A-2` | 10: Аванс (Ђ) | 50,000.00 | 8,333.33 | Transfer 50,000 | `A-1` | Yes |
| 3 | AR `AR-1` | 10: Аванс (Ђ) | 80,000.00 | 13,333.33 | Card 30,000, transfer 50,000 | `A-2` | **No** |
| 4 | PP `S-1` | Wardrobe | 120,000.00 | 20,000.00 | Cash 40,000 | `AR-1` | Yes, names `A-2` and its date |

Check: 30,000 + 50,000 + 40,000 = 120,000. VAT 5,000.00 + 8,333.33 - 13,333.33 + 20,000.00 = 20,000.00. Mirroring mixed methods in step 3 is PROPOSED; the samples have one method only.

Consequences and gaps:

- **Payment check (PROPOSED).** Payments may be lower than the total only on a PP that refers to the signed AR that **closed this order**: not a payout or a cancellation, and not used by another valid PP. Due = total of the PP - total of that AR, read from the store, never typed; without such an AR, due = total. The AR may not exceed the total or the open balance. The payments must reach the amount due; any excess is change and may come only from cash, on a Sale. On PR and AR the payments equal the total exactly.
- **Exception, open:** a refund (return or cancelled mistake) or copy of a PP that had an advance. Its payments are lower than its total and no original read says what to send: stop, nothing is sent. The duty to issue the receipt remains; the accountant decides before money is returned (question 16; [PFR-PROTOCOL.md](PFR-PROTOCOL.md) section 5).
- The AR of a closing moves no money, so keep it out of the cash count (PROPOSED).
- **Fully prepaid:** the sample shows "за уплату 0" ([3] 9.1.2). Which payment line is sent when nothing is due is UNKNOWN: ESIR vendor.
- **Partial delivery is contradictory.** [3] p. 43 says that at partial use of an advance one may repeatedly record "рачун Промет Рефундација са позивом на исти рачун Аванс Продаја". The text names PR; probably AR is meant (HYPOTHESIS), because the help forbids a PR to refer to an AP. The help, case 4, chains the refunds instead: AP < AR1 < AR2 < PP. Furniture is often delivered in parts, so ask the Tax Administration.
- Rulebook 11(1)2 says that PP refers to the advance receipt or receipts; [3] and [4] say to the AR. Follow [3]; the last AP is then in the advertising field.
- **Reference to the proforma.** On a PP: required by Rulebook 11(1)4, optional in [3] 16.6 and the help. Always send it (PROPOSED). On an AP: required by Rulebook 11(1)5 and [4] p. 25, but the help marks the cell grey, "не смете користити". So `P-1` on `A-1` stays **open** until the Tax Administration answers; keep it switchable.
- **Reference time selects the tax rates** (section 7). [3] 9.1.2-9.1.3 show it on AP and PP, while the help names only refunds and copies. On AP and PP send it unless the rates changed since the referenced receipt; then stop and ask the accountant (PROPOSED).
- An individual who paid the whole proforma may get PP straight away **at the moment of supply** ([7] receipts 16). If delivery is later, it is an advance.
- If step 3 succeeds and step 4 fails, the advance is closed without a final receipt. The ERP holds both as one task until step 4 is done (PROPOSED).

## 7. Refund, mistake, copy, free supply, voucher

All VERIFIED in the source given.

| Case | What to issue | Source |
|---|---|---|
| Return, all or part, money **handed back in cash** | PR with the returned items, buyer's document number, reference to the PP, payment Готовина. **Then KR** referring to that PR, signed by the buyer, kept by the cashier. If that PP had an advance, stop: section 6, open exception | [3] 9.6; [4] p. 31 |
| Return, money back to card or account | PR with reference. No KR, no document number. A company's PIB stays mandatory. If that PP had an advance, stop: section 6, open exception | [3] p. 50; [4] p. 31; [7] receipts 4 |
| Exchange of goods | Counts as refund; reference to the PP. The new goods need a new PP (inferred) | [2] Art. 3(3), 11(1)1 |
| Buyer withdraws, advance returned | AR, otherwise as the two rows above | [3] 9.6 |
| Wrong PP or AP | PR or AR with `10:` **seller's** PIB, reference to the wrong receipt, **all** its items, quantities and prices. Then a correct receipt. If that PP had an advance, stop: section 6, open exception | [3] 9.3 |
| Wrong PR or AR | Another PR or AR with the seller's PIB and reference to the wrong one, then a correct one referring to the PP or AP. **For a PR this conflicts with the help**, see below | [3] p. 44; [4] p. 26 |
| Mistake, business buyer | Also keep proof that the buyer was told. The seller's VAT may be reduced only under the VAT Act | [3] pp. 44-45 |
| Reprint, also from the ERP | KP or KR with reference to the original. A plain second print is not allowed. If that PP had an advance, stop: section 6, open exception | [2] Art. 13(5); [7] other 10 |
| Free supply treated as sale | Item prefix `00:`, payment Друго безготовинско, remark in the advertising field | [3] 9.7 |
| Free samples and small gifts in usual quantity | Nothing | [3] 9.7 |
| Single-purpose voucher sold | PP with item `20:` or `21:`, one rate per receipt. No fiscal receipt when redeemed | [3] 9.5 |
| Another invoice is given beside the receipt | The fiscal receipt must quote its number | [2] Art. 11(2)-(3) |

- [5] calls the buyer ID mandatory on all refunds; the newer guide [4] exempts cashless ones from the document number. Follow [4]; a company's PIB is still required on every type ([7] receipts 4).
- KR and document number depend on cash **leaving the till**, not on the word Готовина: the AR of a closing and the cancellation of a mistake can also carry Готовина without any payout. [3] p. 50 ties the KR to money returned on the spot. The till asks "cash handed back?" (PROPOSED; ESIR vendor confirms).
- **Wrong PR:** [3] p. 44 cancels it with a second PR that refers to it; the help table lets a PR refer only to a PP. Ask the Tax Administration. An AR may refer to an AR in both texts. Such a cancelling PR or AR moves no money and no stock (PROPOSED).
- The last row matters for companies that get an invoice in the shop. The reference field takes PFR numbers, so where the number goes is UNKNOWN: ESIR vendor, accountant.
- Always send the reference time on refunds and copies. Without it the processor applies **today's** rates, which is wrong after a rate change ([5] "Ручно тестирање ЕСИР производа"). For AP and PP see section 6.

## 8. Corporate card, public buyers and SEF

A corporate card is one **issued by the seller** to establish what the buyer owes, under a written contract, settled per calendar month or shorter ([2] Art. 2a). A business card issued by a bank is not one; it is an ordinary payment card.

| Step | Rule | Source |
|---|---|---|
| Each sale | Only PP, never AP, even if already paid. `10:` buyer PIB, `50:` card number, payment **always Ваучер** | [2] Art. 2a(1); [3] 9.4 |
| Invoice | VAT invoice for the period, **not before** the fiscal receipts; an e-invoice through SEF for tax periods after 31.3.2026 | [2] Art. 2a(2); E-invoicing Act 3(2)1, 3(3), and Art. 11 of 109/2025 [8] |
| Summary refund | One PR: `10:` buyer PIB, `60:` period, payment Ваучер, reference to the **last** receipt of the period, items may be summed by rate | [3] pp. 46-47 |

- **Prepaid corporate card:** the Rulebook allows only PP, even when the money came earlier, but E-invoicing Act 3(2)1(1) names "примљени аванс за тај промет". How such an advance is documented: accountant.
- All VERIFIED except where stated. The Rulebook says the summary refund **may** be issued ("може"); [3] describes it as the procedure. It is not a return of goods and must not raise stock (PROPOSED). The accountant confirms turnover and VAT records.
- SEF finds these receipts by buyer PIB, card number and Ваучер. The e-invoice must list **every** receipt of the period (prefix `FISR:`), or SEF rejects it (SEF technical instruction of 1.10.2026, 2.87). VERIFIED.
- **A public-sector buyer in a shop** may ask for an e-invoice within 7 days of the retail sale (E-invoicing Act 3(2)1(2) [8]). VERIFIED. Such receipts carry `12:` and payment Ваучер or Друго безготовинско (same instruction, 2.87).
- If NUMANOVIĆ issues no such cards, only the public-sector rule applies. Owner to answer.

## 9. Online sale, delivery, courier

| ID | Rule | Source | Label |
|---|---|---|---|
| FR-20 | Only a seller who trades **exclusively** online issues the receipt in electronic form, with a link instead of the QR code | [2] Art. 13(3); [7] receipts 9 | VERIFIED |
| FR-21 | Everyone else issues it in print. It may be delivered electronically only with the buyer's consent | [2] Art. 13(1)-(2) | VERIFIED |
| FR-22 | Consent does not replace paper in a shop | Ministry opinion, November 2026 [9] T, number not given | REPORTED |
| FR-23 | NUMANOVIĆ has shops, so its web orders fall under FR-21 | From FR-20 | HYPOTHESIS, lawyer |
| FR-24 | Paid by card on the site before delivery: advance, issued **at once** and closed as in section 6. The next-working-day delay covers only payment by transfer order | Act 2(10), 3(1), 6(1) [1]; [2] Art. 11(4)-(5) | HYPOTHESIS, accountant |
| FR-25 | Own delivery, paid at the door: receipt at that moment, on a device registered as **mobile** premises, with the vehicle's registration mark in the form, and its own security element. The official help foresees an app with an L-PFR on the same device | [4] p. 11; [5] "ЕСИР" | VERIFIED that it is possible; choice open |
| FR-26 | Courier collects the cash | No official text found in [1] to [7]. Two commercial sites: the seller issues it at latest when handing over the parcel; one admits that the payment method has no official answer [10][11] S | UNKNOWN, Tax Administration |
| FR-27 | Shop and web sale in the **same** premises: one registration and one device are enough. Otherwise the type "даљинска трговина" at the registered seat | [7] premises 7; [4] p. 11 | VERIFIED |

Until FR-23 is answered, plan to pack a printed receipt with each delivery (PROPOSED).

## 10. End of day, connection loss, device failure, retention

| Topic | Rule | Source | Label |
|---|---|---|---|
| End of day | No daily or periodic report has to be printed | [4] p. 31 | VERIFIED |
| ERP at end of day | Compare sales with receipts, list unsent ones and open advance closings | | PROPOSED |
| Internet lost | Keep issuing on the local processor. Send at once when the connection returns, at latest **5 days** after each receipt | Act 8(2) [1] | VERIFIED |
| No internet at all | Local readout by the taxpayer or an inspector | [4] pp. 29-30 | VERIFIED |
| Device data | Kept in the device until transferred; no duty to keep it **there** afterwards | Act 8(5) [1] | VERIFIED |
| ESIR journal | Searchable list of at least the last 30 days | [3] 10.16 | VERIFIED |
| Retention in the ERP | No period in the fiscal texts read. Receipts can be verified online for 10 years ([7] receipts 6) | Accounting and tax law not read. Same question for signed KR slips and for proof that a business buyer was told of a cancellation | UNKNOWN, accountant |
| Device fails | A **spare device** may take over, with the security element of the broken one. As an additional option V-PFR may be used, "уз обавезу" of at least one L-PFR in the premises | [7] other 11 | VERIFIED |
| Only L-PFR or its card is down, selling on V-PFR | **Legal risk.** Act 6(4) requires a working device with its own processor in each premises; without one the fine is 300,000 to 2,000,000 RSD (Art. 15(1)4). The FAQ does not say whether a broken L-PFR still counts | Act 6(3)1, 6(4), 15(1)4 [1]; [7] other 11 | Rule VERIFIED; whether V-PFR may bridge the gap UNKNOWN: Tax Administration, lawyer |
| Everything fails | No emergency paper receipt exists in [1] to [7]; an ESIR may not issue without PFR data ([3] 9.1) | | VERIFIED as absence; stop selling is PROPOSED |

Keep in each shop a spare **L-PFR** with a spare security element, so that a failure does not leave the shop on V-PFR alone, and a V-PFR certificate for use only after that question is answered (PROPOSED). A card is valid only for its own premises ([6] Art. 2(3)).

## 11. Penalties and bans

Current Act [1], fines in RSD, VERIFIED.

| Breach | Legal entity | Responsible person | Article |
|---|---|---|---|
| Sale not recorded; missing data, or wrong data that affects the tax; unapproved device; no working device with its own processor in the premises; receipt not fiscalized, or not sent in real time while a connection exists | 300,000 to 2,000,000 | 20,000 to 150,000 | 15 |
| No proper security element; data from an outage not sent at once on reconnection, at latest within 5 days | 300,000 | 50,000 | 16 |
| Premises data missing or late | 200,000 | 30,000 | 17 |
| Supplying an unapproved device | 300,000 | 50,000 | 18 |
| Any other breach of the Act or its rulebooks | Order to correct within a set time. If missed: temporary ban on activity until it is corrected | | 13(1), (4), (5) |
| PIB temporarily withdrawn | The security element is taken by decision; no appeal | | 13(2)-(3) |

- Unrecorded sales also close that premises for 15 days, then 90 days, then one year, for repeats within 24 months. Art. 12(1)-(4).
- **New, Official Gazette 80/2026, published 31.8.2026, in force since 8.9.2026** (Art. 12(5)2 and 12(6)): a **one-year** ban, effective at once, for a receipt with a QR code that (a) was not generated by the e-fiscalization system, (b) does not lead to the Tax Administration's portal, (c) leads to a receipt for another sale, amount, date, item or taxpayer, or (d) is on a document later altered, combined or technically made. The ban applies at the **first** finding, as an exception to 12(2). Same wording in [1] and [12], both a publisher's text; not compared with the Official Gazette: lawyer confirms. Whether it closes one premises or the whole company is not stated: 12(4) limits bans to the premises only for irregularities under 12(1).

Consequence (PROPOSED): print only the QR code returned for that receipt. No placeholder, sample or cached QR code may reach a production printer. A reprint is a Copy with its own QR code. Other documents must not look like a receipt. Art. 18 matters if NexORIS is sold with its own ESIR.

## 12. Premises and security elements

| Duty | Deadline | Source |
|---|---|---|
| Register each premises on ePorezi (form ПГЈО) before using a device there | Before use; the mark comes within 3 days, usually the same day | Act 9(1) [1]; [4] pp. 9-13 |
| Report a change or a temporary closure | At least 24 hours before | Act 9(2); [4] p. 13 |
| Report a change outside your control | Within 24 hours of the change (Act 9(3)); [4] p. 13 counts from learning of it | Follow the Act |
| Move a shop | New ПГЈО for the new address, after 24 hours a new security element, then delete the old one | [7] premises 10 |
| Close a premises | Delete by ПГЈО, revoke and return the element. Form ЕП ИПП if other activity continues there | [4] pp. 14-19 |
| Order a security element | Made within 7 days | [6] Art. 6 |
| Renew an expiring element | Request in ESF, "Захтев за обнову", once the element is listed there; notice about 90 days before expiry (REPORTED). No new application beside it | [5] "Захтев за обнову"; SECURITY-ELEMENT.md section 1 |
| Apply for a **new** element instead | "Within 30 days before expiry". Certificates are valid 1 to 4 years | [6] Art. 7 |
| Theft, damage, destruction | Report within 3 days of the event | [6] Art. 8 |

- All VERIFIED except where stated. ПГЈО data: PIB, name, **name of the premises only** (no address, no activity), type (fixed; mobile, with the vehicle's registration mark; distance selling; vending machine), location, address, activity codes, start and closing dates, area in m², status ([4] pp. 11-13).
- The premises name is written into the security element. Changing it needs a new element ([4] p. 11), so fix the names before ordering.
- A fair stand is a mobile premises with its own element, reusable at later fairs. Each fair needs its change reports (start with name and address of the fair, and end), at least 24 hours before ([7] other 17).

## 13. Approval

Source: Technical Instruction [3], version **1.17** of 9.8.2024, unless noted.

| | (a) Use an approved ESIR | (b) Own ESIR |
|---|---|---|
| Who gets approval | The ESIR vendor | The company that develops it |
| Kind (7.2) | Transferable | Own use (**non-transferable**), or transferable to supply others |

Legal basis of own use: Act 6(9) applies 6(6)-(7) to a taxpayer who develops a device for its own business. A **supplier** must be a resident legal entity or sole proprietor with a PIB (Act 2(8)). VERIFIED.

**Requirement for (a):** the ESIR must be of the class **Напредни** (7.2.3). A **Основни** ESIR has no advances and cannot serve a furniture shop. Also check split payment (optional, 10.8), change of price (11.3), advertising field (16.14), A4 or roll (13) and data input by file (optional, 10.17).

**Does an ERP that feeds an approved ESIR need its own approval?**

- "Module of an ERP system" is an ESIR type (questionnaire 3.6), and [5] "ЕСИР" names part of an ERP as an example. An ERP that sends the request to the processor and issues the receipt **is** an ESIR. VERIFIED.
- An ESIR is the element "into which the taxpayer enters the data and from which the receipt is issued" (Act 2(5) [1]). The questionnaire foresees an ESIR that takes items, prices and quantities **from a file** (10.17), and its type "middleware" was removed in version 1.10 (p. 1). So an ERP that only hands over data and reads the result back is outside the definition. Well supported, but no text says so directly: **HYPOTHESIS**. Get it in writing.

**Procedure for (b)** (section 7)

1. Register on the developer environment and receive test certificates.
2. Choose kind and class, answer the questionnaire, attach documents and sample receipts. Own-use class: at least PP, and PR and KR with buyer ID.
3. Technical review; corrections and resubmission are possible.
4. Only after a positive result: approval request, administrative review, decision with the identification number (ИБ). Entry in the public register follows once the decision is final (7.8.2).

| Item | Stated |
|---|---|
| Documents | Product description and user manual; installation and configuration manual for the transferable kind. In Serbian; the own-use manual may be in English. The test page [5] says that own use needs no documentation, which contradicts the questionnaire |
| Duration | Decision within **15 days** of the approval request (section 3, 7.8.3). **No limit for the technical review** |
| Fee | None mentioned in [3], [4], [5] or [7]. UNKNOWN whether an administrative tax applies |
| Change | Any change of function or of receipt appearance is reported and goes through review and approval again, with new samples (7.9) |
| Withdrawal | Error not fixed in time, not adapted to new rules, product differs from the approved one, or on request (7.10). Use must stop by the date in the decision |

The printed ЕСИР број contains the software version, so every approved release changes the receipt. If (b) is ever chosen, make it a small separate program, so that ERP releases need no approval (PROPOSED).

**Recommendation (PROPOSED):** start with (a), as the baseline says. An own-use approval covers NUMANOVIĆ only; NexORIS for other customers needs the transferable kind. Keep the ESIR behind the adapter of ADR-0009.

## 14. Scenarios

For the mock in TASK-0005-007 now, and for the official test environment only after the owner approves. Invented data only.

| ID | Scenario | Expected receipts | Open point |
|---|---|---|---|
| S-01 | Shop sale, cash, with change | PP | |
| S-02 | Part cash and part card | PP, two payment lines | |
| S-03 | Company buys in a shop | PP with `10:` | |
| S-04 | Proforma, then sale; proforma, then advance | Proforma, PP referring to it; AP with and without the reference | AP to proforma |
| S-05 | One advance, delivery later | AP, AR, PP; payment on PP lower than its total | |
| S-06 | Two advances with different methods | Example in section 6 | Methods on AR |
| S-07 | Transfer received yesterday, recorded today | AP with ESIR time of yesterday | |
| S-08 | Advance returned in cash | AR with document number, KR signed | |
| S-09 | Part of the goods returned, cash | PR with those items and document number, KR signed | |
| S-10 | As S-09, money back to card | PR only | |
| S-11 | Wrong price found after issue | PR with seller's PIB and all items, new PP | |
| S-12 | Wrong advance amount | AR with seller's PIB, new AP | |
| S-13 | PIB forgotten, noticed at once / next day | Cancel and new PP / refused by the ERP | |
| S-14 | Reprint from the ERP | KP, marked as not fiscal, own QR code | |
| S-15 | Training mode | Training, marked as not fiscal | |
| S-16 | Corporate card, two sales, month end | Two PP (Ваучер), one e-invoice, one PR with `60:` | Section 8 |
| S-17 | Web order paid by card, delivered later | As S-05, printed | FR-23, FR-24 |
| S-18 | Web order, courier collects cash | Not defined | FR-26 |
| S-19 | Goods given free | PP, `00:`, Друго безготовинско, remark | |
| S-20 | Voucher sold, then redeemed | PP with `20:` at sale, none at redemption | |
| S-21 | Internet lost for two days | Issued locally, sent later, within 5 days | |
| S-22 | Failure between AR and PP | Task stays open, PP issued once | |
| S-23 | Rate changes between sale and return | PR with reference time, old rate | |
| S-24 | Rate changes between advance and delivery | AR with reference time; PP at the new rate? | Accountant |
| S-25 | Fully prepaid order | AP, AR, PP with nothing to pay | Payment line |
| S-26 | Order delivered in two parts | AP, AR1, PP1, AR2, PP2 | Reference of AR2: AP or AR1; [3] p. 43 even says PR |
| S-27 | Rate changes between first and second advance, or between AR and PP | The ERP stops before sending a reference time | Tax Administration, accountant |
| S-28 | Wrong PR found after issue | Second PR with seller's PIB referring to it, correct PR to the PP; no money or stock moved by the cancellation | Reference PR to PR |
| S-29 | New advance after a partial return of the advance, then closing | AP1, AR1, AP2 referring to AR1; the closing AR covers only the open balance | |
| S-30 | Final receipt after an advance: payment equal to the amount due, one para less, more by card, more in cash | Issued; refused; refused; issued with change | |
| S-31 | Refund and copy of a PP that had an advance | Stopped until question 16 is answered | |

## Open questions

| # | Question | Who |
|---|---|---|
| 1 | Web order from a company: retail, because of FR-05? | Accountant |
| 2 | Payment method when a company takes goods now and pays the invoice later | Accountant |
| 3 | Where the number of a parallel invoice goes on the fiscal receipt | ESIR vendor, accountant |
| 4 | References: AR at partial delivery ([3] p. 43 says PR, all to one AP; the help chains AR to AR); AP to a proforma (Rulebook requires, help forbids); PR cancelling a wrong PR ([3] p. 44 against the help). Also AR methods for mixed advances and the payment line of a fully prepaid PP | Tax Administration, ESIR vendor |
| 5 | FR-23, FR-24, FR-26: web card payment, printed receipt with web orders, courier cash | Tax Administration, accountant, lawyer |
| 6 | How long to keep receipts, journals, signed KR slips and proof that a business buyer was told of a cancellation? Legal basis and period for ID document numbers from refunds? | Accountant; lawyer for the last |
| 7 | Written answer: does an ERP feeding an approved ESIR need approval? Is there a fee? Typical length of the technical review? | Tax Administration, ESIR vendor |
| 8 | Does the one-year ban of 80/2026 close one premises or the whole company, given that 12(4) covers only 12(1)? Does the publisher's text match the Official Gazette? | Lawyer |
| 9 | Does NUMANOVIĆ issue its own corporate cards? Does it sell to public bodies in shops? | Owner |
| 10 | Which ESIR and L-PFR are in use (U-18), is the ESIR class Напредни, does each shop have a spare? | Owner, administrator |
| 11 | Does ACIS act as the ESIR or feed another one? Does it follow the closing of section 6 and issue KR at cash refunds? Can it reprint without a Copy? | Art Computer |
| 12 | May a shop sell on V-PFR while its only L-PFR or card is down? | Tax Administration, lawyer |
| 13 | How is an advance on a corporate card documented (Rulebook 2a against E-invoicing Act 3(2)1(1))? | Accountant |
| 14 | May AP and PP carry the reference time, and which rates apply if they changed since the referenced receipt? | Tax Administration, accountant |
| 15 | Is the KR required only when cash is handed back, also if an AR or a cancellation carries Готовина? | ESIR vendor |
| 16 | Which payments does a refund or copy of a PP carry if part of it was paid as an advance? | Tax Administration, accountant |

## Not checked

- Government decree 32/21 on the register and approval of devices (Act 6(10)): not among the saved originals, and the Ministry's file could not be read. It is the legal basis of section 13, so fee and deadlines remain open.
- Decree on exempt activities; [4] p. 36 lists changes up to 110/25. Rulebooks on premises data and on data transfer: only as reported in [4] and [7].
- The Ministry opinion of November 2026 in the original; only a publisher's report. Commercial pages [10][11] through WebFetch only.
- Amendment 80/2026 in the Official Gazette itself; only the publisher's text [1], [12].
- Production label list; the pictures of sample receipts in the online help.
- [7] partly quotes older versions of [2] and [3]; the newer text was followed.
- Nothing was sent to any official system, and no scenario was run.

## Sources

Originals saved and read 2026-12-23, except where WebFetch is stated.

1. [Act on Fiscalization, 153/2020, 96/2021, 138/2022, 80/2026, Paragraf](https://www.paragraf.rs/propisi/zakon-o-fiskalizaciji-republike-srbije.html) (T)
2. [Rulebook on receipt types, 31/21, 99/21, 10/22, 49/22, 50/22, 57/22, Tax Administration](https://www.purs.gov.rs/upload/media/2025/2/4/376528/Pravilnikovrstamafiskalnihraunatipovimatransakcija.pdf) (Z)
3. [Technical Instruction for review of ESIR and L-PFR, v1.17, 9.8.2024](https://www.purs.gov.rs/upload/media/2025/2/4/414144/Tehnickouputstvo-ESIRiliL-PFR.pdf) (Z)
4. Obligations of fiscalization taxpayers, February 2026, Tax Administration, media item 760611, linked from [purs.gov.rs](https://www.purs.gov.rs) (Z)
5. [Official help, version 3.6.13.0](https://tap.sandbox.suf.purs.gov.rs/Help) (Z), pages "Референтни број", "Референтно време", "Захтев за обнову", "ЕСИР", "Рачун са идентификацијом купца", "Креирање рачуна", "Ручно тестирање ЕСИР производа"
6. [Rulebook on the security element, 31/2021, 96/2021, Paragraf](https://www.paragraf.rs/propisi/pravilnik-o-uslovima-i-proceduri-izdavanja-i-nacinu-koriscenja-bezbednosnog-elementa.html) (T)
7. [Frequently asked questions, Tax Administration](https://www.purs.gov.rs/eFiskalizacija/odgovori_najcesca_pitanja.html) (Z); cited by group (premises, receipts, other) and number
8. E-invoicing Act consolidated to 80/2026, and SEF internal technical instruction of 1.10.2026, files 11026 and 8679 on [efaktura.gov.rs](https://www.efaktura.gov.rs/) (Z)
9. [Ministry opinion on printed receipts, Paragraf, 26.11.2026](https://www.paragraf.rs/dnevne-vesti/261126/261126-vest8.html) (T), WebFetch, stored copy of 23.12.2026
10. [Cash on delivery and the fiscal receipt, trek.rs, 26.8.2026](https://trek.rs/propisi/fiskalna-kasa-i-pouzece-kada-se-izdaje-racun/1242) (S), WebFetch
11. [Fiscalization of internet sales, epreduzetnik.rs](https://epreduzetnik.rs/fiskalizacija-internet-prodaje/) (S), WebFetch, stored copy of 22.12.2026
12. [Amendment of the Act, 80/2026, Paragraf](https://www.paragraf.rs/izmene_i_dopune/31082026-zakon-o-izmeni-i-dopuni-zakona-o-fiskalizaciji.html) (T)
