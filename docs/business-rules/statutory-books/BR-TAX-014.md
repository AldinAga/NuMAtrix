# BR-TAX-014: Povraćaj dobavljaču: KPR ili KIR

- **Proces / tip dokumenta:** tip 3 i 23
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. 420 = 0: red u KPR sa znakom stavki.
2. 420 = 1: u KPR ostaje račun, a osnovice, PDV i `PDV_ODBITI` su 0. Osnovice i PDV se upisuju u KIR **sa znakom stavki**, dakle u minusu kada su stavke u minusu.
3. U redu KIR su `UK_NAKNADA_BEZ_P` i `UK_NAKNADA_SA_P` = 0, jer im kod ne dodeljuje vrednost.
4. U KPR je tada račun sa PDV jednak računu bez PDV.

Za povraćaj kupca (BR-TAX-007) kod pri prelasku u drugu knjigu menja znak. Ovde ga ne menja.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
420.

## Primer
Povraćaj −1.000 bez PDV, 20 %:

| 420 | KPR račun | KPR `PDV_ODBITI` | KIR osnovica / PDV | Uticaj na PDV za uplatu |
|---|---|---|---|---|
| 0 | −1.000 / −1.200 | −200 | nema reda | +200 |
| 1 | −1.000 / −1.000 | 0 | −1.000 / **−200** | **−200** |

Uticaj je izveden: obračunati PDV minus odbitni PDV.

## Dokazi
`P_UPIS_U_KPR` 253–288, upis u KIR 1238–1246.

## Test na kopiji
Pročitati 420. Ako je 1, izlistati redove KIR čije zaglavlje ima tip 3 ili 23 i proveriti znak.
