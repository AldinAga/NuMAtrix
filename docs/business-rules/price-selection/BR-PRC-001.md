# BR-PRC-001: Redosled izvora izlazne cene

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-001 |
| Proces / tip dokumenta | Izlaz; tipovi po listi u okidačima `*_CENA_TARIFA` (vidi README) |
| Parametri | nema direktno; vidi kartice izvora |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

Cena se traži redom. Staje se kod prvog izvora koji da **neto** cenu veću od nule.

1. Prodajna akcija (`P_NADJI_CENU_IZLAZ`, BR-PRC-002 do 007).
2. Cenovnik (BR-PRC-008 do 010).
3. Prodajna cena iz `TRENUTNO_STANJE` / `RM_TRENUTNO_STANJE` za objekat i artikal.
4. Ako ništa nije nađeno, cena je 0.

Rabat iz akcije ostaje i kada cena dođe iz cenovnika ili stanja. Zato akcija samo sa rabatom daje par: cena iz cenovnika, rabat iz akcije.
Prelazak na sledeći izvor gleda samo neto cenu. Cenovnik koji ima samo bruto cenu se preskače i uzima se cena iz stanja.
Nabavna i fakturna cena za isti red određuju se posebno (BR-PRC-014).

## Zaokruživanje

Izlazne promenljive cene su DECIMAL(17,4). Izbor izvora ne zaokružuje; zaokruživanje nastaje pri preračunu valute i dopuni PDV-a.

## Dokazi

- `P_IZRAC_CENU_ZA_IZLAZ`, linije 93–97 i 576–580: poziv akcija.
- Linije 100 i 605: uslov „neto cena je NULL ili 0“.
- Linije 220–503 i 711–994: cenovnik. Linije 537–553 i 1018–1040: stanje.

## Primer

| Ulaz | Neto | Bruto | Rabat |
|---|---|---|---|
| Akcija sa neto 90, cenovnik 100/120 | 90,0000 | 108,0000 | 0 |
| Akcija samo sa rabatom 5 %, cenovnik 100/120 | 100,0000 | 120,0000 | 5,00 |
| Bez akcije i cenovnika, stanje 200/240 | 200,0000 | 240,0000 | 0 |
| Cenovnik neto 0, bruto 120, stanje 200/240 | 200,0000 | 240,0000 | 0 |

## Test koji potvrđuje pravilo na kopiji

Za tri artikla (sa akcijom, sa cenovnikom, bez oba) uneti red u izlazni dokument i uporediti `PROD_CENA_*`, `PROC_RAB1` i `CENA_FORMIRANA` sa tabelom.

## Napomene i sumnje

U poslednjem redu tabele oznaka porekla je „Po Cenovniku 1“, iako je cena iz stanja. Oznaka porekla zato nije pouzdan dokaz izvora.
