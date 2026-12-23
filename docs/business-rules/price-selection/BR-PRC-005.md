# BR-PRC-005: Spajanje vrednosti iz više akcija

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-005 |
| Proces / tip dokumenta | Izlaz, akcije cene i praga |
| Parametri | nema |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Jedna akcija treba da da ceo skup vrednosti. Odlučuje vlasnik. |

## Pravilo

Svako polje (neto, bruto, rabat 1 do 5, oznaka) popunjava se nezavisno. **Prva vrednost veća od nule ostaje.** Kasnija akcija popunjava samo prazna polja.

- Na istom nivou: petlja kroz sve važeće akcije, najnovija prva.
- Između nivoa: `P_PREUZMI_NADJENE_VREDNOSTI` čuva već nađeno i dodaje novo.

Posledica: cena može doći iz jedne akcije, a rabat iz druge. Neto i bruto mogu doći sa različitih nivoa i tada ne odgovaraju istoj stopi.

## Zaokruživanje

Nema novog zaokruživanja.

## Dokazi

- `P_NADJI_CENU_IZLAZ_PP`, linije 297–340: popuna samo ako je polje nula.
- `P_PREUZMI_NADJENE_VREDNOSTI`: prvi deo parametara je nova, drugi već nađena vrednost; već nađena ima prednost.
- `P_NADJI_CENU_IZLAZ`, linija 173: redosled argumenata u pozivu.

## Primer

| Akcije | Neto | Bruto | Rabat 1 | Rabat 2 |
|---|---|---|---|---|
| PP od 01.03. rabat 5 %; PP od 01.02. neto 90 | 90,0000 | 108,0000 | 5,00 | 0 |
| Početni dokument: PP samo rabat 2 = 3 %; firma rabat 1 = 7 % | iz stanja | iz stanja | 7,00 | 3,00 |
| PP samo bruto 99,99; firma neto 70 | 70,0000 | 99,9900 | 0 | 0 |

## Test koji potvrđuje pravilo na kopiji

Uneti sve tri kombinacije. Za treću proveriti da li dokument zaista dobija neto 70 i bruto 99,99 uz stopu 20 %.

## Napomene i sumnje

Treći red je sumnja D-10: osnovica i bruto cena se ne slažu.
