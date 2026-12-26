# Zakonske knjige: koji dokument ulazi gde i kako

Zadatak: TASK-0002-006. Izvor: tela deset procedura `P_UPIS_U_*`, njihovih zbirova, trigera i pogleda iz izvoza baze. Status svih pravila: HYPOTHESIS. Ovo nije poresko mišljenje.

## Ukratko

1. U bazi nema odluke koji dokument ide u koju knjigu, ni poziva procedura. Pretpostavka: to radi klijent. KIR, KPR, KID i KPD primaju svaki tip dokumenta; samo KEPU i trgovačka imaju spisak tipova.
2. Ponovno knjiženje menja postojeći red i ne pravi duplikat. Ali prepisuje i druge redove istog dokumenta: storno avansa, zavisne troškove i uplate iz naloga u KEPU.
3. Znak dolazi sa stavki. Procedure ga menjaju samo u posebnim slučajevima.
4. Nađene su 53 sumnje na greške ([SUMNJE](SUMNJE.md)). Dvadeset direktno menja iznose za PDV. Storno avansa za robu u KIR se ne upisuje ako je avans već u knjizi (S-13). Izuzetak je kupac iz regiona 3 uz parametar 134 = 1: tada se storno upisuje.
5. Knjige nemaju kategoriju PDV ni šifru oslobođenja, pa same nisu dovoljne za novu prijavu od 2027.

- Pitanja: [PITANJA-ZA-RACUNOVODJU](PITANJA-ZA-RACUNOVODJU.md)
- Sumnje: [SUMNJE](SUMNJE.md)

## Oznake

- B = osnovni iznos u KEPU, N = isti iznos posle rabata ako je 223 = 1 (BR-FIN-005).
- „223 = 1“ znači: `PARAMETAR` sa `ID` 223 ima `VREDNOST` 1.
- Konačni dokument = `ZAGLAVLJE` / `DNEVNIK`. Početni = `RM_ZAGLAVLJE` / `RM_DNEVNIK`.
- „Bez PDV“ i „sa PDV“ u izlaznim knjigama su vrednosti posle rabata.
- Stope 20 % i 10 % u primerima su izmišljeni podaci tarife, ne tvrdnja o propisu.
- U tekstu je decimalni znak zarez, a hiljade se odvajaju tačkom.

## Mapa: tip dokumenta i knjiga

Nazivi tipova su iz komentara kolone u bazi, a za 26 i 63 iz komentara u trigeru `DNEVNIK_FIN_BIU0_RACUN`. „?“ znači da nijedan od ta dva izvora ne navodi naziv. Kolone KIR i KPR pokazuju šta se dogodi **ako** klijent pozove proceduru za dokument te strane; baza to ne ograničava.

| Tip | Naziv u bazi | KIR / KID | KPR / KPD | KEPU i trgovačka |
|---|---|---|---|---|
| 1 | ulazni | nije predviđeno, ali prolazi | račun, osnovica, PDV | zaduženje B |
| 2 | izlazni | naknada, osnovica, PDV | nije predviđeno, ali prolazi | razduženje N ili uplata na račun |
| 3 | povraćaj ulaza | samo uz 420 = 1, iz KPR | znak stavki | zaduženje B, znak stavki |
| 4 | povraćaj izlaza | znak stavki | samo uz 421 = 1 ili `NOVI PROMET`, iz KIR | razduženje; uz 384 = 1 zaduženje −B |
| 5 | interni ulaz | – | – | zaduženje B |
| 6 | interni izlaz | – | – | razduženje B; uz 251 = 1 zaduženje −B |
| 10 | popis | – | – | zaduženje B |
| 11 | otpis | – | – | razduženje; uz 234 = 1 zaduženje −B ili +B |
| 15 | nivelacija | – | – | zaduženje: razlika pre i posle |
| 23 | ? | kao tip 3 | kao tip 3 | zaduženje B |
| 24 | sporno: kolona kaže „odobrenje, izlaz, finansijski“, triger kaže „račun (izlazni)“ | kao tip 4 | kao tip 4 | razduženje N |
| 25, 27, 36, 70 | ? | – | – | zaduženje B |
| 26 | odobrenje, izlaz (triger) | – | – | razduženje N |
| 28, 37, 48, 57 | ? | – | – | razduženje B; uz 251 = 1 zaduženje −B; 37 i uz 384 = 1 |
| 40 | izveštaj o knjiženju, samo novac | – | – | zaduženje B; −PDV uz `STORNIRANJE PDV-A`, osim KEPU robe |
| 55 | ? | – | promenjen znak; u KPR zavisi od dobavljača (BR-TAX-013, S-03) | razduženje B; uz 251 = 1 zaduženje −B; na objektu sa drugim redom uvek i drugi red (BR-FIN-007, S-48) |
| 56 | ? | – | – | razduženje N; uz 384 = 1 zaduženje B |
| 58 | ? | – | – | zaduženje B |
| 62 | ?, u kodu avansni račun | – | PDV bez osnovice, osim uz 229 = 1 | nema reda |
| 63 | avansni račun izlazni (triger) | PDV bez osnovice, osim uz 228 = 1 | – | nema reda |
| 7, 8, 9, 12, 16, 19 i ostali | narudžbenice, cenovnik, predračun, rashod, korekcija | – | – | nema reda |

