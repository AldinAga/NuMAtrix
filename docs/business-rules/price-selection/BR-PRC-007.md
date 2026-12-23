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

Kada je parametar 520 = 1 i nađena oznaka sadrži `SVI_`, rezultat se odlaže i traži se akcija grupe partnera (vrste 1–6).

- Ako grupa ima rabat ili neto cenu, važi ona. Odloženi rezultat se odbacuje u celini.
- Ako nema, odloženi rezultat se vraća.

Pravilo važi i kada je akcija „svi artikli“ ranije nađena kod firme.

## Zaokruživanje

Odložene cene čuvaju se kao NUMERIC(15,2). Vraćena neto cena je zato zaokružena na 2 decimale. Bruto se tada računa iz zaokružene neto cene.

## Dokazi

- `P_NADJI_CENU_IZLAZ`, linije 71–72: tip privremenih cena.
- Linije 185–234 i 652–790: odlaganje i traženje; 795–813: vraćanje.

## Primer

| Akcije | 520 | Neto | Bruto | Rabat |
|---|---|---|---|---|
| PP svi artikli, neto 83,3250 | 0 | 83,3250 | 99,9900 | 0 |
| Ista | 1 | 83,3300 | 99,9960 | 0 |
| PP svi, neto 83,3250 i rabat 4 %; PPG po kategoriji 6 % | 1 | 200,0000 (stanje) | 240,0000 | 6,00 |

## Test koji potvrđuje pravilo na kopiji

Pročitati parametar 520. Ako je 1, ponoviti drugi i treći red.

## Napomene i sumnje

Zaokruživanje je sumnja D-11.
