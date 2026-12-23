# BR-PRD-008: Operacije rada na artiklu

- **Proces / tip dokumenta:** matični podaci proizvodnje
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Tri nivoa: `OPERACIJA_RADA` (naziv i vreme), `OPERACIJA_RADA_DNEVNIK` (vrednost po kategoriji rada i periodu), `ARTIKAL_OPERACIJA_RADA` (operacija na proizvodu). Jedna operacija ide na artikal samo jednom [izvršeno].
2. Kada se operacija doda na artikal ili zameni, triger uzima **prvi** red iz `OPERACIJA_RADA_DNEVNIK`. Ne gleda period ni kategoriju, a redosled nije zadat [izvršeno].
3. Ako je vrednost tog reda veća od 0, prepisuje se: vrednost, vreme po jedinici mere, kategorija, cilj i jedinica mere. Istovremeno se **brišu korisnikove vrednosti**: količina operacija postaje 1, a period od 01.01.2014. do 31.12.2999 [izvršeno]. Ako reda nema, ostaje ono što je korisnik uneo [izvršeno].
4. Promena kategorije na postojećem redu traži vrednost za tu kategoriju. Ako je nema, stara vrednost ostaje uz novu kategoriju. Količina se tada ne menja [izvršeno].
5. Kasnija promena vrednosti operacije ne stiže do artikala [izvršeno].
6. `VREME_KOLICINA_ZA_OPERACIJU`, `CENA_RADA_SE_RACUNA_ZA_VREME` i `PROCENAT_ZARADE_PO_OPERACIJI` se ne prepisuju; ostaju 0 [izvršeno].
7. Redosled izvršenja: ako je prazan ili 0, najveći za artikal + 1 [izvršeno].
8. Šifra operacije: ako je prazna, ID dopunjen nulama na tri cifre. Mora biti jedinstvena [izvršeno].
9. Baza ne sabira operacije po proizvodu. Vrednost služi za obračun učinka radnika, koji je u TASK-0006-006 (platni spisak) [pročitano].

## Zaokruživanje
Vrednost, vreme i cilj su na 4 decimale. Količina operacija je ceo broj.

## Parametri
Nema u ovim trigerima.

## Primer
Operacija ima 40 za kategoriju 1 (istekla 31.12.2020) i 70 za kategoriju 2 (važeća).

| Korak | Vrednost | Količina |
|---|---:|---:|
| dodavanje na artikal, uneto 99 i količina 4 | **40** | **1** |
| količina promenjena u 4 | 40 | 4 |
| kategorija 2 | 70 | 4 |
| vrednost operacije promenjena u 80 | **70** | 4 |

## Dokazi
`ARTIKAL_OPERACIJA_RADA_BIU0` 14–38 (dodavanje), 39–67 (kategorija), 68–87 (redosled). `OPERACIJA_RADA_BIU0` 5–22. Jedinstvenost: `UNQ1_ARTIKAL_OPERACIJA_RADA`, `UNQ1_OPERACIJA_RADA`.

## Test na kopiji
Prebrojati operacije sa više redova u `OPERACIJA_RADA_DNEVNIK`. Uporediti vrednost na artiklu sa važećom vrednošću operacije.
