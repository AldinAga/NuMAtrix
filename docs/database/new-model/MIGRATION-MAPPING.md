# Mapping from ACIS to the new model

BATCH-0012, 2026-12-26. Status: `PROPOSED` ([ADR-0023](../../adr/0023-migration-and-reconciliation.md)). Tried on invented data only. No real copy has arrived (U-01), so **which columns the firm uses is `UNKNOWN`**.

- [acis-to-nexoris.csv](../../../prototypes/data-model/mapping/acis-to-nexoris.csv): all 1,303 columns of 28 ACIS tables, one line each. The loader reads only columns marked `mapped` or `read`; `opening.py` also those marked `opening`.
- [crosswalk.sample.json](../../../prototypes/data-model/mapping/crosswalk.sample.json): what ACIS codes mean. The sample file is invented; the real one comes from the answers in [PITANJA-BATCH-0012.md](PITANJA-BATCH-0012.md).

**The history is not moved.** The owner decided on 2026-12-26 to start blank. This load fills a staging database, from which the [opening state](OPENING-STATE.md) is made, and it can feed a read-only pilot. Tables that only the opening state needs are described there.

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
| `CENOVNIK`, `CENOVNIK_DNEVNIK` | `price_list`, `price_list_entry`, `partner_price_list` | One list for each site, with dates; a list that a partner uses also becomes a list of its own. What a partner pays is stated for each site |
| `PP_GRUPA` | `partner_group` | |
| `AKCIJA_IZLAZ`, `AKCIJA_IZLAZ_DNEVNIK` | `price_rule`, `price_rule_discount` | Special offers and prices of customers; `AKCIJA_USLOV` and `VRSTA_AKCIJE` are read to understand them |
| `ZAGLAVLJE`, `DNEVNIK` | `document`, `document_line`, `stock_movement` or `stock_reservation` | |
| `TRENUTNO_STANJE` | nothing | Stock is calculated from documents and only compared |

| `DNEVNIK_PRIV`, `ZAGLAVLJE_VEZA`, `FIN_NALOG`, `FIN_NALOG_DNEVNIK`, `KONTO` | orders and `open_item` | Opening state only |

In the initial set the tables of price lists, offers, documents, stock and ledger carry the prefix `RM_`. Lines in other tables (`DNEVNIK_PLAN`, `DNEVNIK_PONUDA`, `DNEVNIK_FIN`, `DNEVNIK_UPOTREBA`) are not read. ACIS does not count them in stock.

## Columns

| Mark | Columns | Meaning |
|---|---|---|
| `mapped` | 157 | Loaded, with a rule |
| `read` | 22 | Decides how a row is treated; the value itself is not stored |
| `opening` | 57 | Used only for the opening state |
| `compared` | 16 | Not loaded, used to check the result |
| `derived` | 67 | ACIS calculates it from other columns |
| `technical` | 117 | Who and when, order on screen, switches of the old program |
| `later` | 546 | Belongs to a later module, named in the note |
| `open` | 221 | Meaning or use not known |
| `drop_candidate` | 28 | Another trade (vehicles, catering, pharmacy); confirm that it is empty |
| `not_carried` | 72 | Access data of other systems, and ledger and order columns that an opening state does not need |

Marks other than `mapped` and `compared` were assigned by column name and existing notes, not by studying each column, so a mark can be wrong. The reconciliation lists every `open`, `later` or `drop_candidate` column that holds data, so nothing is left behind unnoticed. For pictures and long texts it gives only the number of filled rows.

## Rules

1. **One consistent view.** The source is read in one read-only snapshot; the target is written in one transaction and must be empty.
2. **Unknown is held back.** A code missing from the crosswalk is `BLOCK`, and so is a foreign document without an exchange rate. A document is loaded whole or not at all. Every held row is in `import_quarantine`.
3. **Reported, not repaired.** A suspicious value is loaded as it is and listed as `REVIEW`. What the model cannot hold is changed as follows, and the old value stands in the message:
   - Left empty: a counter site that does not exist or is the site itself, an address of another partner, an unknown payment method, payment terms below 0 or from 3,660 days, a link to a document that is not loaded, a group parent that does not exist or closes a circle, and a missing tax category.
   - Given a value: a blank name becomes `ACIS-` and the key, an empty net, VAT, gross or cost of a moved item becomes 0, an exchange rate on a document in the base currency becomes 1, and an empty yes/no mark becomes "no". A mark other than 0 and 1 counts as "no" and is listed. A zero byte is removed from a text, and a byte that the character set does not know is replaced by a sign.
   - Without a message, an empty list price, retail price, retail value, discount, price in a price list, or cost of a line that moves nothing becomes 0, (a price of 0 means "no price"), and so does a line where both quantities are empty.

   Only codes that must be unique are changed (`FIX`): a repeated or blank code of an item or unit gets `~` and the ACIS key.
