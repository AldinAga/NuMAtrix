# BR-FIN-201: Dospeće potraživanja i obaveze

- **Proces / objekti:** zaglavlje dokumenta, `DATUM_PLACANJA`, `ROK_PLACANJA`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
Odakle dolazi rok u danima opisuje [BR-PRC-019](../price-selection/BR-PRC-019.md), a razlike dva skupa [rm-twins, R-06](../../database/rm-twins.md). Ovde je samo ono što važi za potraživanje.

1. Pri promeni partnera, ako rok nije stigao iz akcije (parametar 123), zaglavlje uzima rok kupca ili dobavljača sa partnera, a zatim sa objekta partnera ako je veći od 0, pa rok objekta ima prednost. [izvršeno; veza sa 123 pročitana]
2. Konačni izlazni dokument računa dospeće od **datuma dokumenta partnera** kada rok daje partner, a od **datuma dokumenta** kada ga daje objekat partnera ili kada se menja samo rok. Početni uvek od datuma dokumenta. [izvršeno]
3. Konačni ponovo računa rok kada se promeni dospeće i obrnuto. Početni pri samostalnoj promeni roka ili dospeća ne menja drugo polje. [izvršeno]
4. Promena datuma konačnog dokumenta postavlja rok na 0 i dospeće na novi datum. [izvršeno]
5. Dospeće u redu naloga (`FIN_NALOG_DNEVNIK.DATUM_PLACANJA`) baza ne prepisuje sa dokumenta i ne menja kada se dokument promeni. [pročitano]

## Zaokruživanje
Celi dani, kalendarski. Baza ne pomera dospeće sa neradnog dana.

## Parametri
123 (uslovi akcije na nivou zaglavlja).

## Primer
Izlazni dokument 10. 5. 2026, datum dokumenta partnera 1. 5, rok kupca 30:

| Korak | Konačni: rok / dospeće | Početni: rok / dospeće |
|---|---|---|
| unos | 21 / 31. 5. | 30 / 9. 6. |
| rok na 15 | 15 / 25. 5. | 15 / **9. 6.** |
| dospeće na 1. 7. | 52 / 1. 7. | **15** / 1. 7. |
| datum dokumenta na 20. 5. | **0 / 20. 5.** | 15 / 1. 7. |

Rok objekta partnera 60, uz rok partnera 30: oba skupa daju 60 / 9. 7.

Kašnjenje istog računa na dan 15. 6. zato je 26 dana u konačnom i 0 dana u početnom posle poslednjeg koraka.

## Dokazi
`ZAGLAVLJE_AIU0` 289–306, 374–408 (404: datum dokumenta partnera), 441–473 (471: datum dokumenta); `RM_ZAGLAVLJE_AIU0` 384–470, 548–607. U početnom delu 384–470 tip dokumenta nije učitan osim uz 123 = 1, pa uslovi po tipu ne važe.

## Test na kopiji
Prebrojati konačne dokumente gde `DATUM_PLACANJA` nije `DATUM_DOKUMENTA` + `ROK_PLACANJA`, i redove naloga čije se dospeće razlikuje od dospeća dokumenta.
