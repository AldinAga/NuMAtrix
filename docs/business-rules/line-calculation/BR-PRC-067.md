# BR-PRC-067: Unos marže, razlike ili prodajne cene na ulazu

- **Proces / tip dokumenta:** `KALKULACIJA_DVA`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
| Uneto | Obračun |
|---|---|
| `MARZA` | razlika = R4(`NAB_VRED_BEZ_P` × marža / 100); prodajna iz marže (BR-PRC-066 tačka 1); marža ostaje kako je uneta |
| `VRED_RAZLIKA_U_CENI` | marža = R2(100 × razlika / `NAB_VRED_BEZ_P`); prodajna iz razlike. Nabavna 0: marža ±9999 |
| `MARZA_NA_FAK_CENU` | VBP = `FAK_VRED_BEZ_P` + R4(`FAK_VRED_BEZ_P` × marža / 100 + zavisni trošak + carina + trošak za PDV); VSP = R4(VBP × (1 + st/100)); CSP = R4(VSP / q); CBP = R4(VBP / q) |
| `PROD_CENA_BEZ_P`, `PROD_VRED_BEZ_P`, `PROD_CENA_SA_P`, `PROD_VRED_SA_P` | BR-PRC-050, pa razlika i marža iz vrednosti |

Uvek: `OBRACUNATI_PDVi` = R4(`PROD_VRED_BEZ_P` × stopa i / 100).

## Zaokruživanje
R4 iznosi, R2 procenti. Za cene iz marže u BR-PRC-070, 072 i 075: cena × marža / 100 se odseca na 6 decimala, pa se tek zbir zaokružuje. Poslednja decimala se menja samo za negativnu maržu: cena 83.6961, marža -5.38 daje 79.1933 (bez odsecanja 79.1932).

## Parametri
Nema parametara.

## Primer
q = 10, nabavna = fakturna = 100, st = 20.

- `MARZA` = 25: prodajna 125.0000 / 150.0000, razlika 250.0000, PDV 250.0000.
- `PROD_CENA_SA_P` = 149.99: CBP 124.9917, VBP 1249.9170, `MARZA` 24.99, PDV 249.9834.
- `VRED_RAZLIKA_U_CENI` = 200: `MARZA` 20.00, prodajna 120.0000 / 144.0000.

## Dokazi
`KALKULACIJA_DVA` 632–812; `P_IZRAC_PROD_VR` 27–123. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Ponoviti na kopiji za svih sedam polja.
