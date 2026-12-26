# BR-PRC-010: Cena u stranoj valuti

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-010 |
| Proces / tip dokumenta | Izlaz i ulaz, cena iz cenovnika i iz akcije |
| Parametri | 79 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Jedno pravilo kursa za sve izvore. Odlučuje vlasnik. |

## Pravilo

Ako izvor ima `STRANA_VALUTA` = 1 i kurs u zaglavlju je veći od nule:

- cenovnik: `cena = cena × kurs`; ako parametar 79 nije 1, prvo `kurs = 1 / kurs`;
- akcija: `cena = cena × kurs`, bez parametra 79.

Ako kurs nije veći od nule, broj u stranoj valuti ostaje kao dinarska cena.

## Zaokruživanje

- `1 / DECIMAL(18,8)`: rezultat ima 8 decimala i **odseca** se, ne zaokružuje.
- Proizvod ima 12 decimala; pri dodeli se zaokružuje na 4 decimale, od nule.

## Dokazi

- `P_IZRAC_CENU_ZA_IZLAZ`, linije 124–135 i 616–627: kurs; 504–520 i 995–1011: množenje.
- `P_NADJI_CENU_IZLAZ_PP`, linije 301–317: množenje bez parametra 79.

## Primer

Cena je 100 / 120 u stranoj valuti.

| Izvor | 79 | Kurs u zaglavlju | Neto | Bruto |
|---|---|---|---|---|
| Cenovnik | 1 | 117,2 | 11.720,0000 | 14.064,0000 |
| Akcija | 1 | 117,2 | 11.720,0000 | 14.064,0000 |
| Cenovnik | 0 | 0,0085324 | 11.720,0319 | 14.064,0383 |
| Akcija | 0 | 0,0085324 | **0,8532** | **1,0239** |

## Test koji potvrđuje pravilo na kopiji

Pročitati parametar 79 i prebrojati akcije sa `STRANA_VALUTA` = 1. Ako postoje i 79 nije 1, ponoviti četvrti red.

## Napomene i sumnje

Sumnja D-07.