„–“ znači da procedura nema posebno pravilo za taj tip. Ako je klijent ipak pozove, primeniće opšte pravilo.

## Deset procedura

| Procedura | Knjiga | Redovi | Roba / usluge | Kartice |
|---|---|---|---|---|
| `P_UPIS_U_KIR` | KIR | 1 + usluge | roba | BR-TAX-001, 002, 004–007 |
| `P_UPIS_U_KIR_USLUGA` | KIR | 1 | usluge | BR-TAX-003 |
| `P_UPIS_U_KPR` | KPR | 1 | zajedno | BR-TAX-008 do 015 |
| `P_UPIS_U_KID` | KID | 1 + usluge | roba | BR-FIN-012 |
| `P_UPIS_U_KID_USLUGA` | KID | 1 | usluge | BR-FIN-013 |
| `P_UPIS_U_KPD` | KPD | 1 | zajedno | BR-FIN-014 |
| `P_UPIS_U_KEPU` | KEPU | 1 ili 2 + usluge | roba | BR-FIN-005 do 008 |
| `P_UPIS_U_KEPU_USLUGE` | KEPU | 1 | usluge | BR-FIN-009 |
| `P_UPIS_U_TRGOVACKU_KNJIGU` | trgovačka | 1 ili 2 + usluge | roba | BR-FIN-010 |
| `P_UPIS_U_TR_KNJIGU_USLUGE` | trgovačka | 1 | usluge | BR-FIN-011 |

## Zajedničko ponašanje

| Pitanje | Odgovor | Kartica |
|---|---|---|
| Ko pokreće | u bazi nema poziva; pretpostavka: klijent. Baza samo povezuje robu sa uslugama i KIR sa KPR | BR-FIN-001 |
| Proknjižen ili zatvoren | ne proverava se | BR-FIN-001 |
| Datum | KEPU i trgovačka: datum dokumenta; ostale nemaju datum | BR-FIN-001 |
| Redni broj | samo KEPU ima broj, po objektu, bez godine | BR-FIN-002 |
| Ponovno knjiženje | izmena postojećeg reda, bez brisanja | BR-FIN-003 |
| Uplate iz finansijskog naloga | poseban red u KEPU i trgovačkoj, koji ponovno knjiženje dokumenta prepiše | BR-FIN-003 |
| Gotovina, kartica, virman | nijedna od deset procedura ne čita način plaćanja | BR-FIN-006 |
| Zaokruživanje | 4 decimale; oslobođene kolone i preračunati PDV na 2 | BR-FIN-004, BR-TAX-005 |

## Parametri

