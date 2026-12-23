# Fiscal receipt rules and approval paths

**TASK-0005-001. Status: draft, incomplete.** Read 2026-12-23. Technical reading, not legal advice.

What a developer must not get wrong:

1. Every retail sale and every retail advance gets a fiscal receipt at the time it happens, whatever the payment method. Copy, training and proforma are never fiscal.
2. Money received before delivery is an **advance**. At delivery, issue Advance-Refund first, then the final Sale-Sale that refers to it.
3. A wrong receipt is never edited or deleted. It is cancelled by a refund receipt that carries the **seller's own** tax number as buyer ID, then issued again.
4. Each shop needs at least one working device with a **local** processor. One central or online processor for all shops does not meet Art. 6(4) of the Act.
5. Tax rates come from the Tax Administration's system through the processor. Never hardcode them.

## How far to trust this document

- Source marks: **Z** official body, **T** publisher's text, **S** secondary. `[n]` is the source list.
- All sources were read through WebFetch, which answers through a small model. `VERIFIED` here means "the tool reported it from the cited text", not that the wording was read by eye. Compare with the original before coding.
- The bodies of the official help pages did not load, only menus and short descriptions. The Technical Instruction [3] replaced them where possible.
- The hourly WebFetch budget ran out before the work was finished. Rows marked **NOT READ** are gaps, listed again under "Not checked".
- The Act [1] was read as adopted in 2020. The 2026 change was read separately [5][6]. Changes 96/2021 and 138/2022 were **not** compared, so every Act row needs a check against the current text.

Related: [PFR-PROTOCOL.md](PFR-PROTOCOL.md) (fields, states, errors), [SECURITY-ELEMENT.md](SECURITY-ELEMENT.md) (card), [regulatory baseline](../../compliance/REGULATORY-BASELINE.md). SEF rules are in `../sef/`, VAT from 2027 in `docs/compliance/VAT-2027.md` (another branch at the time of writing).

## 1. Who, when, with what

| ID | Rule | Source | Label |
|---|---|---|---|
| FR-01 | Corporate income tax payers and self-employed persons who sell at retail must record each retail sale on an electronic fiscal device, whatever the payment method, including advances | Act Art. 4 [1] | VERIFIED |
| FR-02 | Retail covers sales to individuals **and** sales in retail premises | Act Art. 3 [1] | VERIFIED |
| FR-03 | So a company buying in a shop gets a fiscal receipt with its tax number | From FR-02 and FR-12 | HYPOTHESIS, accountant |
| FR-04 | Wholesale outside retail premises, invoiced to a company, needs no fiscal receipt | Exact limits of Art. 3 not read | HYPOTHESIS, accountant |
| FR-05 | The Government exempts some activities by decree. A mixed business still records every non-exempt retail sale | Act Art. 4(3)-(4) [1]; [4] p. 5 | VERIFIED |
| FR-06 | The receipt is issued at the moment of sale, with approved components | Act Art. 6(1) [1] | VERIFIED |
| FR-07 | Each business premises has at least one reliably working device with its own processor. Exception: sellers trading only online | Act Art. 6(4) [1] | VERIFIED |
| FR-08 | The seller must check that the components are approved before using them, and keep the device working | Act Art. 6(5) and (8) [1] | VERIFIED |

FR-07 decides the architecture: the L-PFR belongs in each shop, so a VPN failure must not stop issuing (PROPOSED; supports R-10).

## 2. Receipt type x transaction type

Types are defined in the Rulebook [2] Art. 2 and 3.

| | Sale (Продаја) | Refund (Рефундација) | Fiscal |
|---|---|---|---|
| **Promet** (Промет) | Goods or service supplied | Return, or cancelling a wrong sale receipt | **Yes** |
| **Avans** (Аванс) | Money received for a later retail supply | Advance returned, closed at delivery, or cancelled | **Yes** |
| **Predračun** (Предрачун) | Offer before a sale or advance | See protocol | No |
| **Kopija** (Копија) | Copy of an issued receipt | Copy of an issued refund | No |
| **Obuka** (Обука) | Staff training | Staff training | No |

