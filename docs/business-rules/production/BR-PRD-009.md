# BR-PRD-009: Predajnica: nabavna cena proizvoda

- **Proces / tip dokumenta:** ulaz gotovih proizvoda, vrste dokumenta 58 i 59
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
„Predajnica“ je naziv iz komentara trigera za vrste 58 i 59.

1. Kada se na stavku upiše artikal, ili se `ARTIKAL_POD_ID` promeni na vrednost veću od 0, cena se određuje ovim redom; kasnije pravilo prepisuje ranije [izvršeno]:

   | Red | Izvor | Uslov |
   |---:|---|---|
   | 1 | poslednja ulazna cena proizvoda ([BR-INV-004](../stock-valuation/BR-INV-004.md)) | uvek |
   | 2 | planska cena iz akcije ulazne marže | 119 = 1, tip 5, cena veća od 0 |
   | 3 | **normativ** (BR-PRD-001), po nabavnom proseku, na datum dokumenta | 264 = 1 |
   | 4 | preračun po kursu, tačka 8 | 404 = 1; i kada je 264 = 0 [izvršeno] |

2. Cena iz normativa ide u nabavnu i fakturnu cenu. Ako stavka već ima količinu, odmah se računaju i vrednosti [izvršeno]. Pri unosu stavke sa artiklom cena bez poreza je jednaka normativu. Kada se artikal upiše na **postojećoj** stavci, sa količinom ili bez nje, ili se ponovo izabere preko artikla sa **istom ulaznom tarifom**, drugi triger zatim ponovo računa samo nabavnu cenu bez poreza: cena normativa sa porezom / (1 + stopa proizvoda) ([BR-PRC-068](../line-calculation/BR-PRC-068.md), tačka 7). Ako materijal i proizvod nemaju istu stopu, ona je drugačija, a fakturna cena ostaje po normativu. Ako je prethodni artikal imao drugu tarifu, ovog računa nema i ostaje cena normativa. Sledeća promena količine vraća nabavnu cenu na fakturnu (317,3077 → 375) [izvršeno, oba skupa].
3. Rezultat normativa se upisuje **i kada je 0**. Proizvod bez normativa ili bez ulaza materijala gubi i plansku cenu i ulazi po ceni 0 [izvršeno].
4. Početni dokument koristi početne stavke, konačni konačne. Uz 253 = 1 konačna predajnica ima cenu **0** (BR-PRD-001) [izvršeno].
5. Druge vrste tipa 5 ne koriste normativ [izvršeno]. Planska cena važi i za vrstu 198 u početnom, odnosno 199 u konačnom [pročitano].
6. Dokument sa stavkama u `RM_DNEVNIK_FIN` ili `DNEVNIK_FIN`: normativ se upiše, a zatim ga triger posle upisa prepiše poslednjom ulaznom cenom. Cena normativa se **gubi**, a isto i planska [izvršeno, oba skupa]. Bez tog trigera početna cena je 350 [izvršeno]. Ni vrednost ne odgovara ceni: nabavna vrednost bez poreza je prosečna nabavna cena × količina, a vrednost sa porezom je upisana cena **bez** poreza × količina. Primer: cena 110 / 132, prosek 90, količina 10 daje vrednosti 900 i 1.100 [izvršeno, oba skupa]. Podrazumevana je poslednja fakturna cena; 160 = 1 poslednja nabavna; 161 = 1 prosečna fakturna; oba = 1 prosečna nabavna [izvršeno, oba skupa]. Ove tabele nemaju grane za 325, za vrste 198 i 199 ni za 404 [pročitano].
7. Stavka sa `STORNO` = 1 ne dobija cenu. Negativna količina dobija istu cenu i negativnu vrednost [izvršeno].
8. **Kurs (404 = 1).** Važi i kada je 264 = 0; tada se preračunava poslednja ulazna ili planska cena [izvršeno; planska 190 → 228 uz kurseve 90 i 108 i 79 = 1, oba skupa].
   - Cena bez poreza se množi odnosom kurseva: uz 79 = 1 kurs dokumenta / kurs poslednjeg ulaza, inače obrnuto (tada se oba kursa prvo pretvaraju u recipročnu vrednost sa 8 decimala, bez zaokruživanja, pa cena može malo da odstupi: 240 × 90 / 108 daje 199,9998) [izvršeno, oba skupa].
   - Kurs poslednjeg ulaza uvek dolazi iz početnih dokumenata [izvršeno]. Traži se poslednji datum na kome postoji dokument tipa 1 ili 10. **Ako proizvod ima samo predajnice (tip 5), kurs se ne nalazi i preračuna nema** [izvršeno]. Preračuna nema ni kada je kurs dokumenta 0 [izvršeno].
   - Menjaju se samo nabavna i fakturna cena bez poreza. Cena sa porezom i vrednosti ostaju stare do sledeće izmene količine [izvršeno].
   - Kada se artikal upiše naknadno na postojeću stavku, ili ponovo izabere preko artikla iste tarife, **nabavna cena gubi preračun, a fakturna ga zadržava** [izvršeno, oba skupa].
   - Sledeća promena količine prenosi preračunatu fakturnu cenu u nabavnu, cenu sa porezom i vrednosti [izvršeno, oba skupa].

