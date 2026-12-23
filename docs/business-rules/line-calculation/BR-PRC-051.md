# BR-PRC-051: Prodajna cena na izlazu pre rabata

- **Proces / tip dokumenta:** `RACUN`, `RACUN_DVA`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
| Uneto | Redosled računanja |
|---|---|
| `PROD_CENA_BEZ_P` | VBP = R4(CBP × q); CSP = Rc(R4(CBP × (1 + st/100))); VSP = Rv(R4(CSP × q)) |
| isto, uz parametar 568 = 1 | VBP = R4(CBP × q); VSP = Rv(R4(VBP × (1 + st/100))); CSP = Rc(R4(VSP / q)) |
| `PROD_VRED_BEZ_P` | CBP = R4(VBP / q); VSP = Rv(R4(VBP × (1 + st/100))); CSP = Rc(R4(VSP / q)) |
| `PROD_CENA_SA_P` | CSP = Rc(CSP); CBP = R4(CSP × 100 / (100 + st)); VBP = R4(CBP × q); VSP = Rv(R4(CSP × q)) |
| `PROD_VRED_SA_P` | VSP = Rv(VSP); CSP = Rc(R4(VSP / q)); VBP = R4(VSP × 100 / (100 + st)); CBP = R4(VBP / q) |

Rc = zaokruživanje na broj decimala iz parametra 565, Rv = iz parametra 566. Dodatno se zaokružuju samo iznosi sa PDV. Kad se menja količina, polazi se od stare cene sa PDV, osim ako objekat ima `PROD_CENA_SAP_JE_PODRAZUMEVANA` <> 1; tada od stare cene bez PDV.

## Zaokruživanje
R4 na svakom koraku, zatim 565 / 566. Za razliku od BR-PRC-050, kod unosa vrednosti PDV se računa na vrednost, a ne na cenu.

## Parametri
565 = decimale cene sa PDV, 566 = decimale vrednosti sa PDV (čita se `NUM_VREDNOST`; bez reda ili NULL = 4; vrednost 0 = ceo broj). 568 = 1: vrednost sa PDV iz vrednosti bez PDV. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
st = 20, 565 i 566 = 4, 568 = 0.

- q = 3, `PROD_VRED_SA_P` = 100: CSP = 33.3333, VBP = 83.3333, CBP = 27.7778.
- q = 7, `PROD_VRED_BEZ_P` = 600: CBP = 85.7143, VSP = 720.0000, CSP = 102.8571.
- q = 7, `PROD_CENA_BEZ_P` = 83.3333: VBP = 583.3331, CSP = 100.0000, VSP = 700.0000. Uz 568 = 1: VSP = 699.9997, CSP = 100.0000.

## Dokazi
`P_IZRAC_PRODV_UFAK` 19–168; `RACUN` 713. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Ponoviti primere na kopiji sa stvarnim vrednostima 565, 566, 568.
