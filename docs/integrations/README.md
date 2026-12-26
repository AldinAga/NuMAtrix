# Integrations

Interface contracts and failure matrices for ESIR/PFR, smart card, SEF, eOtpremnica, WooCommerce, e-mail and the ACIS read-only feed. Legal requirements are in the [regulatory baseline](../compliance/REGULATORY-BASELINE.md).

| Area | Document | Local mock |
|---|---|---|
| Fiscal receipts: types, content, advances, refunds, approvals | [RULES.md](fiscalization/RULES.md) | |
| ERP or ESIR to L-PFR and V-PFR: requests, errors, recovery | [PFR-PROTOCOL.md](fiscalization/PFR-PROTOCOL.md) | [mock-pfr](../../prototypes/mock-pfr/README.md) |
| Smart card and certificate file: PIN, renewal, loss | [SECURITY-ELEMENT.md](fiscalization/SECURITY-ELEMENT.md) | |
| SEF: API, states, repeats | [API.md](sef/API.md) | [mock-sef](../../prototypes/mock-sef/README.md) |
| SEF: VAT records and preliminary return | [VAT-RECORDS.md](sef/VAT-RECORDS.md) | [mock-sef](../../prototypes/mock-sef/README.md) |
| SEF: invoice fields | [UBL-MAPPING.md](sef/UBL-MAPPING.md) | |
| Daily reports by e-mail: figures and delivery | [REPORTS.md](daily-reports/REPORTS.md), [DELIVERY.md](daily-reports/DELIVERY.md) | |
| eOtpremnica | [SPEC.md](eotpremnica/SPEC.md) | [mock-sef](../../prototypes/mock-sef/README.md) |
| Web shop: items, prices, stock, orders | [SPEC.md](web-shop/SPEC.md), [PITANJA.md](web-shop/PITANJA.md) | [mock-shop](../../prototypes/mock-shop/README.md) |
| What the ACIS schema holds for all of this | [regulatory-schema.md](../database/regulatory-schema.md) | |

Questions for the owner, accountant, lawyer and authorities, in Serbian: [PITANJA-ZA-POTVRDU.md](PITANJA-ZA-POTVRDU.md). The ACIS feed has no document yet.

The mocks answer only on the local machine and hold invented data. They show that a protocol is sound on paper; they are no evidence about the real systems and no production code.