| ID | Efekat | Kartica |
|---|---|---|
| 134 | region 3: grana sa punim PDV u KIR, i za strane i oslobođene kupce; storno avansa | BR-TAX-001, 002, 004 |
| 136 | bez efekta na prazan red KEPU, jer se čita posle uslova | BR-FIN-002 |
| 144 | KEPU broj iz početnog dokumenta | BR-FIN-002 |
| 178 | osnovica za strane partnere; `UVOZ_*` u KPR | BR-TAX-002, 011 |
| 223 | KEPU: razduženje posle rabata | BR-FIN-005 |
| 225, 226, 227 | KEPU: uplata na račun i kupac za dnevni pazar | BR-FIN-006 |
| 386, 425, 543 | storno avansa u KIR: osnovica, naknada, znak oslobođene kolone | BR-TAX-004 |
| 228, 229 | osnovica avansa u KIR, odnosno KPR | BR-TAX-004, 012 |
| 234, 240 | otpis na strani zaduženja i znak | BR-FIN-008 |
| 237 | usluge se ne knjiže u trgovačku knjigu | BR-FIN-010 |
| 244 | dobavljač van PDV: osnovice po stopama | BR-TAX-009 |
| 343 | oslobođene nabavke za svakog partnera sa `U_PDVU` = 0: domaćeg dobavljača, **i stranog dobavljača**, i kupca pri povraćaju u KPR | BR-TAX-009, 011, 012, 007 |
| 246 | poljoprivrednik | BR-TAX-010 |
| 251, 384 | interni izlaz i povraćaj na strani zaduženja | BR-FIN-008 |
| 357 | carinska osnovica pri ponovnom knjiženju | BR-TAX-011 |
| 367 | komision se knjiži u KPR | BR-TAX-008 |
| 420, 421 | povraćaj prelazi u drugu knjigu | BR-TAX-014, 007 |
| 472 | naknada stranog kupca sa PDV | BR-TAX-002 |
| 486, 501 | elektronska dopuna; oporezivanje razlike | BR-TAX-005, 006 |

Vrednosti parametara firme nisu poznate.

## Primeri za ponovni obračun, po jedan po proceduri

Stavke: a) roba 1.000 bez PDV, rabat 100, 20 %, nabavno 600; b) roba 500 bez PDV, 10 %, nabavno 300; c) usluga 200 bez PDV, 20 %; d) ulaz 1.000, rabat 100, 20 %; e) ulaz 500, 10 %; f) usluga 1.000 bez PDV, rabat 100, 20 %. Svi parametri su 0, partner je domaći u PDV.

| Procedura | Ulaz | Izlaz |
|---|---|---|
| KIR | a + b | 1.400 / 1.630; osnovice 900 i 500; PDV 180 i 50 |
| KIR_USLUGA | c | 200 / 240; osnovica 200; PDV 40 |
| KID | a + b | kao KIR |
| KID_USLUGA | c | kao KIR_USLUGA |
| KPR | d + e | račun 1.400 / 1.630; `PDV_ODBITI` 230; osnovice 900 i 500; PDV 180 i 50 |
| KPD | d + e | kao KPR |
| KEPU | a | razduženje 1.200 |
| KEPU_USLUGE | f | razduženje 1.200 |
| TRGOVACKU_KNJIGU | a | razduženje 1.200 |
| TR_KNJIGU_USLUGE | f | razduženje 1.200 |

## POPDV danas i prijava od 2027.

### Kako se kolone pune danas

