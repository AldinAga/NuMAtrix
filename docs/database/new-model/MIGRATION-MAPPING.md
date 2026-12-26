# Mapping from ACIS to the new model

BATCH-0012, 2026-12-26. Status: `PROPOSED` ([ADR-0023](../../adr/0023-migration-and-reconciliation.md)). Tried on invented data only. No real copy has arrived (U-01), so **which columns the firm uses is `UNKNOWN`**.

- [acis-to-nexoris.csv](../../../prototypes/data-model/mapping/acis-to-nexoris.csv): all 988 columns of 18 ACIS tables, one line each. The loader reads only columns marked `mapped` or `read`.
- [crosswalk.sample.json](../../../prototypes/data-model/mapping/crosswalk.sample.json): what ACIS codes mean. The sample file is invented; the real one comes from the answers in [PITANJA-BATCH-0012.md](PITANJA-BATCH-0012.md).

## Tables

| ACIS | New | Notes |
|---|---|---|
| `JEDINICA_MERE` | `unit` | |
| `TARIFA` | `tax_category`, `tax_rate` | The sum of three rates must equal the crosswalk |
| `NACIN_PLACANJA` | `payment_method` | |
| `OBJEKAT` | `site` | Kind through the crosswalk |
| `ARTIKAL_GRUPA` | `item_group` | `KATEGORIJA_ARTIKLA` is a second tree; which one the firm uses is open |
| `ARTIKAL`, `ARTIKAL_BARKOD`, `ARTIKAL_TARIFA`, `ARTIKAL_PAKOVANJA`, `ARTIKAL_DIMENZIJE` | `item` and its tables | |
| `POSLOVNI_PARTNER`, `PP_OBJEKAT` | `partner`, `partner_address` | Address text is not loaded yet. `KONTAKT` (probably retail customers) stays out: personal data |
| `VRSTA_DOKUMENTA` | `document_kind` | Crosswalk by kind, not by type |
| `CENOVNIK`, `CENOVNIK_DNEVNIK` | `price_list`, `price_list_entry` | One list for each site, with dates; a list that a partner uses also becomes a list of its own |
| `ZAGLAVLJE`, `DNEVNIK` | `document`, `document_line`, `stock_movement` or `stock_reservation` | |
| `TRENUTNO_STANJE` | nothing | Stock is calculated from documents and only compared |

In the initial set the last five carry the prefix `RM_`. Lines in other tables (`DNEVNIK_PRIV` for orders and quotes, `DNEVNIK_PLAN`, `DNEVNIK_PONUDA`, `DNEVNIK_FIN`, `DNEVNIK_UPOTREBA`) are not in the core. ACIS does not count them in stock.

## Columns

| Mark | Columns | Meaning |
|---|---|---|
| `mapped` | 129 | Loaded, with a rule |
| `read` | 9 | Decides how a row is treated; the value itself is not stored |
| `compared` | 14 | Not loaded, used to check the result |
| `derived` | 46 | ACIS calculates it from other columns |
| `technical` | 83 | Who and when, order on screen, switches of the old program |
| `later` | 471 | Belongs to a later module, named in the note |
| `open` | 202 | Meaning or use not known |
| `drop_candidate` | 26 | Another trade (vehicles, catering, pharmacy); confirm that it is empty |
| `not_carried` | 8 | Access data of other systems; never copied |

Marks other than `mapped` and `compared` were assigned by column name and existing notes, not by studying each column, so a mark can be wrong. The reconciliation lists every `open`, `later` or `drop_candidate` column that holds data, so nothing is left behind unnoticed. For pictures and long texts it gives only the number of filled rows.

## Rules

