# ACIS Next Gen

Postepena modernizacija ERP sistema ACIS (Art Computer) za firmu NUMANOVIĆ.

> **Faza: Discovery.** U repozitoriju nema produkcijske aplikacije i ne smije je biti dok vlasnik ne odobri kraj faza Discovery i Architecture Validation.

## Gdje početi

| Želim znati | Dokument |
|---|---|
| Dokle smo stigli i šta je blokirano | [PROJECT-STATUS.md](PROJECT-STATUS.md) |
| Šta je pokazao prvi batch | [Izvještaj BATCH-0001](docs/batches/BATCH-0001-REPORT.md) |
| Cilj, obim i pravila projekta | [MASTERPLAN.md](MASTERPLAN.md) |
| Faze i uslovi za prelazak | [ROADMAP.md](ROADMAP.md) |
| Šta još ne znamo | [UNKNOWN-DATA.md](UNKNOWN-DATA.md) |
| Rizici | [RISK-REGISTER.md](RISK-REGISTER.md) |
| Arhitektura (prijedlog) | [ARCHITECTURE.md](ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md) |
| Sigurnost | [SECURITY.md](SECURITY.md) |
| Pravila za AI agente | [CLAUDE.md](CLAUDE.md), [AGENTS.md](AGENTS.md) |
| Ko su agenti i šta smeju | [Registar agenata](docs/agents/REGISTRY.md), [delegiranje](docs/agents/DELEGATION.md) |
| Zadaci i njihov status | [Tabla zadataka](tasks/BOARD.md) |
| Gde nastaviti rad | [Primopredaja](docs/HANDOVER.md) |

## Analize i planovi

- [Provjera naslijeđene analize](docs/discovery/KNOWLEDGE-AUDIT.md)
- [Centralni objekti baze](docs/discovery/CENTRAL-OBJECTS.md)
- [Zavisnosti između modula](docs/discovery/MODULE-DEPENDENCIES.md)
- [Metodologija rekonstrukcije poslovne logike](docs/discovery/BUSINESS-LOGIC-METHODOLOGY.md)
- [Plan analize robno-materijalnog poslovanja](docs/plans/INVENTORY-ANALYSIS-PLAN.md)
- [Plan benchmark testiranja](docs/plans/BENCHMARK-PLAN.md)
- [Procjena tehnologija](docs/plans/TECH-STACK-EVALUATION.md)
- [Strategija modernizacije](docs/plans/MODERNIZATION-STRATEGY.md)
- [Struktura repozitorija](docs/plans/REPOSITORY-STRUCTURE.md)
- [Zakonski i tehnički okvir Srbije](docs/compliance/REGULATORY-BASELINE.md)
- [Prijedlog BATCH-0002](docs/batches/BATCH-0002-PROPOSAL.md)

## Alati

`tools/metadata` čita DDL eksport kao tekst i pravi katalog u `data/catalog`. Ne spaja se na bazu. Potreban je samo Python 3.10+.

```bash
python -m unittest discover -s tools/metadata/tests
python -m unittest discover -s tools/governance/tests
python tools/governance/validate.py --write
python tools/metadata/build_catalog.py --main MAIN.sql --suf SUF.sql --out data/catalog
python tools/metadata/verify_catalog.py --main MAIN.sql --suf SUF.sql --csv <03-Technical-Analysis>
```

Izvorni SQL eksporti nisu u Gitu ([ADR-0007](docs/adr/0007-legacy-material-outside-git.md)). Nalaze se u projektnom folderu `ACIS/02-Legacy-Database`.

## Jezik

Dokumenti za vlasnika su na bosanskom, latinicom. ADR zapisi, `ARCHITECTURE.md`, pravila za agente, kod i commit poruke su na engleskom.