1. `OBRAZAC_POPDV_RED_KIR` i `OBRAZAC_POPDV_RED_KPR` u pogledima `IZV_KIR`, `RM_IZV_KIR`, `IZV_KPR`, `IZV_KID`, `IZV_KPD` i njihovim parnjacima su **tekst iz šifarnika** `NAPOMENE_ZA_PDV_U_KNJIZI`. Bira ga ID na zaglavlju dokumenta (BR-TAX-016).
2. Podrazumevani ID može stajati na vrsti dokumenta i na vrsti dokumenta po objektu. Nijedna rutina u bazi ga ne prenosi na zaglavlje. Pretpostavka: to radi klijent ili korisnik.
3. Zavisni trošak ima svoje ID-eve.
4. Drugi put je glavna knjiga: `KONTO` ima vezu na isti šifarnik i oznake `STRANA_KNJIZENJA_ZA_POPDV`, `U_POPDV_SE_POPUNJAVA_OSNOVICA`, `U_POPDV_SE_POPUNJAVA_PDV` i `IZNOS_SE_ODNOSI_NA_NIZU_STOPU`. Procedure za knjige ih ne čitaju.
5. Rutina koja sabira POPDV u bazi ne postoji. Pretpostavka: obrazac pravi klijent.
6. Kolone `OBRAZAC_EEPP_RED_*` rade isto, ali ID za EEPP prepisuje samo `P_UPIS_U_KPR`. Kada KIR prenosi povraćaj u KPR, EEPP oznaka izostaje.

### Šta traže nova polja, a šta knjige imaju

Zahtevi su iz [VAT-2027](../../compliance/VAT-2027.md); oznake V su odande. Spisak svih polja nove prijave nije deo tog dokumenta, pa je poređenje po grupama.

| Potrebno | Knjige imaju | Nedostaje |
|---|---|---|
| Polje po kategoriji: S i AE u odeljak 1; sve Z, SS samo sa PDV-RS-36b-4 i O samo sa PDV-RS-61 u 3; E u 4; ostale O, kao i R, u 5; ostale SS, OE i N nerešeno | osnovicu i PDV za dve stope, oslobođeno „sa pravom“, ino | kategoriju i šifru izuzeća. `TARIFA.SIFRA_KATEGORIJE_PDVA` postoji, ali je procedure ne čitaju |
| Razdvajanje AE od S | – | oznaku da je poreski dužnik kupac |
| Oslobođeno bez prava na odbitak | kolonu koja je uvek prazna | iznos; sada sve ide u „sa pravom“ |
| Avansi posebno (1.8, 6a.6 i susedna polja) | tip dokumenta 62 / 63 kroz zaglavlje, PDV | osnovicu kada su 228 i 229 = 0; vezu sa konačnim računom |
| Stara pravila za promet od 1.1.2027. koji je u celini ili delom naplaćen ili plaćen do 31.12.2026. (V-17) | avans kao poseban red, bez datuma | datum i iznos naplate do 31.12.2026. u redu; vezu avansa sa računom; podelu računa na stari i novi deo. Pitanje Q-36 |
| Smanjenja posebno (1.9, 6a.7 i susedna polja) | tip 3, 4, 24 i znak | vezu sa originalnim računom i njegovim periodom; uz 420 ili 421 = 1 smanjenje je u drugoj knjizi |
| Posebna evidencija storniranja (V-15) | redove sa negativnim PDV | posebnu oznaku storna. Red storna za robu često i ne nastaje (S-13), a kod usluga se ne može obrisati (S-36) |
| Prethodni porez zbirno do 12. u mesecu. Posle toga prvo evidentiranje nije moguće, a postojeće može da se koriguje; bez evidencije ulazi nula (V-11, V-12) | `PDV_ODBITI`, `PDV_NE_ODBITI`, iznose po stopi | poreski period u redu; podatak da je evidencija poslata i sa kojim iznosom, pa se kasnija promena knjige ne vidi kao potrebna korekcija. Iznos nestaje uz `PDV_SE_MOZE_ODBITI` = 1 |
| Maloprodaja zbirno u SEF-u, do 12. u mesecu za prethodni period (V-22). Bez nje prijava nema PDV maloprodaje | KEPU u bruto iznosu; KIR po dokumentu, ako se za njega poziva procedura | zbir po stopi i periodu za objekat; podatak da je evidencija poslata. KEPU nema osnovicu ni PDV po stopi: `PDV_UKUPNO` i `RAZLIKA_U_CENI` ove procedure ne pune |
| Jedinstven broj evidencije (V-16) | – | broj i status u SEF-u. Postoje u posebnim `SEF_*` tabelama, koje procedure ne čitaju |
| Prilog 2: oprema i objekti | – | oznaku nabavke opreme i objekata |
| Prilog 3: poljoprivreda i sekundarne sirovine | poljoprivrednu osnovicu i PDV (S-16, S-17) | oznaku sekundarnih sirovina |
| Prilog 4: ranije periode | – | period na koji se ispravka odnosi |

