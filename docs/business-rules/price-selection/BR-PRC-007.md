# BR-PRC-007: Akcija „svi artikli“ kao najniži prioritet

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-007 |
| Proces / tip dokumenta | Izlaz |
| Parametri | 520 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

Kada je parametar 520 = 1, a kod **poslovnog partnera** na eksternom dokumentu nađena oznaka sadrži `SVI_`, rezultat se odlaže i traži se akcija grupe partnera (vrste 1–6).

- Ako grupa ima rabat ili neto cenu, važi ona. Odloženi rezultat se odbacuje u celini.
- Ako nema, odloženi rezultat se vraća.
- Vraćeni rezultat se smatra nađenim samo ako ima rabat 1 ili bruto cenu. Ako su oba 0, traženje se nastavlja: grupa partnera „svi artikli“, pa firma. Neto cena ostaje, a rabat se dodaje iz sledeće akcije (BR-PRC-005).

Akcija „svi artikli“ nađena kod grupe partnera, firme ili internog objekta se ne odlaže i ne zaokružuje. Kod ima istu proveru i za partnera na internom dokumentu (170 = 1, 544 = 1), ali se tamo traži samo vrsta 1, pa se ona ne ispunjava.

## Zaokruživanje

Odložene cene čuvaju se kao NUMERIC(15,2). Vraćena neto cena je zato zaokružena na 2 decimale. Bruto se tada računa iz zaokružene neto cene.

## Dokazi

- `P_NADJI_CENU_IZLAZ`, linije 71–72: tip privremenih cena.
- Linije 185–234 i 652–790: odlaganje i traženje; 795–813: vraćanje; linija 804: provera „nađeno“ dobija bruto umesto neto cene.

## Primer

| Akcije | 520 | Neto | Bruto | Rabat |
|---|---|---|---|---|
| PP svi artikli, neto 83,3250 | 0 | 83,3250 | 99,9900 | 0 |
| Ista | 1 | 83,3300 | 99,9960 | 0 |
| PP svi, neto 83,3250 i rabat 4 %; PPG po kategoriji 6 % | 1 | 200,0000 (stanje) | 240,0000 | 6,00 |
| Firma svi artikli, neto 47,1234 | 0 ili 1 | 47,1234 | 56,5481 | 0 |
| PP svi, neto 47,12 bez bruto; firma po kategoriji 8 % | 0 | 47,1200 | 56,5440 | 0 |
| Isto | 1 | 47,1200 | 56,5440 | 8,00 |
| PP svi, neto 47,12 i bruto 56,55; firma po kategoriji 8 % | 1 | 47,1200 | 56,5500 | 0 |

## Test koji potvrđuje pravilo na kopiji

Pročitati parametar 520. Ako je 1, ponoviti drugi i treći red.

## Napomene i sumnje

Zaokruživanje je sumnja D-11. Dodavanje rabata firme na odloženu cenu je sumnja D-31.
