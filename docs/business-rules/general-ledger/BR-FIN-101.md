# BR-FIN-101: Početni nalog pravi konačni (parametar 145)

- **Proces / tip dokumenta:** unos i svaka izmena `RM_FIN_NALOG`
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Kada je parametar 145 = 1, posle **svakog** unosa ili izmene početnog naloga (`izvršeno`):

1. Traži se konačni nalog sa istom grupom i istim brojem. Objekat se ne poredi.
2. Ako postoji, menja mu se **samo datum**. Ako ih ima više, menja se svima.
3. Ako ne postoji, unosi se nov konačni nalog sa grupom, brojem, datumom, napomenom i korisnikom.

| Šta se ne prenosi | Dokaz |
|---|---|
| Stavke naloga | `izvršeno` |
| Objekat, način plaćanja, valuta, banka: u konačnom ostaju 0 | `izvršeno` |
| Kasnija izmena napomene; `PROKNJIZEN` i `ZAKLJUCAN` | `izvršeno` |
| Brisanje početnog naloga | `izvršeno` |
| Promena broja: stari konačni ostaje, nastaje još jedan | `izvršeno` |
| Povratni smer, iz konačnog u početni | `pročitano`: takvog trigera nema |

- Datum se menja i na zaključanom konačnom nalogu. (`izvršeno`)
- Oznaka grupe `DETALJI_SE_NE_KNJIZE_U_KONACNIM` ne sprečava nastanak konačnog zaglavlja. (`izvršeno`) Naziv govori samo o detaljima, pa to može biti namerno.
- Početni nalog sa `BROJ` NULL pravi nov konačni nalog pri svakom čuvanju, jer se NULL ne poredi kao jednak. (`izvršeno`)
- Kako stavke dolaze u konačna knjiženja `nije u bazi`.

## Zaokruživanje
Nema iznosa.

## Parametri
145. Sve osim 1, i izostavljen red parametra, znači isključeno.

## Primer
145 = 1 (`izvršeno`):

| Radnja nad početnim | Konačni nalozi posle |
|---|---|
| unos: grupa 1, broj 10, 1.3.2026., objekat 7 | 10 / 1.3.2026., objekat 0 |
| datum 5.3.2026., nova napomena | 10 / 5.3.2026., stara napomena |
| broj 10 menja se u 11 | 10 i 11 |
| novi početni, broj 11, objekat 8, 6.6.2026. | 10 i 11; nalog 11 sada ima datum 6.6.2026. |
| brisanje oba početna | 10 i 11 |

## Dokazi
`RM_FIN_NALOG_AIU0` 7–33.

## Test na kopiji
Pročitati 145. Uporediti skupove po grupi i broju: konačni bez početnog, početni bez konačnog, različiti datumi. Zatim isto za broj stavki i zbirove.
