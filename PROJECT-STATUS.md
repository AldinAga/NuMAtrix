# Status projekta

**Ažurirano:** 26.12.2026. · **Faza:** 1, Discovery · **Poslednji batch:** [BATCH-0011](docs/batches/BATCH-0011-REPORT.md)

Proizvod je **NexORIS**, a **Numatrix** je njegovo prvo izdanje, za firmu NUMANOVIĆ. ACIS je stari sistem koji se analizira i postepeno zamenjuje.

| Oblast | Stanje |
|---|---|
| Inventar baze MAIN i SUF | Proveren prema DDL-u i Firebird kompajlerom na praznoj bazi |
| Nasleđeni CSV katalozi | Struktura tačna; katalog zavisnosti zamenjen novim |
| Mapa modula ACIS-a | Radna hipoteza, čeka potvrdu korisnika |
| Poslovna pravila | Metodologija spremna; BATCH-0002 radi u posebnoj niti |
| Identitet proizvoda i izdanje Numatrix | Dokumenti, logotipi i podešavanja u repozitorijumu |
| White-label prototip | Dva brenda iz istog programa, testovi prolaze; nije produkcijski kod |
| Ekrani za svakodnevni rad | Prototip prodaje, narudžbina, zaliha i kartice artikla na izmišljenim podacima; čeka ocenu [vlasnika i zaposlenih](docs/ux/SVAKODNEVNI-RAD.md) |
| Dnevni izveštaji i slanje na mejl | Specifikacija i prototip na izmišljenim podacima, samo lokalno test sanduče; ADR-0021 čeka odluku vlasnika |
| Izolacija firmi, podešavanja, licence, propisi | Predlozi ADR-0012 do ADR-0016, čekaju odluku vlasnika |
| Infrastruktura | Nema dokaza u dostavljenom paketu |
| Izvorni kod ili binarni fajlovi starog klijenta | Nedostaju |
| Arhitektura | Predlozi, performanse nisu merene |
| Organizacija agenata | 58 definicija; delegiranje kroz tri nivoa i zaštita opsega isprobani na računaru vlasnika, čeka se potvrda recenzenta |
| Produkcijski kod | Ne postoji, namerno |

## Hitno, nezavisno od razvoja

**Novi PDV režim od 1.1.2027.** Vlasnik treba od Art Computera da dobije pisanu potvrdu da ACIS podržava preliminarnu PDV prijavu i nove evidencije. Detalji: [zakonski okvir](docs/compliance/REGULATORY-BASELINE.md).

## Blokade

| # | Blokada | Šta zaustavlja | Ko rešava |
|---|---|---|---|
| B1 | Nema izolovane kopije baze | RDB$ proveru, stvarni obim, benchmark i testove pariteta | Vlasnik i administrator |
| B2 | Nema podataka iz konfiguracionih tabela | Tumačenje parametara, vrsta dokumenata i šema knjiženja | Vlasnik (izvoz iz kopije) |
| B3 | Nema uvida u stari klijent | Pravila koja se izvršavaju van baze | Vlasnik, Art Computer |
| B4 | Nejasna prava na analizu softvera Art Computera | Dekompilaciju i kopiranje koda, ne i posmatranje ponašanja | Vlasnik i pravnik |
| B5 | Nema podataka firme i spiska modula (U-30, U-33) | Aktiviranje profila NUMANOVIĆ, ne i razvoj | Vlasnik |

## Sledeće

1. Pregled i spajanje pull requesta za BATCH-0003.
2. Proba [ekrana za svakodnevni rad](docs/ux/SVAKODNEVNI-RAD.md) i odgovori na U-36.
3. [BATCH-0002](docs/batches/BATCH-0002-PROPOSAL.md), deo A, ne traži kopiju baze. Deo B čeka B1.
