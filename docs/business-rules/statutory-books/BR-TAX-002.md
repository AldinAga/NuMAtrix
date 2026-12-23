# BR-TAX-002: KIR, roba: strani i oslobođeni kupac

- **Proces / tip dokumenta:** `P_UPIS_U_KIR`; `STRANI` = 1 ili `NE_PLACA_PDV` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Važi kada je `PDV_SE_PLACA` ≠ 1. Ako je `PDV_SE_PLACA` = 1, važi opšti slučaj sa punim PDV.

| Kolona | Strani | Domaći oslobođen |
|---|---|---|
| `UK_NAKNADA_BEZ_P` | bez PDV | bez PDV |
| `UK_NAKNADA_SA_P` | bez PDV; sa PDV ako je 472 = 1 | bez PDV |
| `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` | samo osnovica nulte stope | bez PDV |
| `INO_POSEDUJE_PRAVO` | bez PDV | 0 |
| osnovice | 0; pune ako je 178 = 1 | 0 |
| PDV | 0 | 0 |

Stavke mogu imati obračunat PDV; knjiga ga ne prenosi. Izvoz, promet mesta u inostranstvu i druge vrste oslobođenja se ne razlikuju. Oslobođenje se uzima iz šifarnika partnera na dan knjiženja, ne iz dokumenta.

## Zaokruživanje
`OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale. Primer: 100,4567 oslobođeno daje naknadu 100,4567 i oslobođeno 100,46.

## Parametri
178, 472.

## Primer
Roba 1.000 bez PDV, stopa 20 % na stavci:

| Slučaj | Bez PDV | Sa PDV | Osnovica | PDV | Oslobođeno | Ino |
|---|---|---|---|---|---|---|
| strani | 1.000 | 1.000 | 0 | 0 | 0 | 1.000 |
| strani, 178 = 1 i 472 = 1 | 1.000 | 1.200 | 1.000 | 0 | 0 | 1.000 |
| oslobođeni | 1.000 | 1.000 | 0 | 0 | 1.000 | 0 |

## Dokazi
`P_UPIS_U_KIR` 339–342, 441–491 (izmena), 556–595 (unos).

## Test na kopiji
Izlistati račune stranih i oslobođenih kupaca sa PDV na stavkama različitim od 0 i uporediti sa naplaćenim iznosom.
