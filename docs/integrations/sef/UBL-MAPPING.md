# SEF UBL mapping

TASK-0005-004. Read 2026-12-23: chapter 1 and the user guide of the internal technical instruction of 01.10.2026 [1], rulebook to 129/2026 [2], API document [3], release notes to 4.3.0 [4]. No XML was built or validated. Labels as in [API.md](API.md); a row without a label is `VERIFIED` in the source beside it.

**A developer must not get wrong:**

1. Category and exemption code decide the field of the preliminary return, which nobody can edit.
2. The VAT date code (3, 35 or 432) decides the tax period. 432 means payment date for an advance, but cash accounting for an invoice.
3. The final invoice names **every** advance it uses, with number and date, and repeats the used VAT base and VAT per category in the Serbian extension.
4. Corporate card invoices list **all** fiscal receipts of the period as `FISR:` references.
5. Totals come from the posted document. The mapper never recalculates.

## Document kinds

UBL root `CreditNote` for 381, `Invoice` for the others ([1] table 1, BT-3; [2] Art. 11).

| Kind | Code | Refers to |
|---|---|---|
| Invoice | 380 | All advances used, if any |
| Document on reduction (credit note) | 381 | One or more invoices, a period, or **one** advance invoice ([2] Art. 14) |
| Document on increase (debit note) | 383 | One or more invoices, or a period |
| Advance invoice | 386 | |

If payment and supply fall on the same day, an invoice is issued and the advance invoice is optional ([2] Art. 11). Codes 400 and 401 exist only in VAT records.

## Header fields

Paths are for `Invoice`; `CreditNote` is the same unless noted. Source [1] table 1.

| Term | Path | Rule |
|---|---|---|
| BT-1 | `cbc:ID` | Unique within one tax number; per JBKJS for public users |
| BT-2 | `cbc:IssueDate` | Not in the future |
| BT-3 | `cbc:InvoiceTypeCode`, `cbc:CreditNoteTypeCode` | Table above |
| BT-7 | `cbc:TaxPointDate` | Not used |
| BT-8 | `cac:InvoicePeriod/cbc:DescriptionCode` | See below; omitted when no VAT arises |
| BT-9 | `cbc:DueDate`; credit note `cac:PaymentMeans/cbc:PaymentDueDate` | For 386 mandatory and equal to the **payment date** |
| BT-10 | `cbc:BuyerReference` | Buyer's routing text; starts with `JN-JBKJS:` and five digits when another body ran the procurement |
| BT-16 | `cac:DespatchDocumentReference/cbc:ID` | Dispatch note. Since 4.0.0 also on credit notes, not on advances or debit notes |
| BT-24 | `cbc:CustomizationID` | `urn:cen.eu:en16931:2017#compliant#urn:mfin.gov.rs:srbdt:2022`; with the extension add `#conformant#urn:mfin.gov.rs:srbdtext:2022`. The table has a misprint, "compliantt" |
| BT-25, BT-26 | `cac:BillingReference/cac:InvoiceDocumentReference/cbc:ID`, `cbc:IssueDate` | Every advance or source document; date mandatory |
| BT-E26 | same, `cbc:DocumentTypeCode` | Mandatory if that document was not issued through SEF |
| BT-72 | `cac:Delivery/cbc:ActualDeliveryDate` | Supply date; date of increase or reduction. Not after the issue date |
| BT-73, BT-74 | `cac:InvoicePeriod/cbc:StartDate`, `cbc:EndDate` | Period invoices and fiscal receipts |
| BT-83 | `cac:PaymentMeans/cbc:PaymentID` | `(mod97)` and the number, without dashes or spaces |
| BT-122, BT-125 | `cac:AdditionalDocumentReference` | Fiscal receipts; embedded PDF attachments |

### Parties

| Content | Rule |
|---|---|
| Name, city, postcode, country | Mandatory for resident parties; country `RS` |
| Tax number (BT-31, BT-48) | `RS` before the number, `cac:TaxScheme/cbc:ID` = `VAT` |
| Seller VAT status (BT-32) | `VAT` or `NO-VAT`, tax scheme `RS-VAT-STATUS` |
| Registration number (BT-30, BT-47) | Mandatory for residents, without a scheme |
| `cbc:EndpointID` | Tax number without prefix, scheme `9948` |
| Public body | `cac:PartyIdentification/cbc:ID` = `JBKJS:` and five digits |

Tax and registration numbers are text, because leading zeros matter (`PROPOSED`).

### VAT date code (BT-8)

| Code | Invoice, debit note | Advance invoice |
|---|---|---|
| 35 | By supply date (BT-72) | |
| 3 | By issue date (BT-2): services of Art. 16(2a) of the VAT Act, or costs charged later | |
| 432 | Cash accounting (Art. 36a of the VAT Act) | By payment date (BT-9) |

With a line in S10 or S20 a code is mandatory. Which one applies to our sales is confirmed by the accountant: normal goods are expected to be 35 (`HYPOTHESIS`).

## Lines

- Name, quantity, unit, price and category are mandatory. Since 4.0.0 quantity and price must be above zero; only category N uses quantity -1.
- A return is therefore a 381, never a negative line.
- Unit price may have more than two decimals; every other amount at most two ([2] Art. 12). The user interface allows four.
- Units come from `get-unit-measures`; XML without a unit is refused.

## VAT categories

One exemption code per category on one invoice ([2] Art. 13).

