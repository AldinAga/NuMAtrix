# Struktura repozitorija

Jedan repozitorij za cijeli proizvod. Direktoriji označeni sa * nastaju tek nakon faze 2.

```
/
├── README.md, MASTERPLAN.md, ROADMAP.md, PROJECT-STATUS.md
├── ARCHITECTURE.md, DECISIONS.md, SECURITY.md
├── RISK-REGISTER.md, UNKNOWN-DATA.md
├── CLAUDE.md, AGENTS.md
├── docs/
│   ├── adr/                odluke
│   ├── batches/            prijedlozi i izvještaji
│   ├── compliance/         propisi i zvanične specifikacije
│   ├── discovery/          nalazi o ACIS-u
│   ├── plans/              planovi
│   └── rules/              kartice poslovnih pravila (od BATCH-0002)
├── data/catalog/           izvedeni katalog, bez SQL tijela i podataka
├── tools/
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
└── deploy/ *
```

## Pravila

- `main` je zaštićen: pull request, prolazni testovi i pregled. Grane: `batch/NNNN-naziv`.
- CI od početka: testovi alata, provjera linkova, skeniranje tajni. Kasnije: build, testovi arhitekture i testovi pariteta.
- Modul smije zavisiti samo od ugovora drugog modula; to provjerava test arhitekture.
- Oznake verzija (`v0.x`) od prvog pilota. Batch završava oznakom `batch-NNNN`.
