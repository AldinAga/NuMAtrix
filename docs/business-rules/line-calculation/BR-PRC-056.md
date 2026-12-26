# BR-PRC-056: Osnovica rabata: vrednost bez ili sa PDV

- **Proces / tip dokumenta:** `RACUN`, `RACUN_DVA`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
| Uslov | Osnovica O iznosa rabata | Neto cena polazi od |
|---|---|---|
| firma nije u PDV-u | `PROD_VRED_SA_P` | `PROD_CENA_SA_P` |
| vrsta dokumenta 7, 233 ili 309 i parametar 218 = 0 | `PROD_VRED_SA_P` | `PROD_CENA_SA_P` |
| ostalo | `PROD_VRED_BEZ_P` | `PROD_CENA_BEZ_P` |

U `RM_DNEVNIK` vrste su 30, 234 i 308.

## Zaokruživanje
Kao u BR-PRC-052 i BR-PRC-054.

## Parametri
218: 0 = rabat na vrednost sa PDV za navedene vrste. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Cena 100 / 120, q = 3, st = 20, p1 = 7. Vrsta 7 uz 218 = 0: `VRED_RAB1` = R4(360 × 0.07) = 25.2000. Druga vrsta: R4(300 × 0.07) = 21.0000. Neto cena je u oba slučaja 93.0000 / 111.6000.

## Dokazi
`RACUN` 142, 611–640 i isti uslov u ostalim granama; `RM_DNEVNIK_BIU0_RACUN` isti uslov. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji sabrati `VRED_RAB1` po vrstama 7, 233, 309 i proveriti da li izveštaji tretiraju iznos kao bez ili sa PDV.

## Sumnja na grešku u postojećem kodu
Ista kolona `VRED_RAB1` sadrži iznos sa PDV ili bez PDV, zavisno od vrste dokumenta. Zbir preko više vrsta nije uporediv.
