# BR-TAX-008: KPR: domaći dobavljač u sistemu PDV

- **Proces / tip dokumenta:** `P_UPIS_U_KPR`; `STRANI` = 0, `U_PDVU` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Redosled cele procedure:

1. Preskače se ako je `NE_TREBA_KNJIGA` = 1, ili ako napomena sadrži `KOMISION` ili `komision` a 367 = 0.
2. Zbirovi robe i usluga zajedno (BR-FIN-004).
3. Povraćaj dobavljaču (BR-TAX-014), poljoprivrednik (BR-TAX-010), tip 55 (BR-TAX-013), dobavljač van PDV (BR-TAX-009), avans, elektronska dopuna i storniranje (BR-TAX-012), neodbitni PDV, uvoz (BR-TAX-011).
4. Upis jednog reda.

| Kolona | Vrednost |
|---|---|
| `RACUN_BEZ_PDV_DOBUPDV` | fakturna vrednost bez PDV − rabat 1 − rabat 2 − rabat 3 |
| `RACUN_SA_PDV_DOBUPDV` | to + plaćeni PDV |
| `PDV_ODBITI` | plaćeni PDV |
| `OSNOVICA_*`, `PDV_*` | po stopama |
| `OSNOVICA_POLJ_STOPA`, `PDV_POLJ_STOPA` | samo ako stavke imaju poljoprivredni PDV (BR-TAX-010) |

Odbitak određuju **dva** polja zaglavlja:

| Polje = 1 | Efekat |
|---|---|
| `PDV_SE_NE_MOZE_ODBITI` | osnovice i PDV prelaze u kolone `*_NE_ODBITI`, a ukupan PDV u `PDV_NE_ODBITI` |
| `PDV_SE_MOZE_ODBITI` | PDV se upisuje kao 0 u `PDV_ODBITI` i po stopama. Osnovice ostaju. PDV nije ni u `PDV_NE_ODBITI`; vidi se samo kroz račun sa PDV |

Kada su oba polja 1, važi samo prvo: PDV je u kolonama `*_NE_ODBITI` i u `PDV_NE_ODBITI`. `PDV_SE_PLACA` i parametri 244 i 343 kod ovog dobavljača nemaju efekta. Druge napomene: BR-TAX-012.

Drugi red tabele je suprotan imenu polja i opisu u bazi, koji kaže da polje označava da se PDV može odbiti.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
367.

## Primer
Ulaz 1.000 − 100 rabat po 20 % i 500 po 10 %; plaćeni PDV 180 + 50:

| Slučaj | Račun | `PDV_ODBITI` | `PDV_NE_ODBITI` | Osnovice / PDV |
|---|---|---|---|---|
| obično | 1.400 / 1.630 | 230 | 0 | 900 / 180 i 500 / 50 |
| `PDV_SE_NE_MOZE_ODBITI` = 1 | 1.400 / 1.630 | 0 | 230 | u kolonama `*_NE_ODBITI` |
| `PDV_SE_MOZE_ODBITI` = 1 | 1.400 / 1.630 | 0 | 0 | 900 / 0 i 500 / 0 |
| oba polja = 1 | 1.400 / 1.630 | 0 | 230 | u kolonama `*_NE_ODBITI` |

## Dokazi
`P_UPIS_U_KPR` 210–218, 227–247, 459–479, 573–588 (izmena), 653–668 (unos); upis `P_UPIS_REDA_U_KPR`. Početni deo 731–1236.

## Test na kopiji
Izbrojati ulazne dokumente po vrednosti `PDV_SE_MOZE_ODBITI` i `PDV_SE_NE_MOZE_ODBITI`. Ako je prvo polje 1 na običnim nabavkama, uporediti sa prijavljenim odbitkom.
