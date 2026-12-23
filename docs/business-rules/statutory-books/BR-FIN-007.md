# BR-FIN-007: KEPU: drugi red za razliku u ceni i PDV

- **Proces / tip dokumenta:** `P_UPIS_U_KEPU`, trgovačka knjiga za robu; objekat sa `KEPU_DRUGI_RED_RUC_I_PDV` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Za tipove 2, 4, 24, 26, 55 i 56 nastaju dva reda:

1. Prvi red: razduženje = `PROD_V_BEZRAB_SAP` (naplaćena vrednost sa PDV, posle rabata). Parametri 223, 225, 227 i 384 ovde ne važe. Izuzetak je tip 55 uz 251 = 1: prvi red je tada zaduženje −B (BR-FIN-008), a razduženje 0.
2. Drugi red (`DRUGI_RED_ZA_ISTI_DOKUMENT` = 1): zaduženje = `PROD_V_BEZRAB_SAP` − `NAB_VRED_BEZ_P`.
3. Drugi red nastaje uvek za ovih šest tipova, i kada je prvi red upisan po parametru 251.
4. Neto efekat oba reda na stanje je −`NAB_VRED_BEZ_P`. Za tip 55 uz 251 = 1 to ne važi: neto je −B + `PROD_V_BEZRAB_SAP` − `NAB_VRED_BEZ_P` (S-48).

Za tipove 6, 11, 28, 37, 48, 57 i 58 na istom objektu prvi red ostaje sa nulama i drugog reda nema. Izuzetak: uz 251 = 1 (tipovi 6, 28, 37, 48, 57) i uz 234 = 1 (tip 11) primenjuje se BR-FIN-008.

Red usluga na istom objektu ne dobija drugi red.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Oznaka objekta; 234 i 251 kao izuzetak.

## Primer
Izlaz 1.000 bez PDV, rabat 100, 20 %, nabavno bez PDV 600: prvi red razduženje 1.080; drugi red zaduženje 1.080 − 600 = 480. Ponovno knjiženje daje iste iznose.

Interni izlaz (tip 6) od 1.000 bez PDV: jedan red, sve kolone 0. Uz 251 = 1 zaduženje je −1.200. Otpis (tip 11) uz 234 = 1: zaduženje −1.200.

Tip 55, 2.000 bez PDV, rabat 200, 20 %, nabavno bez PDV 900:

| 251 | Prvi red | Drugi red | Neto efekat na stanje |
|---|---|---|---|
| 0 | razduženje 2.160 | zaduženje 1.260 | −900 |
| 1 | zaduženje −2.400 | zaduženje 1.260 | **−1.140** |

Isto je u trgovačkoj knjizi, u početnom dokumentu i pri ponovnom knjiženju.

## Dokazi
`P_UPIS_U_KEPU` 342–352 (prvi red i zatvoren uslov po tipu), 605–633 (drugi red), 307–328 (izuzeci; grana za 251 ne zavisi od oznake drugog reda).

## Test na kopiji
Naći objekte sa oznakom drugog reda. Za njih izlistati dokumente tipa 6, 11, 28, 37, 48, 57 i 58 čiji su redovi u KEPU nula.
