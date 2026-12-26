# BR-PRC-055: Unos neto cene određuje rabat

- **Proces / tip dokumenta:** `RACUN`; izmena `PROD_C_BEZRAB_*`, `PROD_V_BEZRAB_*`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Iz unete neto veličine računaju se ostale tri: cena bez PDV → vrednost R4(c × q), cena sa PDV R4(c × (1 + st/100)), vrednost sa PDV R4(cena sa PDV × q). Vrednost bez PDV → cena R4(V / q), vrednost sa PDV R4(V × (1 + st/100)), cena sa PDV R4(vrednost sa PDV / q). Cena sa PDV → cena bez PDV R4(c × 100 / (100 + st)). Vrednost sa PDV → cena sa PDV Rc(R4(V / q)), pa cena bez PDV.
   Uneta veličina ostaje u koloni kako je uneta. Parametri 565 / 566 zaokružuju samo izračunate iznose sa PDV, a dalje se računa iz tako zaokruženih.
   Uz 569 = 1 vrednost sa PDV = Rv(R4(vrednost bez PDV × (1 + st/100))), a cena sa PDV = Rc(R4(vrednost sa PDV / q)). Uneta vrednost sa PDV se računa isto kao bez 569.
2. `PROC_RAB1` = R2((bruto cena − neto cena) × 100 / bruto cena); koriste se cene bez PDV. Za vrste 7, 233 i 309 (u `RM_` 308, 30 i 234) uz 218 = 0, i kad firma nije u PDV-u, koriste se cene sa PDV: bruto `PROD_CENA_SA_P` i neto cena sa PDV posle Rc. Ista podela važi za osnovicu O (BR-PRC-056).
3. `VRED_RAB1` = R4(O × `PROC_RAB1` / 100). Četvrti i peti rabat postaju 0. Drugi i treći procenat ostaju, a njihovi iznosi se računaju posle prvog (BR-PRC-052).
4. Bruto cena i nabavna cena ostaju.

Uneta neto cena važi samo do sledeće izmene količine ili cene. Tada se računa ponovo iz procenta na 2 decimale.

## Zaokruživanje
Procenat R2, sve ostalo R4 (i 565 / 566 kao u BR-PRC-054).

## Parametri
218, 565, 566, 569. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Bruto 100 / 120, q = 7, st = 20. Unos `PROD_C_BEZRAB_SAP` = 100: cena bez PDV 83.3333, vrednosti 583.3331 / 700.0000, `PROC_RAB1` = 16.67, `VRED_RAB1` = 116.6900.

Zatim `IZLAZ` = 8: neto cena R4(100 − O6(100 × 16.67 / 100)) = 83.3300 (O6: BR-PRC-054), sa PDV 99.9960, vrednost sa PDV 799.9680 (dogovoreno 8 × 100 = 800.0000).

Uz 565 = 566 = 2, q = 7, bruto 300 / 360, unos `PROD_C_BEZRAB_BEZP` = 245.1474 (ostaje 245.1474): vrednost bez PDV 1716.0318, PDV 343.2064, cena sa PDV 294.1800, `PROC_RAB1` = 18.28. Vrednost sa PDV je 2059.2600 uz 569 = 0 (294.18 × 7) i 2059.2400 uz 569 = 1 (1716.0318 × 1.2).

Izbor cene za procenat: 565 = 566 = 2, bruto 1.00 / 1.20, q = 10, unos `PROD_C_BEZRAB_BEZP` = 0.9130 (sa PDV 1.0956, posle Rc 1.1000). Vrsta 7 uz 218 = 0: `PROC_RAB1` = 8.33, `VRED_RAB1` = 0.9996. Ostale vrste: 8.70 i 0.8700.

## Dokazi
`P_IZRAC_PROD_VR_BEZ_RABAT` 219–339; `RACUN` 906–1183. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji ponoviti: neto cena 100, pa promena količine.

## Sumnja na grešku u postojećem kodu
Dogovorena neto cena se gubi pri svakoj sledećoj izmeni količine. Razlika je mala, ali se vidi na računu (99.9960 umesto 100).

Ako red ima drugi ili treći rabat, `PROC_RAB1` već sadrži ceo popust, a drugi ostaje pored njega. Primer: bruto 100, q = 10, p1 = 10, p2 = 5; unos neto cene 80 daje `PROC_RAB1` = 20.00, `PROC_RAB2` = 5.00 i neto 80.0000. Sledeća izmena `IZLAZ` = 11 daje neto cenu 76.0000 i vrednost 836.0000 umesto 880.0000.
