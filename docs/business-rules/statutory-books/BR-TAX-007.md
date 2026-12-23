# BR-TAX-007: Povraćaj kupca: KIR ili KPR

- **Proces / tip dokumenta:** tip 4 i 24
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. 421 = 0 i napomena nije `NOVI PROMET`: red u KIR sa znakom stavki. Povraćaj umanjuje KIR ako su stavke u minusu.
2. 421 = 1: u KIR ostaju naknade, ali su osnovice i PDV robe 0. `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se ne prenosi i ostaje u KIR. Osnovice i PDV robe se sa **promenjenim znakom** upisuju u KPR.
3. Napomena tačno `NOVI PROMET` i 421 = 0: KIR se ne upisuje (ni usluge), samo KPR.
4. Red u KPR:
   - `RACUN_BEZ_PDV_DOBUPDV` i `RACUN_SA_PDV_DOBUPDV` = −**nabavna** vrednost;
   - osnovice i PDV po stopama = −vrednosti iz prodaje;
   - `PDV_ODBITI` = −(PDV opšte + PDV opšte + PDV posebne);
   - kupac sa `U_PDVU` ≠ 1, domaći ili strani, i 343 = 1: osnovice i PDV 0, `OSLOBODJENE_NABAVKE` = −nabavna vrednost sa PDV;
   - status kupca (strani, oslobođen) i `PDV_SE_PLACA` se **ne gledaju**. PDV sa stavki ide u KPR i kada ga KIR za tog kupca nikada nije sadržao (S-49).
5. Usluge ne prelaze u KPR. Uz 421 = 1 ostaju u KIR sa punim PDV.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
343, 421.

## Primer
Povraćaj robe −1.000 po 20 % (nabavno −600) i −500 po 10 % (nabavno −300), 421 = 1:

| Knjiga | Kolone |
|---|---|
| KIR | naknada −1.500 / −1.750, osnovice 0, PDV 0 |
| KPR | račun 900 / 1.050; osnovice 1.000 i 500; PDV 200 i 50; `PDV_ODBITI` **450** |

Zbir PDV po stopama je 250. Upisano je 450, jer se PDV opšte stope računa dva puta.

Isto bez 421, samo stavka −1.000: KIR osnovica −1.000, PDV −200.

Kupac van PDV, 421 = 1, samo stavka −1.000: uz 343 = 0 `PDV_ODBITI` je 400 (dupli PDV od 200). Uz 343 = 1 `PDV_ODBITI`, osnovica i PDV su 0, a `OSLOBODJENE_NABAVKE` 720.

Povraćaj −2.000 po 20 %, nabavno −900, 421 = 1, `PDV_SE_PLACA` = 0:

| Kupac | KIR: naknada, oslobođeno, ino | KPR: osnovica / PDV | `PDV_ODBITI` | `OSLOBODJENE_NABAVKE` |
|---|---|---|---|---|
| oslobođeni domaći | −2.000 / −2.000, −2.000, 0 | 2.000 / 400 | **800** | 0 |
| strani, 343 = 0 | −2.000 / −2.000, 0, −2.000 | 2.000 / 400 | **800** | 0 |
| strani sa `U_PDVU` = 0, 343 = 1 | −2.000 / −2.000, 0, −2.000 | 0 / 0 | 0 | 1.080 |

## Dokazi
`P_UPIS_U_KIR` 354–403 (izbor), 385–386 (nabavna vrednost), 387–405 (343), 407–410 i 1092–1104 (upis i pozivi); zbir PDV u pozivu na 1104.

## Test na kopiji
Pročitati 421. Ako je 1, za sve povraćaje uporediti `PDV_ODBITI` sa zbirom PDV po stopama u KPR.
