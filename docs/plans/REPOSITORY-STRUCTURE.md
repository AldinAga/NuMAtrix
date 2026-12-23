# Struktura repozitorija

Jedan repozitorij za cijeli proizvod. Direktoriji označeni sa * nastaju tek nakon faze 2.

```
/
├── README.md, MASTERPLAN.md, ROADMAP.md, PROJECT-STATUS.md
├── ARCHITECTURE.md, DECISIONS.md, SECURITY.md
├── RISK-REGISTER.md, UNKNOWN-DATA.md
├── CLAUDE.md, AGENTS.md
├── .claude/                definicije agenata, hook i podešavanja
├── tasks/                  zadaci po batchevima i pregled (BOARD.md)
├── docs/
│   ├── adr/                odluke
│   ├── agents/             registar, delegiranje, Git tok rada
│   ├── batches/            prijedlozi i izvještaji
│   ├── benchmarks/         izmjereni rezultati
│   ├── business-rules/     kartice poslovnih pravila (od BATCH-0002)
│   ├── compliance/         propisi i zvanične specifikacije
│   ├── database/           mape objekata i kvalitet podataka
│   ├── discovery/          nalazi o ACIS-u
│   ├── integrations/       ugovori spoljnih interfejsa
│   ├── plans/              planovi
│   ├── testing/            kontrolne tačke kvaliteta
│   └── ux/                 istraživanje, dizajn i metrike
├── data/catalog/           izvedeni katalog, bez SQL tijela i podataka
├── tools/
│   ├── governance/         provjera agenata, registra i zadataka
│   ├── metadata/           parser i katalog
│   └── verification/       upiti samo za čitanje, za izolovanu kopiju
├── parity/                 testovi pariteta sa pseudonimizovanim podacima
├── prototypes/             odbacivi prototipi iz faze 2
├── src/ *
│   ├── Client.Wpf/
│   ├── Server.Host/
│   ├── Worker.Host/
│   ├── Modules/<Modul>/    domen, ugovor, baza i testovi modula
│   └── Adapters/           Fiscalization, Sef, Eotpremnica, AcisRead, WooCommerce
├── tests/ *
└── infrastructure/         planovi i skripte za izolovane okoline
```

## Pravila

- U `main` se ulazi samo kroz pull request, uz prolazne testove i pregled. GitHub to na trenutnom planu ne nameće tehnički ([Git tok rada](../agents/GIT-WORKFLOW.md)). Grane: `batch/NNNN-naziv`.
- CI od početka: testovi alata, provjera linkova, skeniranje tajni. Kasnije: build, testovi arhitekture i testovi pariteta.
- Modul smije zavisiti samo od ugovora drugog modula; to provjerava test arhitekture.
- Oznake verzija (`v0.x`) od prvog pilota. Batch završava oznakom `batch-NNNN`.
