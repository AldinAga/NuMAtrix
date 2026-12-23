# BR-PRC-074: Početne cene izlaznog reda

- **Proces / tip dokumenta:** `CENA_TARIFA`; tipovi 2, 4, 6, 11, 28, 37, 48, 55, 57, 63; novi ili promenjen artikal
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Cene i rabate daje `P_IZRAC_CENU_ZA_IZLAZ`.

1. 22 = 1 i vrsta iz liste (BR-DOC-007): sve cene se dele sa `U_JEDINICI_MERE`, ako je veće od 1.
2. `PROD_CENA_*` = `PROD_C_BEZRAB_*` = dobijena cena (rabat još nije odbijen). `NAB_CENA_*` = prosečna nabavna, `FAK_CENA_*` = prosečna fakturna.
3. Vrednosti = R4(cena × `IZLAZ`).
4. `PROC_RAB1`–`5` se upisuju ako su > 0; za tipove 6, 28, 37, 48, 57, 58 samo uz 254 = 1. Iznosi rabata i PDV se ne računaju (BR-DOC-005).
5. 325 = 1 i planska cena <> 0: nabavna cena = planska.
6. 116 = 1 i način plaćanja <> 2: cene se traže drugi put; rabati ostaju iz prvog poziva.

## Zaokruživanje
R4.

## Parametri
22, 79, 116, 124, 126, 254, 325. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Prodajna 100 / 120, prosečna nabavna 60 / 72, fakturna 58 / 69.6, `IZLAZ` = 0: cene su upisane, sve vrednosti 0.0000. Zatim `IZLAZ` = 3 (BR-PRC-058): `PROD_VRED_BEZ_P` 300.0000, `NAB_VRED_BEZ_P` 180.0000, PDV 60.0000.

## Dokazi
`CENA_TARIFA` 689–960. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji uneti red za tip 2 i tip 6 za kupca sa rabatom i uporediti procente.

## Sumnja na grešku u postojećem kodu
`P_IZRAC_MARZU_ZA_IZLAZ` dobija `ULAZ` umesto `IZLAZ` (872).
