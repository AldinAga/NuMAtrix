# Web shop connection: ERP and WooCommerce

BATCH-0013. Read 2026-12-26. Everything under "Design" is `PROPOSED`; the real connection starts after ROADMAP Phase 4. Questions for people, in Serbian: [PITANJA.md](PITANJA.md). Local test: [mock-shop](../../../prototypes/mock-shop/README.md). Decision record: [ADR-0026](../../adr/0026-sales-channel-adapter.md).

**What a developer must not get wrong**

1. Send the **whole wanted state in absolute values**, never a difference. "Stock is 4" can be repeated; "one less" cannot.
2. **Read orders by asking the shop.** Webhooks may speed this up, but nothing may depend on them.
3. Read orders **before** publishing stock, and publish the stock of an item **again after every order** that touches it, even when our number did not change.
4. An answer that did not arrive means *unknown*, not *failed*.
5. A price of zero, no price, or an unusual jump is never published by itself.
6. The connection never deletes in the shop, and never makes a refund.
7. Before writing, check that the stored product ID or order ID **still belongs to the same code or order key**. After a restore of the shop it may not.
8. Connect orders from a stated moment. Finished orders from before it must not reserve goods that left long ago; open ones still hold goods and go to a person.

## 1. What is known

### The site today

| Fact | Evidence | Label |
|---|---|---|
| Two product pages and the home page show regular and sale price, code and "Na zalihama", but no cart. They offer a phone number of the stores and an inquiry by e-mail | [product 1](https://numanovic.com/proizvodi/trosed-domino/), [product 2](https://numanovic.com/proizvodi/komoda-chikuma-chkk231-u60/), read as text; a button drawn by a script could be missed | VERIFIED for these pages |
| The terms do describe an order through the site: it is an offer, and the contract arises when the company confirms it. Availability, delivery time and final price are confirmed then | [terms of use](https://numanovic.com/uslovi-koriscenja/) 2.4, 5 | VERIFIED |
| Prices include VAT; delivery and assembly are extra. No card payment online | same, 4 and 6 | VERIFIED |
| Discounts of 3, 5 and 7 % over 300,000, 600,000 and 900,000 RSD in one contract | [payment terms](https://numanovic.com/korisnicki-servis/) | VERIFIED |
| The shop runs on WooCommerce | Project goal set by the owner; the pages themselves do not show it | REPORTED |
| Item codes on the site are the same as in ACIS | Owner, 2026-12-26 (U-63); stage 0 compares them before anything is written | REPORTED |
| WooCommerce version, theme, extensions, stock management on or off, who updates the site | U-60 | UNKNOWN |

**Consequence.** There is probably no stream of web orders to connect today. The useful first step is correct prices and availability. **Owner's decision, 2026-12-26: the site stays a catalogue with inquiries (U-61).** Stages 0 to 2 in section 10 apply; sections 4 to 6 stay as the specification for a later change or another company.

### ACIS

All `VERIFIED` in the MAIN export, by name.

| Object | Content |
|---|---|
| `ARTIKAL.ZA_WEB`, `ARTIKAL_OBJEKAT.ZA_WEB` | A mark that an item is for the web, for the whole company or per location |
| `WEB_NARUDZBA`, `WEB_NARUDZBA_DETALJI` | Web order: web user, number, date, location, processed; lines with item and quantity only. **No price, no payment, no delivery address** |
| `KORISNIK_WEB*`, `PP_KORISNIK_WEB` | Web users and their link to partners and contacts |
| `NACIN_PLACANJA_ID_ZA_WEB` in `VRSTA_DOKUMENTA` and `VRSTA_DOKUMENTA_OBJEKAT` | Means of payment for the web, per document kind and location |

The counters of both order tables are 0 in the export, and no routine in the database uses the tables apart from the triggers that assign an ID. That they were never used is therefore a `HYPOTHESIS`; the database copy settles it (U-01). The new model must not copy this structure, because an order without a price cannot be checked.

### WooCommerce

| Topic | What the official text says | Source |
|---|---|---|
| Products | `sku` unique; `regular_price`, `sale_price`; `manage_stock`, `stock_quantity`, `stock_status` (`instock`, `outofstock`, `onbackorder`) | [Products](https://developer.woocommerce.com/docs/apis/rest-api/v3/products/) |
| Batch | Up to 100 objects in one request by default | same, and [Orders](https://developer.woocommerce.com/docs/apis/rest-api/v3/orders/) |
| Orders | Filters `modified_after`, `dates_are_gmt`; `orderby=modified`. States pending, processing, on-hold, completed, cancelled, refunded, failed, trash. `order_key` | [Orders](https://developer.woocommerce.com/docs/apis/rest-api/v3/orders/) |
| Stock and states | Pending may hold goods for a set time; on-hold and processing reduce stock; cancelled returns it | [Order statuses](https://woocommerce.com/document/managing-orders/order-statuses/), [Products settings](https://woocommerce.com/document/configuring-woocommerce-settings/products/) |
| Webhook | Signed with HMAC-SHA256 of the body, base64. **No retry is described** | [Webhooks API](https://developer.woocommerce.com/docs/apis/rest-api/v3/webhooks/) |
| Webhook switched off after failures | **The texts disagree:** "5 consecutive" non-2xx in the API text, the seventh in the user text for version 11.4, where 200 to 302 count as success. The code of 11.4.1 follows the user text | same, and [Webhooks](https://woocommerce.com/document/webhooks/) |
| Refund | `api_refund` is **true by default** and sends money back through the payment provider; `api_restock` is also true by default | [Order refunds](https://developer.woocommerce.com/docs/apis/rest-api/v3/order-refunds/) |
| Sign-in | Key and secret over HTTPS | [REST API](https://woocommerce.github.io/woocommerce-rest-api-docs/) |
| Repeated request, change only if unchanged | No such feature found in the pages read | |

The pages were read through a text extraction tool, so wording is not quoted here.

**Seen on a real WooCommerce 11.4.1** (WordPress 7.2, empty local installation, taxes off, no extensions, 2026-12-26; `contract_probe.py`), `VERIFIED` for that installation only:

| Question | Answer |
|---|---|
| Same code twice, also in other letters | Refused, `product_invalid_sku` |
| Sale price equal to the regular one | Dropped without an error |
| More than 100 in a batch | Refused, 413; one bad entry does not stop the others and carries its ID |
| Stock after an order | Taken for on-hold, processing, completed. Returned for cancelled, pending **and failed**. Not returned for refunded |
| `modified_after` | Does **not** find the same second, so the overlap is needed |
| Same state written again | Moves the change time |
| Partial refund | State and total stay the same, `refunds` lists it, the change time moves |
| Order in the bin | Not listed, but still readable by ID with state `trash` |
| Order of 3 with stock 1 through the API | Accepted, stock becomes -2 |
| Dated sale | The price shown changes on time even without the scheduled job; the sale fields stayed filled |

## 2. Who owns what

One owner per fact (ADR-0006). The other side holds a copy and never writes back. Confirmed by the owner on 2026-12-26: after the connection prices change only in the ERP, pictures and descriptions stay on the site.

| Data | Owner | Note |
|---|---|---|
| Code, price, sale price and its dates, VAT rate, stock | ERP | Changes in the shop's administration are overwritten, and reported. An order placed at such a price goes to a person |
| Whether an item is offered on the web | ERP | |
| Description, pictures, category, order of display, SEO | Shop | The ERP never sends them |
| New order as the customer placed it, including the price | Shop, until the ERP takes it | The price that the customer saw is kept, also if ours is different now |
| Order after it is taken: goods, delivery, receipt, cancellation | ERP | The shop gets the state |
| Customer | ERP partner register; the shop account stays the shop's | Section 6 |

## 3. Items, prices, stock: ERP to shop

**Link.** By code (`sku`), then by the shop's product ID, which is stored. Codes are compared without regard to upper and lower case. An unknown code, a code found twice, or a product that has disappeared is reported and left alone. Creating products is a setting, off by default; a created product is a **draft**, because only a person can add pictures and text.

Before each batch the ERP reads the products that it is about to change. If the ID now belongs to another code, nothing is written, the link is dropped and the code is searched again. The same reading shows what the shop has now, so unchanged items are not sent and the brakes below compare with the truth, not with memory.

**When.** A change of price, stock or web mark sets the item as "to publish", in the same database transaction. A worker sends all marked items every minute or two. If an item changes ten times while the shop is down, only the last state is sent.

**Price**

- `regular_price` and `sale_price` are final prices with VAT, two decimals, computed by the ERP under ADR-0010 with a named rounding (half away from zero here). Round first, check afterwards. How the shop is set up for taxes is a stage 0 question.
- `date_on_sale_from_gmt` and `date_on_sale_to_gmt` are sent with the sale price, so that a sale ends on time also when the ERP is down.
- The ERP refuses to publish when there is no price above zero, or the sale price is not below the regular one. In ACIS, price selection ends with **0** when it finds nothing (BR-PRC-001), so this is a real case.
- A change larger than a set percentage waits for a person. **Both** amounts are watched, because a wrong regular price with an unchanged sale price is a false discount. The approval belongs to that exact price and ends when another price comes, so it cannot be used again months later.
- The change is measured from the last price of ours that the shop has: the last confirmed one, or a later one whose answer was lost, if the shop shows it. A price typed in the shop does not count.
- When the shop shows something else than we sent, someone changed it there. Ours is put back without waiting for approval, and reported. If a new price of ours waits for a person, the last confirmed one is put back meanwhile.
- A sale that ends, or a start date that has passed, is not a change by hand, also when the shop clears those fields itself.
- A sale whose end has passed is not sent again.
- **A held price does not hold the stock**, which is still published.
- **The struck-through price is a legal matter.** When a price reduction is announced, the previous price is the lowest one that the trader offered in the 30 days before the reduction began; for goods shorter in the range, in at least 15 days. Within one sale that falls step by step without a break, it stays the lowest price of the 30 days before the **sale began**, not of the last 30 days. Perishable goods are excepted. Source: Trade Act art. 37, amended by [Sl. glasnik RS 35/2026](https://www.paragraf.rs/izmene_i_dopune/230426-zakon-o-izmenama-i-dopunama-zakona-o-trgovini.html), art. 14, read at Paragraf (`VERIFIED` text; application to this shop: lawyer, U-64). The ERP therefore needs a history of offered prices per item and must compute this value, not let someone type it.
- Discounts by contract value (section 1) do not belong in the item price. If orders come online, the shop would have to compute them; open, U-61.

**Stock**

`published = max(0, on hand - all reservations - safety stock)`, whole units, for the locations that supply the web.

- *All reservations* are those of the stores and those of web orders, each once. In ACIS terms *on hand* is `KOLICINA`; `RASPOLOZIVO` already has reservations taken off (BR-INV-001), so subtracting from it would count them twice.
- A location with negative stock lowers the sum (+5 and -3 give 2). That is the careful choice, and the negative location is reported; the owner may decide otherwise (U-62).
- A web order reserves when its goods the shop has already taken from its own number: on-hold, processing, completed but not yet shipped by us, and any unknown state.
- *Pending* orders are **not** subtracted. The shop holds those goods itself and has not reduced its number; subtracting would count them twice.
- Which locations supply the web, and whether goods on display count, is open (U-62). ACIS allows negative stock (BR-INV-003); the published number stops at zero.
- **Two modes.** `quantity` publishes the number. `status` publishes only available or not available, which fits a site without a cart: the shop then never changes our number, and the race below does not exist. `PROPOSED` for the first step. `quantity` is allowed only when orders are connected; otherwise each publication would undo what the shop has sold.

**The unavoidable race.** WooCommerce offers no "change only if still 5". If a customer orders between our reading of orders and our publishing, our older, higher number overwrites the shop's. The next cycle reads the order and publishes again. In between, about one cycle, the last piece can be sold twice. Safety stock makes this rarer; only a person can solve it when it happens (section 4, `MANUAL`).

**Removing an item** hides it (`private`). When it comes back, a person publishes it again. Nothing is deleted. The nightly comparison hides it again if it became public by hand or by a restore. This also covers a public product that the ERP never linked, because its item is not for the web.

**Brakes.** If more items than a set number would fall to zero or be hidden in one run, compared with what the shop shows now, nothing is sent until a person confirms. This stops an empty or half-loaded ERP from clearing the shop, also at the first connection.

## 4. Orders: shop to ERP

**Reading.** Ask for orders changed after the last seen change time minus an overlap (300 seconds), ordered by change time.

- Do **not** walk by page number: when an order changes while pages are read, it moves to the end, everything shifts by one, and an unread order lands on a page already read. Move the time limit forward instead. The test shows the loss with page numbers.
- The time comes from the shop, not from our clock, and only from this list. An order read because of a webhook must not move it.

**Identity.** Shop, order ID **and** `order_key`. The ID alone is not enough: a shop restored from a backup gives the same ID to a different order.

**Start.** A channel has a moment from which orders count. At the connection all older orders are read once. A finished one is only noted. One that is still open (on-hold, processing, unknown state) keeps its goods reserved, because the shop has already taken them from its number, and goes to a person: it may be in the ERP under another number.

**Taking an order** is one transaction: order, lines, reservation, ERP number. The same order with the same content does nothing, however often it arrives. An older version than the stored one is ignored.

| Shop state | ERP |
|---|---|
| `pending`, `checkout-draft` | Noted as WAITING; no number, no reservation |
| `on-hold`, `processing` | NEW: number and reservation |
| `completed` without our decision | Reservation, and MANUAL: someone closed it in the shop, or the ERP lost its decision in a restore |
| `cancelled`, `refunded`, `failed` before we decided, or back to `pending` | Reservation released, reported if it had one. If it returns later it is MANUAL |
| `trash` | Not listed, so only the nightly comparison notices it, by asking for the ID. Reservation released, reported |
| Unknown state from an extension | Reservation, and MANUAL |

**MANUAL** means that a person decides. It is reported once while it lasts, and again when it ends and comes back:

- unknown code, wrong currency, parts that do not add up to the total;
- not enough goods, also when a store sells them **after** the order was taken, and checked again before shipping;
- content different from what we took over, also if the order was cancelled or pending in between;
- any refund, which can leave state and total the same;
- a price that the ERP did not offer around that time, wrong VAT on an item or on delivery, a fee or discount line, delivery without a service item;
- a reused ID, or an order that went back in time.

Goods stay reserved meanwhile. The person ends it by stating the **quantities that will really be delivered**; those are then reserved and booked. Only known codes and whole numbers from zero up are accepted, and more than was ordered needs an extra confirmation. If the order changes in the shop afterwards, the settlement ends, the reservation follows the order again and a person decides anew.

**Which price was offered.** The ERP keeps every price it sent, with the time of sending and of confirmation. An order is compared with all prices valid within the overlap (300 seconds, limits included) around its creation, including the start and end of a sale. A line may differ from quantity times price by 0.01 at most. If the answer to a price change was lost, both the old and the new price are accepted, because the shop may have shown either.

**After our decision** (shipped or cancelled) the shop can no longer change our order. A cancellation, a change or a return to an earlier state is reported.

**Amounts** are read from the text fields `total`, `total_tax`, `shipping_total` and so on. The line field `price` is a number with a rounding error and is not used. Ask with `dp=6`, add up, and round the sum once: with tax rounded at subtotal level, sums of two-decimal lines can differ by small amounts from a correct total. VAT for the books comes from the ERP's own calculation; if the shop reports VAT, a line that differs by more than 0.01 goes to MANUAL. If taxes are switched off in the shop, it reports none, and only that is accepted. Shipping and assembly need their own service items (accountant).

**Payment.** `payment_method`, `date_paid_gmt` and `refunds` are stored as events for the fiscal step, which has its own deadlines, also for an order that was paid and refunded between two readings. `processing` does **not** prove payment: cash on delivery has it too. For a transfer the bank statement decides. A paid order that ends as cancelled, failed or refunded, in the shop or by us, is always reported: money and receipts must be checked. So is a payment that arrives after we cancelled.

**What the order becomes** is a customer order with a reservation, not an invoice and not a fiscal receipt. By the site's own terms the contract arises when the company confirms, so confirmation is a step by a person until the owner decides otherwise.

**Fiscal receipt.** [RULES.md](../fiscalization/RULES.md) section 9 applies. One consequence matters here: if the site ever takes cards, the payment is an advance, whose receipt is due **at once** (FR-24, `HYPOTHESIS`, accountant). An ERP that is down, or a cycle that is late, then breaks a rule. Card payment must not be switched on before that is solved. Cash on delivery and a payment order do not have this problem in the same form.

## 5. Order state: ERP to shop

| Our decision | Shop state |
|---|---|
| Taken, in preparation | nothing is sent |
| Shipped or collected | `completed` |
| Cancelled | `cancelled` |

- **Read, then write.** If the state is already the wanted one, nothing is sent, so a repeat after a lost answer does not trigger a second mail to the customer.
- If the shop is already in another final state, nothing is overwritten and a person is told. A small gap remains between reading and writing.
- Money back is **never** triggered through the API. A refund is a decision of a person, with its own fiscal receipt. If a later version needs the refund call, it must send `api_refund: false`.

## 6. Customers

- An order keeps the name, address, phone and e-mail that were typed. A **consumer** does not become a partner in the ERP by itself.
- A company becomes a partner after a person confirms it. The checkout then needs a field for the tax ID (PIB), checked by control digit. Whether a company's web order is a retail sale is open in [PITANJA-ZA-POTVRDU](../PITANJA-ZA-POTVRDU.md) (R1).
- The same e-mail or phone only **suggests** an existing customer. Nothing is merged automatically.
- Personal data stay out of logs, messages and the stored comparison data; these use order numbers. Retention in the ERP and deletion on request: lawyer (U-64).

## 7. When something fails

| Event | What happens | Test |
|---|---|---|
| Request lost, or done and the answer lost | Item stays marked and is sent again; the same state twice does no harm | `test_every_unclear_answer_is_repeated_without_harm` |
| 429, 5xx, a maintenance page with code 200 | Unclear: pause, then repeat | same; `test_pause_after_429_is_respected` |
| An old request is processed late and overwrites a newer one | Not visible at once; the nightly comparison repairs it | `test_late_request_overwrites_and_the_comparison_repairs` |
| Webhook twice, out of order, forged, lost, switched off | No effect on the result | `test_webhook_...`, `test_disabled_webhook_changes_nothing` |
| Same order read many times | One ERP order | `test_order_is_taken_once_and_holds_goods` |
| Order placed between reading and publishing | Wrong number for one cycle, then right | `test_order_between_reading_orders_and_publishing_stock` |
| One bad item in a batch | The others are published, this one is reported, and again if it is refused anew later | `test_one_bad_item_does_not_stop_the_others`, `test_refusal_that_returns_is_said_again` |
| Create product, answer lost | Search by code finds it; one draft | `test_create_with_lost_answer_makes_one_draft` |
| **Shop down** | The ERP and the stores work as usual; later the last state is sent once | `test_shop_down_only_the_last_state_is_sent` |
| **ERP or its connection down** | The shop goes on selling from the last published numbers; orders wait and are read in order later | `test_erp_down_for_two_days` |
| Too much sold in the meantime | MANUAL; the customer is called. No automatic cancellation | `test_more_sold_than_we_have`, `test_a_store_sells_what_a_web_order_holds` |
| ERP process dies at any point | A transaction is whole or absent; the cycle repeats | `test_crash_...` |
| Key refused | Alarm, every time it happens; nothing is lost or marked as sent | `test_refused_key_loses_nothing`, `test_refused_key_is_said_again` |
| Price changed by hand in the shop | Put back and reported; an order at that price goes to a person | `test_price_typed_in_the_shop_is_not_our_offer` |
| Payment after we cancelled | Reported: return the money | `test_payment_after_we_cancelled` |
| **Shop restored from a backup** | Orders: reused IDs are recognized by `order_key`, missing ones and those that went back in time are reported. Products: a reused ID is not written to. Run the comparison **before** the normal cycle | `test_shop_restored_...`, `test_restored_shop_...`, `test_product_number_reused_after_a_restore` |
| **ERP restored from a backup** | Orders are read again and prices and stock repaired by the comparison. **Decisions made after the backup are lost**: such orders are completed in the shop and open here, so they become MANUAL. ERP numbers given after the backup are given again | `test_erp_restored_...` |

**How long may the shop sell without the ERP?** Without an extension in the shop, the ERP cannot stop it. Choices: accept it; higher safety stock; or a small extension that hides the button when the last sign of life is too old. Owner, only if orders come online (U-61).

**Nightly comparison** reads all products and orders and compares them with the ERP. An order that the ERP holds and the list does not show, such as one from before the connection, is asked for by its ID. It also runs after every restore. It reports products without an item, a code that the shop has twice, orders that only one side has and every value that it repairs. More than a page of orders changed within one second can escape the normal reading; the comparison finds them. The number of repairs is itself a signal: it should be close to zero.

## 8. Technical frame

- A separate adapter in the central backend (ADR-0003), with its own tables. No network call inside a posting transaction. The ERP core knows "sales channel", not "WooCommerce"; a second shop or another platform is another channel.
- The backend calls the shop; the shop does not call the backend. No opening from the internet into the company network is needed. Webhooks would need one, so they wait until measured delay requires them.
- **Key.** A separate WordPress user with only the needed rights. A key with write access can do what its user can, so do not use an administrator. The secret lives in the server's secret store, never in the repository or configuration file, and is replaced when staff change.
- HTTPS with certificate check. Hosting protection may block the calls; agree on an exception with the host.
- Load on the live site is unknown. Measure on a copy: 100 per batch at most, one request at a time.
- Alarms: no successful cycle for 15 minutes, key refused, any MANUAL older than a working day, number of nightly repairs.
- WooCommerce changes several times a year. Before the shop is updated, run `contract_probe.py` on a copy with the new version.

### Settings per channel

| Setting | Neutral default | Company value |
|---|---|---|
| Address, key reference, currency | none, none, company currency | with the owner |
| What is connected: prices, stock, orders | all off | first prices and stock |
| Stock mode; safety stock; locations | `status`; 0; none | U-62 |
| Price list; largest change without approval | none; 50 % | U-62 |
| Moment from which orders count | none, orders not connected | at the start of stage 3 |
| Whether the shop adds VAT; VAT rate on delivery | no; 20 % | stage 0; accountant |
| Largest number of items to zero or hide at once | 20 | after the first comparison |
| Create products | no | |
| State map; service items for shipping and assembly | section 5; none | accountant |
| Overlap; cycle | 300 s; 1 to 2 min | |

The numbers are placeholders, not measurements. Nothing about one company belongs in the code.

## 9. Not covered

Variable products (`products/<id>/variations`, same rules, own endpoint), sets sold as one code, made-to-order goods and fabric choice, coupons and discounts by contract value (such an order goes to a person), several currencies, reviews, customer accounts, export to marketplaces.

## 10. Stages and acceptance

| Stage | Content | Accepted when |
|---|---|---|
| 0 | Reading only, on a **copy** of the site: codes, prices, versions, extensions | Every product is matched with an item or explained |
| 1 | Prices and availability to the copy | 30 days without an unexplained difference in the nightly comparison; probe and failure tests repeated on that version |
| 2 | The same to the live site, first 20 items | Owner approves; return to manual work was tried |
| 3 | Orders, only if the owner wants online sales | Accountant confirmed receipt, VAT and advance; every failure in section 7 repeated on the copy |

Stage 0 to 2 need reliable prices and stock, which is what Phase 3 proves. Stage 3 needs Phase 4. The ROADMAP puts all of it after Phase 4; starting stages 0 to 2 earlier would be the owner's decision.
