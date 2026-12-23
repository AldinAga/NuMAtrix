# BR-PRC-073: Početne cene ulaznog reda

- **Proces / tip dokumenta:** `CENA_TARIFA`; tipovi 1, 3, 5, 10, 15, 27, 36, 56, 58, 62; novi ili promenjen artikal
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Cene dobija iz `P_IZRAC_CENU_ZA_ULAZ` (prodajna, prosečna i poslednja nabavna i fakturna).

Red sa `STORNO` = 1 se preskače: nema početnih cena, tarifa i carinska stopa ostaju iz `DNEVNIK_BI` (linija 103).

1. Ulazna cena U: poslednja fakturna; 160 = 1: poslednja nabavna; 161 = 1: prosečna fakturna, a uz 160 = 1 prosečna nabavna.
2. Opšti slučaj: `NAB_CENA_*` = `FAK_CENA_*` = `FAK_C_BEZRAB_*` = U.
3. Tip 15: nabavna = prosečna, fakturna = poslednja; `KOLICINA` = `TRENUTNO_STANJE.KOLICINA` objekta; stare vrednosti = cena × ta količina.
4. Tip 36 uz 500 = 0: nabavna i fakturna = prosečna nabavna. Tip 10: 374 = 1 fakturna = prosečna; 375 = 1 nabavna = poslednja.
5. Vrednosti = R4(cena × `ULAZ`); `OBRACUNATI_PDVi` = R4(`PROD_VRED_BEZ_P` × stopa i / 100). Plaćeni PDV se ne računa.
6. 116 = 1 i način plaćanja <> 2: cene se traže drugi put i ponovo upisuju.
7. Posle vrednosti se mogu zameniti cene: planska cena (tip 5 vrste 58, 59, 199; parametar 325 za tipove 5, 36), normirana cena (264, vrste 58, 59), kursna korekcija (404). Vrednosti se tada ponovo računaju samo za 264.

## Zaokruživanje
R4. Kursni odnos (404): količnik dva kursa na 8 decimala.

## Parametri
22, 79, 116, 119, 127, 160, 161, 264, 325, 374, 375, 404, 500. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Prodajna 120 / 144, U = 80 / 96, `ULAZ` = 10, st = 20: `NAB_VRED_BEZ_P` 800.0000, `NAB_VRED_SA_P` 960.0000, `PROD_VRED_BEZ_P` 1200.0000, obračunati PDV 240.0000, plaćeni PDV 0.0000.

116 = 1, prosečna nabavna 80 / 96, poslednja fakturna 82 / 98.4: `NAB_CENA_BEZ_P` 82.0000, `NAB_VRED_BEZ_P` 800.0000, `NAB_VRED_SA_P` 820.0000, `FAK_VRED_SA_P` 984.0000.

## Dokazi
`CENA_TARIFA` 103, 331–687. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji pročitati parametar 116 i naći redove gde je `NAB_VRED_SA_P` manje od `FAK_VRED_SA_P` bez rabata.

## Sumnja na grešku u postojećem kodu
Uz 116 = 1 (532–533) nabavna vrednost bez PDV koristi prosečnu, a ne upisanu cenu, a vrednost sa PDV koristi cenu bez PDV: 820.0000 umesto 984.0000. Ispravi se pri prvoj izmeni količine.
