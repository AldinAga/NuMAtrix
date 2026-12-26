# Zalihe: količina, vrednost i prosečna cena

Pravila su izvedena iz tela procedura bez komentara. Za svako pravilo status je `HYPOTHESIS`: kod je pročitan, a primeri su izvršeni na praznoj Firebird 3 bazi, ali ništa nije mereno na kopiji ni snimljeno kroz klijent. Zadatak: TASK-0002-004.

| Kartica | Sadržaj |
|---|---|
| [BR-INV-001](BR-INV-001.md) | Količina, komadi i rezervacije |
| [BR-INV-002](BR-INV-002.md) | Vrednost i prosek kada je stanje pozitivno |
| [BR-INV-003](BR-INV-003.md) | Stanje nula ili negativno |
| [BR-INV-004](BR-INV-004.md) | Poslednja ulazna cena i marže |
| [BR-INV-005](BR-INV-005.md) | Korekcija vrednosti bez količine |
| [BR-INV-006](BR-INV-006.md) | Cena po kojoj se roba razdužuje |
| [BR-INV-007](BR-INV-007.md) | Naknadna izmena ulaza |
| [BR-INV-008](BR-INV-008.md) | Pozivaoci, dva skupa i zaključavanje |

## Odgovori na pitanja iz plana analize

### Pitanje 2: po kojoj ceni se roba razdužuje?

U bazi: po **prosečnoj nabavnoj ceni objekta iz zbirne tabele, u trenutku upisa artikla u stavku**. Umesto nje se uzima poslednja ulazna cena kada je uključen prekidač objekta ili kada se dve cene razlikuju više od 75 %. Uz parametar 325 uzima se planska cena. FIFO u bazi nije izveden; postoje samo podešavanja. Da li ga klijent primenjuje nije poznato. Detalji: BR-INV-006.

### Pitanje 3: kada je dozvoljena negativna zaliha i kako se tada računa cena?

Baza ne zabranjuje negativno stanje ni u jednom slučaju. Podešavanje postoji, ali ga nijedna procedura ni triger ne proverava. U minusu i na nuli prosečna nabavna cena je prosek svih ulaza ikada. Ako ulaza nema, cena je 0. Prvi ulaz posle minusa preuzima vrednosnu razliku, pa prosek može biti veći od svake plaćene cene. Detalji: BR-INV-003.

### Pitanje 6: šta se dešava pri naknadnoj izmeni starog ulaza?

Stari izlazi zadržavaju staru cenu. Pri sledećem preračunu cela razlika pada na robu koja je ostala, a ako je nema, na sledeći ulaz. U bazi postoji poseban preračun izlaza, ali ga baza sama ne pokreće. Ne vidi se da li klijent to radi, niti da li se tada menjaju knjiženja. Detalji: BR-INV-007.

## Kolone zbirne tabele

Važi za `RM_TRENUTNO_STANJE` i `TRENUTNO_STANJE` (po 69 kolona).

| Kolone | Puni `P_AZURIRAJ_TRENUTNO_STANJE` | Pravilo |
|---|---|---|
| `KOLICINA`, `UKUPAN_ULAZ`, `UKUPAN_IZLAZ` | da, i u lakom režimu | 001 |
| `REZERVISANO`, `RASPOLOZIVO` | da | 001 |
| `PROSECNA_NAB_CENA_*`, `PROSECNA_FAK_CENA_*`, `PROSECNA_PROD_CENA_*` | da | 002, 003, 005 |
| `NABAVNA_CENA_*`, `FAKTURNA_CENA_*`, `PROD_CENA_*` | da | 004 |
| `POSLEDNJA_ULAZNA_MARZA`, `PROSECNA_ULAZNA_MARZA` | da | 004 |
| `ARTIKAL_ID`, `OBJEKAT_ID` | samo novi red | 008 |
| `REZERVISANO_ULAZ`, `REZERVISANO_IZLAZ` | ne; `P_AZURIRAJ_REZERVACIJE` i `P_AZURIRAJ_REZERVISANE_KOLICINE` | nije obrađeno |
| `NARUCENO_ULAZ`, `NARUCENO_IZLAZ` | ne; `P_AZURIRAJ_NARUCENE_KOLICINE` | nije obrađeno |
| `CENOVNIK_CENA_*`, `CENA_IZ_CENOVNIKA_DRUGA_VALUTA` | ne; `P_AZURIRAJ_CENE_PO_CENOVNIKU` | nije obrađeno |
| Ostale, uključujući `UKUPAN_ULAZ_IZNOS`, `UKUPAN_IZLAZ_IZNOS`, `PROSECAN_KURS`, `DOZVOLJENO_NEGATIVNO_STANJE`, planske cene i granice zaliha | ne; nijedna rutina baze ih ne puni | klijent ili nekorišćeno |

