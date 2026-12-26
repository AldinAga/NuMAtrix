# BR-PRC-004: Važenje akcije u vremenu i izbor između više akcija

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-004 |
| Proces / tip dokumenta | Izlaz, akcije cene i praga |
| Parametri | nema |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. U novom sistemu vreme dokumenta i jednoznačan redosled. Odlučuje vlasnik. |

## Pravilo

Akcija važi ako je:

`POCETAK_AKCIJE + OD_VREMENA ≤ datum dokumenta + trenutno vreme servera ≤ KRAJ_AKCIJE + DO_VREMENA`

Za akciju cene dodatno važi: `OD_KOLICINE`, `DO_KOLICINE`, `OD_IZNOSA` i `DO_IZNOSA` su nula.
Akcija mora pripadati objektu iz zaglavlja. Više važećih akcija čita se po `AKCIJA.DATUM` opadajuće. Drugog kriterijuma nema.

Vreme nije vreme dokumenta, nego trenutak obrade. Naknadno unet dokument zato dobija akciju prema satu unosa.

## Zaokruživanje

Nema.

## Dokazi

- `P_NADJI_CENU_IZLAZ_PP`, linije 232–266: filter i redosled; promenljiva vremena ima početnu vrednost NOW.
- Kolone `PROKNJIZEN` i `ZAKLJUCAN` akcije nisu u filteru.

## Primer

Datum dokumenta 15.06.2025, rabat 5 %.

| Akcija | Rabat |
|---|---|
| Kraj 15.06.2025, `DO_VREMENA` 23:59:59 | 5,00 |
| Kraj 15.06.2025, `DO_VREMENA` 00:00:01, unos kasnije tog dana | 0,00 |

## Test koji potvrđuje pravilo na kopiji

Napraviti akciju koja važi od 08 do 12 časova. Isti dokument uneti u 11 i u 13 časova.

## Napomene i sumnje

Skriveni ulazi su vreme servera i redosled fizičkog čitanja kada dve akcije imaju isti datum.
