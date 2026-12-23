# BR-DOC-005: Unos reda ne pokreće obračun vrednosti

- **Proces / tip dokumenta:** svi tipovi; INSERT
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Pri unosu stara vrednost ne postoji (NULL), pa nijedno poređenje iz BR-DOC-002 nije ispunjeno. Trigeri 2–7 ne računaju ništa.
2. Početne cene i proste vrednosti `cena × količina` upisuje samo `CENA_TARIFA` (BR-PRC-073, BR-PRC-074).
3. Procenti rabata se upišu, ali iznosi rabata, neto cena sa rabatom i PDV izlaznog reda ostaju neobračunati do prve izmene.
4. Izuzetak: u `KALKULACIJA` uslov „novi `STORNO` = 1” važi i pri unosu.

## Zaokruživanje
`R4` na svakoj dodeljenoj koloni.

## Parametri
Nema parametara.

## Primer
Tip 2, cene 83.3333 / 100, rabat 10 %, INSERT sa `IZLAZ` = 3:

- `PROD_VRED_BEZ_P` = 249.9999, `PROD_VRED_SA_P` = 300.0000, `PROC_RAB1` = 10.00.
- `VRED_RAB1` = 0.0000, `PROD_C_BEZRAB_BEZP` = 83.3333 (bez rabata), `OBRACUNATI_PDV1` = 0.0000.

## Dokazi
`RACUN` 149–181; `KALKULACIJA` 150–152; `CENA_TARIFA` 725–749, 779–845. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji tražiti izlazne redove sa `PROC_RAB1` > 0 i `VRED_RAB1` = 0. To su redovi upisani jednim INSERT-om bez kasnije izmene.

## Sumnja na grešku u postojećem kodu
Procedura ili uvoz koji upiše stavku jednim INSERT-om sa količinom daje red bez PDV-a i bez primenjenog rabata, osim ako sama popuni te kolone.
