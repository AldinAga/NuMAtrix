# BR-PRC-052: Rabat kupcu: procenti u iznose

- **Proces / tip dokumenta:** `RACUN`; izmena `PROC_RAB1`–`PROC_RAB5`, cene, vrednosti ili količine
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Ako je bar jedan procenat različit od nule, iznosi se računaju redom iz osnovice O (BR-PRC-056):

1. r1 = R4(O × p1 / 100).
2. r2 = R4((O − r1) × p2 / 100); ako je `RABAT2_NA_BRUTO` = 1: R4(O × p2 / 100).
3. r3 = R4((O − r1 − r2) × p3 / 100), odnosno na O uz `RABAT3_NA_BRUTO` = 1.
4. r4 = R4((O − r1 − r2 − r3) × p4 / 100), odnosno na O uz `RABAT4_NA_BRUTO` = 1.
5. r5 = R4((O − r1 − r2 − r3 − x) × p5 / 100), odnosno na O uz `RABAT5_NA_BRUTO` = 1, gde je x stari ulazni `VRED_RAB4`, a ne r4.

U grani izmene procenta ulazni iznosi su 0, pa je x = 0.

Pri unosu `PROD_VRED_BEZ_P` ili `PROD_VRED_SA_P` u `RACUN` četvrti i peti procenat se ne prosleđuju: `PROC_RAB4`, `PROC_RAB5`, `VRED_RAB4` i `VRED_RAB5` postaju 0. Neto cena se u istoj naredbi ipak računa sa starim procentima 4 i 5 (BR-PRC-054).

## Zaokruživanje
Svaki iznos R4, pre sledećeg koraka. Procenat ima 2 decimale.

## Parametri
Nema parametara.

## Primer
O = 1000, q = 10, st = 20, p1 = 10, p2 = 5: r1 = 100.0000, r2 = 45.0000. Zatim p4 = 10 i p5 = 10: r4 = 85.5000, r5 = 85.5000.

Ispravan niz bi dao r5 = R4((1000 − 100 − 45 − 85.5) × 0.10) = 76.9500. Neto vrednost je i dalje 692.5500 (BR-PRC-054), pa zbir rabata (316.0000) ne odgovara razlici 1000 − 692.55 = 307.4500.

## Dokazi
`P_IZRAC_RAB_KUPCU` 70–114 (linija 109: x); `RACUN` 614–646, 855–898. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji naći redove sa `PROC_RAB4` i `PROC_RAB5` <> 0 i uporediti `VRED_RAB5` sa oba načina.

## Sumnja na grešku u postojećem kodu
1. Peti rabat ne oduzima četvrti. Greška je u iznosu `VRED_RAB5`, ne u neto ceni.
2. Unos prodajne vrednosti briše rabate 4 i 5 iz reda, a ne iz neto cene. Primer i posledica su u BR-PRC-054.
