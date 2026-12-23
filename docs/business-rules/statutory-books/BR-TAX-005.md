# BR-TAX-005: KIR: napomena ELEKTRONSKA DOPUNA

- **Proces / tip dokumenta:** napomena zaglavlja tačno `ELEKTRONSKA DOPUNA`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Stopa s je zbir tri dela tarife čiji period obuhvata `DATUM_DOKUMENTA`.
2. Za opštu i posebnu stopu: P' = P × s / (100 + s), gde je P obračunati PDV te stope. Ako je P' različito od 0:
   - razlika P − P' ide u `OSLOB_PROMETA_SA_PRAVOM_NA_ODB`. Zbir se zaokružuje posle svake stope, a ne jednom na kraju;
   - PDV postaje P'.
3. Ako je 486 = 1 i postoji osnovica opšte stope:
   - uz rabat različit od 0: osnovica opšte stope = rabat 1 + rabat 2 + rabat 3 (svih stavki), PDV = osnovica × s / 100;
   - uz rabat 0: osnovica i PDV opšte stope ostaju iz tačke 2;
   - **u oba slučaja** osnovica posebne stope postaje 0, a njen PDV iz tačke 2 ostaje (S-52).

   Ako osnovice opšte stope nema, a posebne ima, isti račun po rabatu važi za posebnu stopu.
4. Kada je 486 = 0, osnovica ostaje puna, a PDV je umanjen.

5. Napomena ima prednost nad oslobođenjem kupca: oslobođeni domaći i strani kupac u `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` dobijaju samo razliku iz tačke 2.

Isti račun važi za robu i za usluge.

## Zaokruživanje
P' i `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se smeštaju u promenljive sa **2 decimale**, polovina od nule. Osnovica ostaje na 4 decimale.

## Parametri
486.

## Primer
Prodaja 1.000 bez PDV, 20 %, PDV na stavci 200: P' = 200 × 20 / 120 = 33,33. Osnovica 1.000, PDV 33,33, oslobođeno 166,67.

Isto sa rabatom 60 i 486 = 1: naknada 940 / 1.128, osnovica 60, PDV 12 (20 % na 60), oslobođeno 188 − 31,33 = 156,67.

Dve stope, 2.000 po 20 % i 700 po 10 %, 486 = 1:

| Rabat na stavci od 2.000 | Osnovica / PDV opšte | Osnovica / PDV posebne | Oslobođeno |
|---|---|---|---|
| 0 | 2.000 / 66,67 | **0** / 6,36 | 396,97 |
| 60 | 60 / 12 | **0** / 6,36 | 386,97 |

Zaokruživanje: 100,01 po 20 % i 100,03 po 10 %. PDV je 20,002 i 10,003, a P' 3,33 i 0,91. Posle prve stope 16,672 postaje 16,67; posle druge 16,67 + 9,093 = 25,763 postaje **25,76**. Zaokruživanje jednom na kraju dalo bi 25,77.

## Dokazi
`P_UPIS_U_KIR` 232–290 (277: osnovica posebne stope 0 bez obzira na rabat); preračun 251 i 258; promenljive deklarisane na 2 decimale (deklaracije, linije 62 i 63).

## Test na kopiji
Naći dokumente sa ovom napomenom i uporediti red sa provizijom i fakturom operatera. Osnovica 1.000 sa PDV 33,33 nije 20 %: pitanje za računovođu.
