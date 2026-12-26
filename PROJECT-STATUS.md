# Status projekta

**Ažurirano:** 26.12.2026. · **Faza:** 1, Discovery · **Poslednji batch:** [BATCH-0017](docs/batches/BATCH-0017-REPORT.md)

Proizvod je **NexORIS**, a **Numatrix** je njegovo prvo izdanje, za firmu NUMANOVIĆ. ACIS je stari sistem koji se analizira i postepeno zamenjuje.

| Oblast | Stanje |
|---|---|
| Inventar baze MAIN i SUF | Proveren prema DDL-u i Firebird kompajlerom na praznoj bazi |
| Nasleđeni CSV katalozi | Struktura tačna; katalog zavisnosti zamenjen novim |
| Mapa modula ACIS-a | Radna hipoteza, čeka potvrdu korisnika |
| Poslovna pravila | Kartice iz [BATCH-0002, deo A](docs/batches/BATCH-0002-PART-A-REPORT.md) i [BATCH-0006](docs/batches/BATCH-0006-REPORT.md), izvedene samo iz definicija baze; [šest ispravljeno](docs/batches/BATCH-0014-REPORT.md); čekaju kopiju i računovođu |
| Poređenje sa ACIS-om | [Alat i referentni skup](docs/batches/BATCH-0008-REPORT.md) na praznoj bazi; čeka pravu kopiju |
| Fiskalizacija, SEF, eOtpremnica | [Specifikacije i lokalne probe](docs/batches/BATCH-0005-REPORT.md); demo okruženje nije korišćeno |
| Identitet proizvoda i izdanje Numatrix | Dokumenti, logotipi i podešavanja u repozitorijumu |
| White-label prototip | Dva brenda iz istog programa, testovi prolaze; nije produkcijski kod |
| Ekrani za svakodnevni rad | Prototip prodaje, narudžbina, zaliha i kartice artikla na izmišljenim podacima; čeka probu [sa zaposlenima](docs/ux/SVAKODNEVNI-RAD.md) |
| Dozvole, upiti za popust i primaoci izveštaja | [Ekrani u prototipu](docs/batches/BATCH-0017-REPORT.md) po odgovorima vlasnika od 26.12.2026; bez lozinke i bez slanja |
| Dnevni izveštaji i slanje na mejl | Specifikacija i prototip na izmišljenim podacima, samo lokalno test sanduče. [Primaoci se čitaju iz podešavanja](docs/batches/BATCH-0015-REPORT.md); ADR-0021 čeka odluku vlasnika |
| Veza sa sajtom | [Specifikacija i lokalna proba](docs/batches/BATCH-0013-REPORT.md), i na praznom WooCommerce-u; sajt ostaje katalog sa upitom, pa se povezuju samo cene i dostupnost |
| Putni nalozi | Prototip za ljude i vozila na izmišljenim podacima; pravila firme potvrđuju [vlasnik i računovođa](docs/ux/PUTNI-NALOZI.md#pitanja) |
| Izolacija firmi, podešavanja, licence, propisi | Predlozi ADR-0012 do ADR-0016, čekaju odluku vlasnika |
| Infrastruktura | Nema dokaza u dostavljenom paketu |
| Izvorni kod ili binarni fajlovi starog klijenta | Nedostaju |
| Arhitektura | Izmereno na izmišljenim podacima ([BATCH-0004](docs/batches/BATCH-0004-REPORT.md)); čeka odluku vlasnika i potvrdu na kopiji |
| Prijava, trag, backup, rad bez veze | [ADR-0017 do ADR-0020](docs/batches/BATCH-0010-REPORT.md) odobreni 26.12.2026; proba na opremi firme još nije rađena |
| Nova baza i prenos podataka | [Predlog modela, mapiranje i proba](docs/batches/BATCH-0012-REPORT.md) na izmišljenim podacima; istorija ostaje u ACIS-u, prenosi se [početno stanje](docs/database/new-model/OPENING-STATE.md); ADR-0022 do ADR-0024 čekaju odluku |
| Organizacija agenata | 58 definicija; delegiranje kroz tri nivoa i zaštita opsega isprobani na računaru vlasnika, čeka se potvrda recenzenta |
| Produkcijski kod | Ne postoji, namerno |

## Hitno, nezavisno od razvoja

**Novi PDV režim od 1.1.2027.** Prema vlasniku, Art Computer je pisano potvrdio da ACIS podržava novi režim (26.12.2026). Njegov odgovor o verziji, „latest“, čitamo kao najnoviju verziju. Tekst potvrde nije viđen. Prema vlasniku, ta verzija je instalirana. Ostaje da se potvrdi da li šalje zbirnu evidenciju i prethodni porez u SEF. Detalji: [zakonski okvir](docs/compliance/REGULATORY-BASELINE.md).

## Blokade

| # | Blokada | Šta zaustavlja | Ko rešava |
|---|---|---|---|
| B1 | Nema izolovane kopije baze; [paket za administratora](docs/batches/BATCH-0007-REPORT.md) je spreman | RDB$ proveru, stvarni obim, benchmark i testove pariteta | Vlasnik i administrator |
| B2 | Nema podataka iz konfiguracionih tabela | Tumačenje parametara, vrsta dokumenata i šema knjiženja | Vlasnik (izvoz iz kopije) |
| B3 | Nema uvida u stari klijent | Pravila koja se izvršavaju van baze | Vlasnik, Art Computer |
| B4 | Nejasna prava na analizu softvera Art Computera | Dekompilaciju i kopiranje koda, ne i posmatranje ponašanja | Vlasnik i pravnik |
| B5 | Nema podataka firme i spiska modula (U-30, U-33) | Aktiviranje profila NUMANOVIĆ, ne i razvoj | Vlasnik |

## Sledeće

1. Administrator pokreće [paket za izolovanu kopiju](docs/batches/BATCH-0007-REPORT.md).
2. Proba [ekrana za svakodnevni rad](docs/ux/SVAKODNEVNI-RAD.md) i odgovori na U-36 i U-80.
3. [BATCH-0002](docs/batches/BATCH-0002-PROPOSAL.md), deo B, čeka B1.
