# Proizvodnja: normativi, radni nalozi i cena proizvoda

Zadatak: TASK-0006-005. Izvor: tela trigera, procedura i pogleda iz izvoza baze. Status svih kartica: HYPOTHESIS.

## Ukratko

1. Cena proizvoda u bazi je **samo materijal**: zbir prosečna cena × količina iz normativa. Rad i drugi troškovi ne ulaze (BR-PRD-001).
2. Baza **ne razdužuje materijal** kada se upiše predajnica i ne poredi plan sa stvarnim utroškom (BR-PRD-011).
3. Cena predajnice dolazi iz normativa samo uz parametar 264 = 1. Računa se pri izboru artikla ili promeni `ARTIKAL_POD_ID`. Ako materijal i proizvod nemaju istu poresku stopu, naknadno izabran artikal može dati drugačiju nabavnu cenu od nove stavke, do sledeće promene količine. Kasna cena materijala ili izmena normativa je ne menjaju (BR-PRD-009, 010).
4. Kada normativ ili ulaz materijala nedostaje, cena je 0, bez upozorenja, i briše plansku cenu. Isto se dešava konačnom dokumentu uz 253 = 1.
5. Kalkulacija na redu normativa ima više sumnjivih mesta. Najvažnije: red sa radom ili troškom ne preračunava vrednost kada se promeni količina (BR-PRD-007).
6. Radni nalog je samo veza po broju. Baza ga ne zatvara i ne sabira njegov trošak (BR-PRD-012).

- [SUMNJE](SUMNJE.md): 23 stavke
- [PITANJA](../PITANJA-BATCH-0006.md): 15 pitanja

## Oznake

- **izvršeno**: dobijeno pokretanjem na praznoj bazi; **pročitano**: iz koda; **zaključak**: izvedeno; **pretpostavka** ili **nije u bazi**: može da pokaže samo klijent ili kopija podataka.
- Brojevi linija su linije tela bez komentara i praznih redova.
- Početni dokument = `RM_*`, konačni = isto ime bez `RM_`.
- Porez 20 % i sve cene u primerima su izmišljeni.

## Mapa objekata

| Objekti | Kartica |
|---|---|
| `P_IZRAC_CENU_GOTOVOG_PROIZVODA` | 001, 002, 004 |
| `ARTIKAL_NORMATIV_PROIZVODNJA`, `_PROIZV_KON`, `_PROVERA`, `_TRGOVINA`, `_TRGOV_KON` i njihovi trigeri `*_BIU0`, `*_AIU0`, `*_AU0`, `*_AU1`, `*_BI` | 003, 005, 006, 007 |
| `ARTIKAL_NORMATIV_DETALJI`, `ARTIKAL_ELEMENT`, `ARTIKAL_ELEMENT_KARAKT`, `ARTIKAL_ELEMENT_NORMATIV`, `VW_ARTIKAL_ELEMENT_NORMATIV`, `DNEVNIK_ELEMENT`, `RM_DNEVNIK_ELEMENT`, `VW_DNEVNIK_ELEMENT`, `VW_RM_DNEVNIK_ELEMENT`, `VW_ARTIKLI_SA_ELEMENTIMA`, `VW_GOT_PR_BEZ_NORMATIVA` | 003 |
| `OPERACIJA_RADA`, `OPERACIJA_RADA_DNEVNIK`, `ARTIKAL_OPERACIJA_RADA` i trigeri, `VW_OPERACIJA_RADA` | 008 |
| deo za vrste 58 i 59 u `RM_DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_FIN_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA` | 009, 010 |
| `PRENOS_VARIJANTA*` (samo oznake za normative) | 011 |
| `VW_RADNI_NALOZI_ZA_NORMATIVE`, `VW_RADNI_NALOZI_KON_ZA_NORMAT`, `RADNI_NALOG_ID`, `ZAGLAVLJE_RADNA_LISTA`, `RM_ZAGLAVLJE_RADNA_LISTA` | 012 |

Van obima:

