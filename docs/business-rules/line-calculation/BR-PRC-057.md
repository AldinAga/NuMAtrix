# BR-PRC-057: PDV na izlaznom redu

- **Proces / tip dokumenta:** `RACUN`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Ako je firma u PDV-u, za svaku stopu i = 1..3:

- `OBRACUNATI_PDVi` = R4(`PROD_V_BEZRAB_BEZP` × stopa i / 100). Osnovica je neto vrednost posle rabata.
- `PLACENI_PDVi` = osnovica' × stopa i / 100, gde je osnovica' = R2(`NAB_VRED_BEZ_P`).
- `_ZBIRNO` = zbir.

Ako firma nije u PDV-u ili je osnovica 0, PDV je 0. PDV se ne računa kao razlika vrednosti sa i bez PDV, pa vrednost bez PDV + PDV može da odstupi od `PROD_V_BEZRAB_SAP`.

## Zaokruživanje
Obračunati PDV R4. Plaćeni PDV: osnovica prvo R2, rezultat R4, a za stopu 2 rezultat R2.

## Parametri
Nema parametara.

## Primer
Neto vrednost 539.5292, st = 20 → `OBRACUNATI_PDV1` = 107.9058. Zbir 647.4350, a `PROD_V_BEZRAB_SAP` = 647.4349.

`NAB_CENA_BEZ_P` = 61.1111, q = 7 → `NAB_VRED_BEZ_P` = 427.7777, osnovica 427.78, `PLACENI_PDV1` = 85.5560 (bez zaokruživanja osnovice 85.5555).

## Dokazi
`P_IZRAC_PDV_U_FAKTURI` 5, 12, 20–54; `RACUN` 484–511, 588–603. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji: uporediti zbir `OBRACUNATI_PDV_ZBIRNO` po računu sa PDV-om iz zaglavlja i sa glavnom knjigom.

## Sumnja na grešku u postojećem kodu
Osnovica plaćenog PDV-a je deklarisana na 2 decimale, a ostale na 4. Isto odstupanje nemaju ulazni dokumenti (BR-PRC-069).
