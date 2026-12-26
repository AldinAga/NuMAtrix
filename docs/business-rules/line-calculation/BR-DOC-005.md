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
4. Red sa `STORNO` = 1 ne dobija početne cene ni vrednosti: `CENA_TARIFA` izlazi na prvoj liniji (103).
5. U `KALKULACIJA` uslov „novi `STORNO` = 1” važi i pri unosu i pri svakoj izmeni reda. Zato se takav ulazni red računa odmah, ali samo iz cena koje je poslao klijent.

## Zaokruživanje
`R4` na svakoj dodeljenoj koloni.

## Parametri
Nema parametara.

## Primer
Tip 2, cene 83.3333 / 100, rabat 10 %, INSERT sa `IZLAZ` = 3:

- `PROD_VRED_BEZ_P` = 249.9999, `PROD_VRED_SA_P` = 300.0000, `PROC_RAB1` = 10.00.
- `VRED_RAB1` = 0.0000, `PROD_C_BEZRAB_BEZP` = 83.3333 (bez rabata), `OBRACUNATI_PDV1` = 0.0000.

Isti artikal, INSERT sa `IZLAZ` = 10 i `STORNO` = 1: sve cene i vrednosti su 0.0000.

Tip 1, INSERT sa `ULAZ` = 10, `STORNO` = 1, `FAK_CENA_BEZ_P` = 100, prodajna 120 / 144: `NAB_VRED_BEZ_P` = 1000.0000, ali `PROC_RAB1` = 100.00 i `FAK_C_BEZRAB_BEZP` = 0.0000. Zatim bilo koji UPDATE, npr. samo `NAPOMENA`: `VRED_RAB1` = 1000.0000, a `NAB_VRED_BEZ_P` i `PLACENI_PDV1` postaju 0.0000.

## Dokazi
`RACUN` 149–181; `KALKULACIJA` 150–152; `CENA_TARIFA` 103, 725–749, 779–845. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji tražiti izlazne redove sa `PROC_RAB1` > 0 i `VRED_RAB1` = 0. To su redovi upisani jednim INSERT-om bez kasnije izmene.

## Sumnja na grešku u postojećem kodu
1. Procedura ili uvoz koji upiše stavku jednim INSERT-om sa količinom daje red bez PDV-a i bez primenjenog rabata, osim ako sama popuni te kolone.
2. Ulazni red unet sa `STORNO` = 1 i fakturnom cenom dobija rabat od 100 %, jer pri unosu nema starih procenata, pa je izračunata neto cena 0. Prva sledeća izmena briše nabavnu vrednost i ulazni PDV. Ko upisuje `STORNO` u red i da li cene šalje u INSERT-u: UNKNOWN.