- Non-fiscal documents carry a fixed mark (КОПИЈА, ОБУКА, ПРЕДРАЧУН or ОВО НИЈЕ ФИСКАЛНИ РАЧУН), at least twice the size of the other text. They do not prove that a sale was recorded. [2] Art. 2, VERIFIED.
- The Rulebook also names cancellation (поништавање) for correcting an error. In practice it is a refund receipt, see section 7. [2] Art. 3, [4] pp. 26-27, VERIFIED.
- A receipt issued without the security element is not a fiscal receipt. [4] p. 15 ff., VERIFIED.

## 3. Content of a fiscal receipt

Act Art. 5(2) [1] and Tax Administration guide [4] pp. 6-7, VERIFIED:

| Group | Elements |
|---|---|
| Kind | Receipt type, transaction type |
| Seller | Name, business premises mark, tax number (PIB) |
| Buyer | PIB if the buyer is a legal entity or sole proprietor |
| Items | Name or code, quantity, unit, unit price, tax rate, value |
| Tax | Breakdown by rate, amount per rate, total tax |
| Payment | Total, amount due, method, amount paid, change |
| Identity | Date and time to the second, unique number, number by receipt and transaction type |
| Link | Reference to another receipt or document where needed |
| Check | QR code, or a verification link on an electronic receipt |

- Language: Serbian, Cyrillic and/or Latin. [4] pp. 7-8, VERIFIED.
- QR code: 40 to 50 mm square, no logo or picture. Read in the 2021 text [7] Art. 10; later changes to this article not compared. VERIFIED for 2021 only.
- Advertising and other text is allowed in a smaller font than the receipt data. [7] Art. 12, same limit.
- Rates are defined and updated by the Tax Administration's system, and the device takes them from there. [7] Art. 5, same limit.

### Tax labels

| Label | Meaning | Source |
|---|---|---|
| Ђ | 20 %, general rate | [4] Table 1 |
| Е | 10 %, reduced rate | [4] Table 1 |
| Г | 0 %, exempt supply | [4] Table 1 |
| А | 0 %, seller outside VAT | [4] Table 1 |

VERIFIED, but only as used for advances in that table. Other labels were not read. Map each product to a tax category in the ERP, and the category to a label from the processor's current list (PROPOSED).

## 4. Payment methods

[2] Art. 6, VERIFIED: cash, instant payment, payment card, cheque, transfer to account, voucher, other cashless payment. One receipt may combine methods, with the amount shown for each. The shorter list of four methods is for food and drink consumed on site and for bakery sales, so it does not concern furniture.

A company buyer's **bank** card is an ordinary payment card. It is not the "corporate card" of section 8 (HYPOTHESIS, accountant).

## 5. Buyer identification

| Field | Code | Use | Source | Label |
|---|---|---|---|---|
| Buyer ID | `10:` + PIB | Buyer is a legal entity or sole proprietor | [3] v1.17; duty in [4] pp. 5-6 | VERIFIED |
| Buyer ID | `10:` + **seller's** PIB | Cancelling a wrong receipt | [3] 9.3; [4] pp. 26-27 | VERIFIED |
| Optional field | `50:` + card number | Corporate card sale, with `10:` | [3] 9.4 | VERIFIED |
| Optional field | `60:` + `DDMMYYYY_DDMMYYYY` | Period on the corporate card summary refund | [3] 9.4 | VERIFIED |
| Optional field | `20:` | Seen in an example, meaning not stated | [3] | UNKNOWN |
| Both | All other codes (public funds, pensioner cards, farms, personal documents) | | [3] 9.8 | **NOT READ** |

