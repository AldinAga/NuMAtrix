# Zarade: šta baza računa i šta ne

Zadatak: TASK-0006-006. Izvor: tela procedura, trigera i pogleda iz izvoza baze. Status svih pravila: HYPOTHESIS. Ovo nije pravno ni poresko mišljenje. Svi radnici i iznosi u primerima su izmišljeni.

## Ukratko

1. **Obračun bruto–neto nije u bazi.** Nijedna rutina ne računa porez, doprinose, neto, obustave ni isplatu. Procedure `P_IZRAC*` samo sabiraju ono što je već upisano. Pretpostavka: računa klijent.
2. Baza računa ulaz: iznos reda po satima ili danima, učinak, zaradu po dokumentu, pogodnosti i ostatak odmora. Gotovo sve je u početnom skupu.
3. Isti podaci mogu dati različit iznos, zavisno od toga da li je red unet ili menjan. Obrađen red nije zaključan i može se preračunati.
4. Učinak grupe se ne deli brojem članova. Uz cenu za vreme, druga promena količine daje pogrešnu zaradu. Uz procenat dodatka red sa zaradom preko oko 922 ne može da se unese.
5. Nijedna stopa nije upisana u izvršni kod. Stope su u šifarnicima, čiji sadržaj nemamo.
6. Nađeno je 36 sumnji na greške ([SUMNJE](SUMNJE.md)). Pitanja su u [PITANJA](../PITANJA-BATCH-0006.md).

## Oznake

- `izvršeno`: dobijeno izvršavanjem. `pročitano`: vidi se u kodu. `zaključak`: izvedeno. `nije u bazi`: može da pokaže samo klijent ili podaci.
- Početni skup = tabele `RM_*`. Konačni = iste tabele bez prefiksa.
- Brojevi linija važe za tela bez komentara i praznih redova.
- U tekstu je decimalni znak zarez, a hiljade se odvajaju tačkom.

## Mapa objekata

| Objekat | Šta radi | Kartica |
|---|---|---|
| `RM_RADNIK_ZARADA_BIU0` | iznos reda zarade | 002 do 006 |
| `POREZ_UMANJENJE_BI0`, `RM_POREZ_UMANJENJE_BI0` | stopa, umanjenje i osnovice u zaglavlju | 007 |
| `P_IZRACUNAJ_ZARADE_UKUPNO`, `P_IZRACUNAJ_ZARADE_PRIMANJA_UK`, `P_IZRAC_ZARADE_PO_RADNIKU` | zbirovi, bez upisa | 008 |
| `P_PROVERI_OBUSTAVE`, `VW_ZARADA_OBUSTAVA_OBRACUN` | kontrola i pregled obustava | 009 |
| `RM_RADNIK_OPERACIJA_DNEV_AIU0`, `RM_RADNIK_OPERACIJA_DNEV_BIU0`, `RADNIK_OPERACIJA_DNEV_BIU0` | učinak | 010, 011 |
| `RM_ZAGLAVLJE_RADNIK_ZARADA_BIU0` | zarada po dokumentu | 012 |
| `RADNIK_POGODNOST_BIU0`, `RM_RADNIK_GODISNJI_ODMOR_BU0` | pogodnosti, odmor | 013 |
| `P_GEN_ZARADA_OBRACUN_KON_ID`, `P_GEN_RM_ZARADA_OBRACUN_KON_ID`, trigeri `*_BI` | samo dodela ID | – |
| `VW_RADNIK_ZARADA*`, `VW_ZARADA_*`, `VW_RM_ZARADA_*` | prikaz tabela bez obračuna; `VW_ZARADA_SATI_RADA` poredi sate, a pregledi obustava grupišu iznose | S-ZR-33 |
| `ERR_ZARADA_*` | već opisani u [err-views](../../database/err-views.md) | – |

Van obima: razlike konačnog i početnog skupa u kolonama (već u [rm-twins](../../database/rm-twins.md)), cena operacije kao trošak proizvodnje (oblast proizvodnje), evidencija prisustva `ODSUSTVO_*` i kadrovske odluke koje nijedna rutina zarada ne čita.

Imena pogleda varaju: `VW_ZARADA_DNEVNIK`, `VW_RADNIK_ZARADA` i `VW_ZARADA_KONACNO_OSTALO` čitaju **početni** skup, a konačni čitaju oni sa `_KON`. `VW_ZARADA_NAKNADA_DNEVNIK` i `VW_ZARADA_PRIMANJA_DNEVNIK` čitaju konačni. `pročitano`

## Šta baza ne radi

