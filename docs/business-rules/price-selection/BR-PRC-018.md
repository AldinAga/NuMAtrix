# BR-PRC-018: Način plaćanja po akciji

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-018 |
| Proces / tip dokumenta | Zaglavlje; izlaz ako je 210 = 1, ulaz ako je 211 = 1 |
| Parametri | 122, 210, 211 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Odlučuje vlasnik. |

## Pravilo

Redosled nivoa je isti kao za maržu: izlaz bez PPG, ulaz sa PPG. Staje se kada način plaćanja nije NULL.
Rezultat bi trebalo da ima prednost nad `POSLOVNI_PARTNER.KUPAC_NACIN_PLACANJA_ID` odnosno `DOBAV_NACIN_PLACANJA_ID`.

U okidačima zaglavlja to ne radi, iz dva razloga:

1. Izlazi procedure primaju se zamenjenim redosledom: tekst porekla ide u celobrojnu promenljivu. Ako je akcija nađena, nastaje greška konverzije.
2. Kao zaglavlje se šalje `NEW.ZAGLAVLJE_ID` (veza na drugi dokument), a `NEW.ID` ide na mesto reda.

## Zaokruživanje

ID načina plaćanja vraća se kao NUMERIC(5,2). Firebird 3 taj tip čuva u celom broju od 32 bita, pa i veći ID prolazi (provereno za 1.234.567).

## Dokazi

- `P_NADJI_NACPL_IZLAZ`, linije 55–115; `P_NADJI_NACPL_ULAZ`, linije 55–135.
- `ZAGLAVLJE_AIU0`, linije 322–323 i 335–336; `RM_ZAGLAVLJE_AIU0`, linije 488–489 i 503–504.

## Primer

| Slučaj | Rezultat |
|---|---|
| Izlaz, PP, način 4 | 4,00 |
| Izlaz, PPG, način 4 | **0,00** |
| Ulaz, PPG, način 4 | 4,00 |
| Prijem kao u okidaču, akcija nađena | **greška konverzije** |
| Prijem kao u okidaču, akcija nije nađena | NULL, važi vrednost partnera |

## Test koji potvrđuje pravilo na kopiji

Pročitati 210 i 211. Ako je neki 1, promeniti partnera u zaglavlju koje je vezano za drugi dokument.

## Napomene i sumnje

Sumnje D-19 i D-21.