## Zaokruživanje
Cene i vrednosti na 4 decimale: vrednost = cena × količina.

## Parametri
119 (planska cena), 253, 264, 325 (planska kao nabavna, samo za tip 5 i 36), 404 i 79 (kurs), 160 i 161 (izvor cene u `*_DNEVNIK_FIN`). Vrednosti firme nisu poznate.

## Primer
Ulaz 10 kom proizvoda G iz BR-PRD-001, planska cena 300.

| 119 | 264 | Normativ | Nabavna cena | Vrednost |
|---:|---:|---|---:|---:|
| 0 | 0 | da | 0 | 0 |
| 0 | 1 | da | 350 (sa porezom 420) | 3.500 |
| 1 | 0 | da | 300 | 0 pri upisu; 3.000 kada se posle artikla unese količina |
| 1 | 1 | da | **350** | 3.500 |
| 1 | 1 | nema | **0** | 0 |

Različite stope: materijal 10 %, proizvod 30 %, normativ 375 bez i 412,50 sa porezom, količina 10.

| Način | Cena bez poreza | Vrednost |
|---|---:|---:|
| nova stavka sa artiklom | 375 | 3.750 |
| artikal upisan naknadno na postojeću stavku, ili ponovo izabran preko artikla iste tarife | **317,3077** | **3.173,077** |

Kurs: normativ 160 bez i 192 sa porezom, iste stope, kurs ulaza 100, kurs dokumenta 120, 404 = 1. Količina 10, zatim 11; oba skupa. Cene i vrednosti su bez poreza gde ne piše drugačije.

| 79 | Unos | Nabavna / fakturna | Sa porezom | Vrednost | Posle količine 11: nabavna / sa porezom / vrednost |
|---:|---|---|---:|---:|---|
| 1 | nova stavka | 192 / 192 | 192 | 1.600 | 192 / 230,40 / 2.112 |
| 1 | artikal upisan naknadno | **160** / 192 | 192 | 1.600 | 192 / 230,40 / 2.112 |
| 0 | nova stavka | 133,3333 / 133,3333 | 192 | 1.600 | 133,3333 / 160 / 1.466,6663 |
| 0 | artikal upisan naknadno | **160** / 133,3333 | 192 | 1.600 | 133,3333 / 160 / 1.466,6663 |

Kurs uz 264 = 0: poslednja ulazna cena 301, kurs ulaza 100, kurs dokumenta 80 daje 376,25 (79 = 0) ili 240,8 (79 = 1). Proizvod koji ima samo ulaze tipa 5 zadržava cenu 283; posle ulaza tipa 1 dobija 226,4 ili 353,75, zavisno od parametra 79.

## Dokazi
`RM_DNEVNIK_BIU0_CENA_TARIFA` 112–114 (kada), 580–611 (planska), 612–638 (normativ), 639–693 (kurs). `DNEVNIK_BIU0_CENA_TARIFA` 567–625, 626–676 (kurs). Kurs poslednjeg ulaza: `P_KURS_POSLEDNJE_NAB_CENE` 31–43. Ponovni račun cene bez poreza: `RM_DNEVNIK_BIU0_KALKULACIJA_DVA` 148–151 i 822–840, `DNEVNIK_BIU0_KALKULACIJA_DVA` 140–143, 171 i od 831 (promena tarife se otkriva poslednja: 165 u početnom, 171 u konačnom); bez tog trigera cena je 375. `RM_DNEVNIK_FIN_BIU0_CENA_TARIFA` 461–501 i prepisivanje u `RM_DNEVNIK_FIN_AIU0_CENA_TARIFA` 149–190. `DNEVNIK_FIN_BIU1_CENA_TARIFA` 448–489 i `DNEVNIK_FIN_AIU0_CENA_TARIFA` 143–184.

## Test na kopiji
Očitati parametre 79, 119, 160, 161, 253, 264 i 404. Naći predajnice sa nabavnom cenom 0 i vrstu tabele stavki za vrste 58 i 59.