| Objekti | Razlog |
|---|---|
| `RESURS*`, `P_DODELI_BROJ_CEN_RESURSA`, `VW_RESURS_VARIJANTA` | Resurs se zakupljuje po intervalu i ima polje za hotelski dnevnik; nema veze sa normativom. Procedura daje najveći broj cenovnika objekta + 1, a 1 ako ga nema [izvršeno] |
| `VW_RESURS_NEFAKTURISANO` | Spisak početnih dokumenata vrste 791 koji imaju finansijski nalog. Ime kaže „nefakturisano“, ali pogled to ne proverava [pročitano] |
| `VW_AKC_I_PROIZV`, `VW_AKC_U_PROIZV`, njihovi `_DNEVNIK` i `VW_RM_*` | Cene po **proizvođaču**, ne proizvodnja; videti [izbor cene](../price-selection/README.md) |
| `RM_RADNIK_OPERACIJA_DNEVNIK`, `RADNIK_OPERACIJA_*` | Učinak radnika: TASK-0006-006 |
| `DNEVNIK_UPOTREBA*` | Sitan inventar i osnovna sredstva |
| Uticaj na zalihu i prosek | [Zalihe](../stock-valuation/README.md) |
| `P_UPISI_IZMENU_ZA_SINHR` | Zapis za sinhronizaciju; ne menja iznose normativa |

## Početni i konačni

| Poređenje | Rezultat |
|---|---|
| `PROIZVODNJA` i `PROIZV_KON` | iste kolone; razlika je traženje tarife i triger za sinhronizaciju |
| Pet `AIU0` i pet `BIU0` trigera | isti osim naziva tabele i tarife |
| Obračun predajnice | isti; početni čita početne, konačni konačne stavke; samo konačni gleda 253 |
| Planska cena | vrsta 198 u početnom, 199 u konačnom; ista podela kao parovi vrsta (zaključak) |
| Pogledi radnih naloga i `DNEVNIK_ELEMENT` | iste kolone; `RM_DNEVNIK_ELEMENT` ima podrazumevanu 0 tamo gde konačna nema |

## Parametri

| ID | Učinak | Kartica |
|---:|---|---|
| 119 | uključuje plansku cenu i maržu na ulazu | 009 |
| 253 | konačna cena ne koristi normativ, pa je 0 | 001 |
| 264 | cena predajnice iz normativa | 009 |
| 325 | planska cena kao nabavna, tip 5 i 36 | 009 |
| 404, 79 | preračun cene bez poreza po kursu; 79 bira smer | 009 |
| 160, 161 | cena koja prepisuje normativ u `*_DNEVNIK_FIN`: poslednja nabavna, prosečna fakturna; oba = 1 prosečna nabavna | 009 |

Vrednosti firme nisu poznate.

## Šta baza NE radi

- ne razdužuje materijal i ne pravi trebovanje;
- ne proverava da li materijala ima dovoljno;
- ne sabira rad po proizvodu i ne dodaje ga u cenu;
- ne ide u dubinu normativa i ne sprečava ciklus;
- ne poredi plan i stvarno, ni po proizvodu ni po nalogu;
- ne zatvara radni nalog;
- ne preračunava stare predajnice;
- ne čuva istoriju normativa;
- ne računa količinu iz dimenzija u `ARTIKAL_NORMATIV_DETALJI`.

Da li klijent radi nešto od ovoga, iz baze se ne vidi.

## Primer za ponovni obračun

Proizvod G: 2 × A i 3 × B, jedna operacija od 40. Ulazi: A 100 kom po 100, B 100 kom po 50, porez 20 %. Predajnica 10 kom, vrsta 59, parametar 264 = 1.

| Rezultat | Vrednost |
|---|---:|
| cena bez poreza | 2 × 100 + 3 × 50 = 350 |
| cena sa porezom | 420 |
| rad u ceni | 0 |
| vrednost predajnice | 3.500 |
| zaliha posle izdavanja A 20 i B 30 | 8.000 + 3.500 + 3.500 = 15.000, isto kao pre |

