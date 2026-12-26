# BR-PRC-009: Poseban cenovnik po načinu plaćanja

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-009 |
| Proces / tip dokumenta | Izlaz |
| Parametri | 171, 172 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

Ako je parametar 171 = 1 ili 172 = 1, koristi se samo cenovnik čiji je `NACIN_PLACANJA_ID` jednak načinu plaćanja iz zaglavlja. Oba parametra u ovoj proceduri imaju isti efekat.
Ako nijedan nije 1, način plaćanja se uopšte ne proverava. Cenovnik vezan za drugo plaćanje tada važi kao i svaki drugi.

## Zaokruživanje

Nema.

## Dokazi

`P_IZRAC_CENU_ZA_IZLAZ`, linije 197–219 i 220–503 (konačni), 688–994 (početni).

## Primer

Plaćanje u zaglavlju je 3, stanje je 200.

| Cenovnik | 171 | Neto |
|---|---|---|
| Plaćanje 3, cena 100 | 1 | 100,0000 |
| Plaćanje 0, cena 100 | 1 | 200,0000 |
| Plaćanje 2, cena 100 | 0 | 100,0000 |

## Test koji potvrđuje pravilo na kopiji

Pročitati 171 i 172. Uneti isti artikal za dva načina plaćanja.

## Napomene i sumnje

Nazivi promenljivih razlikuju „svaki način“ (171) i „gotovinsko“ (172), ali kod ne proverava da li je plaćanje gotovinsko.
