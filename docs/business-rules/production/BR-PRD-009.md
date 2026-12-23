# BR-PRD-009: Predajnica: nabavna cena proizvoda

- **Proces / tip dokumenta:** ulaz gotovih proizvoda, vrste dokumenta 58 i 59
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
„Predajnica“ je naziv iz komentara trigera za vrste 58 i 59.

1. Kada se na stavku upiše artikal, cena se određuje ovim redom; kasnije pravilo prepisuje ranije [izvršeno]:

   | Red | Izvor | Uslov |
   |---:|---|---|
   | 1 | poslednja ulazna cena proizvoda ([BR-INV-004](../stock-valuation/BR-INV-004.md)) | uvek |
   | 2 | planska cena iz akcije ulazne marže | 119 = 1, tip 5, cena veća od 0 |
   | 3 | **normativ** (BR-PRD-001), po nabavnom proseku, na datum dokumenta | 264 = 1 |
   | 4 | preračun po kursu | 404 = 1 [pročitano] |

2. Cena iz normativa ide u nabavnu i fakturnu cenu. Ako stavka već ima količinu, odmah se računaju i vrednosti [izvršeno].
3. Rezultat normativa se upisuje **i kada je 0**. Proizvod bez normativa ili bez ulaza materijala gubi i plansku cenu i ulazi po ceni 0 [izvršeno].
4. Početni dokument koristi početne stavke, konačni konačne. Uz 253 = 1 konačna predajnica ima cenu **0** (BR-PRD-001) [izvršeno].
5. Druge vrste tipa 5 ne koriste normativ [izvršeno]. Planska cena važi i za vrstu 198 u početnom, odnosno 199 u konačnom [pročitano].
6. Dokument sa stavkama u `RM_DNEVNIK_FIN` ili `DNEVNIK_FIN`: normativ se upiše, a zatim ga triger posle upisa prepiše poslednjom ulaznom cenom. Cena normativa se **gubi** [izvršeno; kada se taj triger isključi, početna cena je 350].
7. Stavka sa `STORNO` = 1 ne dobija cenu. Negativna količina dobija istu cenu i negativnu vrednost [izvršeno].

## Zaokruživanje
Cene i vrednosti na 4 decimale: vrednost = cena × količina.

## Parametri
119 (planska cena), 253, 264, 325 (planska kao nabavna, samo za tip 5 i 36), 404 i 79 (kurs). Vrednosti firme nisu poznate.

## Primer
Ulaz 10 kom proizvoda G iz BR-PRD-001, planska cena 300.

| 119 | 264 | Normativ | Nabavna cena | Vrednost |
|---:|---:|---|---:|---:|
| 0 | 0 | da | 0 | 0 |
| 0 | 1 | da | 350 (sa porezom 420) | 3.500 |
| 1 | 0 | da | 300 | 0 pri upisu; 3.000 kada se posle artikla unese količina |
| 1 | 1 | da | **350** | 3.500 |
| 1 | 1 | nema | **0** | 0 |

## Dokazi
`RM_DNEVNIK_BIU0_CENA_TARIFA` 112–114 (kada), 580–611 (planska), 612–638 (normativ), 639–693 (kurs). `DNEVNIK_BIU0_CENA_TARIFA` 567–625. `RM_DNEVNIK_FIN_BIU0_CENA_TARIFA` 461–501 i prepisivanje u `RM_DNEVNIK_FIN_AIU0_CENA_TARIFA` 149–190. `DNEVNIK_FIN_BIU1_CENA_TARIFA` 448–489 i `DNEVNIK_FIN_AIU0_CENA_TARIFA` 143–184.

## Test na kopiji
Očitati parametre 119, 253, 264 i 404. Naći predajnice sa nabavnom cenom 0 i vrstu tabele stavki za vrste 58 i 59.