- The optional field is used only when the buyer is identified. [3], VERIFIED.
- When money goes back to a card or by another cashless method, no buyer ID is needed; the receipt number is enough. [4] p. 31, VERIFIED. This suggests that a **cash** refund does need identification (HYPOTHESIS).
- Do not store more personal data than the code requires (PROPOSED).

## 6. Advance to final invoice

| Step | Rule | Source |
|---|---|---|
| Deadline | Advance-Sale by the next working day after payment | [4] pp. 20-24 |
| Bank transfer seen later | Issue on the next working day and put the **payment date** in the "ESIR time" field | [4] p. 21; [8] |
| Item | Standard item `Аванс (label)`, codes 10 to 13, quantity 1, price = gross advance. The cashier must be able to change the price | [4] Table 1 |
| Several advances | Each new Advance-Sale refers to the previous one | [4] |
| Delivery, first | Advance-Refund referring to the **last** Advance-Sale. It is not given to the customer | [4] |
| Delivery, second | Sale-Sale referring to the **Advance-Refund** | [4] |
| Remark | The final receipt states, below the end line, the number and date of the last Advance-Sale | [4] |

All VERIFIED. The item codes were read as a range, so which code belongs to which label is open.

**Invented example.** One wardrobe, 120,000.00 RSD gross at 20 % (net 100,000.00, VAT 20,000.00). Numbers are made up.

| # | Receipt | Item | Gross | VAT | Reference | Given to customer |
|---|---|---|---|---|---|---|
| 0 | Proforma-Sale `P-1` | Wardrobe | 120,000.00 | 20,000.00 | none | Yes, not fiscal |
| 1 | Advance-Sale `A-1` | Аванс (Ђ) | 30,000.00 | 5,000.00 | `P-1` | Yes |
| 2 | Advance-Sale `A-2` | Аванс (Ђ) | 50,000.00 | 8,333.33 | `A-1` | Yes |
| 3 | Advance-Refund `AR-1` | Аванс (Ђ) | 80,000.00 | 13,333.33 | `A-2` | **No** |
| 4 | Sale-Sale `S-1` | Wardrobe | 120,000.00 | 20,000.00 | `AR-1` | Yes, remark names `A-2` and its date |

Paid at delivery: 40,000.00. Check: 30,000 + 50,000 + 40,000 = 120,000. Net VAT over all fiscal receipts: 5,000.00 + 8,333.33 - 13,333.33 + 20,000.00 = 20,000.00.

Not confirmed (HYPOTHESIS): that `AR-1` carries the **sum** of all advances; which payment method `AR-1` uses; how `S-1` splits payment between the 80,000 already paid and the 40,000 paid now; and whether the remark must also show the advance total and its VAT. Settle these from [3] section 9 before coding.

If step 3 succeeds and step 4 fails, the advance is closed with no final receipt. The ERP must hold both as one task and show it until step 4 is done (PROPOSED).

## 7. Refund, mistake, copy, free supply, voucher

| Case | What to issue | Source | Label |
|---|---|---|---|
| Customer returns goods, all or part | Sale-Refund referring to the original Sale-Sale, with the returned items | [2] Art. 3; [4] p. 25 | VERIFIED |
| Exchange of goods | Counts as a refund, followed by a new sale | [2] Art. 3; the new sale is inferred | HYPOTHESIS |
| Advance returned, no delivery | Advance-Refund referring to the last Advance-Sale | [4] pp. 20-24 | VERIFIED |
| Wrong receipt | Refund of the same type, seller's PIB as buyer ID, reference to the wrong receipt, **all** its items, quantities and prices. Then a correct receipt | [4] pp. 26-27 | VERIFIED |
| Wrong receipt, business buyer | Also keep proof that the buyer was told | [4] pp. 26-27 | VERIFIED |
| Reprint | Copy referring to the original | [4] p. 25 | VERIFIED |
| Supply without charge | Item prefix `00:` and a non-cash method. Free samples in usual quantities are exempt | [4] pp. 20-24 | VERIFIED |
| Single-purpose voucher sold | Sale-Sale with the voucher as an item. Redeeming it needs no fiscal receipt | [4] pp. 27-28 | VERIFIED |
| Buyer's signature on a refund | Not mentioned in [4] | Rulebook Art. 11-13 | **NOT READ** |

