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
   | 4 | preračun po kursu, tačka 8 | 404 = 1; i kada je 264 = 0 [ovo drugo pročitano] |

2. Cena iz normativa ide u nabavnu i fakturnu cenu. Ako stavka već ima količinu, odmah se računaju i vrednosti [izvršeno]. Pri unosu stavke sa artiklom cena bez poreza je jednaka normativu. Kada se artikal upiše ili promeni na **postojećoj** stavci, drugi triger je zatim izračuna ponovo: cena normativa sa porezom / (1 + stopa proizvoda). Ako materijal i proizvod nemaju istu stopu, cena je drugačija ([BR-PRC-068](../line-calculation/BR-PRC-068.md), tačka 7) [izvršeno, oba skupa].
3. Rezultat normativa se upisuje **i kada je 0**. Proizvod bez normativa ili bez ulaza materijala gubi i plansku cenu i ulazi po ceni 0 [izvršeno].
4. Početni dokument koristi početne stavke, konačni konačne. Uz 253 = 1 konačna predajnica ima cenu **0** (BR-PRD-001) [izvršeno].
5. Druge vrste tipa 5 ne koriste normativ [izvršeno]. Planska cena važi i za vrstu 198 u početnom, odnosno 199 u konačnom [pročitano].
6. Dokument sa stavkama u `RM_DNEVNIK_FIN` ili `DNEVNIK_FIN`: normativ se upiše, a zatim ga triger posle upisa prepiše poslednjom ulaznom cenom. Cena normativa se **gubi**, a isto i planska [normativ izvršeno; planska pročitano]. Bez tog trigera početna cena je 350 [izvršeno]. Podrazumevana je poslednja fakturna cena; 160 = 1 uzima poslednju nabavnu, a 161 = 1 prosek [pročitano]. Ove tabele nemaju grane za 325, za vrste 198 i 199 ni za 404 [pročitano].
7. Stavka sa `STORNO` = 1 ne dobija cenu. Negativna količina dobija istu cenu i negativnu vrednost [izvršeno].
8. **Kurs (404 = 1).** Cena bez poreza se množi odnosom kurseva: uz 79 = 1 kurs dokumenta / kurs poslednjeg ulaza, inače obrnuto [izvršeno, oba skupa]. Kurs poslednjeg ulaza uvek dolazi iz početnih dokumenata [pročitano]. Ako je neki kurs 0, nema preračuna [pročitano]. Menjaju se **samo** nabavna i fakturna cena bez poreza. Cena sa porezom i vrednosti ostaju stare do sledeće izmene količine [izvršeno].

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
| artikal upisan naknadno ili ponovo izabran | **317,3077** | **3.173,077** |

Kurs: normativ 160 bez i 192 sa porezom, količina 10, kurs ulaza 100, kurs dokumenta 120, 404 = 1.

| 79 | Cena bez poreza | Cena sa porezom | Vrednost bez poreza |
|---:|---:|---:|---:|
| 0 | 133,3333 | **192** | **1.600** |
| 1 | 192 | **192** | **1.600** |

## Dokazi
`RM_DNEVNIK_BIU0_CENA_TARIFA` 112–114 (kada), 580–611 (planska), 612–638 (normativ), 639–693 (kurs). `DNEVNIK_BIU0_CENA_TARIFA` 567–625, 626–676 (kurs). Ponovni račun cene bez poreza: `RM_DNEVNIK_BIU0_KALKULACIJA_DVA` 148–151 i 822–840, `DNEVNIK_BIU0_KALKULACIJA_DVA` 140–143 i od 831; bez tog trigera cena je 375. `RM_DNEVNIK_FIN_BIU0_CENA_TARIFA` 461–501 i prepisivanje u `RM_DNEVNIK_FIN_AIU0_CENA_TARIFA` 149–190. `DNEVNIK_FIN_BIU1_CENA_TARIFA` 448–489 i `DNEVNIK_FIN_AIU0_CENA_TARIFA` 143–184.

## Test na kopiji
Očitati parametre 79, 119, 160, 161, 253, 264 i 404. Naći predajnice sa nabavnom cenom 0 i vrstu tabele stavki za vrste 58 i 59.
