# Izvještaj: BATCH-0001

**Datum:** 23.12.2026. · **Status:** isporučen, čeka pregled vlasnika

## Zaključak

Naslijeđeni popis strukture baze je tačan, ali njegov katalog zavisnosti nije i zamijenjen je novim, koji je potvrdio sam Firebird. Dokumentacija i planovi su spremni. Za poslovna pravila DDL nije dovoljan: dio logike je u konfiguraciji, a dio vrlo vjerovatno u klijentu. Zato je sljedeći korak izolovana kopija baze.

## Traži pažnju odmah

1. **PDV od 1.1.2027.** Uvodi se preliminarna prijava iz SEF-a i mijenjaju se evidencije. ACIS popunjava POPDV oznake na dokumentima. Od Art Computera tražiti pisanu potvrdu da je nadogradnja spremna. [Detalji i izvori](../compliance/REGULATORY-BASELINE.md)
2. **Pristupni podaci u projektnom folderu.** `SefTabeleIzOsnovneBaze.sql` sadrži adresu servera i administratorski nalog baze. Zamijeniti ga redigovanom verzijom, a ako je lozinka još važeća, promijeniti je uz dogovor sa Art Computerom. [Detalji](../../SECURITY.md)
3. **Serveri bez redovnih zakrpa.** CentOS 7 i Windows Server 2012, prema prijavljenim verzijama. Izolovati ih i isprobati vraćanje backupa. [R-03](../../RISK-REGISTER.md)

## Glavni nalazi

| Nalaz | Zašto je važan |
|---|---|
| 934 tabele, 18.851 kolona, 199 procedura, 1.271 triger, 499 pogleda i oko 174.000 linija SQL-a | Obim traži zamjenu po dijelovima |
| Od 1.271 trigera samo 367 sadrži logiku | Stvarni obim analize je manji nego što izgleda |
| Dokumenti, cijene i zalihe čine jednu cjelinu | Moraju se analizirati zajedno i prvi |
| Baza vodi dva paralelna skupa, početna i konačna knjiženja | Bez objašnjenja računovođe nema dizajna finansija |
| Smjer obračuna zavisi od posljednje promijenjenog polja | Glavni izvor razlika u decimalama |
| Broj dokumenta se računa kao `MAX+1`, bez zaštite u bazi | Mogući dupli brojevi pri istovremenom radu |
| `ZAGLAVLJE` nema indeks po datumu, objektu ni partneru | Kandidat za spore liste i izvještaje; još nije mjereno |
| 55 procedura se ne može ponovo kreirati iz eksporta na Firebirdu 3.0.11 | SQL eksport nije zamjena za backup |
| Treći SQL fajl nije SEF, nego ponovljena SUF baza | SEF baza i dalje nedostaje |

Potpun popis grešaka i kontradikcija je u [provjeri naslijeđene analize](../discovery/KNOWLEDGE-AUDIT.md).

## Izvršenje 15 zadataka

| # | Zadatak | Rezultat |
|---|---|---|
| 1–3 | Analiza, provjera, nedostaci i greške | [Provjera analize](../discovery/KNOWLEDGE-AUDIT.md), [nepoznati podaci](../../UNKNOWN-DATA.md) |
| 4 | Kanonska dokumentacija | 11 dokumenata u korijenu repozitorija |
| 5 | ADR | 10 zapisa, [registar](../../DECISIONS.md): 2 prihvaćena, 8 predloženih |
| 6 | Metodologija | [Rekonstrukcija logike](../discovery/BUSINESS-LOGIC-METHODOLOGY.md) |
| 7 | Zavisnosti modula | [Mapa modula](../discovery/MODULE-DEPENDENCIES.md), radna hipoteza |
| 8 | Centralni objekti | [Centralni objekti](../discovery/CENTRAL-OBJECTS.md) |
| 9 | Robno-materijalno | [Plan analize](../plans/INVENTORY-ANALYSIS-PLAN.md) |
| 10 | Benchmark | [Plan testiranja](../plans/BENCHMARK-PLAN.md) |
| 11 | Tehnologija | [Procjena](../plans/TECH-STACK-EVALUATION.md) |
| 12 | Modernizacija | [Strategija](../plans/MODERNIZATION-STRATEGY.md) |
| 13 | Struktura repozitorija | [Prijedlog](../plans/REPOSITORY-STRUCTURE.md) |
| 14 | Acceptance kriteriji | [Roadmap](../../ROADMAP.md) |
| 15 | Sljedeći batch | [BATCH-0002](BATCH-0002-PROPOSAL.md) |

Preporučena tehnologija: C# na .NET 10 LTS i WPF. Za bazu je vodeći kandidat PostgreSQL 18, uz Firebird 5 kao kontrolu. Izbor baze čeka benchmark.

## Blokade

| Blokada | Potrebno |
|---|---|
| GitHub repozitorij nije kreiran jer veza projekta to ne dozvoljava (greška 403) | Vlasnik kreira prazan privatni repozitorij `acis-next-gen` |
| Remote Control nema ACIS folder | Vlasnik dodaje folder u desktop aplikaciji |
| Nema izolovane kopije baze ni sadržaja konfiguracije | Administrator vraća backup na izolovanu mašinu |
| Nema uvida u klijent ni ugovor sa Art Computerom | Vlasnik, po potrebi pravnik |

Svih 26 otvorenih pitanja je u [UNKNOWN-DATA.md](../../UNKNOWN-DATA.md), a 16 rizika u [RISK-REGISTER.md](../../RISK-REGISTER.md).

## Šta je provjereno, a šta nije

**Provjereno:** svih 7 testova parsera prolazi; kolone, strani ključevi, pogledi, procedure i trigeri iz CSV-a jednaki su DDL-u; Firebird 3.0.11 na praznoj bazi potvrdio je broj objekata i svih 4.684 zavisnosti; interni linkovi u dokumentaciji rade.

**Nije provjereno:** živa baza, stvarni podaci, koje se funkcije koriste, performanse i ponašanje klijenta. Mapa modula nastala je prema nazivima. Dio propisa je pročitan preko sekundarnih izvora, što je označeno uz svaku stavku; pravna tumačenja potvrđuju računovođa i pravnik.

Produkcijski server nije korišten i produkcijska aplikacija nije započeta.
