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
4. Kod domaćeg dobavljača u PDV račun sa PDV je tada jednak računu bez PDV. Kod dobavljača van PDV račun sa PDV zadržava PDV, a `PDV_NE_ODBITI` je 0. Kod stranog je račun kao u BR-TAX-011.
5. Status dobavljača i oznake za odbitak se **ne gledaju** pri upisu u KIR. PDV umanjuje KIR i za dobavljača van PDV i za stranog bez `PDV_SE_PLACA`, čiji PDV pri nabavci nije bio u odbitku (S-50).
6. Poljoprivredna osnovica i PDV su 0 u KPR i ne prelaze u KIR.

Za povraćaj kupca (BR-TAX-007) kod pri prelasku u drugu knjigu menja znak. Ovde ga ne menja.

Uz 343 = 1 i `U_PDVU` = 0 `OSLOBODJENE_NABAVKE` ostaje sa znakom stavki.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
343, 420.

## Primer
Povraćaj −1.000 bez PDV, 20 %:

| 420 | KPR račun | KPR `PDV_ODBITI` | KIR osnovica / PDV | Uticaj na PDV za uplatu |
|---|---|---|---|---|
| 0 | −1.000 / −1.200 | −200 | nema reda | +200 |
| 1 | −1.000 / −1.000 | 0 | −1.000 / **−200** | **−200** |

Uticaj je izveden: obračunati PDV minus odbitni PDV.

Povraćaj −2.000 bez PDV, 20 %, carinska osnovica −2.200, 420 = 1, prvi upis:

| Dobavljač | KPR račun | KPR PDV, sve kolone | KIR osnovica / PDV |
|---|---|---|---|
| van PDV | −2.000 / −2.400 | 0 | −2.000 / **−400** |
| strani, `PDV_SE_PLACA` = 0 | −2.200 / −2.200 | 0 | −2.000 / **−400** |

## Dokazi
`P_UPIS_U_KPR` 253–288, upis u KIR 1238–1246.

## Test na kopiji
Pročitati 420. Ako je 1, izlistati redove KIR čije zaglavlje ima tip 3 ili 23 i proveriti znak.
