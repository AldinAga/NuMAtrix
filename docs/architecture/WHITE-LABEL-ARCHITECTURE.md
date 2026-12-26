# White-label architecture

Status: **proposal**, see [ADR-0014](../adr/0014-configuration-and-branding-engine.md). Tried out in `prototypes/white-label`; nothing here is production code.

## Principle

One program, many companies. Differences are data. In order of preference:

| Mechanism | For | Example |
|---|---|---|
| Configuration | Values and switches | Currency, payment terms, active modules |
| Branding profile | Look and wording | Name, colors, logo, report header |
| Template | Document layout | Invoice, contract, e-mail |
| Feature flag | Gradual release of a finished function | New stock list for one company |
| Policy extension point | A rule that really differs | Discount approval, valuation method |
| Jurisdiction pack | The law of a country | Serbian fiscalization ([ADR-0015](../adr/0015-jurisdiction-packs-and-localization.md)) |

A condition on a company name or id in the code is a defect.

## Logical components

| Component | Responsibility | Deployed as (proposal) |
|---|---|---|
| NexORIS Core | Tenancy, module gate, shared kernel | Library |
| NexORIS Desktop | Windows client | WPF application |
| NexORIS Gateway | The only entry for clients: sign-in, session, authorization | Part of the backend process |
| NexORIS Worker | Scheduled reports, mail, outbox | Second process from the same code |
| NexORIS Intelligence | Forecasts and assisted analysis; reads, never posts | Module |
| NexORIS Administration | Company configuration, users, branding screens | Module, shown as Control |
| NexORIS Reporting | Reports, PDF, printing | Library used by backend and worker |
| NexORIS Branding | Profiles, validation, versions | Library |
| NexORIS Configuration | Company configuration and change policy | Library |
| NexORIS Licensing | Entitlements; extension point only | Interface in Core |
| NexORIS Integrations | SEF, fiscal devices, web shop | Adapters (ADR-0009) |

These are boundaries in one modular monolith (ADR-0003), not services.

## Dependency rule

```mermaid
flowchart LR
  Desktop --> Branding
  Reporting --> Branding
  Desktop --> Gateway
  Gateway --> Modules["Business modules"]
  Modules --> Core
  Configuration --> Core
  Branding --> Core
```

Business modules and Configuration never reference Branding. A test checks this for the prototype (`Business_code_does_not_depend_on_branding`). It rules out a direct dependency; it cannot prove that nobody passes a brand value into a calculation by hand, so review still covers that.

## Path of a branding change

1. An administrator edits a draft. The preview affects only that person's window.
2. The server validates: schema, contrast, names, placeholders, assets, font licence.
3. Publication requires the permission `branding.publish`, a reason, and the version on which the draft was based. If someone else published in the meantime, it is refused.
4. A new version is appended. Clients load it at the next start or refresh.
5. Rollback publishes an old version as a new one. Restoring the default publishes an empty profile.

Details: [BRANDING-SPECIFICATION.md](../branding/BRANDING-SPECIFICATION.md).

## Issued documents

An issued invoice is archived as it was sent. A later branding change applies to new documents only. The archived document records the branding version.

## Open points

- Executable, installer and shortcut carry the NexORIS name and icon, because they are fixed at build time. A company-named shortcut can be created during installation.
- Clients at remote sites need a local copy of the active profile, so that a slow link does not delay the start.