| Category | Use | Code |
|---|---|---|
| S (20, 10) | Normal VAT | None, or `PDV-RS-OBJ` for new buildings |
| AE20, AE10 | The recipient owes the VAT | Mandatory |
| Z | Exempt with right to deduct, for example export | Mandatory |
| E | Exempt without right to deduct | Mandatory |
| R | Excluded, for example transfer of a business | Mandatory |
| O | Outside Serbian VAT 1, for example place of supply abroad | Mandatory |
| OE | Outside VAT 2, for example amounts collected for others | Mandatory |
| SS | Special procedures | Mandatory |
| N | Annulment: amounts not charged | Mandatory |

Codes come from `getValueAddedTaxExemptionReasonList`. `PROPOSED`: the category is chosen by a dated rule table approved by the accountant. A line without a category stops posting, not only sending.

## Advances

| Step | Document | Content |
|---|---|---|
| Payment received | 386 | BT-9 payment date, BT-8 = 432. **Since 4.3.0 an advance without the advance date is refused** |
| Delivery | 380 | BT-25 and BT-26 for each advance; BT-113 = sum of the advances used; extension below |
| Advance returned in part or whole | 381 to that one 386, or storno of the 386 | Storno only while no active final invoice uses it |

Before 4.3.0 a final invoice failed if its linked advance had no advance date. Old advances sent without it must be found before the final invoice is made (`PROPOSED` check).

Extension `xmlns:sbt="http://mfin.gov.rs/srbdt/srbdtext"` ([1] table 2):

| Element | Content |
|---|---|
| `InvoicedPrepaymentAmmount` (sic), one per advance | BT-E1 the number as in BT-25, then `cac:TaxTotal/cac:TaxSubtotal` with base, VAT and category of the **used** part |
| `ReducedTotals` | Subtotals and totals after the advances; BT-E13 = BT-112 minus BT-113 |

- The rulebook requires the advance's number, date and the amounts by which fee, base and VAT are reduced ([2] Art. 12).
- One advance may be used by several invoices, and one invoice may use several advances. Our books keep the unused rest per advance and category (`PROPOSED`).
- An advance in foreign currency is also stated in dinars at the rate of the advance day.
- An advance not issued through SEF, for example on a fiscal receipt, is entered with number, date and BT-E26.

## Corporate card invoice

[3] 1.87, [1] 3.9:

- Period in BT-73 and BT-74, and one reference per receipt: `cac:AdditionalDocumentReference/cbc:ID` = `FISR:` and the receipt number, for example `FISR:EXAMPLE1-EXAMPLE1-1`.
- **Contradiction:** table 1 writes the prefix as "FISR " with a space, section 1.87 and its XML use the colon. Use the colon and check in demo.
- All receipts of that buyer in the period must be listed; a missing or already invoiced receipt is refused.
- Sales, with refunds that refer to them, make a 380. Refunds of sales from an earlier period make a 381. A refund whose sale was never invoiced cannot be invoiced.
- The user interface sums receipts into at most three lines, by receipt tax label: 20%, 10% and without VAT. Label "without VAT" needs a category chosen by hand.

## Cases

| Case | Documents | To confirm |
|---|---|---|
| Advance, one or several deliveries | 386, then 380 for each delivery | Demo |
| Cancelled order after an advance | 381 or storno of the 386 | Accountant |
| Return after delivery | 381 to the 380. The seller lowers VAT with the notice of a buyer who is a VAT payer; for another buyer with the document confirmed where that is prescribed, and acceptance in SEF confirms it ([2] Art. 22) | Accountant |
| Wrong buyer after sending | Storno and a new number | Accountant |
| Free replacement or gift | Category N or a VAT record | Accountant |

## Amounts and validation

Follow [ADR-0010](../../adr/0010-money-and-rounding.md). `BT-114` holds the rounding amount; SEF's tolerance is not published. Legacy `SEF_DOKUMENT` stores totals as `DOUBLE PRECISION`: take imported amounts from the XML (`PROPOSED`).

Before sending (`PROPOSED`): UBL 2.1 schema; the rules above, each with an identifier and a test; totals equal to the posted document; advances and originals known. Then bytes are fixed and hashed. In demo use `executeValidation=true`. The public [validation service](https://efaktura.gov.rs/tekst/342/servis-za-validaciju-dokumenata-u-xml-formatu-ubl-21-standard.php) (rule set "UBL Invoice 2.1") only with invented data and after approval. Every case needs an example with invented data; none exists yet.

## Open questions

| Question | Who answers |
|---|---|
| VAT date code and category per type of sale | Accountant |
| Rounding tolerance, number length, prefix `FISR:` | Demo |
| How old advances from ACIS and from fiscal receipts are linked | Accountant, demo |

## Not checked

The [XML examples of 11.07.2025](https://efaktura.gov.rs/tekst/330/azurirani-primeri-xml-datoteka-po-ubl-21-standardu-od-11072025.php) and the separate [EN 16931 adaptation](https://efaktura.gov.rs/tekst/367/azurirana-specifikacija-prilagodjene-primene-standarda-en-16931-1-za-elektronske-fakture-u-unutrasnjem-prometu-u-republici-srbiji.php); [1] chapter 1 was used instead. The articles of the VAT Act are quoted as [1] names them.

## Sources

Official (Z), read 2026-12-23.

1. [Internal technical instruction, 01.10.2026](https://efaktura.gov.rs/extfile/sr/8679/СЕФ%2001%20okt%202026.pdf)
2. [Rulebook on electronic invoicing, to 129/2026](https://www.efaktura.gov.rs/tekst/11719/pravilnik-o-izmenama-i-dopunama-pef-18122026.php)
3. [API documentation, 31.07.2026](https://www.efaktura.gov.rs/extfile/sr/8682/API%20dokumentacija_31_07_2026.pdf)
4. Release notes 4.0.0 to 4.3.0, listed in [API.md](API.md#sources)