`DATUM_RADA` i `VREME_RADA` dobijaju vrednost samo pri nastanku reda, pa ne pokazuju kada je stanje poslednji put preračunato. Procedura ne upisuje ukupnu vrednost zalihe.

## Šta menja rezultat

| Izvor | Učinak | Kartica |
|---|---|---|
| `PARAMETAR` 22 | Izlaz u komadima | 001, 006 |
| `PARAMETAR` 116 | Izbor cene nad konačnim skupom | 006 |
| `PARAMETAR` 325 | Planska cena kao nabavna | 006 |
| `PARAMETAR` 276 i 474 | FIFO i ažuriranje cena; pominju se samo u komentarima, nijedna rutina ih ne čita | 006, 007 |
| `OBJEKAT.VRSTA_OBJEKTA_ID` | Komadi (1); obuhvat preračuna | 001, 007, 008 |
| `OBJEKAT.OBJEKAT_ID_01_ZA_REZERVACIJE` | Rezervacije | 001, 004 |
| `OBJEKAT.IZLAZNA_NABC_JE_POSLEDNJA_NABC`, `IZLAZNA_FAKC_JE_POSLEDNJA_FAKC` | Poslednja umesto prosečne | 006 |
| `ARTIKAL_PAKOVANJA.U_JEDINICI_MERE` | Broj komada | 001, 006 |
| Vrsta dokumenta 875 | Korekcija vrednosti | 005 |
| Tipovi 1, 5, 10, 15, 56, 58 | Poslednja cena | 004 |
| Tekst `IZLAZNA NIVELACIJA` u napomeni zaglavlja | Dokument ne daje poslednju cenu | 004 |

Sama procedura čita samo parametar 22. Ostali deluju kroz cenu upisanu na stavci.

## Razlike između početnog i konačnog skupa

Računanje je isto osim u ovome: uslov rezervacija pri traženju poslednje cene (004), uslov za nastanak novog reda (008), i grana prodajnog proseka bez izlaza (003).

## Sumnje na greške u starom sistemu

Nisu ispravljene. Za svaku treba odluka: zadržati, ispraviti ili ukinuti.

