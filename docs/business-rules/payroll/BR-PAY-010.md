# BR-PAY-010: Učinak: koja cena operacije važi

- **Proces / tip dokumenta:** `RM_RADNIK_OPERACIJA_DNEVNIK`, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Cena se traži pri unosu i pri promeni radnika ili operacije.

1. Pri unosu: prvo cena za artikal i operaciju (`ARTIKAL_OPERACIJA_RADA`), ako je veća od 0. Zatim cena operacije (`OPERACIJA_RADA_DNEVNIK`). Bez obe je 0. `izvršeno`
2. **Kada se promeni samo radnik, cena artikla se zameni cenom operacije.** `izvršeno`
3. Datum rada se ne poredi sa periodom cene. Uz više redova cene uzima se prvi, i ako je istekao. Komentar u trigeru kaže da se računa na jedan red po operaciji. `izvršeno`
4. Ručno upisana cena pri unosu se prepisuje. Naknadno promenjena ostaje. `izvršeno`
5. Uz parametar 318 = 1: cena = cena rada kategorije / cilj za jedinicu mere, ako su obe različite od 0. `izvršeno`
6. Kategorija je ona iz operacije. Ako se razlikuje od kategorije radnika, a operacija dozvoljava drugu, uzima se kategorija radnika. `izvršeno`
7. Kod naknadne promene operacije, u slučaju iz tačke 6, kategorija postaje 0, pa se ni cena kategorije ne nađe. `izvršeno`
8. Promena jedinice mere: cena operacije / odnos jedinica iz `JEDINICA_MERE_ODNOS`. Ako cena zavisi od kategorije, bira se red cene sa kategorijom iz reda. Vraćanje na osnovnu jedinicu **ne vraća** staru cenu. `izvršeno` bez različite kategorije
9. Upis operacije za artikal pri unosu sam prepisuje cenu iz operacije; posebna cena artikla traži naknadnu izmenu. `izvršeno`

## Zaokruživanje
Cena i zarada na 4 decimale, bez zaokruživanja na 2.

## Parametri
318: cena iz kategorije rada ([hard-coded-ids](../../database/hard-coded-ids.md)). Vrednost u firmi nije poznata.

## Primer
Cena operacije 50, cena za artikal 80, količina 10. Kategorije: K1 8.000, K2 9.600; cilj 100.

| Slučaj | Cena | Zarada |
|---|---:|---:|
| unos sa artiklom | 80 | 800 |
| zatim drugi radnik iste kategorije | **50** | **500** |
| dve cene: 50 za 2029, 60 za 2030; rad u junu 2030 | **50** | 500 |
| 318 = 1, radnik K2, druga kategorija nije dozvoljena | 80 | 800 |
| 318 = 1, radnik K2, dozvoljena | 96 | 960 |
| isti radnik, operacija promenjena na drugu istih osobina | **50**, kategorija 0 | **500** |
| odnos jedinica 8; zatim povratak na osnovnu | 6,25; ostaje 6,25 | 62,5 |

## Dokazi
`RM_RADNIK_OPERACIJA_DNEV_AIU0` 32–35, 54–61, 74–97, 105–124, 147–174, 188–243, 244–269, 282–297, 491–578. Primeri L1, L10–L12, L14–L21, L24–L26.

## Test na kopiji
Naći operacije sa više redova cene i dnevnike čija se cena ne slaže sa cenom važećom na datum rada.
