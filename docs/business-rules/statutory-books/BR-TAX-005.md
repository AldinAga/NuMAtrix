# BR-TAX-005: KIR: napomena ELEKTRONSKA DOPUNA

- **Proces / tip dokumenta:** napomena zaglavlja tačno `ELEKTRONSKA DOPUNA`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Stopa s je zbir tri dela tarife čiji period obuhvata `DATUM_DOKUMENTA`.
2. Za opštu i posebnu stopu: P' = P × s / (100 + s), gde je P obračunati PDV te stope. Ako je P' različito od 0:
   - razlika P − P' ide u `OSLOB_PROMETA_SA_PRAVOM_NA_ODB`;
   - PDV postaje P'.
3. Ako je 486 = 1 i postoji osnovica opšte stope: osnovica = rabat 1 + rabat 2 + rabat 3, PDV = osnovica × s / 100, a osnovica posebne stope = 0. Ako opšte nema, isto za posebnu stopu. Ako je rabat 0, ništa se ne menja.
4. Kada je 486 = 0, osnovica ostaje puna, a PDV je umanjen.

Isti račun važi za robu i za usluge.

## Zaokruživanje
P' i `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se smeštaju u promenljive sa **2 decimale**, polovina od nule. Osnovica ostaje na 4 decimale.

## Parametri
486.

## Primer
Prodaja 1.000 bez PDV, 20 %, PDV na stavci 200: P' = 200 × 20 / 120 = 33,33. Osnovica 1.000, PDV 33,33, oslobođeno 166,67.

Isto sa rabatom 60 i 486 = 1: naknada 940 / 1.128, osnovica 60, PDV 12 (20 % na 60), oslobođeno 188 − 31,33 = 156,67.

## Dokazi
`P_UPIS_U_KIR` 232–290; preračun 251 i 258; promenljive deklarisane na 2 decimale (deklaracije, linije 62 i 63).

## Test na kopiji
Naći dokumente sa ovom napomenom i uporediti red sa provizijom i fakturom operatera. Osnovica 1.000 sa PDV 33,33 nije 20 %: pitanje za računovođu.
