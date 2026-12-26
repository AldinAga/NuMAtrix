# BR-PRC-065: Nabavna cena i vrednost na ulazu

- **Proces / tip dokumenta:** `KALKULACIJA`, `KALKULACIJA_DVA`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
R = zbir pet rabata, Z = troškovi (BR-PRC-063, 064), P = ulazni PDV.

| Uslov | `NAB_VRED_BEZ_P` | `NAB_VRED_SA_P` |
|---|---|---|
| firma i dobavljač u PDV-u, R = 0 i Z = 0 | `FAK_VRED_BEZ_P` | `FAK_VRED_SA_P` |
| firma i dobavljač u PDV-u, inače | `FAK_VRED_BEZ_P` − R + Z | `FAK_VRED_BEZ_P` − R + P + Z |
| ulaz iz magacina (`INTERNI_DOK` = 1; tipovi 5, 27, 36, 58 uvek) | `FAK_VRED_BEZ_P` − R + Z | `FAK_VRED_SA_P` − R + Z |
| firma u PDV-u, dobavljač nije | `FAK_VRED_SA_P` − R + Z | isto kao bez PDV |
| ostalo | `FAK_VRED_BEZ_P` − R + Z | cena bez PDV × (1 + st/100), pa × q |

`NAB_CENA_*` = R4(vrednost / q); za q = 0 cena = vrednost. `VRED_RAZLIKA_U_CENI` = `PROD_VRED_BEZ_P` − `NAB_VRED_BEZ_P`.

Nabavna cena sa PDV ne uvećava zavisni trošak za PDV.

## Zaokruživanje
R4; zaokružuje se svaka dodela.

## Parametri
Nema parametara.

## Primer
q = 10, fakturna 100 / 120, rabat 10 %, trošak 45, PDV 180: `NAB_VRED_BEZ_P` = 945.0000, `NAB_VRED_SA_P` = 1125.0000, cene 94.5000 / 112.5000. Dobavljač van PDV-a, fakturna 95, bez rabata: 950.0000 / 950.0000.

## Dokazi
`P_IZRAC_NAB_VR` 26–84; `KALKULACIJA` 999–1004. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji ponovo izračunati nabavnu vrednost za sve ulazne redove po ovoj tabeli i izbrojati odstupanja.

## Sumnja na grešku u postojećem kodu
Kod ulaza iz magacina rabat obračunat na osnovicu bez PDV odbija se od vrednosti sa PDV, pa cena sa PDV nije cena bez PDV × (1 + st).
