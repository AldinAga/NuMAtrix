# New data model: core

BATCH-0012, 2026-12-26. Status: `PROPOSED` ([ADR-0022](../../adr/0022-core-data-model-and-stock-movements.md)). The model covers what the first read-only pilot needs: items, prices and special offers, sites, partners, stock, documents and lines, and what the starting day needs: open orders and unpaid amounts ([OPENING-STATE.md](OPENING-STATE.md)). It is a prototype. No production code depends on it.

The definition is the SQL itself: [core.sql](../../../prototypes/data-model/schema/core.sql), [import.sql](../../../prototypes/data-model/schema/import.sql) and the PostgreSQL additions in [postgres.sql](../../../prototypes/data-model/schema/postgres.sql). This page explains the choices.

```mermaid
erDiagram
    company ||--o{ site : has
    item }o--|| unit : "is counted in"
    item }o--o| item_group : "belongs to"
    item ||--o{ item_barcode : has
    item ||--o{ item_tax : "taxed from a date"
    tax_category ||--o{ tax_rate : "rate from a date"
    item ||--o{ item_attribute : "dimension, colour"
    partner ||--o{ partner_address : has
    price_list ||--o{ price_list_entry : "price from a date"
    item ||--o{ price_list_entry : priced
    site ||--o| site_price_list : uses
    partner ||--o{ partner_price_list : "pays, by site"
    site ||--o{ price_rule : "offers"
    partner |o--o{ price_rule : "special price"
    partner_group |o--o{ price_rule : "price of a group"
    price_rule ||--o{ price_rule_discount : "up to 9 steps"
    partner ||--o{ open_item : "owes or is owed"
    document |o--o{ open_item : "advance on an order"
    document ||--o| order_terms : "delivery, advance"
    document_kind ||--o{ document : "decides the effect"
    site ||--o{ document : issues
    partner |o--o{ document : "buyer or supplier"
    document ||--|{ document_line : contains
    item ||--o{ document_line : sold
    document_line ||--o{ document_line_discount : "up to 9 steps"
    document ||--o{ document_link : "made from, transfer"
    document_line ||--o| stock_movement : moves
    document_line ||--o| stock_reservation : holds
    stock_movement }o--|| stock_balance : "adds up to"
```

## What changes compared with ACIS

| ACIS | New model | Why |
|---|---|---|
| Two parallel sets of tables, initial (`RM_`) and final | One `document` with `status` DRAFT, POSTED or CANCELLED | The twins differ in defaults and rules ([rm-twins.md](../rm-twins.md)). What the two sets mean for the firm is open (U-04), so the migration loads **one** set at a time and the choice is not built into the model |
| Stock is a table that procedures rewrite; it can disagree with the documents and can hold two rows for one item | `stock_movement` is the only source and rows are only added; `stock_balance` is derived in the same transaction | A disagreement can be found and repaired by adding up |
| Any change of an old line changes stock and cost | A posted document is corrected by a new document | Keeps the past fixed. How users will feel about it is a question for the pilot |
| Highest number plus one | A counter row that is locked (`document_series`) | ACIS's way gave duplicates in tests ([document-numbering.md](../document-numbering.md)). Old numbers may repeat, so uniqueness applies to new documents only |
| 0 and NULL both mean "none" | Only NULL | Real foreign keys become possible everywhere |
| Quantity in `ULAZ` or `IZLAZ`, about 60 amount columns | Direction, one quantity, and the document's own net, VAT and gross, plus cost and retail value | Which ACIS columns are "own" depends on the kind of document |
| Up to five discount columns | One row for each discount step | |
| Price list copied into the stock table | Prices with a date; the newest valid one is looked up | No copy that can go stale. A net price of 0 means "no price", as in ACIS |
| Offers with a kind, a holder kind and a condition as codes, and a number whose meaning depends on the kind | `price_rule` says for whom (`PARTNER`, `PARTNER_GROUP`, `EVERYONE`) and on what (`ITEM`, `ITEM_GROUP`, `ALL_ITEMS`), with real keys; a price, discount steps or both | The database can check that the partner, item or group exists. The order in which offers are tried is a setting of the company, not part of the data |
| 136 columns on an item, many for other trades | A small `item` and `item_attribute` for the rest | Another company adds a property without a new column |
| `_ID` codes with a meaning in program code | `flow` and `stock_effect` on the document kind | The effect is visible in data |

## Rules the database itself keeps

Tested on PostgreSQL 18.7, and the portable ones also on Firebird 5.0.4:

- A movement has the site of its document and the item of its line.
- One line makes at most one movement and at most one reservation.
- A document is reversed at most once, and not by itself.
- A new posted document must have a number from a series of its own site and kind. A migrated one need not.
- An address belongs to the partner on the document; the other site of a transfer is not the same site.
- PostgreSQL only, for now: a posted document with its lines and discounts, movements and reservations cannot be added to, changed, deleted or truncated. Posting therefore writes lines and movements first and sets the status last, in one transaction. The document is locked while a line is written, so another user cannot post it in between; tested with two sessions.

Not kept by the database, so the application must: balance equals the sum of movements, net plus VAT equals gross, stock below zero (`allow_negative` on the site says whether the program refuses or only warns; the owner chose a warning for this company on 2026-12-26), a movement agrees with its line in quantity, direction and date, a line does not both move and reserve, stock moves only when the document is posted. Links between documents, the kept ACIS marks, tax rates and prices can be changed at any time; whether old prices and rates should be closed is a later decision. The owner of the database can switch the protection off; who may do that belongs to the security design.

## Independent of the database engine

ADR-0005 is not decided. `core.sql` and `import.sql` load unchanged on PostgreSQL 18 and Firebird 5. Two things to keep in mind:

- A unique key over several columns treats partly empty keys differently in the two engines, so the model has no such key; a pair is either both filled or both empty.
- Protection against changes and the extra indexes are in a separate file for each engine. Only the PostgreSQL one exists.

The prototype loader and the reconciliation write to PostgreSQL only.

## Shops without a link

[ADR-0020](../../adr/0020-store-node-and-single-writer.md) gives every fact one writer. `origin_node` and `origin_number` identify a document that a shop's computer wrote, so the centre can receive it twice without storing it twice. A transfer stays two documents, one for each site, joined by `document_link`. The limit of 24 hours is a rule of the shop program, not of this model.

## Deliberately left for later

Ledger and VAT books, payments (the owner requires at least 30 % paid before delivery starts, so the sales module has to check it; advances taken over from ACIS are in `open_item`), fiscal receipts, SEF, retail customers (personal data, R-15), offers by quantity or amount and offers for contacts, landed cost, foreign currency amounts on lines and the direction of the exchange rate, warehouse places, serial numbers, item variants, production, accounting periods, draft editing, audit trail (ADR-0018). The mapping lists which ACIS columns wait for them.

## Weak points

- **Cost.** `unit_cost` is stored as ACIS wrote it. How the new system will calculate cost itself is not designed; it needs the accountant.
- **Retail value.** `retail_amount` is quantity times retail price, plus price changes. It is not proven to equal the KEPU book.
- **Services.** ACIS counts stock for a service if a line has a quantity. The staging load keeps that, so the comparison is exact. The opening state leaves it out.
- **Orders use the document tables.** An order has kind `ORDER` and moves no stock. How a delivery is tied to a line of an order in the new system is not designed; only what ACIS had delivered is stored.
- **Kinds of goods** (`GOODS`, `MATERIAL`, …) and **kinds of site** are a first list.
