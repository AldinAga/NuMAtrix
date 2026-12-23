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
│   ├── architecture/       white-label, podešavanja, izolacija, jezici
│   ├── branding/           specifikacija brenda i slike
│   ├── product/            identitet, moduli, izdanja, prodaja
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
├── assets/branding/        zvanični logotipi i izvedene ikone
├── config/                 šeme, podrazumevane vrednosti i početni profili firmi
├── data/catalog/           izvedeni katalog, bez SQL tijela i podataka
├── tools/
│   ├── branding/           izrada ikona iz vektora
│   ├── config/             provera podešavanja
│   ├── governance/         provjera agenata, registra i zadataka
│   ├── metadata/           parser i katalog
│   └── verification/       upiti samo za čitanje, za izolovanu kopiju
├── parity/                 testovi pariteta sa pseudonimizovanim podacima
├── prototypes/             odbacivi prototipi iz faze 2
├── src/ *
│   ├── NexORIS.Core/       firma, dozvole, moduli, zajednički tipovi
│   ├── NexORIS.Domain/     poslovna pravila, folder po modulu
│   ├── NexORIS.Application/    radnje i ugovori modula
│   ├── NexORIS.Infrastructure/ baza, fajlovi, serverski i pozadinski proces
│   ├── NexORIS.Desktop/    WPF klijent
│   ├── NexORIS.Branding/, NexORIS.Configuration/, NexORIS.Reporting/
│   └── NexORIS.Integrations/   Fiscalization, Sef, Eotpremnica, AcisRead, WooCommerce
├── tests/ *                unit, integration, security, financial-reconciliation, tenant-isolation
└── infrastructure/         planovi i skripte za izolovane okoline
```

## Pravila

- U `main` se ulazi samo kroz pull request, uz prolazne testove i pregled. GitHub to na trenutnom planu ne nameće tehnički ([Git tok rada](../agents/GIT-WORKFLOW.md)). Grane: `batch/NNNN-naziv`.
- CI od početka: testovi alata, provjera linkova, skeniranje tajni. Kasnije: build, testovi arhitekture i testovi pariteta.
- Modul smije zavisiti samo od ugovora drugog modula; to provjerava test arhitekture.
- Oznake verzija (`v0.x`) od prvog pilota. Batch završava oznakom `batch-NNNN`.
- Nalazi o ACIS-u ostaju u `docs/discovery` i `data/catalog`. Predloženi `docs/legacy-acis` nije uveden, da se postojeći linkovi i alati ne kvare.
- Podela `src/` na projekte je predlog i potvrđuje se zajedno sa ADR-0003 i ADR-0004.
