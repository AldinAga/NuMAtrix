# ADR-0026: Web shops as sales channels behind one adapter

- Status: Proposed
- Date: 2026-12-26
- Decider: owner

## Context
The ERP must later connect to the company's WooCommerce site, and NexORIS is meant for other companies with other shops. WooCommerce does not describe a retry of webhooks, switches them off after repeated failures, and in the pages read offers neither a request ID against duplicates nor a conditional update (`VERIFIED` in the official documentation, [SPEC](../integrations/web-shop/SPEC.md) section 1). Either side can be down, or be restored from a backup.

## Decision
- The ERP core knows *sales channels*. WooCommerce is one adapter; everything about a company is configuration.
- The ERP owns price, stock and the order after it is taken. The shop owns presentation and the order as placed.
- The ERP publishes complete absolute states. It never sends differences.
- The ERP reads orders by change time. Webhooks are optional hints that only trigger an earlier read.
- An order is identified by channel, order ID and order key, enforced by the database. A product ID is checked against its code before every write.
- Orders count from a stated moment; older ones that are still open go to a person with their goods reserved.
- The ERP remembers every price it sent, and an order at another price goes to a person. Money events (paid, refunded) are stored for the fiscal step.
- A nightly comparison with the real content of the shop is part of the design, not an extra tool.
- The adapter does not delete products and does not refund money.

## Consequences
- No access from the internet into the company network is needed.
- Orders arrive with a delay of one cycle, and stock can be wrong for one cycle. The last piece can be sold twice; a person solves it.
- Changes of price in the shop's administration are overwritten.
- The nightly comparison reads the whole shop, so its load must be measured.

## Alternatives
- **Webhooks as the main path:** a lost message is a lost order, and the backend must be reachable from the internet.
- **A plugin in the shop that writes into the ERP:** the same exposure, plus code to maintain in every shop. A small plugin may still be needed to stop sales when the ERP is silent too long.
- **A ready-made connector or a message broker:** nothing measured requires one. A connector could be reconsidered for a customer with another platform.
- **File import by hand:** remains the fallback when the connection is off.

## Validation
`prototypes/mock-shop` tests the failures against a local stand-in, and the main sequences against an empty local WooCommerce 11.4.1. Still open: a copy of the real site with its extensions, load on its hosting, and the owner's answers U-60 to U-64.
