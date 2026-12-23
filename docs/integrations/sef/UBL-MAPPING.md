# SEF UBL mapping

TASK-0005-004. Read 2026-12-23. **Incomplete:** the official data specification and XML examples were not read. This document fixes what is confirmed and what still has to be filled in; it is not enough to generate a valid invoice. Labels as in [API.md](API.md).

**A developer must not get wrong:**

1. The VAT category and exemption code decide the field of the preliminary return. A wrong code cannot be corrected by hand in that return.
2. Take exemption codes and units from SEF's lists; do not invent or hardcode them.
3. The document date and the VAT date cannot be in the future; the sales date is mandatory.
4. An advance invoice is its own document type and must be linked to the final invoice.
5. Totals come from the posted document. The mapper never recalculates or rounds differently.

## Document kinds

| Kind | Code | Business case | Label |
|---|---|---|---|
| Invoice | 380 | Delivery to a business buyer | VERIFIED* [1][2] |
| Credit note | 381 | Reduction of an earlier invoice | VERIFIED* code; use is H |
| Debit note | 383 | Increase of an earlier invoice | VERIFIED* code; use is H |
| Advance invoice | 386 | Payment received before delivery | VERIFIED* code; use is H |

Codes are listed as `DocumentType` in the VAT record interface, and the general interface names the same four kinds. That the UBL field uses the same numbers is `HYPOTHESIS` (H) until checked in the data specification. Codes 400 and 401 belong to VAT records, not to e-invoices.

## Rules confirmed so far

| Rule | Label |
|---|---|
| Sales date is mandatory since SEF 3.14 | VERIFIED* [1] |
| VAT date and document date not in the future | VERIFIED* [1] |
| With categories S10 or S20 the period description code must be 3, 35 or 432 | VERIFIED* [1] |
| Code lists come from `getValueAddedTaxExemptionReasonList` and `get-unit-measures` | VERIFIED* [1] |
| `executeValidation` exists as an upload parameter; its effect was not read | VERIFIED* [1] |

The codes 3, 35 and 432 tell SEF when the VAT obligation arises. Their exact meanings were not read and must not be guessed: a wrong one moves VAT to another period.

## VAT categories

How categories lead to fields of the preliminary return is described in `docs/compliance/VAT-2027.md` ("Šifre izuzeća u e-fakturi"); it is not restated here. The categories mentioned there are S, AE, Z, SS, O, E and R.

`PROPOSED`: the category is chosen from the supply type, buyer and item by a dated rule table that the accountant approves. An operator may choose another one only with a reason. A line without a category stops posting, not only sending.

## Field checklist

Everything in this table is `HYPOTHESIS`: it is the expected content of an EN 16931 invoice, and **whether each field is mandatory in Serbia must be filled in from the official specification [3]**.

| Content | ERP source | Check against [3] |
|---|---|---|
| Specification identifier | Constant per mapping version | Exact value |
| Number, issue date, type code, currency | Document header | Number format and length |
| Due date | Payment terms | When mandatory |
| Sales or delivery date | Dispatch or handover | Field used |
| VAT period code | VAT rule | 3, 35, 432 |
| Seller: name, address, tax number, registration number | Company | Identifier formats |
| Buyer: same, and JBKJS for budget users | Partner | Identifier formats |
| Contract, order or lot reference | Sales order | Public sector rules |
| Payment account and reference | Company, document | Format |
| Reference to the original document | Credit or debit note link | Several originals, period |
| Reference to advances and their VAT | Advance allocation | Structure |
| Reference to the fiscal receipt | Corporate card sale | Whether a field exists |
| VAT per category and rate, exemption code | Posted VAT | Rounding tolerance |
| Totals, prepaid amount, amount due | Posted totals | Rounding tolerance |
| Lines: name, quantity, unit, price, discount, category | Document lines | Unit codes, decimals |
| Attachments | Document archive | Types, number, size |

Tax and registration numbers are kept as text, because leading zeros matter (`PROPOSED`).

## Typical cases to specify

| Case | Expected documents | Must be confirmed |
|---|---|---|
| Advance, later delivery in one part | 386, then 380 with deduction | VAT deduction structure |
| Advance, several deliveries | 386, several 380 | Allocation across invoices |
| Cancelled order after an advance | Storno or 381 for the 386 | Which one: accountant |
| Return after delivery | 381 linked to 380 | Period and reference |
| Wrong buyer data after sending | Storno and a new number | Accountant |
| Corporate buyer in a shop | Fiscal receipt, then 380 | Reference, VAT counting |
| Public buyer | 380 with JBKJS and `sendToCir` | CRF rules |

## Amounts

Follow [ADR-0010](../../adr/0010-money-and-rounding.md). Legacy `SEF_DOKUMENT` stores totals as `DOUBLE PRECISION`, so imported ACIS amounts must be taken from the XML and not from those columns (`PROPOSED`).

## Validation before sending (`PROPOSED`)

1. UBL 2.1 XML schema.
2. Serbian rules of [3], each with an identifier and a test.
3. Our checks: totals equal the posted document, categories approved, originals known to SEF.
4. Bytes are then fixed and hashed. The official [validation service](https://efaktura.gov.rs/tekst/342/servis-za-validaciju-dokumenata-u-xml-formatu-ubl-21-standard.php) may be used only with invented data and after approval.

Each supported case needs an example file with invented data, validated in automated tests. None exist yet.

## Open questions

| Question | Who answers |
|---|---|
| Meaning and choice of 3, 35 and 432 in our sales | Accountant |
| Category and code per type of supply | Accountant |
| Structure of advance deduction | Specification [3], then demo |
| Fiscal receipt reference for corporate cards | SEF support, accountant |
| Attachment limits | SEF support |

## Not checked

The data specification [3], the [XML examples of 11.07.2025](https://efaktura.gov.rs/tekst/330/azurirani-primeri-xml-datoteka-po-ubl-21-standardu-od-11072025.php), the [tax category page](https://efaktura.gov.rs/tekst/1382/poreske-kategorije-za-elektronske-fakture.php), and release notes 4.0 to 4.3. No XML was validated.

## Sources

Official (Z), read 2026-12-23 except [3].

1. [API documentation, 31.07.2026](https://www.efaktura.gov.rs/extfile/sr/8682/API%20dokumentacija_31_07_2026.pdf)
2. [API for VAT records, 11.08.2024](https://www.efaktura.gov.rs/extfile/sr/6342/API%20EEO%20PDV%2011082024.pdf)
3. [Adaptation of EN 16931-1 for domestic e-invoices](https://efaktura.gov.rs/tekst/367/azurirana-specifikacija-prilagodjene-primene-standarda-en-16931-1-za-elektronske-fakture-u-unutrasnjem-prometu-u-republici-srbiji.php), found, not read; also chapter 1 of the technical instruction of 01.10.2026
