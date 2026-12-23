# BR-PRC-019: Rok plaćanja

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-019 |
| Proces / tip dokumenta | Izlaz ako je 126 = 1; ulaz ako je 127 = 1 |
| Parametri | 122, 126, 127 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Odlučuje vlasnik. |

## Pravilo

Traži se redom:

1. Akcija roka: INT 1–5 za interne, inače PP 1–5, PPG 1–5; zatim firma 1–5. Pretraga staje na prvoj vrednosti koja nije NULL, pa je zaustavlja i rok 0.
2. `TRENUTNO_STANJE.ROK_PLACANJA_ZA_KUPCA` (izlaz) ili `ROK_PLACANJA_OD_DOBAVLJACA` (ulaz), ako je rok iz koraka 1 nula ili NULL.
3. `ARTIKAL.VALUTA_KUPCU` ili `VALUTA_OD_DOBAVLJACA`, ako je rok i dalje nula ili NULL.
4. Inače 0.

Izuzeci u kodu:

- Izlaz, početni dokument: zaglavlje se ne čita, objekat je NULL, pa se korak 2 preskače.
- Ulaz: `P_NADJI_ROK_ULAZ` prima izlaze listova zamenjenim redosledom. Tekst ide u ceo broj i nastaje greška, i kada akcija postoji i kada ne postoji.

## Zaokruživanje

Rok je ceo broj dana.

## Dokazi

- `P_NADJI_ROK_IZLAZ`, linije 60–140; `P_NADJI_ROK_ULAZ`, linije 55–135, 20 poziva.
- `P_IZRAC_ROK_ZA_IZLAZ`, linije 84–103: grana početnog dokumenta.

## Primer

Artikal: kupac 30, dobavljač 45.

| Slučaj | Rok |
|---|---|
| Izlaz, akcija 60 | 60 |
| Izlaz, PP akcija 0, akcija firme 33 | **30** (artikal, ne 33) |
| Izlaz, konačni, stanje 15 | 15 |
| Izlaz, početni, stanje 15 | **30** |
| Ulaz, bez akcije | **greška konverzije** |
| Ulaz, akcija 60 | **greška konverzije** |

## Test koji potvrđuje pravilo na kopiji

Pročitati parametar 127. Ako je 1, uneti ulazni red i videti da li nastaje greška.

## Napomene i sumnje

Sumnje D-22 i D-23. Greška je dobijena na Firebirdu 3.0.11; ponašanje verzije koju firma koristi treba proveriti.
