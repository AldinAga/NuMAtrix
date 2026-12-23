# BR-PRC-071: Nivelacija: razlika i PDV

- **Proces / tip dokumenta:** `NIVELACIJA`; tip 15; izmena `KOLICINA`, `PROD_CENA_*`, `PROD_VRED_*`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Stara cena = `PROD_C_BEZRAB_*`, nova cena = `PROD_CENA_*`, q = `KOLICINA`.

1. Nove vrednosti: BR-PRC-050.
2. D_SP = `PROD_VRED_SA_P` − R4(q × stara cena sa PDV); D_BP = `PROD_VRED_BEZ_P` − q × stara cena bez PDV.
3. Osnovica B: modul 1 i parametar 146 <> 1 → D_SP; inače D_BP.
4. `OBRACUNATI_PDVi` = R4(B × stopa i / 100).
5. `VRED_RAZLIKA_U_CENI` = D_SP u modulu 1, inače B.
6. `MARZA` = R2(B / (stara količina × stara cena) × 100); cena je sa PDV kad je B sa PDV. Pri izmeni `KOLICINA` marža se upisuje samo u modulu 1 uz 146 <> 1; inače ostaje stara.

## Zaokruživanje
R4 iznosi, R2 marža.

## Parametri
146: 1 = osnovica bez PDV u modulu 1 (`VRSTA_DOKUMENTA.MODUL_ID`). Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
q = 10, stara cena 100 / 120, `PROD_CENA_SA_P` = 150, st = 20; nova CBP 125.0000.

| Modul | 146 | B | PDV | Razlika | Marža |
|---|---|---|---|---|---|
| 1 | 0 | 300.0000 | 60.0000 | 300.0000 | 25.00 |
| 1 | 1 | 250.0000 | 50.0000 | 300.0000 | 25.00 |
| 2 | 0 | 250.0000 | 50.0000 | 250.0000 | 25.00 |

## Dokazi
`NIVELACIJA` 96–110, 198–272, 310–530. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji pročitati parametar 146 i uporediti PDV nivelacije sa glavnom knjigom.

## Sumnja na grešku u postojećem kodu
1. Uz modul 1 i 146 <> 1 PDV je 20 % od iznosa koji već sadrži PDV: 60.0000 umesto 50.0000.
2. Samo modul 1 i 146 <> 1: izmena količine deli novu razliku starom količinom. Razlika 100, marža 8.33 za q = 10; `KOLICINA` = 20 daje `MARZA` = 16.67 umesto 8.33. U ostalim slučajevima marža se ne upisuje i ostaje 8.33, što je ispravno.
3. `PROD_CENA_BEZ_P` i `PROD_VRED_BEZ_P` (335, 380) koriste staru količinu za novu cenu ili vrednost, a novu količinu za staru vrednost, pa je pogrešno ako se u istoj naredbi promeni i `KOLICINA`. Modul 2, stara 100 / 120, q = 10; `KOLICINA` = 20 i `PROD_VRED_BEZ_P` = 2500 odjednom: `PROD_CENA_BEZ_P` = 250.0000 umesto 125.0000.
