# BR-TAX-009: KPR: dobavljač van sistema PDV

- **Proces / tip dokumenta:** `STRANI` = 0, `U_PDVU` = 0
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. `RACUN_BEZ_PDV_DOBNEUPDV` = fakturna vrednost bez PDV − rabat 1 − 2 − 3.
2. `RACUN_SA_PDV_DOBNEUPDV` = fakturna vrednost sa PDV − rabat 1 − 2 − 3.
3. Plaćeni PDV, ako ga stavke imaju, ide u `PDV_NE_ODBITI`; `PDV_ODBITI` = 0.
4. 343 = 1: `OSLOBODJENE_NABAVKE` = iznos iz tačke 2.
5. 244 = 1: upisuju se i osnovice po stopama. Kod sadrži preračun iz bruto iznosa, ali pre njega stope postavlja na 0, pa je upisana osnovica nepromenjena.
6. PDV po stopama je uvek 0.

Ako partner nema upisanu vrednost `U_PDVU` (NULL), nijedna grana ne važi i red se ne upisuje.

## Zaokruživanje
`OSLOBODJENE_NABAVKE` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale.

## Parametri
244, 343.

## Primer
Nabavka 1.000 bez poreza, stopa 0: račun 1.000 / 1.000, ostalo 0.

Stavka greškom ima stopu 20 % (1.000 + 200), 343 = 1 i 244 = 1: račun 1.000 / 1.200, `PDV_NE_ODBITI` 200, oslobođene nabavke 1.200, osnovica opšte stope 1.000.

## Dokazi
`P_UPIS_U_KPR` 363–369, 481–509 (stope na 0: 508–509), 600–619 (izmena), 680–700 (unos).

## Test na kopiji
Naći nabavke od dobavljača van PDV sa PDV na stavkama i partnere bez vrednosti `U_PDVU`.
