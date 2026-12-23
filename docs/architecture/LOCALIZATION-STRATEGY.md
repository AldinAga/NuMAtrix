# Localization and regulatory adapters

Decision: [ADR-0015](../adr/0015-jurisdiction-packs-and-localization.md), proposed.

## Four separate choices

| Choice | Example for NUMANOVIĆ | Decides |
|---|---|---|
| User language | `sr-Latn-RS` | Texts on the screen; per user |
| Document language | `sr-Latn-RS` | Texts on a document; per document or partner |
| Regional format | `dd.MM.yyyy.`, `1.234,56`, `Europe/Belgrade` | Display only |
| Tax jurisdiction | `RS` | Which law applies |

Language never decides the law, and a format never changes a stored value.

## Texts

- Every text on a screen or document has a key. Languages are files, not code. English is the reference and Serbian Latin the first complete language.
- Every language must have the same keys; a missing text is an error in the build, not an empty label.
- Search treats `č`, `ć`, `š`, `ž` and `đ` predictably, and sorting follows the language.
- Amounts are stored as decimals with a currency, time as UTC with the company's time zone. A business date is a date without time.
- Serbian Cyrillic is possible later. Names of companies and people are not transliterated automatically.

## Jurisdiction packs

A pack contains everything that is true for one country. Business modules ask for a capability and receive the pack of the company's jurisdiction. There is no fallback: a missing capability stops the operation, because applying the law of another country is worse than stopping.

| Capability | Serbian pack | State of the rules |
|---|---|---|
| Fiscalization: ESIR, L-PFR, smart card | Separate adapters behind one contract | Official documents listed; own or approved ESIR is open |
| Electronic invoicing | SEF, eOtpremnica | Official documents listed |
| VAT | Rates, records, returns, valid by date | The new regime of 1 January 2027 needs analysis |
| Statutory accounting | Chart of accounts, KEPU, KIR, KPR, retention | Not analyzed |
| Payroll | Taxes, contributions, electronic return | Not analyzed |
| Consumer protection | Complaint deadlines and register, price display | New law of 2026, see below |

Sources and dates: [REGULATORY-BASELINE.md](../compliance/REGULATORY-BASELINE.md).

Rules in a pack have a validity period, so an old document is always calculated by the rule of its date. Each rule names its source. Adapters follow ADR-0009.

## Adding a country

New pack, new texts, official test cases, and review by a local accountant. If the core has to change, the boundary was wrong and an ADR is needed. The first proof is a pack for an invented country in the test suite.