| Deo obračuna | Trag u bazi | Ko računa |
|---|---|---|
| bruto iz ugovorenog neta | koeficijent u tri tabele; prema komentaru je (100 − zbir procenata doprinosa zaposlenog) / 100. Prednost: normirani troškovi, pa radnik, pa vrsta zarade. Cela formula nije zapisana | klijent, pretpostavka |
| doprinosi, izbor jedne od 10 stopa | `ZARADA_DOPRINOS_VRSTA`, dnevnici | klijent, pretpostavka |
| najniža i najviša osnovica po radniku | samo iznos u zaglavlju | klijent, pretpostavka |
| porez, poresko umanjenje po satima, olakšice, drugi porez na velike zarade | stope i oznake | klijent, pretpostavka |
| minuli rad, topli obrok, regres, prevoz, stimulacija | šifarnici i kolone | klijent, pretpostavka |
| prosek za odmor i bolovanje do 30 dana | komentar u trigeru, izričito „u kodu“ | klijent |
| naknade i primanja van zarade | `*_NAKNADA_*`, `*_PRIMANJA_*` | klijent, pretpostavka |
| iznos obustave, granica, otplata duga | kolone za dug i rate | klijent, pretpostavka |
| akontacija i konačni obračun, zaokruživanje isplate | tip obračuna, oznake | klijent, pretpostavka |
| prenos u konačni skup, zaključavanje perioda | – | klijent, pretpostavka |
| poreska prijava, nalozi za plaćanje, knjiženje | šifarnici i `ZARADA_VIRMAN` | klijent, pretpostavka |

## Ponovljen obračun

| Šta se ponavlja | Rezultat | Dokaz |
|---|---|---|
| poziv zbirne procedure | isti zbir, bez upisa | izvršeno |
| `P_PROVERI_OBUSTAVE` | ista lista; stara se prvo briše | izvršeno |
| čuvanje reda zarade | zavisi od ugovora, BR-PAY-004 | izvršeno |
| promena količine učinka više puta | pogrešno uz cenu za vreme, BR-PAY-011 | izvršeno |
| čuvanje zaglavlja obračuna | šifarnik se čita ponovo samo za vrednosti 0 ili nov period | izvršeno |
| ponovljen ceo obračun meseca | nije u bazi | – |

## Parametri

| ID | Efekat | Kartica |
|---|---|---|
| 318 | cena operacije iz kategorije rada | BR-PAY-010 |
| 581 | pominje se samo u komentaru kolone `PROC_UMANJ_RADITI_PO_IZNOSU`; rutine zarada ga ne čitaju | – |

## Konfiguracija čiji sadržaj je potreban

Bez ličnih podataka, svi periodi važenja:

- vrste i podešavanja: `ZARADA_VRSTA`, `ZARADA_OBRACUN_SETUP`, `ZARADA_NAKNADA_OBR_SETUP`, `ZARADA_PRIMANJA_OBR_SETUP` i njihove `RM_` tabele, `ZARADA_VRSTA_NAKNADE`, `ZARADA_VRSTA_PRIMANJA`, `ZARADA_RADNI_ODNOS`, `ZARADA_RADNI_ODNOS_TIP`, `ZARADA_OBRACUN_TIP`, `ZARADA_NACIN_OBRACUNA`, `ZARADA_TIP`;
- porez: `ZARADA_POREZ`, `ZARADA_POREZ_RADNI_ODNOS`, `ZARADA_POREZ_PRIMANJA`, `ZARADA_POREZ_UMANJENJE`, `ZARADA_NORMIRANI_TROSKOVI`;
- doprinosi: `ZARADA_DOPRINOS_VRSTA`, `ZARADA_DOPRINOS_VRSTA_RO`, `ZARADA_DOPRINOS_SETUP`, `ZARADA_DOPRINOS_TIP`, `ZARADA_DOPRINOS_PLACA`, `ZARADA_BENIFICIRANI_STAZ`;
- osnovice i olakšice: `ZARADA_OSNOVICA`, `ZARADA_PODACI_REPUBLICKI`, `ZARADA_OLAKSICA`, `ZARADA_OLAKSICA_KATALOG`, `ZARADA_INVALIDI_OBAVEZA`;
- dodaci: `ZARADA_MINULI_RAD`, `ZARADA_POGODNOST`, `ZARADA_STRUCNA_SPREMA`, `ZARADA_STATUS_LICA`, `ZARADA_OBUSTAVA`;
- izveštavanje: `ZARADA_VERZIJA_KATALOGA`, `ZARADA_VRSTA_PRIMAOCA`, `ZARADA_OZN_VRSTE_PRIHODA`, `ZARADA_SIFRA_PRIMANJA`, `ZARADA_SIFRA_PLACANJA`, `ZARADA_OPSTINA`;
- učinak: `OPERACIJA_RADA`, `OPERACIJA_RADA_DNEVNIK`, `ARTIKAL_OPERACIJA_RADA`, `RADNIK_KATEGORIJA_RADA`, `JEDINICA_MERE_ODNOS`; `VRSTA_DOKUMENTA` tipa 44; `PARAMETAR` 318 i 581.