4. **Keys.** The new row takes the ACIS key and new rows continue after the highest one. Nothing may rely on that: `import_map` is the record. If every year is a separate database (U-07), keys of different years collide and the loader must give new ones.
5. **All documents are POSTED**, because ACIS counts every line in stock whatever its marks say. The marks (`PROKNJIZEN`, `ZAKLJUCAN`, `ZATVOREN`, `STORNO`, `RELATIVNO`) are kept in `import_document_flags` until their meaning is known.
6. **Amounts** come from the purchase columns or the sales columns, by document kind:

   | Side | Net, VAT, gross |
   |---|---|
   | Purchase | `FAK_V_BEZRAB_BEZP`, `PLACENI_PDV_ZBIRNO`, `FAK_V_BEZRAB_SAP` |
   | Sale | `PROD_V_BEZRAB_BEZP`, `OBRACUNATI_PDV_ZBIRNO`, `PROD_V_BEZRAB_SAP` |
   | Stock count, value correction | `NAB_VRED_BEZ_P`, `PLACENI_PDV_ZBIRNO`, `NAB_VRED_SA_P` |
   | Price change | new value less old value, with `OBRACUNATI_PDV_ZBIRNO` |

   For a stock count ACIS calculates VAT from the cost value, so only the cost columns add up. The accountant has to confirm this choice (question 17). ACIS calculates input VAT from `TARIFA_ULAZ_ID`, so purchases and stock counts take the tax category only from there. A line where VAT is not the rate of its category is listed as `VAT_DIFFERS_FROM_RATE`; with no VAT at all it is only `INFO`, because that is usual for a partner outside VAT. Three cases need care when the amounts are used:
   - The compensation paid to a farmer is inside the VAT amount. Such lines are listed as `FARMER_COMPENSATION`.
   - With a customs base, VAT is not calculated on the invoice amount, so net plus VAT is not gross. Listed as `NET_PLUS_VAT_IS_NOT_GROSS`.
   - Transfers carry VAT in ACIS, on the invoice price on the receiving side and on the sales price on the sending side. It is not VAT that is owed.
7. **Pieces.** In a shop (kind 1, parameter 22 on) ACIS divides every issued quantity, also transfers and write-offs, by the pieces in a unit and cuts the result at four decimals. The movement does the same. The value uses the undivided quantity, as in ACIS.
8. **Reservations.** A document reserves for its other site only if that site names the site of the document in `OBJEKAT_ID_01_ZA_REZERVACIJE`. It becomes `stock_reservation`, divided by the pieces of the site that reserves. The matching issue on that site makes no movement. Any other document on the reservation site moves stock there like everywhere else. In ACIS the goods set aside count as stock on both sites; in the new model only on the first.
9. **Prices of one day.** If a site has two price lists with the same date, the higher list number (`BROJ_CENOVNIKA`) wins, as when ACIS prices a sale. A price that loses is listed when it differs. ACIS sets no order for two lists with the same date and the same number; in the trial it took the one with the lower key, and so does the loader, always with a message if the prices differ. ACIS's copy of the price in the stock table goes by the key of the list instead, so the two can disagree inside ACIS; the reconciliation lists such items. A partner who uses the other list keeps it.
10. **Price of a partner.** A partner's own list applies only at the site of that list. The rank picks the first, second or third price, also from the list of the site when the partner has no own list. Ranks 2 and 3 are loaded, and 0, a negative rank or an empty one means the first price. For rank 1 and ranks above 3 ACIS reads no list price ([BR-PRC-008](../../business-rules/price-selection/BR-PRC-008.md), `HYPOTHESIS`), so the list is not assigned and the partner is listed. Two differences remain:
   - **No price in the list.** When the list gives no net price for the partner (another site than that of the own list, an empty second or third price, a price of 0, a date before the first list), ACIS takes the current price from its stock table, whatever the date of the document. The model keeps no such copy. It takes the first price of the site on that date, or has no price. The same goes for a partner whose own list was held or whose rank is unclear.
   - **Offers that were held back** (rules 14 to 16). While one is held, the new system must not be used to tell a customer a price.