| # | Nalaz | Uticaj | Dokaz |
|---:|---|---|---|
| 1 | Razlika od naknadne izmene ulaza pada na preostalu ili sledeću robu, a ne na prodatu | Pogrešna vrednost zalihe i trošak prodaje: 700 umesto 520 u primeru A | BR-INV-007 |
| 2 | Prekidač za fakturnu cenu upravlja nabavnom; prekidač za nabavnu nema učinka | Razduženje po pogrešnoj ceni | `P_IZRAC_CENU_ZA_IZLAZ` 1061–1065 |
| 3 | Izlaz pre prvog ulaza ima cenu 0; ceo ulaz pada na ostatak | Prosek 200 umesto 100 | BR-INV-003 |
| 4 | Preračun izlaza ne deli sa brojem komada | 230 umesto oko 10 po komadu | `P_AZURIRAJ_TREN_STANJE_U_DOK` 54, 95–110 |
| 5 | Isti preračun menja cenu na ulazima tipa 15, 27, 36 i 62 (u konačnom skupu i 56 i 58) i može upisati NULL | Gubi se stvarna ulazna cena | ista procedura, 52 i 111–222 |
| 6 | U objektu vrste 1 procedura deli svaki izlaz sa `N`, a triger deli cenu samo za vrste dokumenta sa spiska | Ako je na drugoj vrsti upisana cena po jedinici, prosek u primeru pada sa 120 na 62,6083 | 001, 006 |
| 7 | `P_IZRACUNAJ_PROSECNE_CENE` u saldu fakturne cene bez poreza množi izlaznu cenu sa `ULAZ` umesto sa `IZLAZ` | 33,3333 umesto oko 100 kada postoji rabat | linije 65 i 176 |
| 8 | `P_IZRAC_CENU_GOTOVOG_PROIZVODA`, vrsta cene 2: u cenu bez poreza dodaje se cena **sa** porezom | Previsoka cena gotovog proizvoda | linija 92 |
| 9 | `P_AZUR_TREN_STANJE_POGLED` puni istu tabelu starijim računom: bez komada, korekcija, rezervacija i zamene negativnog proseka | Rezultat zavisi od toga ko je poslednji računao. Ulaz 10 × 130, izlaz 15 × 100: 40 umesto 130. Laki režim (205–209) računa količinu iz starih zbirova, pa u testu obrasca ostaje 6 umesto 11. | linije 46–72, 121–210 i 290–363; baza je ne poziva |
| 10 | Sa objektom za rezervacije, konačni skup u drugom prolazu gleda samo dokumente vezane za rezervacije | Takav dokument, ako postoji, daje poslednju cenu. Ako ga nema, cena može doći iz nivelacije, a poslednja marža je NULL | 1066, 1075, 1091 |
| 11 | `INT_OBJEKAT_ID` NULL uz uključene rezervacije izbacuje stavku iz stanja. Bez rezervisanih stavki `REZERVISANO` i `RASPOLOZIVO` postaju NULL | Manja količina, prazno raspoloživo stanje | 139, 144–150, 182 |
| 12 | Prosečna ulazna marža meša ulaze i izlaze i dvaput broji korekciju | Pogrešna informacija o marži | 118–120, 239–266 |
| 13 | Prag od 75 % je u kodu; podešavanje po objektu se ne čita | Korisnik podešava nešto bez učinka, osim ako ga čita klijent | BR-INV-006 |
| 14 | Dupli red za isti par nije sprečen | Dvostruka zaliha u zbiru | BR-INV-008 |
| 15 | Jedan red zaključava preračun za sve artikle i objekte | Odbijene transakcije pri istovremenom radu | BR-INV-008 |

## Provera

- `P_AZURIRAJ_TRENUTNO_STANJE`, `P_AZURIRAJ_TREN_STANJE_U_DOK`, `P_IZRACUNAJ_PROSECNE_CENE` i `P_AZUR_TREN_STANJE_POGLED` izvršene su na privremenoj Firebird 3.0.11 bazi sa izmišljenim podacima i samo neophodnim tabelama, bez trigera.
- Primeri iz kartica ponovo su izračunati nezavisnim skriptom sa decimalnom aritmetikom.
- Izbor cene u BR-INV-006 je pročitan i proveren računom, a nije izvršen. Izvršen je samo test upisa dve kolone u istu promenljivu.

Primer za validatora: BR-INV-007, primer A.

## Ograničenja

- Redosled poziva, FIFO, kontrola minusa i izmena starih izlaza mogu biti u klijentu. To se vidi tek uz trace na kopiji.
- Vrednosti parametara i značenje većine vrsta dokumenta nisu poznati.
- Nije ispitano da li glavna knjiga prati promenu proseka.
- Prenos u novu godinu (pitanje 8) nije obrađen. Komentari u `OBJEKAT` kažu da se nabavna cena podrazumevano prenosi kao prosečna, a fakturna kao poslednja, uz podešavanje. Kod za prenos nije nađen u bazi.