1. **One consistent view.** The source is read in one read-only snapshot; the target is written in one transaction and must be empty.
2. **Unknown is held back.** A code missing from the crosswalk is `BLOCK`, and so is a foreign document without an exchange rate. A document is loaded whole or not at all. Every held row is in `import_quarantine`.
3. **Reported, not repaired.** A suspicious value is loaded as it is and listed as `REVIEW`. Four things that the model cannot hold are left empty, and the old value stands in the message: a counter site that does not exist or is the site itself, an address of another partner, an unknown payment method, and payment terms below 0 or from 3,660 days. Only codes that must be unique are changed (`FIX`): a repeated or blank code of an item or unit gets `~` and the ACIS key.
4. **Keys.** The new row takes the ACIS key and new rows continue after the highest one. Nothing may rely on that: `import_map` is the record. If every year is a separate database (U-07), keys of different years collide and the loader must give new ones.
5. **All documents are POSTED**, because ACIS counts every line in stock whatever its marks say. The marks (`PROKNJIZEN`, `ZAKLJUCAN`, `ZATVOREN`, `STORNO`, `RELATIVNO`) are kept in `import_document_flags` until their meaning is known.
6. **Amounts** come from the purchase columns or the sales columns, by document kind:

   | Side | Net, VAT, gross |
   |---|---|
   | Purchase | `FAK_V_BEZRAB_BEZP`, `PLACENI_PDV_ZBIRNO`, `FAK_V_BEZRAB_SAP` |
   | Sale | `PROD_V_BEZRAB_BEZP`, `OBRACUNATI_PDV_ZBIRNO`, `PROD_V_BEZRAB_SAP` |
   | Stock count, value correction | `NAB_VRED_BEZ_P`, `PLACENI_PDV_ZBIRNO`, `NAB_VRED_SA_P` |
   | Price change | new value less old value, with `OBRACUNATI_PDV_ZBIRNO` |

   For a stock count ACIS calculates VAT from the cost value, so only the cost columns add up. The accountant has to confirm this choice (question 17). ACIS calculates input VAT from `TARIFA_ULAZ_ID`, so purchases and stock counts take the tax category from there. Three cases need care when the amounts are used:
   - The compensation paid to a farmer is inside the VAT amount. Such lines are listed as `FARMER_COMPENSATION`.
   - With a customs base, VAT is not calculated on the invoice amount, so net plus VAT is not gross. Listed as `NET_PLUS_VAT_IS_NOT_GROSS`.
   - Transfers carry VAT in ACIS, at cost on the receiving side and at the sales price on the sending side. It is not VAT that is owed.
7. **Pieces.** In a shop (kind 1, parameter 22 on) ACIS divides every issued quantity, also transfers and write-offs, by the pieces in a unit and cuts the result at four decimals. The movement does the same. The value uses the undivided quantity, as in ACIS.
8. **Reservations.** A document reserves for its other site only if that site names the site of the document in `OBJEKAT_ID_01_ZA_REZERVACIJE`. It becomes `stock_reservation`, divided by the pieces of the site that reserves. The matching issue on that site makes no movement. Any other document on the reservation site moves stock there like everywhere else. In ACIS the goods set aside count as stock on both sites; in the new model only on the first.
9. **Prices of one day.** If a site has two price lists with the same date, the higher ACIS key wins, as in ACIS. A partner who uses the other list keeps it.
10. **Price rank of a partner.** Ranks 2 and 3 are loaded, and 0, a negative rank or an empty one means the first price. For rank 1 and ranks above 3 ACIS reads no list price ([BR-PRC-008](../../business-rules/price-selection/BR-PRC-008.md), `HYPOTHESIS`), so the list is not assigned and the partner is listed.
11. **Kinds with lines in another table** are held back. A document of such a kind blocks nothing unless it also has lines in `DNEVNIK`.
12. **Exchange rate** is stored as ACIS wrote it. Depending on parameter 79 ACIS divides or multiplies by it, so its direction is open (question 18) and every foreign document is listed.

## What the trial showed about ACIS

On an empty ACIS structure with invented data, `VERIFIED` there and not on real data:

- ACIS has foreign keys from a line to its document and item, so a line without either cannot be entered while they are active.
- **Changing the pieces in a unit changes past stock.** ACIS divides old sales by today's number. After the change, the stock table and the documents disagree until the next recalculation, and then the old quantity is lost. The average cost changes too.
- If a site has a reservation site and a document has an empty (NULL) `INT_OBJEKAT_ID`, ACIS leaves the document out of stock without a message. A value of 0 is counted. The new model counts both and reports the document.
- If a site has a reservation site and nothing is reserved for an item, ACIS writes NULL, not 0, into `REZERVISANO` and `RASPOLOZIVO`. In the sample this is so for 57 of 60 items on that site. A report that adds or filters these columns would skip them.
- ACIS copies the newest price list into the stock table even when its date is in the future. The new model uses a price from its date.
- `VALUTA_ID` defaults to 0 in the final set and to 1 in the initial set, so 1 may mean "nobody chose a currency".
- With module 1 and parameter 146 off, a price change writes VAT as 20 % of a difference that already contains VAT: 4.00 instead of 3.33 on a difference of 20. Known from [BR-PRC-071](../../business-rules/line-calculation/BR-PRC-071.md); here it appears as `NET_PLUS_VAT_IS_NOT_GROSS`.
