# BR-PAY-013: Pogodnosti i ostatak godišnjeg odmora

- **Proces / tip dokumenta:** `RADNIK_POGODNOST`, `RM_RADNIK_GODISNJI_ODMOR`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
**Pogodnosti** (konačni skup)
1. Iznos iz šifarnika pogodnosti prepisuje uneti iznos ako je različit od 0. Šifarnik sa 0 ostavlja uneti. `izvršeno`
2. Promena šifarnika menja stari red pri prvoj sledećoj izmeni reda, i kada je već obrađen. `izvršeno`
3. Početna tabela nema ovo pravilo. `pročitano`

**Godišnji odmor** (početni skup)

4. Ostalo = dani ovog reda − iskorišćeno + (dani − iskorišćeno) svih **drugih** redova istog radnika. `izvršeno`
5. Zbir ne gleda godinu, period važenja ni zastarevanje. `pročitano`
6. Menja se samo red koji se čuva; ostali redovi zadržavaju stari ostatak. `izvršeno`
7. Prazan broj iskorišćenih dana daje prazan ostatak. `izvršeno`
8. `ODLUKA_O_GOD_ODMORU` i `ODLUKA_O_DANIMA_G_ODMORA` ovaj triger ne čita. `pročitano`

## Zaokruživanje
Iznos pogodnosti prolazi kroz jednostruku preciznost: 16.777.217,33 postaje 16.777.218. Iznosi sa parama se često menjaju na četvrtoj decimali: 2.345,67 postaje 2.345,6699 (225 od 300 probnih iznosa). `izvršeno`

## Parametri
`ZARADA_POGODNOST.IZNOS`.

## Primer
- Šifarnik 1.000, unos 700: upisano 1.000. Šifarnik postaje 1.500, zatim se u obrađenom redu promeni napomena: 1.500.
- Odmor: red 1 ima 20 dana i 5 iskorišćenih, ostalo 15. Red 2 ima 20 i 0, ostalo 35. U redu 1 iskorišćeno postaje 10: red 1 pokazuje **30**, red 2 i dalje **35**. Posle čuvanja reda 2 oba pokazuju 30.

## Dokazi
`RADNIK_POGODNOST_BIU0` 6–12; `RM_RADNIK_GODISNJI_ODMOR_BU0` 7–19. Primeri P1–P5, N1–N5.

## Test na kopiji
Uporediti ostatak u svakom redu sa ponovnim zbirom; uporediti iznos pogodnosti sa šifarnikom.
