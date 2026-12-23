# BR-PRC-020: Uslovi na nivou dokumenta

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-020 |
| Proces / tip dokumenta | Izmena objekta ili vrste dokumenta u zaglavlju, ako je 123 = 1. Izlaz: tipovi 2, 4, 6, 11, 24, 26, 28, 37, 48, 56, 58 (početni i 8). Ulaz: 1, 3, 5, 10, 15, 23, 25, 27, 36, 55, 57 |
| Parametri | 122, 123, 159, 170 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Odlučuje vlasnik. |

## Pravilo

Namera koda je da akcija dokumenta (`AK_DOK_*`) da rok, zbirni rabat 2, „relativno“, „PDV se plaća“ i fiksnu maržu. Artikal, količina i iznos su u pozivu 0, pa praktično vredi samo vrsta 5 (ključ 0). Akcija mora imati i isti `VRSTA_DOKUMENTA_ID` kao zaglavlje; bez toga se ne nalazi ništa.

Izlaz, stvarno ponašanje:

- Svaki nivo upisuje direktno u izlazne promenljive. **Poslednji pozvani nivo briše rezultat prethodnih.** Ostaje samo firma, vrsta 5. Interni dokument uz 159 = 1 zadržava INT, vrsta 5.
- Rok i fiksna marža porede se sa nulom, a početna vrednost im je NULL. Nikada se ne popune.
- „PDV se plaća“ se gubi u spajanju.

Ulaz: jedna procedura bez nosioca; nosilac akcije se ne proverava. Rok i marža su takođe NULL. „PDV se plaća“ se vraća.

Okidač zatim te vrednosti, i NULL, upisuje u zaglavlje.

## Zaokruživanje

Rabati i marža su NUMERIC(5,2).

## Dokazi

- `P_NADJI_DOK_IZLAZ`, linije 131–811; `P_NADJI_DOK_IZLAZ_PP`, linije 73–82 (početne vrednosti) i 270–278.
- `P_NADJI_DOK_ULAZ`, linije 233–241.
- `ZAGLAVLJE_AIU0`, linije 248–285; `RM_ZAGLAVLJE_AIU0`, linije 348–385.

## Primer

Akcija dokumenta: rok 60, rabat 2 = 5 %, marža 12 %, PDV se plaća = 1.

| Nosilac | Rabat 2 | Rok | Marža | PDV se plaća |
|---|---|---|---|---|
| Izlaz, PP | **0** | NULL | NULL | NULL |
| Izlaz, firma | 5,00 | **NULL** | **NULL** | **NULL** |
| Ulaz | 5,00 | **NULL** | **NULL** | 1 |

## Test koji potvrđuje pravilo na kopiji

Pročitati 123. Ako je 1, promeniti vrstu dokumenta u probnom zaglavlju i pročitati `ROK_PLACANJA`, `FIKSNA_MARZA` i `PDV_SE_PLACA`.

## Napomene i sumnje

Sumnja D-24.
