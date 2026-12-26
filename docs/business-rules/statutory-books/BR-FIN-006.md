# BR-FIN-006: KEPU, roba: maloprodaja, dnevni pazar i sopstvene potrebe

- **Proces / tip dokumenta:** `P_UPIS_U_KEPU`; tipovi sa razduženjem; `VRSTA_OBJEKTA_ID` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Važi za tipove sa razduženjem, osim kada je pre toga primenjeno BR-FIN-007 ili BR-FIN-008. Prvi ispunjen uslov odlučuje:

| # | Uslov | Upis |
|---|---|---|
| 1 | maloprodajni objekat, 227 ≠ 0, 225 ≠ 0, partner ≠ partner iz parametra 226 | `UPLATA_NA_RACUN` = N, razduženje 0 |
| 2 | maloprodajni objekat, 227 ≠ 0, 225 = 0, partner ≠ partner iz 226 | razduženje = N |
| 3 | maloprodajni objekat, 227 ≠ 0, 225 ≠ 0, partner = partner iz 226, nije za sopstvene potrebe | razduženje = N |
| 4 | `SOPSTVENE_POTREBE` = 1, svaki objekat | `UPLATA_NA_RACUN` = N, razduženje 0 |
| 5 | tip 6, 28, 37, 48, 55, 57 | razduženje = B |
| 6 | tip 58 | zaduženje = B |
| 7 | sve ostalo | razduženje = N |

- N i B su iz BR-FIN-005. Kada je 223 = 0, N = B.
- U slučajevima 1 do 4, kada je 223 = 1, upisuje se i `ZADUZENJE_STORNO_RABAT` = `ZADUZENJE_ZBIRNO` = −rabat. U slučaju 7 te kolone su 0.
- Partner iz 226 čita se iz kolone `NUM_VREDNOST`; ime promenljive kaže da je to kupac za knjiženje dnevnog pazara.
- Slučaj 1 ne gleda tip dokumenta. Interni izlaz, otpis i tip 58 iz maloprodajnog objekta tako idu u uplatu na račun.
- Nijedan slučaj ne gleda način plaćanja. Gotovina, kartica i virman se u ovoj proceduri ne razlikuju.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
223, 225, 226, 227.

## Primer
Izlaz 1.000 bez PDV, rabat 100, 20 %, maloprodajni objekat, 227 = 1:

| Partner | 225 | 223 | Razduženje | Uplata na račun | Storno rabat |
|---|---|---|---|---|---|
| obični kupac | 1 | 0 | 0 | 1.200 | 0 |
| obični kupac | 1 | 1 | 0 | 1.080 | −100 |
| obični kupac | 0 | 1 | 1.080 | 0 | −100 |
| kupac iz 226 | 1 | 1 | 1.080 | 0 | −100 |
| kupac iz 226 | 0 | 1 | 1.080 | 0 | 0 |

Interni izlaz (tip 6) od 1.000 bez PDV, obični partner, 225 = 1, 223 = 0: `UPLATA_NA_RACUN` = 1.200.

## Dokazi
`P_UPIS_U_KEPU` 160–184 (parametri), 217 (maloprodaja), 370–389, 394–413, 418–438, 443–462, 467–485, 489–533.

## Test na kopiji
Pročitati 223, 225, 226 i 227. Za jednu prodavnicu i dan sabrati razduženje i uplatu na račun i uporediti sa fiskalnim izveštajem i prometom po načinu plaćanja.