Zaključak (HYPOTHESIS): knjige mogu da posluže kao **kontrola** ukupne osnovice i PDV po stopi. Ne mogu same da daju raspored po poljima. Stara oznaka POPDV reda važi za ceo dokument, a nova polja traže kategoriju po stavci ili stopi. Da li ACIS taj podatak vodi u `SEF_*` tabelama nije ispitano ovde.

## Poređenja urađena skriptom

| Poređenje | Rezultat |
|---|---|
| KEPU usluge i trgovačka usluge | 0 razlika posle zamene naziva |
| KEPU roba i trgovačka roba | tip 40 uz storno, parametar 237, napomena pri unosu |
| Roba i usluge u KEPU | BR-FIN-009 |
| Roba i usluge u KIR i KID | BR-TAX-003, BR-FIN-013 |
| Konačni i početni deo iste procedure | KID roba i KPD jednaki; ostalo S-07, S-09, S-14, S-17, S-18, S-27, S-32, S-33, S-45 |
| Storno avansa, konačni i početni | isti iznosi u izvršenim slučajevima; razlike u BR-TAX-004, tačka 7 |

## Kako je provereno

- Tela su pročitana bez komentara, granu po granu.
- Deset procedura, njihovih 12 zbirova, dve pomoćne procedure za upis reda, tri procedure za storno avansa i trigeri uplata iz naloga izvršeni su na privremenoj Firebird 3 bazi sa izmišljenim podacima. Napravljene su samo potrebne tabele i trigeri za KEPU broj i uplate. Predugačka imena promenljivih su skraćena, jer ih Firebird 3 odbija; drugih izmena nema.
- Primeri u karticama sa oznakom „izvršen“ upoređeni su skriptom sa rezultatom procedura. Skripta i baza nisu u repozitorijumu.
- Pravila iz kartica su prepisana u model i upoređena sa procedurama za **sve kombinacije** uslova u tabeli ispod. Svaki dokument je knjižen dva puta, konačni i početni. Razlika nema.

| Knjiga | Kombinovani uslovi | Knjiženja |
|---|---|---|
| KPR | 7 vrsta dobavljača; 343, 244, 246; pojedinačno 178, 229, 357, 420; `PDV_SE_PLACA`, `PDV_SE_NE_MOZE_ODBITI`, `PDV_SE_MOZE_ODBITI`; 5 napomena; tipovi 1, 3, 55, 62 | 152.320 |
| KIR, usluge i povraćaj u KPR | 9 vrsta kupaca; 134, 178, 472; 228, 343, 421, 486, 501; `PDV_SE_PLACA`, `PDV_SE_MOZE_ODBITI`; 4 napomene; tipovi 2, 4, 63 | 50.688 |
| KID, roba i usluge | 9 vrsta kupaca; 134, 178, 472; iste oznake; 3 napomene; tipovi 2, 4, 63 | 10.368 |
| KEPU i trgovačka, roba i usluge | 6 vrsta objekata; 223, 225, 227, 234, 237, 240, 251, 384; partner iz 226; `SOPSTVENE_POTREBE`; 12 tipova | 113.664 |

- Model je pisan uz čitanje procedura, pa ova provera potvrđuje potpunost kartica, a ne nameru koda.
- Posle druge nezavisne provere ispravljene su kartice BR-FIN-002, 007, 008, 009 i BR-TAX-001 do 014. Dodate su sumnje S-42 do S-53.
- Posle prve nezavisne provere ispravljene su kartice BR-FIN-001, 003, 007, 008, 010, 012, 013 i BR-TAX-003, 004, 007, 011, 012, 013, 015. Dodate su sumnje S-34 do S-41.

## Ograničenja