`RADNIK_OBRACUN_SETUP` i `ZARADA_PREVOZ` su takođe konfiguracija, ali sadrže radnika. Oni čekaju odluku o pseudonimizaciji (R-15). `ZARADA_OBUSTAVA`, `ZARADA_OPSTINA`, `ZARADA_POREZ*` i doprinosi imaju tekuće račune: te kolone ne izvoziti.

## Stope i pravni brojevi nađeni u kodu

U izvršnim linijama nema nijedne stope, osnovice ni granice. Provereno je popisom svih brojeva u 13 rutina iz mape: ostaju samo 0, 1, 2, 100, ID-evi (1, 26, 27, 318), tip 44 i šifre doprinosa 1–8.

Ispod su brojevi iz komentara i podrazumevanih vrednosti tabela. Ovo je popis, a ne tvrdnja šta važi. Linija važi za opis tabele u pripremljenom materijalu.

| Broj | Gde | Linija |
|---|---|---|
| 12 % poreza, „trenutno važeći zakon“ | komentar tabele `ZARADA_POREZ_RADNI_ODNOS` | 4 |
| 0,701, „najčešće je bio“, koeficijent bruto od neta | komentari `ZARADA_OBRACUN_SETUP`; `RADNIK_OBRACUN_SETUP`; `ZARADA_NORMIRANI_TROSKOVI` | 81 i 94; 87 i 100; 17 i 30 |
| 45 i 50 godina, olakšica za novozaposlene | komentar tabele `ZARADA_OLAKSICA` | 1 |
| najviše 3 meseca za prosek; 30 dana bolovanja | komentar u `RM_RADNIK_ZARADA_BIU0`, oblik sa komentarima | 119–130 |
| šifra plaćanja 240 | komentar `ZARADA_OBRACUN_SETUP` | 25 |
| šifra plaćanja 253, model 97 | podrazumevane vrednosti `ZARADA_POREZ`; `ZARADA_DOPRINOS_VRSTA`; `ZARADA_OBUSTAVA_OBRACUN` i druge | 20, 21, 23; 23, 25, 27; 32–34 |

## Praviti ili kupiti

Odlučuje vlasnik. Ovo je samo šta nalazi znače; tržište, cene i propisi nisu istraživani.

| Pitanje | Nalaz | Šta znači |
|---|---|---|
| Može li se obračun preneti iz baze? | Ne. Bruto–neto je van baze | Pravljenje znači novu specifikaciju iz propisa i od računovođe, ne prenos |
| Koliko pravila treba održavati? | Šifarnici imaju 10 stopa doprinosa, 3 stope poreza, olakšice, normirane troškove i kataloge za prijavu, sve sa periodom važenja | Stalno praćenje propisa, i kada se u firmi ništa ne menja |
| Šta je posebno za firmu? | Učinak, cena operacije po artiklu, zarada po dokumentu | Taj deo je vezan za proizvodnju i prodaju i ima smisla u ERP-u |
| Može li stari obračun biti merilo? | Samo delimično: iznos reda zavisi od redosleda izmena | Merilo treba da budu predate prijave i isplate, ne preračun redova |
| Kakva je veza sa ostatkom? | Zbirovi i dokument tipa 44; nijedna rutina baze ne prenosi zaradu u glavnu knjigu | Granica je uska: sati i učinak izlaze, zbirni nalog ulazi |
| Koji je rizik podataka? | Zdravstveni i drugi osetljivi podaci u istoj bazi | Odvojen program smanjuje broj ljudi i delova ERP-a koji ih vide, ali traži proveru dobavljača |

| Varijanta | Za | Protiv |
|---|---|---|
| Kupiti obračun, učinak zadržati u ERP-u | propise prati dobavljač; uska veza | zavisnost od dobavljača; veza za sate, učinak i nalog |
| Napraviti sve | jedan sistem | najveći deo se piše od početka; stalno održavanje i odgovornost |
| Zadržati ACIS samo za zarade | nema prelaska sada | logika ostaje u klijentu koji ne poznajemo; sumnje ostaju |
| Obračun kod spoljne knjigovodstvene agencije | bez programa | osetljivi podaci izlaze iz firme |