Ostali primeri su u karticama. Povraćaj predajnice (−10) daje cenu 350 i vrednost −3.500 [izvršeno]. Negativna zaliha je u BR-INV-003.

## Kako je provereno

- Izvršeno je na privatnoj kopiji prazne Firebird 3.0.11 baze sa celom šemom i pravim trigerima. Skripta sa izmišljenim podacima ima 102 provere; sve se slažu sa karticama. Skripta i baza nisu u repozitorijumu.
- Za jednu proveru (S-PRD-03) isključen je triger `RM_DNEVNIK_FIN_AIU0_CENA_TARIFA`, da se potvrdi uzrok.
- U kopiji su uklonjeni strani ključevi `OBJEKAT` 3–5 i `ARTIKAL` 1–3 i 5–9 (šifarnici bez uticaja na obračun).
- Ulazi i izdavanja materijala upisani su sa `ISKLJUCI_SVE_TRIGERE` = 1 i zadatim cenama, da bi obračun bio nezavisan od cene ulaza. Predajnica ide kroz sve trigere.
- Zbirna tabela je popunjena ručno za BR-PRD-005 do 007.
- Nezavisna provera, dva agenta koji nisu pisali kartice. Pregledač je ponovo pročitao tela i pokrenuo svoje primere. Validator je napravio svoj model iz kartica i poredio ga sa bazom: cena po normativu, 400 slučajnih proizvoda i 1.600 cena, bez razlike; ukupno na redu normativa, 600 redova u pet tabela, nijedna razlika veća od 0,0006.
- Provera je našla propuste u BR-PRD-003, 005, 006, 007, 009 i 010. Kartice su ispravljene, a dodate su S-PRD-19 do 23.
- Drugi krug, posle ispravki: 95 provera reda normativa u svih pet tabela, bez razlike, i tabela iz BR-PRD-011 u oba skupa. Našao je propuste u BR-PRD-006, 007, 009 i 010; ispravljeni su po izvršenim primerima iz tog kruga.

## Ograničenja

- Klijent i podaci nisu dostupni: ne zna se da li firma koristi normative, naloge ni predajnicu.
- Preračun planske cene po kursu (404) je pročitan, nije izvršen.
- Validator nije proverio poglede, izbor planske cene kada važi više akcija, radne naloge (BR-PRD-012) i normative po elementu.
- Greške na redu normativa (S-PRD-08 do 14) izvršene su prvo u tabeli `PROIZVODNJA`; drugi krug je red normativa proverio i u ostale četiri.
- Pogled za konačne radne naloge je pročitan, nije izvršen.
- Svaka kartica traži merenje na kopiji pre oznake `VERIFIED`.

## Kartice

| Kartica | Naslov |
|---|---|
| [BR-PRD-001](BR-PRD-001.md) | Cena gotovog proizvoda po normativu |
| [BR-PRD-002](BR-PRD-002.md) | Koji redovi normativa ulaze u cenu |
| [BR-PRD-003](BR-PRD-003.md) | Pet tabela normativa i tabela po elementu |
| [BR-PRD-004](BR-PRD-004.md) | Normativ u više nivoa i ciklusi |
| [BR-PRD-005](BR-PRD-005.md) | Red normativa: odakle cena materijala i kada se osvežava |
| [BR-PRD-006](BR-PRD-006.md) | Red normativa: energija, rad, ostali trošak, marža i ukupno |
| [BR-PRD-007](BR-PRD-007.md) | Red normativa: rad ili trošak zaustavlja preračun |
| [BR-PRD-008](BR-PRD-008.md) | Operacije rada na artiklu |
| [BR-PRD-009](BR-PRD-009.md) | Predajnica: nabavna cena proizvoda |
| [BR-PRD-010](BR-PRD-010.md) | Predajnica: šta se menja naknadno |
| [BR-PRD-011](BR-PRD-011.md) | Utrošak materijala uz predajnicu |
| [BR-PRD-012](BR-PRD-012.md) | Radni nalog i radna lista |
