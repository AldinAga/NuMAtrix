# Company configuration

Schema: [company.schema.json](../../config/schemas/company.schema.json). Decision: [ADR-0014](../adr/0014-configuration-and-branding-engine.md).

## Content

| Group | Settings |
|---|---|
| `identity` | Legal and commercial name, address, tax and registration number, VAT status, bank accounts, contact, website, representatives |
| `organization` | Stores, warehouses, showrooms, offices, organizational units, cost centers |
| `regional` | Country, tax jurisdiction, language, currency, time zone, date and number format, decimals, fiscal year |
| `operational` | Modules, document types, numbering, approvals, payment terms, warehouse, valuation, price and discount policy, reports, notifications, schedules, widgets, roles |
| `integrations` | Environment of fiscalization and e-invoicing, and a reference to the credential |

`null` means "not known yet". Country, tax jurisdiction and currency have no default: a missing value stops the setup instead of silently becoming Serbian.

## Who may change what

Each setting carries its class in the schema as `x-change`:

| Class | Rule | Examples |
|---|---|---|
| `standard` | Administrator | Date format, contact, widgets |
| `approval` | Administrator proposes, a named business owner approves; never the same person | Tax number, bank accounts, discounts, roles, modules |
| `locked` | As `approval` until the first posting; afterwards refused | Currency, decimals, fiscal year, valuation method, existing numbering |

A **new** entry in the numbering list, for example for a new document type, needs approval but is not locked, because it changes no history. Approval names a person other than the author and their business role.

A locked value can change later only through a separate procedure with an effective date, the accountant's decision and a migration that leaves history as it was. That procedure is not designed yet. The classification is a proposal and needs the accountant's confirmation.

## Life cycle

`draft` accepts unknown values. `active` requires everything in `x-required-for-activation`, including country, tax jurisdiction and currency. The NUMANOVIĆ profile is a draft.

## Storage

The repository holds schemas, defaults and a non-sensitive starting profile. In operation the configuration lives in the company's own database, with versions and an audit entry for every change: who, when, old and new value, who approved. Real tax numbers and bank accounts are entered there, not in Git.

## Secrets

A credential is only a reference such as `secret://numanovic/sef-sandbox`. The value is in the protected store of that installation. `tools/config/validate_config.py` refuses setting names that look like a password, key, token or PIN.

## Checks

```bash
python tools/config/validate_config.py
python -m unittest discover -s tools/config/tests
```