- Klijent nije ispitan: ne zna se koji dokumenti stvarno idu u koju knjigu, kojim redom i koliko puta.
- Vrednosti parametara, vrste dokumenata i podaci firme nisu dostupni.
- Uplate iz finansijskih naloga (`FIN_NALOG_DNEVNIK`) ispitane su samo koliko utiču na redove dokumenata. Brisanje naloga i uslov modula 9 nisu izvršeni.
- Storno avansa je izvršen za tabelu stavki 3. Nisu izvršeni: vezani dokument vrste 233 / 234 uz oslobođenog kupca i vrste 795 i 796.
- Matrice ne sadrže: partnera sa praznim oznakama, kombinacije više od jednog među 178, 229, 357 i 420, vrste dokumenata 793–796 i zavisne troškove.
- `P_UPIS_TROSKA_U_KPR` je pročitana, nije izvršena.
- Propisi nisu provereni. Pitanja su u posebnom dokumentu.
- Oznaka `VERIFIED` traži merenje na kopiji.

## Kartice

| Kartica | Naslov |
|---|---|
| [BR-FIN-001](BR-FIN-001.md) | Ko pokreće knjiženje i koji datum važi |
| [BR-FIN-002](BR-FIN-002.md) | Redni broj u knjizi |
| [BR-FIN-003](BR-FIN-003.md) | Ponovno knjiženje i brisanje |
| [BR-FIN-004](BR-FIN-004.md) | Zbirovi dokumenta koji ulaze u knjige |
| [BR-FIN-005](BR-FIN-005.md) | KEPU, roba: iznos i strana knjige |
| [BR-FIN-006](BR-FIN-006.md) | KEPU, roba: maloprodaja, dnevni pazar i sopstvene potrebe |
| [BR-FIN-007](BR-FIN-007.md) | KEPU: drugi red za razliku u ceni i PDV |
| [BR-FIN-008](BR-FIN-008.md) | KEPU, roba: povraćaj, interni izlaz, otpis i nivelacija |
| [BR-FIN-009](BR-FIN-009.md) | KEPU, usluge |
| [BR-FIN-010](BR-FIN-010.md) | Trgovačka knjiga, roba |
| [BR-FIN-011](BR-FIN-011.md) | Trgovačka knjiga, usluge |
| [BR-FIN-012](BR-FIN-012.md) | KID, roba |
| [BR-FIN-013](BR-FIN-013.md) | KID, usluge |
| [BR-FIN-014](BR-FIN-014.md) | KPD |
| [BR-TAX-001](BR-TAX-001.md) | KIR, roba: domaći obveznik |
| [BR-TAX-002](BR-TAX-002.md) | KIR, roba: strani i oslobođeni kupac |
| [BR-TAX-003](BR-TAX-003.md) | KIR, usluge |
| [BR-TAX-004](BR-TAX-004.md) | KIR: avansni račun i storno avansa |
| [BR-TAX-005](BR-TAX-005.md) | KIR: napomena ELEKTRONSKA DOPUNA |
| [BR-TAX-006](BR-TAX-006.md) | KIR: oporezivanje razlike u ceni |
| [BR-TAX-007](BR-TAX-007.md) | Povraćaj kupca: KIR ili KPR |
| [BR-TAX-008](BR-TAX-008.md) | KPR: domaći dobavljač u sistemu PDV |
| [BR-TAX-009](BR-TAX-009.md) | KPR: dobavljač van sistema PDV |
| [BR-TAX-010](BR-TAX-010.md) | KPR: poljoprivrednik |
| [BR-TAX-011](BR-TAX-011.md) | KPR: strani dobavljač i uvoz |
| [BR-TAX-012](BR-TAX-012.md) | KPR: avans, storniranje i elektronska dopuna |
| [BR-TAX-013](BR-TAX-013.md) | KPR: tip 55 |
| [BR-TAX-014](BR-TAX-014.md) | Povraćaj dobavljaču: KPR ili KIR |
| [BR-TAX-015](BR-TAX-015.md) | KPR: zavisni trošak i ponovno knjiženje |
| [BR-TAX-016](BR-TAX-016.md) | Oznaka POPDV reda u knjigama |