**Odluka vlasnika, 26.12.2026:** zakonski obračun zarada se kupuje kao gotov program, a učinak i sati se vode u Numatrixu. Proizvod nije izabran.

Raniji zaključak specijaliste (`PROPOSED`): nalazi idu u prilog prvoj varijanti. Pre odluke treba odgovor na Q-78, Q-141 i Q-121 i provera proizvoda na tržištu. Zarade ostaju odvojen modul u svakoj varijanti.

## Osetljivi lični podaci

Spisak je po nazivu kolone. Da li su popunjene nije poznato; pravnu ocenu daje pravnik. Kolone koje po sadržaju mogu biti **posebne kategorije**:

| Vrsta | Kolone |
|---|---|
| zdravlje | `ODLUKA_O_BOLOVANJU` i `ODLUKA_O_BOLOV_30DANA`: `SIFRA_BOLESTI`, `KATEGORIJA_BOLESTI_ID`, `BOLOVANJE_ZBOG_DETETA`, `NAPOMENA`, periodi; `ODLUKA_O_PORODILJSKOM`: ceo red, `RAZLOG`; `ODLUKA_O_POVREDI_NA_RADU`: `RAZLOG`, `OPIS`; `ODLUKA_O_INVALDNOSTI` i `ODLUKA_O_LEKAR_UVERENJU`: ceo red |
| zdravlje, matični podaci | `RADNIK` i `CLAN_PORODICE`: `KATEGORIJA_INVALIDNOSTI_ID`, `KRVNA_GRUPA_ID`, `BR_ZDRAVSTVENOG_KARTONA`, `BR_ZDRAVSTVENE_KNJIZICE`; `RADNIK`: `BR_ZDRAVSTVENOG_OSIGURANJA`, `LBO_BROJ_ZDR_OSIGURANJA`; `RADNIK_ZDR_KNJIZICA` |
| zdravlje, posredno | `SATI_BOLOVANJA`, `DANA_BOLOVANJA`, `ODLUKA_O_PORODILJSKOM_ID` i vrsta zarade 26 ili 27 u redovima zarade i dnevnicima oba skupa; naknade u `RADNIK_VRSTA_NAKNADE` i `*_NAKNADA_DNEVNIK` |
| sindikat | `RADNIK.SINDIKAT_ID`, `RADNIK_SINDIKAT`; posredno obustava koja bi po nazivu bila članarina |
| veroispovest, nacionalnost | `VEROISPOVEST_ID` i `NACIONALNOST_ID` u `RADNIK` i `CLAN_PORODICE` |
| slobodan tekst i slike, sadržaj nepoznat | `RADNIK.KRATKA_BIOGRAFIJA`, `RADNIK.SLIKA`, `RADNIK_NAPOMENA`, `RADNIK_DETALJI.OPIS`, `CLAN_PORODICE.O_CLANU_PORODICE`, `CLAN_PORODICE.SLIKA`, `RESENJE.TEKST_RESENJA`, sve `NAPOMENA` |
| moguća biometrija ili kartica, vrsta nepoznata | `RADNIK.IDENTIFIKACIJA`, `RADNIK.ZAPOSLENI_VRSTA_IDENTIF_ID` |

Ostali podaci koje treba štititi: JMBG (i u `CLAN_PORODICE`, `VIRMAN`, `VIRMAN_SVRHA`, `ZARADA_VIRMAN`), dokumenti, adresa, telefoni, tekući račun, bračno stanje, dugovi i obustave (npr. alimentacija), disciplinske mere, svi iznosi zarade. `RADNIK.ODSUSTVO_LOZINKA` i `PODSETNIK_LOZINKA` su tekstualne kolone za lozinke; ne zna se da li je sadržaj zaštićen.

`VW_IZDVAJANJA_RADNIK` u jednom pogledu vraća ime, JMBG, veroispovest, nacionalnost, invalidnost, krvnu grupu, sindikat i lozinke. `VW_CLAN_PORODICE` isto čini za porodicu. Pogledi `ERR_ZARADA_*`, `VW_ZARADA_SATI_RADA` i `VW_ZARADA_OBUSTAVA_OBRACUN` vraćaju ime i JMBG. Pseudonimizacija samo tabele `RADNIK` nije dovoljna (R-15).

## Primeri

Glavni primeri su u karticama. Za ponovni račun, po jedan:

