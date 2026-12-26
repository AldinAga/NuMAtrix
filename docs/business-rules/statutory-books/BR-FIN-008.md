# BR-FIN-008: KEPU, roba: povraćaj, interni izlaz, otpis i nivelacija

- **Proces / tip dokumenta:** `P_UPIS_U_KEPU`; tipovi 4, 6, 11, 15, 28, 37, 48, 55, 56, 57, 58
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Redom, pre pravila maloprodaje:

1. Tip 6, 28, 37, 48, 55, 57 i parametar 251 = 1: zaduženje = −B, sve ostalo 0. Za tip 55 na objektu sa drugim redom to je samo prvi red; nastaje i drugi, zaduženje `PROD_V_BEZRAB_SAP` − `NAB_VRED_BEZ_P` (BR-FIN-007, S-48).
2. Tip 11 i parametar 234 = 1: zaduženje = −B kada je 240 = 0, a **+B** kada je 240 = 1.
3. Tip 4, 37, 56, 58 i parametar 384 = 1 (objekat bez drugog reda): razduženje 0; zaduženje = −B za 4 i 37, +B za 56 i 58.
4. Bez tih parametara važe BR-FIN-005 i BR-FIN-006.
5. Tip 15 (nivelacija): zaduženje = prodajna vrednost − prodajna vrednost posle rabata.

Povraćaj kupca (tip 4) ima znak sa stavki. Ako su stavke u minusu, razduženje je negativno, a uz 384 = 1 zaduženje je pozitivno. Efekat na stanje je isti: raste.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
234, 240, 251, 384. Parametri 240 i 251 zadržavaju prethodnu pročitanu vrednost ako reda u `PARAMETAR` nema: 240 vrednost parametra 234, a 251 vrednost parametra 227. Zato 234 = 1 bez reda 240 daje **+B**, a ne −B.

## Primer
Iznos 1.000 bez PDV, 20 %:

| Slučaj | Zaduženje | Razduženje |
|---|---|---|
| povraćaj kupca, stavke −1.000, 384 = 0 | 0 | −1.200 |
| isti, 384 = 1 | 1.200 | 0 |
| interni izlaz, 251 = 0 | 0 | 1.200 |
| interni izlaz, 251 = 1 | −1.200 | 0 |
| otpis, 234 = 0 | 0 | 1.200 |
| otpis, 234 = 1, 240 = 0 | −1.200 | 0 |
| otpis, 234 = 1, 240 = 1 | 1.200 | 0 |
| otpis, 234 = 1, red 240 ne postoji | **1.200** | 0 |
| tip 55, 251 = 1 | −1.200 | 0 |
| tip 55, 251 = 1, objekat sa drugim redom, 2.000 bez PDV, rabat 200, nabavno 900: prvi red | −2.400 | 0 |
| isti dokument, drugi red | 1.260 | 0 |
| nivelacija, 1.200 pre i 1.080 posle | 120 | 0 |

## Dokazi
`P_UPIS_U_KEPU` 117–134 (234 i 240 bez vraćanja na 0), 186–203 (251 i 384), 286–293, 296–305, 307–314, 318–328, 357–366, 605–633 (drugi red).

## Test na kopiji
Pročitati četiri parametra. Naći po jedan dokument tipa 4, 6, 11 i 15 i uporediti znak i kolonu. Za tip 15 proveriti da li triger nivelacije upisuje staru i novu vrednost u iste kolone.
