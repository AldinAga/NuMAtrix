# BR-FIN-005: KEPU, roba: iznos i strana knjige

- **Proces / tip dokumenta:** `P_UPIS_U_KEPU`; tipovi iz tabele
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Procedura radi samo kada je ulaz `IZ_FIN_NALOGA` = 0. Redom:

1. **Osnovni iznos** B = `PROD_VRED_SA_P` (prodajna vrednost sa PDV, pre rabata). Ako objekat ima `KEPU_KNJIGA_PO_CENAMA_BEZ_P` = 1, B = `PROD_VRED_BEZ_P`.
2. **Neto iznos** N = B. Ako je parametar 223 = 1, N je vrednost posle rabata (sa PDV ili bez, prema objektu).
3. Ako objekat ima `KEPU_KNJIGA_PO_NAB_CENAMA` = 1, B i N su nabavna vrednost, sa PDV, odnosno bez PDV ako je i prethodna oznaka 1.
4. Strana knjige zavisi od tipa:

| Tip dokumenta | Zaduženje | Razduženje |
|---|---|---|
| 1, 3, 5, 10, 23, 25, 27, 36, 40, 70 | B | 0 |
| 15 | prodajna vrednost − prodajna vrednost posle rabata | 0 |
| 2, 4, 6, 11, 24, 26, 28, 37, 48, 55, 56, 57 | 0 | B, ili N kada važi parametar 223 (ne za 6, 28, 37, 48, 55, 57) |
| 58 | B | 0 |
| ostali (npr. 12, 62, 63) | nema reda | nema reda |

5. Povraćaj, interni izlaz i otpis mogu preći na drugu stranu (BR-FIN-008). Maloprodaja može preći u kolonu `UPLATA_NA_RACUN` (BR-FIN-006). Objekat sa drugim redom ima poseban obračun (BR-FIN-007).
6. Strani i oslobođeni kupac: isti iznos, uključujući PDV koji im nije naplaćen.
7. Znak se ne menja. Povraćaj dobavljaču (tip 3) umanjuje zaduženje samo ako stavke već imaju minus.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
223; oznake objekta. Parametar 224 se čita, ali se ne koristi.

## Primer
| Slučaj | Zaduženje | Razduženje |
|---|---|---|
| Ulaz, prodajna vrednost 1.500 bez PDV, 20 % | 1.800 | 0 |
| Izlaz 1.000 bez PDV, rabat 100, nabavno 600, 20 %, 223 = 0 | 0 | 1.200 |
| isti, 223 = 1 | 0 | 1.080 |
| isti, objekat bez PDV, 223 = 1 | 0 | 900 |
| isti, objekat po nabavnim cenama | 0 | 720 |

## Dokazi
`P_UPIS_U_KEPU` 212 (oznake objekta), 237–278 (iznosi), 281–293 (zaduženje i tip 15), 333–533 (razduženje), 549–599 (upis). `RM_` polovina 642–1076 ima ista pravila.

## Test na kopiji
Za jedan objekat i dan uporediti zaduženje i razduženje sa stavkama. Pročitati oznake objekta i vrednost 223. Posebno proveriti dane sa rabatom.
