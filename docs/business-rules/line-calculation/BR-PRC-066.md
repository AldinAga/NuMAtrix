# BR-PRC-066: Prodajna cena pri izmeni ulaza

- **Proces / tip dokumenta:** `KALKULACIJA`; svaka izmena fakturne strane
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Prvi ispunjen uslov:

1. Stara `PROD_CENA_BEZ_P` = 0, ili `CENA_FORMIRANA` = „DEFINISANA_MARZA” (dopunjeno razmacima), ili počinje sa „AkM”: prodajna cena se računa iz marže. Razlika = R4(`NAB_VRED_BEZ_P` × `MARZA` / 100); VSP = R4((nabavna + razlika) × (1 + st/100)); CSP = R4(VSP / q); VBP = R4(VSP × 100 / (100 + st)); CBP = R4(VBP / q).
2. `NAPOMENA` počinje sa „AZURIRANJE”: prodajna cena i marža se ne diraju.
3. `VRSTA_DOKUMENTA.MARZA_U_DOKUMENTU_UVEK_NULA` = 1: prodajna = nabavna, `MARZA` = 0.
4. Inače: prodajna cena ostaje, a marža se računa: `MARZA` = R2((`PROD_VRED_BEZ_P` − `NAB_VRED_BEZ_P`) × 100 / `NAB_VRED_BEZ_P`); za nabavnu 0 marža je 0. Pre toga, ako se cene bez i sa PDV razlikuju više od 0.01, za vrste 1, 6, 199 ispravlja se cena bez PDV, za ostale cena sa PDV.

`MARZA_NA_FAK_CENU` = R2((`PROD_VRED_BEZ_P` − `FAK_VRED_BEZ_P`) × 100 / `FAK_VRED_BEZ_P`).

## Zaokruživanje
R4 iznosi, R2 procenti. Prag ispravke 0.01.

## Parametri
Nema parametara.

## Primer
q = 10, st = 20, prodajna 120 / 144, fakturna 80 → 100.

- Obična cena: prodajna ostaje 120.0000, `MARZA` 50.00 → 20.00.
- „DEFINISANA_MARZA”, `MARZA` = 30: prodajna 130.0000 / 156.0000, vrednosti 1300.0000 / 1560.0000.
- Marža uvek nula, fakturna 95: prodajna 95.0000 / 114.0000.

## Dokazi
`KALKULACIJA` 1005–1086, 1108–1154; `P_IZRAC_PROD_VR` 29–46. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji prebrojati ulazne redove po `CENA_FORMIRANA` i ponoviti sva tri slučaja.

## Sumnja na grešku u postojećem kodu
Izmena zavisnih troškova ili carine (`KALKULACIJA_DVA` 332, 593) upisuje NULL u `MARZA_NA_FAK_CENU`, jer se fakturna vrednost u toj grani ne prosleđuje. Isto ne proverava „DEFINISANA_MARZA”, pa se marža menja umesto cene.