Separate buttons for "return" and "cancel a mistake" are needed, because the buyer ID differs (PROPOSED).

## 8. Corporate card and SEF

A corporate card here is one that the **seller issued** to the buyer [9], used under a written contract with settlement monthly or more often ([2] Art. 2a). VERIFIED.

1. Each sale in the shop: Sale-Sale only, even if money was already collected, with `10:` buyer PIB and `50:` card number. [2] Art. 2a, [3] 9.4.
2. End of the settlement period: one summary Sale-Refund with `60:` period. [2] Art. 2a, [3] 9.4.
3. The VAT invoice is issued separately ([2] Art. 2a), as an e-invoice through SEF. The SEF duty and its dates are in VAT-2027.md.

The refund in step 2 presumably prevents the sale from counting twice (HYPOTHESIS). The accountant must confirm its effect on stock, turnover and the collective VAT record: it is **not** a return of goods and must not raise stock (PROPOSED).

If NUMANOVIĆ issues no such cards, this section does not apply to it. Owner to answer.

## 9. Online sale (numanovic.com)

| ID | Rule | Source | Label |
|---|---|---|---|
| FR-20 | Only sellers who trade **exclusively** online may issue an electronic receipt instead of a printed one | [4] pp. 7-8; [2] Art. 13 | VERIFIED |
| FR-21 | Others give a printed receipt. An electronic copy may be added with the buyer's consent; consent in an app does not replace paper | Ministry of Finance opinion, reported 21-26.11.2026 [10] T | VERIFIED as reported |
| FR-22 | NUMANOVIĆ has shops, so web orders also need a **printed** receipt | From FR-20 and FR-21 | HYPOTHESIS, lawyer |
| FR-23 | Payment by card on the site before delivery is an advance, closed at delivery as in section 6 | From FR-01 | HYPOTHESIS, accountant |
| FR-24 | Own delivery, paid at the door | Moment and place of issue | UNKNOWN, accountant |
| FR-25 | Courier collects the cash | Payment method, moment of issue, who hands over the receipt | UNKNOWN, accountant |
| FR-26 | Whether the web shop needs its own business premises mark | | UNKNOWN, Tax Administration |

Until FR-22 is answered, plan to pack a printed receipt with each delivery (PROPOSED).

## 10. End of day, connection loss, device failure, retention

| Topic | Rule | Source | Label |
|---|---|---|---|
| End of day | No duty to print daily or periodic reports; data can be searched in the Tax Administration's service | [4] p. 31 | VERIFIED |
| ERP at end of day | Compare ERP sales with issued receipts, list unsent receipts and open advance closings, total by payment method | | PROPOSED |
| Internet lost | Keep issuing on the local processor. Send when the connection returns, at latest **5 days** after each receipt | Act Art. 8(2) [1]; [4] pp. 28-29 | VERIFIED |
| No internet at all | Local reading by the taxpayer or an inspector | [4] pp. 29-30 | VERIFIED |
| Device data | Kept in the device until successfully transferred; no duty to keep it **there** afterwards | Act Art. 8(5) [1]; [4] p. 30 | VERIFIED |
| Retention in the ERP | Period under accounting and tax law | | UNKNOWN, accountant |
| Whole device fails | No emergency paper receipt was found in [1] or [4]. Art. 6(4) requires a working device, so an unrecorded sale is a breach | Absence of a rule is not proof | HYPOTHESIS, lawyer |

Plan for failure: a spare device and security element in each shop, and no sale from that till until a receipt can be issued (PROPOSED). Technical behaviour is in PFR-PROTOCOL.md.

