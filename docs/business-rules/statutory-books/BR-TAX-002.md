# BR-TAX-002: KIR, roba: strani i oslobođeni kupac

- **Proces / tip dokumenta:** `P_UPIS_U_KIR`; `STRANI` = 1 ili `NE_PLACA_PDV` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Važi kada je `PDV_SE_PLACA` ≠ 1, osim za region 3 uz 134 = 1 i `PDV_SE_MOZE_ODBITI` = 0. U ta dva slučaja važi opšti upis sa punim PDV (BR-TAX-001, grane a i c), uz jednu razliku: oslobođeni domaći zadržava ceo promet i u koloni oslobođenog (S-42).

| Kolona | Strani | Domaći oslobođen |
|---|---|---|
| `UK_NAKNADA_BEZ_P` | bez PDV | bez PDV |
| `UK_NAKNADA_SA_P` | bez PDV; sa PDV ako je 472 = 1 | bez PDV |
| `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` | samo osnovica nulte stope | bez PDV |
| isto, uz napomenu iz BR-TAX-005 ili 006 | iznos iz te kartice | iznos iz te kartice |
| `INO_POSEDUJE_PRAVO` | bez PDV | 0 |
| osnovice | 0; pune ako je 178 = 1 | 0 |
| PDV | 0 | 0 |

Kupac koji je i strani i oslobođen ide kao strani. `PDV_SE_MOZE_ODBITI` u ovoj grani nema efekta. Kod stranog kupca osnovica nulte stope stoji i u `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` i u `INO_POSEDUJE_PRAVO`.

Stavke mogu imati obračunat PDV; knjiga ga ne prenosi. Izvoz, promet mesta u inostranstvu i druge vrste oslobođenja se ne razlikuju. Oslobođenje se uzima iz šifarnika partnera na dan knjiženja, ne iz dokumenta.

## Zaokruživanje
`OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale. Primer: 100,4567 oslobođeno daje naknadu 100,4567 i oslobođeno 100,46.

## Parametri
134, 178, 472.

## Primer
Roba 1.000 bez PDV, stopa 20 % na stavci:

| Slučaj | Bez PDV | Sa PDV | Osnovica | PDV | Oslobođeno | Ino |
|---|---|---|---|---|---|---|
| strani | 1.000 | 1.000 | 0 | 0 | 0 | 1.000 |
| strani, 178 = 1 i 472 = 1 | 1.000 | 1.200 | 1.000 | 0 | 0 | 1.000 |
| oslobođeni | 1.000 | 1.000 | 0 | 0 | 1.000 | 0 |

Sve kombinacije statusa i `PDV_SE_PLACA`, roba 2.000 bez PDV, 20 %, bez napomene, 178 = 472 = 0:

| Kupac | `PDV_SE_PLACA` | Bez / sa PDV | Osnovica / PDV | Oslobođeno | Ino |
|---|---|---|---|---|---|
| strani | 0 | 2.000 / 2.000 | 0 / 0 | 0 | 2.000 |
| strani | 1 | 2.000 / 2.400 | 2.000 / 400 | 0 | 0 |
| oslobođeni | 0 | 2.000 / 2.000 | 0 / 0 | 2.000 | 0 |
| oslobođeni | 1 | 2.000 / 2.400 | 2.000 / 400 | **2.000** | 0 |
| oslobođeni, `PDV_SE_MOZE_ODBITI` = 1 | 1 | 2.000 / 2.400 | 2.000 / 0 | **2.000** | 0 |
| strani, region 3, 134 = 1 | 0 ili 1 | 2.000 / 2.400 | 2.000 / 400 | 0 | 0 |
| oslobođeni, region 3, 134 = 1 | 0 ili 1 | 2.000 / 2.400 | 2.000 / 400 | **2.000** | 0 |

Domaći kupac koji nije oslobođen ide kao u BR-TAX-001 za obe vrednosti `PDV_SE_PLACA`. Usluge: iste vrednosti pri prvom upisu; ponovno knjiženje je u BR-TAX-003.

## Dokazi
`P_UPIS_U_KIR` 339–351 (oslobođeno), 417 i 542 (region 3, pre provere kupca), 441–491 (izmena), 556–595 (unos).

## Test na kopiji
Izlistati redove gde su popunjeni i osnovica i oslobođeno, a dokument nema stavke po nultoj stopi. Izlistati račune stranih i oslobođenih kupaca sa PDV na stavkama različitim od 0 i uporediti sa naplaćenim iznosom.
