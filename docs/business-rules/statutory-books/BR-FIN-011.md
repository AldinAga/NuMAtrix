# BR-FIN-011: Trgovačka knjiga, usluge

- **Proces / tip dokumenta:** `P_UPIS_U_TR_KNJIGU_USLUGE`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Posle zamene naziva tabela procedura je ista kao `P_UPIS_U_KEPU_USLUGE`: poređenje skriptom daje 0 razlika. Važi BR-FIN-009, sa svim odstupanjima od robe.

Poziva se samo kada je parametar 237 različit od 1.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Kao BR-FIN-009, i 237.

## Primer
Račun sa robom 1.000 i uslugom 200 bez PDV, 20 %:
- 237 = 0: dva reda, razduženje 1.200 (roba) i 240 (usluga);
- 237 = 1: jedan red, razduženje 1.200.

Usluga 1.000, rabat 100, 20 %, 223 = 1: razduženje 1.200, a ne 1.080.

## Dokazi
`P_UPIS_U_TR_KNJIGU_USLUGE` 205–851; poziv u `P_UPIS_U_TRGOVACKU_KNJIGU` 658 i 1110.

## Test na kopiji
Kao BR-FIN-009, na tabeli `KNJIGA_TRGOVACKA`. Pročitati 237.