## 11. Penalties and bans

Amounts are from the 2020 text [1]; the Art. 15 figures were repeated by a November 2026 article [10]. In RSD.

| Breach | Legal entity | Responsible person | Article |
|---|---|---|---|
| Sale not recorded, invalid receipt, unapproved or no working device, no real-time sending | 300,000 to 2,000,000 | 20,000 to 150,000 | 15 |
| Security element or late data | 300,000 | 50,000 | 16 |
| Premises data missing or late | 200,000 | 30,000 | 17 |
| Supplying an unapproved device | 300,000 | 50,000 | 18 |

- Unrecorded sales also bring a ban on work at that premises: up to 15 days, 90 days, then one year for repeats within 24 months. Art. 12 [1].
- **New, Official Gazette RS 80/2026, published 31.8.2026, in force on the eighth day after:** a **one-year** ban, effective at once, for a receipt whose QR code was not produced by the Tax Administration's system or leads elsewhere, for example to another receipt, amount or date. Text [5] T; details from the Government's proposal [6] Z. VERIFIED.

Consequence (PROPOSED): print only the QR code returned for that receipt. No placeholder, sample or cached QR code may reach a printer in production, and a document that is not fiscal must not look like one. Art. 18 matters if NexORIS is sold to others with its own ESIR.

## 12. Premises and security elements

| Duty | Deadline | Source |
|---|---|---|
| Register each premises electronically (PGJO), separately, before using a device there | Before use; mark usually issued the same day, at latest in 3 days | Act Art. 9 [1]; [4] pp. 9-14 |
| Report a change | At least 24 hours before | same |
| Report a change outside your control (flood, fire) | Within 24 hours of learning of it | [4]; the Act counts from the event |
| Annual closing | Two PGJO notices, start and end | [4] |
| Close a premises | Deregister and file form EP IPP | [4] |
| Order a security element | Made within 7 days; collected by an authorised person | [4] pp. 15-19 |
| Renew | Valid at most 4 years; apply up to 30 days before expiry | [4] |
| Theft, damage, destruction | Report within 3 days | [4] |

All VERIFIED. "Up to 30 days before" may mean that you cannot apply earlier; check, because 7 days of production plus collection leaves little slack. Card handling is in SECURITY-ELEMENT.md.

## 13. Approval

Source for this section: Technical Instruction [3], version **1.17**, last revised 9.8.2024, unless noted. The official page [11] lists the document but shows no version, so a newer one cannot be excluded.

| | (a) Use an approved ESIR | (b) Own ESIR |
|---|---|---|
| Who gets approval | The ESIR vendor | The company that develops it |
| Kind | Transferable | Own use (**non-transferable**), or transferable to supply others |
| NUMANOVIĆ's duty | Check it is approved (FR-08), register premises, order security elements | The same, plus the whole procedure below, again for each relevant change |
| Main dependence | Vendor's interface, updates and price | Own team must follow each legal change |

**Does an ERP that feeds an approved ESIR need its own approval?**

- [3] lists an ERP module as one kind of ESIR. So an ERP that itself builds the fiscal request, talks to the processor and prints the receipt **is** an ESIR and needs approval. VERIFIED for the category, inference for the rest.
- An ERP that only hands items, prices and payments to an approved ESIR, which does the rest unchanged, probably needs none. No official text was found that says so: **HYPOTHESIS**. Get it in writing from the Tax Administration and the ESIR vendor before design is frozen.
- If the vendor has to change the ESIR for this and it affects function or receipt appearance, that ESIR version needs approval again.

**Procedure for (b)**

1. Register on the Tax Administration's developer portal and receive certificates.
2. Fill in the self-assessment questionnaire, choose the approval kind and ESIR class, and file for technical review.
3. The technical team tests the product and samples.
4. After a positive result, file the approval request; administrative review follows.
5. The decision contains the product's identification number.