11. **Kinds with lines in another table** are held back. A document of such a kind blocks nothing unless it also has lines in `DNEVNIK`.
12. **Exchange rate** is stored as ACIS wrote it. Depending on parameter 79 ACIS divides or multiplies by it, so its direction is open (question 18) and every foreign document is listed. The amounts of its lines are in the base currency, as in ACIS. A price list in a foreign currency keeps its currency; ACIS converts such a price by the rate of the document, which the model leaves to the program that sells.
13. **Price lists by payment method.** With parameter 171 or 172 on, ACIS keeps a separate list for each payment method. The model has no place for that yet, so all price lists are held back. If the firm uses it (question 15), the model has to be extended first. Lists for a single address of a partner (parameter 186) are not read either; their columns are marked `later` or `open`.

14. **Special offers.** ACIS looks at them before any price list ([BR-PRC-002 to 007](../../business-rules/price-selection/README.md)). The owner confirmed that the firm uses them. Loaded are offers for one partner, a group of partners or everyone, on one item, an item group or all items, for any or one payment method, with a period to the second, a price, up to five discounts, or both. If a header has several lines, each becomes a rule of its own.
15. **Offers that the model cannot express are held back:** for contacts or inner sites, for a manufacturer, category, supplier or parent item, by delivery method, and by quantity or amount. An offer that can never apply in ACIS (a kind that ACIS does not look up, a condition that is switched off, no period, nothing given) is held as `PROMOTION_NEVER_USED`.
16. **Which offer wins** is not data. ACIS goes partner, group, everyone, first for one item and then for groups and all items (parameter 170). It takes each value from the newest offer that has it, so a price of one offer can meet a discount of another. The search ends only at a first discount or a net price above 0. An offer for the payment method goes before the general one ([BR-PRC-003](../../business-rules/price-selection/BR-PRC-003.md)), and contacts would go before partners. The test repeats that rule on the loaded offers and gets the price and discounts of the ACIS procedure in every tried case (final documents, parameter 170 on and 520 off). An offer that is held back can hide another one in ACIS, so one held offer makes other prices doubtful too. Two offers for the same place decided on the same day are listed, because ACIS sets no order between them. On final documents ACIS applies only the first discount ([suspicions D-01 to D-03](../../business-rules/price-selection/README.md)); all are loaded.

## What the trial showed about ACIS

On an empty ACIS structure with invented data, `VERIFIED` there and not on real data:

- ACIS has foreign keys from a line to its document and item, so a line without either cannot be entered while they are active.
- **Changing the pieces in a unit changes past stock.** ACIS divides old sales by today's number. After the change, the stock table and the documents disagree until the next recalculation, and then the old quantity is lost. The average cost changes too.
- If a site has a reservation site and a document has an empty (NULL) `INT_OBJEKAT_ID`, ACIS leaves the document out of stock without a message. A value of 0 is counted. The new model counts both and reports the document.
- If a site has a reservation site and nothing is reserved for an item, ACIS writes NULL, not 0, into `REZERVISANO` and `RASPOLOZIVO`. In the sample this is so for 57 of 60 items on that site. A report that adds or filters these columns would skip them.
- Of two price lists with the same date, a sale takes the one with the higher number and the stock table the one with the higher key. The two prices can differ.
- ACIS copies the newest price list into the stock table even when its date is in the future. The new model uses a price from its date.
- `VALUTA_ID` defaults to 0 in the final set and to 1 in the initial set, so 1 may mean "nobody chose a currency".
- With module 1 and parameter 146 off, a price change writes VAT as 20 % of a difference that already contains VAT: 4.00 instead of 3.33 on a difference of 20. Known from [BR-PRC-071](../../business-rules/line-calculation/BR-PRC-071.md); here it appears as `NET_PLUS_VAT_IS_NOT_GROSS`.
