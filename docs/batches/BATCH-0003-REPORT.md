# Izveštaj: BATCH-0003, PRODUCT-REBRANDING-AND-WHITE-LABEL-FOUNDATION

**Datum:** 23.12.2026. · **Status:** isporučen, čeka pregled vlasnika

## Zaključak

Proizvod se u dokumentaciji zove NexORIS, a Numatrix je njegovo prvo izdanje. Prototip potvrđuje osnovnu ideju: isti program prikazuje NexORIS i Numatrix samo na osnovu fajlova sa podešavanjima. Boje, uglovi, font, logo i nazivi menjaju se bez nove verzije programa. Ovo nije produkcijski kod, a svi iznosi na slikama su izmišljeni.

![Numatrix](../branding/images/numanovic-light-executive.png)

## Izvršenje 15 zadataka

| # | Zadatak | Rezultat |
|---|---|---|
| 1–3 | Pregled dokumentacije, stari naziv, razdvajanje ACIS referenci | [Identitet proizvoda](../product/PRODUCT-IDENTITY.md). Nazivi starih objekata i izvoza nisu menjani |
| 4 | Identitet NexORIS | Osnovni dokumenti, [ADR-0012](../adr/0012-product-identity-and-single-codebase.md) |
| 5 | Izdanje Numatrix | [Opis izdanja](../product/NUMATRIX-EDITION.md) |
| 6 | Logotipi | NexORIS 4, Numatrix 18 i zvanični logo firme NUMANOVIĆ, bez izmena, sa kontrolnim zbirovima; NexORIS ICO u 9 veličina |
| 7 | Šema za brending | [Specifikacija](../branding/BRANDING-SPECIFICATION.md) |
| 8 | Šema podešavanja firme | [Podešavanja](../architecture/COMPANY-CONFIGURATION.md) |
| 9 | Izolacija firmi | [Predlog](../architecture/TENANT-ISOLATION.md), [ADR-0013](../adr/0013-tenant-isolation.md) |
| 10 | Jezici i propisi država | [Strategija](../architecture/LOCALIZATION-STRATEGY.md), [ADR-0015](../adr/0015-jurisdiction-packs-and-localization.md) |
| 11 | Moduli i licence | [Moduli](../product/PRODUCT-MODULES.md), [licenciranje](../product/PRODUCT-LICENSING-STRATEGY.md), samo tačke proširenja |
| 12 | Prototip sa dve teme | [Prototip](../../prototypes/white-label/README.md) |
| 13 | Automatski testovi | Vidi sledeći odeljak |
| 14 | Dokumentacija | 10 novih i 10 ažuriranih dokumenata, 8 novih agenata |
| 15 | Izveštaj | Ovaj dokument |

Naknadni zahtev za **zaobljeni dizajn sistem Numatrix** urađen je u istom batch-u: tokeni za uglove, razmake, debljine slova i animacije, komponente u svetloj i tamnoj temi, početni ekran, dijalog, obaveštenje i meni.

**Zvanični logo i memorandum** stigli su istog dana. Zaglavlje dokumenta prati raspored starog memoranduma. Podaci firme sa memoranduma nisu uneti u repozitorijum, jer je javan.

**NexORIS oznake** uklonjene su iz izdanja za NUMANOVIĆ po odluci vlasnika, a test proverava da se to ime ne pojavi u tekstu ni na jednom ekranu. Račun je preuređen i dodat je primer dnevnog izveštaja po uzoru na izveštaj iz ACIS-a. Izvorni izveštaj sadrži imena kupaca i zaposlenih, pa nije u repozitorijumu.

**Isti izgled ima 37 vrsta dokumenata**, sastavljenih od zajedničkih delova. Spisak je izveden iz tragova u ACIS-u, a ne iz potvrde korisnika: [DOCUMENT-CATALOG.md](../branding/DOCUMENT-CATALOG.md). Po zahtevu vlasnika naknadno su dodati fiskalni račun, elektronska faktura i otpremnica, putovanja, zarade, osnovna sredstva i zakonske knjige. To su primeri izgleda: program ne obračunava zarade i ne povezuje se sa PFR-om, SEF-om ni sistemom eOtpremnica.

## Šta je provereno

| Provera | Rezultat |
|---|---|
| Profili, podešavanja, izolacija, proširenja | 129 od 129 testova prolazi |
| Ekrani: 6 stranica, oba brenda, obe teme, oba jezika, dve veličine prozora, i ponašanje komponenti | 77 od 77 prolazi na Linuxu kroz Wine; na Windowsu ih GitHub CI pokreće pri svakoj izmeni PR-a |
| `tools/config`, `tools/governance`, `tools/metadata` | 6, 22 i 7 testova prolazi; 0 grešaka u podešavanjima i registrima |
| Nezavisan pregled koda, bezbednosti i izgleda | Tri kruga. Prva dva su tražila ispravke i sve blokirajuće su urađene. Treći je potvrdio ispravke koda i našao dve slike odsečene pri izvozu; slike su ponovo napravljene i proverene, bez četvrtog kruga |

Pregledi su našli stvarne greške. Tri najvažnije: podešavanja koja se zaključavaju posle prvog knjiženja mogla su da se zaobiđu, neispravan logo mogao je da obori program, a dva administratora mogla su da prepišu izmene jedan drugom. Svaka sada ima test.

## Ograničenja

- **Izolacija je pokazana na SQLite fajlovima**, ne na pravoj bazi. Bezbednosna potvrda ostaje otvorena (TASK-0003-007).
- **Na Windowsu su program pokrenuli samo automatski testovi.** Slike su napravljene kroz Wine, a izgled na Windows 11 računaru još niko nije pogledao.
- Na Windows 11 uglove glavnog prozora zaobljuje sam sistem, bez izbora poluprečnika. Na Windows 10 glavni prozor ostaje pravougaon.
- Zahtev je tražio rad specijalizovanih agenata. Glavna sesija je pratila njihove definicije, ali ih nije pokretala; pregled su radili zasebni nezavisni subagenti.
- Ako drugi program drži fajl sa verzijama brenda zaključan duže od sekunde, prototip se ne pokreće.

## Potrebno od vlasnika

| Šta | Zašto | Oznaka |
|---|---|---|
| Potvrda licence za Gotham Rounded | Do tada se koristi Nunito, otvoren zaobljen font | U-28 |
| Vektorska verzija logotipa NUMANOVIĆ | Slika koja je stigla oštra je u štampi do oko 11 cm širine | U-29 |
| Podaci firme i spisak modula | Bez njih profil ostaje nacrt. Ne slati u javni repozitorijum | U-30, U-33 |
| NexORIS ikona za tamnu podlogu | Slabo se vidi na tamnoj Windows traci | U-31 |
| Raniji zahtevi za kontrolnu tablu uprave | Pominju se, ali nisu u projektu | U-27 |
| Računovođa: koja se podešavanja zaključavaju | Sada je to predlog | TASK-0003-006 |
| Odluka o ADR-0012 do ADR-0016 | Svi su u statusu Proposed | [Odluke](../../DECISIONS.md) |

## Sledeći korak

Deo A iz [BATCH-0002](BATCH-0002-PROPOSAL.md) je u toku i ne čeka ništa sa ovog spiska.

Produkcijski server nije korišćen i produkcijska aplikacija nije započeta.
