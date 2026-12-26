# BR-PRC-014: Nabavna i fakturna cena uz izlaznu cenu

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-014 |
| Proces / tip dokumenta | Izlaz |
| Parametri | kolone `OBJEKAT.IZLAZNA_NABC_JE_POSLEDNJA_NABC` i `IZLAZNA_FAKC_JE_POSLEDNJA_FAKC` |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Odlučuje vlasnik; utiče na nabavnu vrednost izlaza. |

## Pravilo

Za nabavnu (NAB) i fakturnu (FAK) cenu iz stanja bira se prosečna ili poslednja:

1. Ako je oznaka objekta 1, uzima se poslednja.
2. Inače, ako je poslednja > 0 i `|prosek − poslednja| / poslednja × 100 > 75`, uzima se poslednja.
3. Inače, ako je prosek < 0 ili > 999.999.999, uzima se poslednja, a ako ni nje nema, 0.
4. Inače prosek.

Stvarno ponašanje oznaka objekta je drugačije: obe kolone se čitaju u **istu promenljivu**. `IZLAZNA_FAKC_JE_POSLEDNJA_FAKC` zato određuje nabavnu cenu, `IZLAZNA_NABC_JE_POSLEDNJA_NABC` nema efekta, a oznaka za fakturnu ostaje 0.

## Zaokruživanje

Procenat se računa sa 8 decimala i odseca. Granica od 75 je stroga.

## Dokazi

`P_IZRAC_CENU_ZA_IZLAZ`, linije 1061–1123; čitanje obe kolone u jednu promenljivu 1064–1065; provera pogrešne poslednje cene 1116.

## Primer

Nabavna: prosek 50, poslednja 60. Fakturna: prosek 55, poslednja 65.

| Oznaka NAB | Oznaka FAK | Nabavna | Fakturna |
|---|---|---|---|
| 0 | 0 | 50 | 55 |
| 1 | 0 | **50** | 55 |
| 0 | 1 | **60** | **55** |
| 1 | 1 | 60 | **55** |

| Prosek | Poslednja | Uzeto |
|---|---|---|
| 174,99 | 100 | 174,99 |
| 175,01 | 100 | 100 |
| 25,00 | 100 | 25 |
| 24,99 | 100 | 100 |

## Test koji potvrđuje pravilo na kopiji

Popisati obe oznake po objektima. Za objekat sa samo jednom oznakom uneti izlaz i uporediti `NAB_CENA_BEZ_P` i `FAK_CENA_BEZ_P`.

## Napomene i sumnje

Sumnja D-12. Vrednovanje zaliha opisuju kartice BR-INV.
