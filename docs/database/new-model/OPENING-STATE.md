# Opening state on the starting day

BATCH-0012, 2026-12-26. Status: `PROPOSED` ([ADR-0024](../../adr/0024-opening-state-instead-of-history.md)). Tried on invented data only.

The owner decided on 2026-12-26 that the new system starts blank in 2027 and that everything else stays in ACIS. So no old document moves. A blank system still cannot sell on the first morning without items, prices, partners, stock, open orders and unpaid amounts. This page says how those are taken over. **Which of them are wanted and which day it is await the owner's confirmation**; the day is a parameter of the program.

## What is taken over

ACIS documents dated **before** the day count. Documents dated on the day or later do not, and must be entered in the new system.

| Data | In the new system | Rule |
|---|---|---|
| Items, partners, sites, tax rates, payment methods | The same rows | Complete, as in [MIGRATION-MAPPING.md](MIGRATION-MAPPING.md) |
| Price lists | The price valid on the day and later ones | Older prices stay in ACIS |
| Special offers and customer prices | Those that have not ended | Rules 14 to 16 of the mapping |
| Stock | One document `OPENING_STOCK` for each site, one line for each item | Quantity and cost are the sums of the ACIS documents before the day. Retail value of a shop is quantity times the price of the day. Services have no stock |
| Goods set aside | One document `OPENING_RESERVATION` for each site | The sum that is still set aside. It does not say for whom |
| Open orders, of customers and to suppliers | The order with its ACIS number, lines, discounts and agreed advance (`order_terms`) | Open means that ACIS has 0 in `OBRADJEN`. The whole ordered quantity stays on the line; what ACIS had already delivered is in `order_opening` |
| Unpaid amounts and unused advances | One `open_item` for each | From the ledger, see below |

Not taken over: old documents, the ledger, VAT books, settled amounts, ended prices and offers. ACIS has to stay readable for as long as the law requires the records.

## How it is made

```mermaid
flowchart LR
    A[(ACIS copy)] -->|migrate.py| S[(Staging database<br>with history)]
    S -->|reconcile.py, R1 to R8| S
    A --> O[opening.py]
    S --> O
    O --> N[(New database<br>without history)]
    A --> C[opening_check.py]
    S --> C
    N --> C
```

The whole history is loaded once more into a staging database, because stock can only be trusted when it is added up from checked documents. The staging database is thrown away afterwards. The new database is made in one transaction; it is complete or empty.

## Orders

- ACIS links a delivery to an order only as a document, not line by line. The delivered quantity is therefore worked out by item, and fills the lines of that item in their order. Every partly delivered order is listed for a person to look at.
- Held back: an order whose mark is empty, a reversed one, one without lines, one already delivered in full, one of an unknown kind, one with a quantity on the wrong side, and orders that were delivered together by one document, because nobody can tell which quantity belongs to which.
- In a line of a purchase order ACIS leaves the net invoice value empty. The amounts come from the cost columns, which already contain the discount. Whether they also contain landed cost on real orders is open.
- ACIS writes the day of entry as the delivery date when nobody enters one. A delivery date equal to the day of entry may therefore mean "not agreed".
- A customer who exists only as a contact (`KONTAKT`) is not in the model yet (personal data, R-15). Such an order is taken over without a customer and listed. If most shop customers are contacts, this must be solved before the start.

## Unpaid amounts

ACIS has no list of unpaid invoices in the database. The ledger has a debit or credit on an account, sometimes a document, and sometimes a link to the row that it closes. No database code matches payments to invoices ([BR-FIN-200](../../business-rules/receivables-payables/BR-FIN-200.md)); the client may.

1. The crosswalk says which accounts are receivables, payables, advances received and advances paid, by the first digits. The sample uses 204, 435, 430 and 150; **the accountant gives the real list**.
2. The partner is the one on the document of the row. Without a document it is the partner who alone has that account, and otherwise the partner of the row that is being closed. If the document and the account name different partners, or no partner is found, the row is held back.
3. Rows that close each other, or that belong to the same document, make one amount. If the sum is 0, nothing is taken over.
4. If payments were never linked, invoice and payment stay as two amounts with opposite signs. The sum of the partner is right even then. People can settle them later.
5. An advance is tied to an order when the booked document is that order or was made from it. The sum of the booked advances is compared with the agreed advance on the order.

For the final invoice after an advance the program that issues it also needs the VAT of the advance and the number of the fiscal receipt of the advance. **Those are not taken over yet.** Until they are, an order with an advance is best finished in ACIS; that is a question for the accountant.

## Check

`opening_check.py` shares no conversion code with the two programs that fill the databases. It works out from ACIS every row that must be there and compares whole rows.

| Check | Compares |
|---|---|
| O1 | Master data equal to the checked staging database; nothing of the history is present |
| O2 | Prices and offers: valid on the day or later, and no others |
| O3 | Stock, cost and goods set aside, from the ACIS lines before the day. Then the ACIS stock table: opening, held and later documents together must give its quantity |
| O4 | Orders: which are open, delivered quantity; the ordered quantity that ACIS keeps in its stock table |
| O5 | Every document, line, discount and term, whole rows |
| O6 | Every unpaid amount, and the sum for each partner and kind against the ledger |
| O7 | Every trace, held row and message is needed and true |

`LOAD` must be 0 and nothing may be held back as `BLOCK`. The classes are those of [RECONCILIATION.md](RECONCILIATION.md). Two figures come from outside the database and people compare them: the ledger balance of each account printed from ACIS (the ACIS procedure that should keep these sums is empty, so there is no stored total to compare with), and the physical count.

## Proposed order of the switch

1. Weeks before: trial openings on fresh copies. The lists of held and doubtful rows are worked off **in ACIS**: close finished orders, link payments, correct negative stock.
2. Evening before the day: the last sales in ACIS, then a physical count. Differences are booked in ACIS, dated before the day, so both systems agree with the shelf.
3. Copy of ACIS, load, check, opening, check. The accountant compares the figures by site and by account and signs them.
4. The day: work starts in the new system. ACIS is only read.
5. Way back: until the first document is written in the new system, ACIS simply goes on. After that, the documents of the new system would have to be entered in ACIS by hand, so the first shop and the length of that period need a decision of their own.

If shops start one after another, this plan needs an addition: stock and orders can be opened for one site, but what a partner owes belongs to the whole firm, and goods sent between an old and a new shop cross two systems. The program opens all sites on one day.

## Doubtful cases that the program lists

| Message | Meaning |
|---|---|
| `OPENING_NEGATIVE_STOCK` | Less than zero on the day. Taken over as it is |
| `OPENING_VALUE_WITHOUT_QUANTITY` | No goods, but a value is left in the documents. Not taken over; the accountant books it |
| `OPENING_COST_UNUSABLE` | Cost is 0 or has the wrong sign |
| `OPENING_WITHOUT_PRICE` | A shop has goods without a price in its list on the day, or a price in a foreign currency. Retail value 0 |
| `OPENING_PRICE_PER_PIECE` | Stock in packages, price for a piece. Retail value is packages × pieces × price; confirm on one item |

Retail value at the start can differ from the sum of old documents, because ACIS documents keep the price of their own day. The check prints both for each shop. **The accountant decides which one the retail book starts from.**
