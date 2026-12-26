# BR-PRC-011: Dopuna neto ili bruto cene iz akcije

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-011 |
| Proces / tip dokumenta | Izlaz, akcije cene i praga |
| Parametri | nema |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti po ADR-0010. Odlučuje vlasnik. |

## Pravilo

Ako je jedna od dve cene 0 ili NULL, računa se iz druge. `stopa = STOPA1 + STOPA2 + STOPA3` iz `TARIFA`, preko `ARTIKAL_TARIFA` na datum dokumenta. Poljoprivredna stopa se ne koristi. Bez tarife stopa je 0.

1. Ako nema neto: `neto = bruto × 100 / (stopa + 100)`.
2. `bruto = neto + neto × stopa / 100`.

Korak 2 radi i kada je unet bruto. Unet bruto se tada može promeniti na četvrtoj decimali.
Cena iz cenovnika i stanja se ne dopunjava.

## Zaokruživanje

Neto se dodelom zaokružuje na 4 decimale, od nule. Bruto se računa iz već zaokružene neto cene i ponovo zaokružuje na 4 decimale.

## Dokazi

`P_NADJI_CENU_IZLAZ`, linije 963–999; `P_NADJI_C_IZL_ZA_KOLICINU`, linije 649–681; isto u `P_NADJI_C_IZL_ZA_IZNOS`.

## Primer

| Uneto u akciju | Stopa | Neto | Bruto |
|---|---|---|---|
| neto 83,3250 | 20 % | 83,3250 | 99,9900 |
| bruto 99,99 | 20 % | 83,3250 | 99,9900 |
| bruto 100,00 | 10 % | 90,9091 | 100,0000 |
| bruto 0,05 | 10 % | 0,0455 | **0,0501** |

## Test koji potvrđuje pravilo na kopiji

Uneti akciju samo sa bruto cenom za obe stope. Uporediti `PROD_CENA_SA_P` u redu sa unetom vrednošću.

## Napomene i sumnje

ADR-0010 predlaže da se vrednost koju je korisnik uneo čuva. Unos cene, vrednosti i rabata direktno u red dokumenta obrađuje zadatak 001.
