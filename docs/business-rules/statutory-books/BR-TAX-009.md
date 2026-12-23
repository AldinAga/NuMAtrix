# BR-TAX-009: KPR: dobavljač van sistema PDV

- **Proces / tip dokumenta:** `STRANI` = 0, `U_PDVU` = 0
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. `RACUN_BEZ_PDV_DOBNEUPDV` = fakturna vrednost bez PDV − rabat 1 − 2 − 3.
2. `RACUN_SA_PDV_DOBNEUPDV` = fakturna vrednost sa PDV − rabat 1 − 2 − 3. Rabat je iznos **bez** PDV, pa je uz rabat i stopu različitu od 0 rezultat veći od osnovice i PDV zajedno (S-51).
3. Plaćeni PDV, ako ga stavke imaju, ide u `PDV_NE_ODBITI`; `PDV_ODBITI` = 0. Izuzetak: uz `PDV_SE_NE_MOZE_ODBITI` = 1 `PDV_NE_ODBITI` je **0**, a osnovice i PDV su u kolonama `*_NE_ODBITI` (S-45).
4. 343 = 1: `OSLOBODJENE_NABAVKE` = iznos iz tačke 2.
5. 244 = 1: upisuju se i osnovice po stopama. Kod sadrži preračun iz bruto iznosa, ali pre njega stope postavlja na 0, pa je upisana osnovica nepromenjena.
6. PDV po stopama je uvek 0.
7. `PDV_SE_PLACA`, `PDV_SE_MOZE_ODBITI` i 246 nemaju efekta. 343 i 244 deluju nezavisno jedan od drugog i od `PDV_SE_NE_MOZE_ODBITI`.

Ako partner nema upisanu vrednost `U_PDVU` (NULL), nijedna grana ne važi i red se ne upisuje.

## Zaokruživanje
`OSLOBODJENE_NABAVKE` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale.

## Parametri
244, 343.

## Primer
Nabavka 1.000 bez poreza, stopa 0: račun 1.000 / 1.000, ostalo 0.

Stavka greškom ima stopu 20 % (1.000 + 200), 343 = 1 i 244 = 1: račun 1.000 / 1.200, `PDV_NE_ODBITI` 200, oslobođene nabavke 1.200, osnovica opšte stope 1.000.

Sve kombinacije, 2.000 bez PDV, 20 %; račun je uvek 2.000 / 2.400:

| `PDV_SE_NE_MOZE_ODBITI` | 244 | `PDV_NE_ODBITI` | Osnovica | Osnovica / PDV `*_NE_ODBITI` |
|---|---|---|---|---|
| 0 | 0 | 400 | 0 | 0 / 0 |
| 0 | 1 | 400 | 2.000 | 0 / 0 |
| 1 | 0 | **0** | 0 | 2.000 / 400 |
| 1 | 1 | **0** | 2.000 | 2.000 / 400 |

U svakom redu `OSLOBODJENE_NABAVKE` je 2.400 uz 343 = 1, a 0 uz 343 = 0.

Fakturna 2.200, rabat 200, 20 %: račun 2.000 / **2.440**, `PDV_NE_ODBITI` 400.

## Dokazi
`P_UPIS_U_KPR` 363–369, 459–479 i 603 (redosled zbog kojeg je `PDV_NE_ODBITI` 0), 481–509 (stope na 0: 508–509), 600–619 (izmena), 680–700 (unos).

## Test na kopiji
Naći nabavke od dobavljača van PDV sa PDV na stavkama i partnere bez vrednosti `U_PDVU`.