| Item | Stated |
|---|---|
| Documents | Product description, user, installation and (transferable) configuration manual, sample receipts, possibly a sample device or software. In Serbian, with exceptions |
| Duration | 15 days for the decision after the approval request. None stated for technical review |
| Fee | None mentioned in the part read. UNKNOWN whether an administrative tax applies |
| Change | New technical review for changes to function or receipt appearance; new approval for each version affecting receipts |
| Revocation | Product no longer complies, error not fixed in time, not adapted to new law, product differs from the approved one, or supplier asks. The product must then stop being used |

**Recommendation (PROPOSED):** start with (a), as the baseline already says. An own-use approval would cover NUMANOVIĆ only. Because NexORIS is meant for several customers, its own ESIR would need the transferable kind. Keep the ESIR behind the adapter of ADR-0009 so that (b) stays possible.

## 14. Scenarios

For the mock in TASK-0005-007 now, and for the official test environment only after the owner approves. Invented data only.

| ID | Scenario | Expected receipts | Open point |
|---|---|---|---|
| S-01 | Shop sale, cash | Sale-Sale | |
| S-02 | Shop sale, part cash and part card | Sale-Sale, two payment amounts | |
| S-03 | Company buys in a shop | Sale-Sale with `10:` | FR-03 |
| S-04 | Proforma, then sale | Proforma, Sale-Sale referring to it | |
| S-05 | One advance, delivery later | Advance-Sale, Advance-Refund, Sale-Sale | Section 6 |
| S-06 | Two advances, delivery | Example in section 6 | Section 6 |
| S-07 | Transfer received yesterday, recorded today | Advance-Sale with payment date in ESIR time | |
| S-08 | Order cancelled, advance returned | Advance-Refund | Buyer ID for cash |
| S-09 | Part of the goods returned | Sale-Refund with those items | Buyer ID for cash |
| S-10 | Wrong price found after issue | Sale-Refund with seller's PIB, new Sale-Sale | |
| S-11 | Wrong advance amount | Advance-Refund with seller's PIB, new Advance-Sale | |
| S-12 | Reprint | Copy, marked as not fiscal | |
| S-13 | Training mode | Training, marked as not fiscal | |
| S-14 | Corporate card, two sales, month end | Two Sale-Sale, one summary Sale-Refund, one e-invoice | Section 8 |
| S-15 | Web order paid by card, delivered later | As S-05, printed receipt | FR-22, FR-23 |
| S-16 | Web order, courier collects cash | Not defined | FR-25 |
| S-17 | Goods given free | Sale-Sale, `00:`, non-cash method | |
| S-18 | Voucher sold, then redeemed | Sale-Sale at sale, none at redemption | |
| S-19 | Internet lost for two days | Issued locally, sent later, all within 5 days | |
| S-20 | Failure between Advance-Refund and Sale-Sale | Task stays open, Sale-Sale issued once | |
| S-21 | Tax rate changes between advance and delivery | Not defined | Accountant |

## Open questions

| # | Question | Who |
|---|---|---|
| 1 | FR-03 and FR-04: which sales to companies are retail, including payment by transfer after a shop purchase? | Accountant |
| 2 | FR-23 to FR-25: receipt, moment and payment method for web card payment, own delivery and courier cash | Accountant |
| 3 | FR-22: is a printed receipt needed with each web order? | Lawyer |
| 4 | Payment method and amounts on Advance-Refund and on the final receipt | Accountant, ESIR vendor |
| 5 | Identification of the buyer and signature at a cash refund | Accountant |
| 6 | What to do when the whole device fails | Lawyer, Tax Administration |
| 7 | How long the ERP keeps receipts and journals | Accountant |
| 8 | Does an ERP feeding an approved ESIR need approval? Is there a fee? | Tax Administration, ESIR vendor |
| 9 | Does NUMANOVIĆ issue its own corporate cards? | Owner |
| 10 | Which ESIR and L-PFR are in use (U-18), and does each shop have a local processor and a spare? | Owner, administrator |
| 11 | Does ACIS act as the ESIR or feed another one, and does it follow the advance chain of section 6? | Art Computer |

