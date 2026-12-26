# Mock web shop with failure tests

BATCH-0013, for [the specification](../../docs/integrations/web-shop/SPEC.md). Throwaway prototype: Python standard library (run on 3.13, Linux), invented data, 127.0.0.1 only. It is not an adapter and must not become one (ADR-0001).

```
python -m unittest discover -s prototypes/mock-shop
python prototypes/mock-shop/contract_probe.py
python prototypes/mock-shop/contract_probe.py http://127.0.0.1:8099 KEY SECRET     # disposable local WooCommerce
python prototypes/mock-shop/real_run.py http://127.0.0.1:8099 KEY SECRET 1         # the same, last number is the seed
```

| File | Content |
|---|---|
| `mock_shop.py` | The part of the WooCommerce REST API that the ERP uses, with faults: lost request, lost answer, late processing, error codes, a maintenance page |
| `sync_client.py` | The ERP side on SQLite: publishing, reading orders, order state, comparison |
| `support.py` | Simulated crashes, the final comparison, and three clients that are broken on purpose |
| `test_items.py`, `test_orders.py`, `test_random.py` | Named cases, and 60 random days with fixed seeds |
| `contract_probe.py` | Asks a shop how it behaves. Runs on the mock, and on a disposable local WooCommerce |
| `real_run.py` | The ERP side against that WooCommerce: random steps with lost requests and lost answers, then a comparison |

## What it shows
- In the tested sequences, after the faults stop and one comparison has run, both sides agree: no order lost or taken twice, same stock, same price unless a person must approve it, and every open conflict reported.
- The checks work: a client that walks by page number loses orders, one that trusts what it sent leaves wrong stock, and one that does not publish after an order keeps selling goods that are gone.

- On 2026-12-26 the mock and a local WooCommerce 11.4.1 gave the same answer to every question of the probe, after three corrections of the mock: a failed order returns stock, an order in the bin is not listed, refunds have their own address. `real_run.py` ended without a difference for seeds 1, 2 and 3. The comparison does find a stock, price or order that is changed on purpose.

**Local WooCommerce for the test:** WordPress, WooCommerce and MariaDB on 127.0.0.1, with outside requests and mail blocked. Key sign-in needs HTTPS, so a one-line `mu-plugins` file sets `$_SERVER['HTTPS'] = 'on'`. Use `woocommerce_calc_taxes` = no and permalinks other than plain.

## What it cannot show
- How the real site behaves: its version, theme, extensions and hosting protection.
- Load, two workers at once, real power loss. A crash is an exception, and time is a virtual clock.
- Not built: variable products, sets, coupons, customers, fiscal receipts (only their events are stored), several locations, price history for the struck-through price, webhooks over HTTP, sign-in other than a key.
- The random days do not cover sales with dates, prices changed by hand, refunds or old open orders. Only named cases do.

## Known limits of the design
- Between reading orders and publishing stock, an order can be overwritten for one cycle. The shop offers no conditional update.
- After a restore of the shop, normal cycles alone do not notice an order that went back in time. The comparison must run first.
- Between reading an order state and writing ours, a cancellation by the customer can be overwritten.
- More than a page of orders changed in the same second, one of them again while being read: found by the nightly comparison.
- Decisions made in the ERP after its backup are lost with it; an order that is completed in the shop goes to a person.
