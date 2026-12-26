# BR-PRC-050: Osnovna veza cene i vrednosti, bez i sa PDV

- **Proces / tip dokumenta:** sve cene (fakturna, nabavna, prodajna)
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Ulaz je tačno jedna od četiri veličine. Ako je prosleđeno više, važi prva različita od nule redom: CBP, VBP, CSP, VSP. Ako su sve nula, sva četiri rezultata su 0.

| Uneto | Redosled računanja |
|---|---|
| CBP | VBP = R4(CBP × q); CSP = CBP + CBP × st / 100, pa R4; VSP = R4(CSP × q) |
| VBP | CBP = R4(VBP / q); CSP kao gore iz CBP; VSP = R4(CSP × q) |
| CSP | CBP = R4(CSP × 100 / (100 + st)); VBP = R4(CBP × q); VSP = R4(CSP × q) |
| VSP | CSP = R4(VSP / q); CBP = R4(CSP × 100 / (100 + st)); VBP = R4(CBP × q) |

Ako je q = 0, cena = uneta vrednost. Ova veza važi za fakturnu cenu, nabavnu cenu, popis i nivelaciju. Prodajna cena na izlazu odstupa (BR-PRC-051). Fakturna cena bez obračuna PDV: BP = SP ako firma nije u PDV-u (izlaz), odnosno ako dobavljač nije u PDV-u (ulaz).

## Zaokruživanje
Skala kolona je 4. Množenje u Firebird-u daje zbir skala, deljenje odseca višak, a dodela zaokružuje na 4 decimale, polovina od nule. Zaokružuje se svaki međurezultat, pre sledećeg koraka.

## Parametri
Nema parametara.

## Primer
st = 20.

- Popis, q = 12, `PROD_VRED_SA_P` = 1500: CSP = 125.0000, CBP = 104.1667, VBP = 1250.0004.
- q = 10, `FAK_VRED_SA_P` = 1000: CSP = 100.0000, CBP = 83.3333, VBP = 833.3330.
- q = 12, `PROD_VRED_BEZ_P` = 1300: CBP = 108.3333, CSP = 130.0000, VSP = 1560.0000.

## Dokazi
`P_IZRAC_FAK_VR`, `P_IZRAC_NABV_U_FAK`, `P_IZRAC_NAB_VR_POPIS`, `P_IZRAC_PROD_VR_POPIS`, `P_IZRAC_FAK_VR_EURO`; `P_IZRAC_PROD_VR` 50–101. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Ponoviti unos sva četiri polja na kopiji za q = 7 i q = 0.3 i uporediti svih četiri kolona.