## Not checked

- Current consolidated Act; amendments 96/2021 and 138/2022. Candidate texts: [paragraf.rs](https://www.paragraf.rs/propisi/zakon-o-fiskalizaciji-republike-srbije.html), [neobilten.com](https://www.neobilten.com/zakon-o-fiskalizaciji-3/). Found, not opened.
- Rulebook [2] Art. 7 to 14 in the amended text: time, QR code, all reference rules, delivery, refunds.
- Technical Instruction [3] section 9.8 (all buyer codes), and sections 9.1 to 9.4 in full.
- Rulebooks on premises, security elements and data transfer, and the decree on exempt activities. Only the guide [4] was used.
- Whether [3] and [4] have newer versions.
- Nothing was sent to any official system, and no scenario was run.

## Sources

Read 2026-12-23. Copy dates are those the tool reported.

1. [Act on Fiscalization, 2020 text, Open Parliament](https://otvoreniparlament.rs/uploads/akta/Zakon%20o%20fiskalizaciji.pdf). Unofficial copy of the adopted text (T). Copy of 23.12.2026
2. [Rulebook on receipt types, 31/21, 99/21, 10/22, 49/22, 50/22, 57/22, Tax Administration](https://www.purs.gov.rs/upload/media/2025/2/4/376528/Pravilnikovrstamafiskalnihraunatipovimatransakcija.pdf) (Z). Art. 2, 3 and 6 read
3. [Technical Instruction for review of ESIR and L-PFR, v1.17, 9.8.2024](https://purs.gov.rs/upload/media/2025/2/4/414144/Tehnickouputstvo-ESIRiliL-PFR.pdf) (Z). First 100,000 of 116,300 characters searched. Copy of 23.12.2026
4. [Obligations of fiscalization taxpayers, January 2025, Tax Administration](https://purs.gov.rs/upload/media/2025/3/7/759121/Obaveze_obveznika_fiskalizacije_jan.pdf) (Z). Copy of 23.12.2026
5. [Amendment of the Act, 80/2026, Paragraf](https://www.paragraf.rs/izmene_i_dopune/31082026-zakon-o-izmeni-i-dopuni-zakona-o-fiskalizaciji.html) (T). Copy of 23.12.2026
6. [Government proposal 2591-26 with reasons, National Assembly](https://www.parlament.gov.rs/upload/archive/files/lat/pdf/predlozi_zakona/14_saziv/2591-26%20-%20Lat..pdf) (Z, proposal, not the adopted text). Copy of 22.12.2026
7. [Rulebook on receipt types, original 31/2021, Ministry of Finance](https://www.mfin.gov.rs//upload/media/p5gc3u_60ec28f3959a8.pdf) (Z, superseded by [2]). Copy of 23.12.2026
8. [Help: transfer older than the Advance-Sale receipt](https://tap.suf.purs.gov.rs/Help/view/1537511296/Евидентирање-вирманске-уплате-која-је-старија-од-издавања-рачуна-Аванс-Продаја/sr-Cyrl-RS) (Z, description only)
9. [Help: sale by corporate card](https://tap.suf.purs.gov.rs/Help/view/1537511296/Продаја-добара-и-услуга-путем-корпорацијских-картица/sr-Cyrl-RS) (Z, description only)
10. [Ministry opinion on printed receipts, Paragraf, 26.11.2026](https://www.paragraf.rs/dnevne-vesti/261126/261126-vest8.html) (T). Copy of 23.12.2026
11. [Technical guide page, Tax Administration](https://www.purs.gov.rs/sr/eFiskalizacija/tehnicki-vodic.html) (Z)
