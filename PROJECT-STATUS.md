# Status projekta

**Ažurirano:** 23.12.2026. · **Faza:** 1, Discovery · **Batch:** BATCH-0001 isporučen; BATCH-0001-AGENT-BOOTSTRAP čeka pregled vlasnika

| Oblast | Stanje |
|---|---|
| Inventar baze MAIN i SUF | Provjeren prema DDL-u i Firebird kompajlerom na praznoj bazi |
| Naslijeđeni CSV katalozi | Struktura tačna; katalog zavisnosti zamijenjen novim |
| Mapa modula | Radna hipoteza, čeka potvrdu korisnika |
| Poslovna pravila | Metodologija spremna, rekonstrukcija nije počela |
| Infrastruktura | Nema dokaza u dostavljenom paketu |
| Izvorni kod ili binarni fajlovi starog klijenta | Nedostaju |
| Arhitektura | Prijedlozi, ništa nije mjereno |
| Organizacija agenata | 50 definicija, registar i validator postoje; prvo stvarno delegiranje čeka sesiju pokrenutu u repozitorijumu |
| Produkcijski kod | Ne postoji, namjerno |

## Hitno, nezavisno od razvoja

**Novi PDV režim od 1.1.2027.** Vlasnik treba od Art Computera dobiti pisanu potvrdu da ACIS podržava preliminarnu PDV prijavu i nove evidencije. Detalji: [zakonski okvir](docs/compliance/REGULATORY-BASELINE.md).

## Blokade

| # | Blokada | Šta zaustavlja | Ko rješava |
|---|---|---|---|
| B1 | Nema izolovane kopije baze | RDB$ provjeru, stvarni volumen, benchmark i testove pariteta | Vlasnik i administrator |
| B2 | Nema podataka iz konfiguracionih tabela | Tumačenje parametara, vrsta dokumenata i šema knjiženja | Vlasnik (izvoz iz kopije) |
| B3 | Nema uvida u stari klijent | Pravila koja se izvršavaju van baze | Vlasnik, Art Computer |
| B4 | Nejasna prava na analizu softvera Art Computera | Dekompilaciju i kopiranje koda, ne i posmatranje ponašanja | Vlasnik i pravnik |

## Sljedeće

[BATCH-0002](docs/batches/BATCH-0002-PROPOSAL.md), nakon odobrenja vlasnika. Deo A može početi bez kopije baze.
