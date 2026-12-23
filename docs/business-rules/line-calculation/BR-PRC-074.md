# BR-PRC-074: Početne cene izlaznog reda

- **Proces / tip dokumenta:** `CENA_TARIFA`; tipovi 2, 4, 6, 11, 28, 37, 48, 55, 57, 63; novi ili promenjen artikal
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Cene i rabate daje `P_IZRAC_CENU_ZA_IZLAZ`. Red sa `STORNO` = 1 se preskače i nema početnih cena (linija 103).

1. 22 = 1 i vrsta iz liste (BR-DOC-007): sve cene se dele sa `U_JEDINICI_MERE`, ako je veće od 1.
2. `PROD_CENA_*` = `PROD_C_BEZRAB_*` = dobijena cena (rabat još nije odbijen). `NAB_CENA_*` i `FAK_CENA_*` = nabavna i fakturna cena koje vrati rutina: prosečna, a u određenim uslovima poslednja (prekidač objekta, odstupanje veće od 75 %, neispravan prosek). Pravilo izbora je u BR-INV-006 i BR-PRC-014.
3. Vrednosti = R4(cena × `IZLAZ`).
4. `PROC_RAB1`–`5` se upisuju ako su > 0; za tipove 6, 28, 37, 48, 57, 58 samo uz 254 = 1. Iznosi rabata i PDV se ne računaju (BR-DOC-005).
5. 325 = 1 i planska cena <> 0: nabavna cena = planska.
6. 116 = 1 i način plaćanja <> 2: cene se traže drugi put. Iz drugog poziva se upisuju `PROD_CENA_*`, `PROD_C_BEZRAB_*` i `PROD_VRED_*`. Nabavne i fakturne cene i vrednosti se upisuju samo ako je vrsta dokumenta na listi i 22 = 1. Rabati i `PROD_V_BEZRAB_*` ostaju iz prvog poziva, a `FAK_V_BEZRAB_*` u svakom slučaju.

## Zaokruživanje
R4.

## Parametri
22, 79, 116, 124, 126, 254, 325. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Prodajna 100 / 120, prosečna nabavna 60 / 72, fakturna 58 / 69.6, `IZLAZ` = 0: cene su upisane, sve vrednosti 0.0000. Zatim `IZLAZ` = 3 (BR-PRC-058): `PROD_VRED_BEZ_P` 300.0000, `NAB_VRED_BEZ_P` 180.0000, PDV 60.0000.

116 = 1, `IZLAZ` = 10. Prvi poziv kao gore; drugi: prodajna 200 / 240, nabavna 70 / 84, fakturna 68 / 81.6. Upisano: `PROD_CENA_BEZ_P` 200.0000, `PROD_VRED_BEZ_P` 2000.0000, `PROD_C_BEZRAB_BEZP` 200.0000, a `PROD_V_BEZRAB_BEZP` 1000.0000. `NAB_CENA_BEZ_P` je 60.0000; samo uz vrstu sa liste (npr. 28) i 22 = 1 je 70.0000.

## Dokazi
`CENA_TARIFA` 103, 689–960 (116: 846–960; nabavne i fakturne 886–921; `PROD_*` 929–935); `P_IZRAC_CENU_ZA_IZLAZ` 1061–1123. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji uneti red za tip 2 i tip 6 za kupca sa rabatom i uporediti procente.

## Sumnja na grešku u postojećem kodu
1. Uz 116 = 1 (način plaćanja <> 2, INSERT sa količinom <> 0) neto vrednost ostaje iz prvog poziva, a neto cena je iz drugog: 1000.0000 umesto 2000.0000. Ispravi se pri prvoj izmeni količine ili cene.
2. `P_IZRAC_MARZU_ZA_IZLAZ` dobija `ULAZ` umesto `IZLAZ` (872).