| Oblast | Ulaz | Izlaz |
|---|---|---:|
| sati | 160.000, 120 od 160 sati | 120.000 |
| procenat | 300.000, 65 %, pun mesec | 194.999,99 |
| bolovanje, vrsta 26 | odluka 100.000 uz 65 % | 100.000 |
| porodiljsko, vrsta 27 | odluka 100.000 uz 65 % | 65.000 |
| učinak | 10 × 50, procenat 10, dodatak 3 | 580 |
| dokument | osnovica 10.000, procenat promenjen na 6 | 600 |

## Kako je provereno

- Sve navedene rutine su pročitane bez komentara. Komentari su korišćeni samo za nameru i nazive.
- Primeri su izvršeni na praznoj Firebird 3.0.11 bazi sa celom ACIS šemom i izmišljenim redovima. Trigeri i strani ključevi tabela zarada bili su aktivni.
- Za primere sa zbirovima isključeni su trigeri tabela `ZAGLAVLJE` i `RM_ZAGLAVLJE`, osim dodele ID, i uklonjeni njihovi strani ključevi. Ti trigeri nisu deo zarada.
- Preciznost: 1.500 slučajnih zarada, dva puta, poređeno sa decimalnim računom.
- Skripta nije u repozitorijumu; čuva je izvršilac za validatora.
- Nezavisna provera, dva agenta koji nisu pisali kartice. Pregledač je ponovo pročitao tela i pokrenuo svoje primere. Validator je napravio svoj model iz kartica i poredio ga sa bazom: 700 redova po satima, danima i satnici, bez razlike osim one od jednostruke preciznosti; 700 redova učinka, i sa dodatkom uz cenu za vreme, slažu se kada se f zaokruži na 4 decimale; 360 izmena zarade po dokumentu, bez razlike.
- Validator je ponovio i merenje preciznosti: od 2 × 1.500 zarada razlikuje se 445 i 490 redova, najviše 0,02.
- Provera je našla propuste u BR-PAY-002, 004, 005, 006, 008, 009, 011 i 013. Kartice su ispravljene, a dodate su S-ZR-34 do 36.
- Drugi krug, posle ispravki: 700 redova sa po pet slučajnih izmena; razlika samo kod promene vrste zarade. Procedure po radniku i za primanja: 2.404 poređenja sa BR-PAY-008, bez razlike. Našao je propuste u BR-PAY-002, 004, 005, 008, 009 i 011; ispravljeni su po izvršenim primerima iz tog kruga.

## Ograničenja

- Klijent, sadržaj šifarnika i stvarni podaci nisu viđeni. Ne zna se da li se modul koristi.
- Pretpostavka „računa klijent“ znači samo da u bazi nema rutine. Potvrdu daje snimljen SQL.
- Nisu izvršeni: posebna cena po danu; koeficijent uz vrstu 27; istovremeni rad dva korisnika; promena jedinice mere sa različitom kategorijom.
- Validator nije proverio S-ZR-12 i 33, ni spiskove konfiguracije i osetljivih podataka.
- Kod više odgovarajućih redova bez redosleda, izvršeni primer pokazuje samo šta je baza vratila u tom slučaju.
- Propisi i proizvodi na tržištu nisu istraživani.

## Kartice

| Kartica | Naslov |
|---|---|
| [BR-PAY-001](BR-PAY-001.md) | Šta baza računa, a šta ne |
| [BR-PAY-002](BR-PAY-002.md) | Iznos reda zarade: sati, dani i procenat |
| [BR-PAY-003](BR-PAY-003.md) | Koji ugovor i koji koeficijent važe |
| [BR-PAY-004](BR-PAY-004.md) | Ponovni obračun i ručna izmena reda |
| [BR-PAY-005](BR-PAY-005.md) | Bolovanje, porodiljsko i vrste po proseku |
| [BR-PAY-006](BR-PAY-006.md) | Razlika u iznosu i u procentu |
| [BR-PAY-007](BR-PAY-007.md) | Stopa poreza, umanjenje i osnovice u zaglavlju obračuna |
| [BR-PAY-008](BR-PAY-008.md) | Zbirovi obračuna i po radniku |
| [BR-PAY-009](BR-PAY-009.md) | Obustave: dug, rate i kontrola |
| [BR-PAY-010](BR-PAY-010.md) | Učinak: koja cena operacije važi |
| [BR-PAY-011](BR-PAY-011.md) | Učinak: količina, vreme, dodatak i grupa |
| [BR-PAY-012](BR-PAY-012.md) | Zarada po dokumentu |
| [BR-PAY-013](BR-PAY-013.md) | Pogodnosti i ostatak godišnjeg odmora |
