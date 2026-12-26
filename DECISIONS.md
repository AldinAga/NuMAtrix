# Registar odluka

`Accepted` znači da je odluku donio vlasnik. `Proposed` čeka dokaz ili odobrenje.

| ADR | Odluka | Status | Šta je potrebno za odluku |
|---|---|---|---|
| [0001](docs/adr/0001-discovery-before-production-code.md) | Discovery i Architecture Validation prije produkcijskog koda | Accepted | Zahtjev vlasnika, 23.12.2026. |
| [0002](docs/adr/0002-native-windows-desktop-client.md) | Nativni Windows desktop klijent | Accepted | Zahtjev vlasnika |
| [0003](docs/adr/0003-modular-monolith-central-backend.md) | Modularni monolit sa centralnim backendom | Proposed | Mereno sa zadatim kašnjenjem ([BATCH-0004](docs/batches/BATCH-0004-REPORT.md)); nedostaju stvarno kašnjenje (U-12), i način rada poslovnica (U-13); rad bez veze je odlučen (ADR-0020) |
| [0004](docs/adr/0004-dotnet-wpf-platform.md) | C# na .NET 10 LTS, WPF | Proposed | Tabela je izmerena ([BATCH-0004](docs/batches/BATCH-0004-REPORT.md)); isti test na najstarijem računaru u firmi (U-17) |
| [0005](docs/adr/0005-database-engine.md) | PostgreSQL 18 kao kandidat za novu bazu; Firebird ostaje izvor za ACIS | Proposed | Mereno protiv Firebirda 5 na izmišljenim podacima ([BATCH-0004](docs/batches/BATCH-0004-REPORT.md)); potvrda na kopiji i ko održava PostgreSQL |
| [0006](docs/adr/0006-incremental-replacement.md) | Postepena zamjena, jedan vlasnik po podatku | Proposed | Odobrenje vlasnika; način čitanja iz ACIS-a |
| [0007](docs/adr/0007-legacy-material-outside-git.md) | Stari SQL i podaci van Gita | Proposed, već se primjenjuje | Pregled ugovora |
| [0008](docs/adr/0008-characterization-tests-define-parity.md) | Paritet se definiše testovima na stvarnim rezultatima | Proposed | Izolovana kopija |
| [0009](docs/adr/0009-isolated-regulatory-adapters.md) | Fiskalizacija, SEF i eOtpremnica kroz odvojene adaptere; outbox red za e-dokumente, ne i za fiskalni račun | Proposed | Prototip u demo okruženjima |
| [0010](docs/adr/0010-money-and-rounding.md) | Decimalni tipovi i eksplicitna pravila zaokruživanja | Proposed | Pravilo računovođe o zaokruživanju i provera na stvarnim dokumentima |
| [0011](docs/adr/0011-agent-organization.md) | Organizacija agenata definisana u repozitorijumu | Proposed | Odobrenje vlasnika; iskustvo iz BATCH-0002 |
| [0012](docs/adr/0012-product-identity-and-single-codebase.md) | NexORIS kao samostalan proizvod sa jednim kodom; Numatrix je izdanje | Accepted | Zahtev vlasnika, 23.12.2026. |
| [0013](docs/adr/0013-tenant-isolation.md) | Posebna baza po firmi, najpre posebna instalacija po kupcu | Proposed | Testovi na izabranoj bazi |
| [0014](docs/adr/0014-configuration-and-branding-engine.md) | Podešavanja sa verzijama i odvojen brending | Proposed | Pregled vlasnika i računovođe |
| [0015](docs/adr/0015-jurisdiction-packs-and-localization.md) | Paket propisa po državi, odvojen od jezika | Proposed | Pregled vlasnika |
| [0016](docs/adr/0016-module-activation-and-licensing.md) | Moduli se proveravaju na serveru; licenciranje je samo tačka proširenja | Proposed | Pregled vlasnika, poslovni model |
| [0017](docs/adr/0017-identity-and-access.md) | Lični nalozi u ERP-u; ovlašćenje je radnja, objekat i iznos | Accepted | Odobrio vlasnik 26.12.2026. Dozvole uključuje i isključuje samo vlasnik, po korisniku. Popust do 5 % bez upita. Ostaju stvarna radna mesta (U-46) |
| [0018](docs/adr/0018-audit-trail.md) | Trag o svakoj izmeni u istoj transakciji; otisci i van baze | Accepted | Odobrio vlasnik 26.12.2026. Ostaje ko prima dnevni otisak i rokovi čuvanja |
| [0019](docs/adr/0019-backup-and-recovery.md) | Drugi server, kopija na drugoj lokaciji, nedeljna proba vraćanja | Accepted | Odobrio vlasnik 26.12.2026. Ostaje proba na stvarnoj opremi |
| [0020](docs/adr/0020-store-node-and-single-writer.md) | Mali računar u svakoj radnji vodi prodaju i bez veze | Accepted | Odobrio vlasnik 26.12.2026. Ostaje proba na računaru iz radnje; rok od 24 sata produžava samo vlasnik (U-14) |
| [0021](docs/adr/0021-report-generation-and-delivery.md) | Izveštaj se čuva kao PDF i šalje kroz odlaznu listu sa dnevnikom | Proposed | Izabrana baza, pružalac pošte, odgovori U-40 do U-43 |
| [0026](docs/adr/0026-sales-channel-adapter.md) | Sajt kao prodajni kanal: ERP vlada cenom i zalihom, sam čita porudžbine | Proposed | Odgovori U-60 do U-64 i proba na kopiji sajta |
| [0022](docs/adr/0022-core-data-model-and-stock-movements.md) | Jedan dokument sa stanjima; stanje robe samo iz promena koje se ne menjaju | Proposed | Računovođa: ispravka novim dokumentom, obračun nabavne cene; proba na kopiji |
| [0023](docs/adr/0023-migration-and-reconciliation.md) | Prenos svega iznova, bez pogađanja, uz nezavisno poređenje sa ACIS-om | Proposed | Značenje ACIS šifara (U-47), ko prihvata razlike (U-51) |
| [0024](docs/adr/0024-opening-state-instead-of-history.md) | Novi sistem počinje početnim stanjem na izabrani dan; istorija ostaje u ACIS-u | Proposed | Dan početka i sadržaj početnog stanja (U-48), konta i avansi (U-53, U-55) |

Novi ADR piše se prema [predlošku](docs/adr/0000-template.md).
