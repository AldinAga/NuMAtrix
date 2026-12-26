# Registar odluka

`Accepted` znači da je odluku donio vlasnik. `Proposed` čeka dokaz ili odobrenje.

| ADR | Odluka | Status | Šta je potrebno za odluku |
|---|---|---|---|
| [0001](docs/adr/0001-discovery-before-production-code.md) | Discovery i Architecture Validation prije produkcijskog koda | Accepted | Zahtjev vlasnika, 23.12.2026. |
| [0002](docs/adr/0002-native-windows-desktop-client.md) | Nativni Windows desktop klijent | Accepted | Zahtjev vlasnika |
| [0003](docs/adr/0003-modular-monolith-central-backend.md) | Modularni monolit sa centralnim backendom | Proposed | Mjerenje preko VPN-a, odluka o offline radu |
| [0004](docs/adr/0004-dotnet-wpf-platform.md) | C# na .NET 10 LTS, WPF | Proposed | Prototip mreže podataka i Windows verzije stanica |
| [0005](docs/adr/0005-database-engine.md) | PostgreSQL 18 kao kandidat za novu bazu; Firebird ostaje izvor za ACIS | Proposed | Benchmark protiv Firebirda 5 |
| [0006](docs/adr/0006-incremental-replacement.md) | Postepena zamjena, jedan vlasnik po podatku | Proposed | Odobrenje vlasnika |
| [0007](docs/adr/0007-legacy-material-outside-git.md) | Stari SQL i podaci van Gita | Proposed, već se primjenjuje | Pregled ugovora |
| [0008](docs/adr/0008-characterization-tests-define-parity.md) | Paritet se definiše testovima na stvarnim rezultatima | Proposed | Izolovana kopija |
| [0009](docs/adr/0009-isolated-regulatory-adapters.md) | Fiskalizacija i SEF kroz odvojene adaptere sa outbox redom | Proposed | Prototip u demo okruženjima |
| [0010](docs/adr/0010-money-and-rounding.md) | Decimalni tipovi i eksplicitna pravila zaokruživanja | Proposed | Analiza obračuna iz BATCH-0002 |
| [0011](docs/adr/0011-agent-organization.md) | Organizacija agenata definisana u repozitorijumu | Proposed | Odobrenje vlasnika; iskustvo iz BATCH-0002 |
| [0012](docs/adr/0012-product-identity-and-single-codebase.md) | NexORIS kao samostalan proizvod sa jednim kodom; Numatrix je izdanje | Accepted | Zahtev vlasnika, 23.12.2026. |
| [0013](docs/adr/0013-tenant-isolation.md) | Posebna baza po firmi, najpre posebna instalacija po kupcu | Proposed | Testovi na izabranoj bazi |
| [0014](docs/adr/0014-configuration-and-branding-engine.md) | Podešavanja sa verzijama i odvojen brending | Proposed | Pregled vlasnika i računovođe |
| [0015](docs/adr/0015-jurisdiction-packs-and-localization.md) | Paket propisa po državi, odvojen od jezika | Proposed | Pregled vlasnika |
| [0016](docs/adr/0016-module-activation-and-licensing.md) | Moduli se proveravaju na serveru; licenciranje je samo tačka proširenja | Proposed | Pregled vlasnika, poslovni model |
| [0021](docs/adr/0021-report-generation-and-delivery.md) | Izveštaj se čuva kao PDF i šalje kroz odlaznu listu sa dnevnikom | Proposed | Izabrana baza, pružalac pošte, odgovori U-40 do U-43 |

Novi ADR piše se prema [predlošku](docs/adr/0000-template.md).
