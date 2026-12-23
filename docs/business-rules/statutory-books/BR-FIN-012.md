# BR-FIN-012: KID, roba

- **Proces / tip dokumenta:** `P_UPIS_U_KID`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Značenje skraćenice KID nije navedeno u bazi. Kolone su iste kao u KIR. Redom:

1. Zbirovi robe i osnovice po opštoj i posebnoj stopi (BR-FIN-004). Nulta stopa se ne izdvaja.
2. Kupac je strani, ili je domaći sa `NE_PLACA_PDV` = 1:
   - osnovice 0, osim ako je 178 = 1; PDV 0;
   - `OSLOB_PROMETA_SA_PRAVOM_NA_ODB`, `INO_POSEDUJE_PRAVO` i `UK_PROMET_SA_PRAVOM_NA_ODBITAK` = naknada bez PDV;
   - `UK_NAKNADA_SA_P` = naknada bez PDV, ili sa PDV ako je 472 = 1. **Samo za strane**; za oslobođenog domaćeg ostaje 0.
3. Inače: puna naknada, osnovice i PDV.
4. Postojeći red se broji samo po `ZAGLAVLJE_ID`, a menja se samo red sa `RED_USLUGA` = 0. Ako dokument u KID ima samo red usluga, red robe se **ne unosi i ne menja** (S-35). To stanje nastaje ako je procedura za usluge pozvana sama ili je red robe obrisan.
5. Poziva se `P_UPIS_U_KID_USLUGA`.

Za razliku od KIR, KID ne gleda: `NE_TREBA_KNJIGA`, `PDV_SE_PLACA`, `PDV_SE_MOZE_ODBITI`, avans (tip 63), region i napomene.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
178, 472.

## Primer
| Slučaj | Bez PDV | Sa PDV | Osnovica / PDV | Oslobođeno | Ino |
|---|---|---|---|---|---|
| 1.000 − 100 po 20 % i 500 po 10 % | 1.400 | 1.630 | 900 / 180 i 500 / 50 | 0 | 0 |
| strani kupac, 1.000 | 1.000 | 1.000 | 0 / 0 | 1.000 | 1.000 |
| oslobođeni domaći, 1.000 | 1.000 | **0** | 0 / 0 | 1.000 | **1.000** |

Dokument sa robom 1.000 i uslugom 1.000 (20 %), u KID postoji samo red usluge 1.000 / 1.200. Posle knjiženja robe i dalje postoji samo taj jedan red. Nedostaje osnovica 1.000 i PDV 200. Isto je u početnom delu.

## Dokazi
`P_UPIS_U_KID` 88–105, 111–114 i 272–275 (brojanje), 153–154 i 173 (uslov izmene), 117–137, 158, 178–198, 218, 398 (usluge). Početni deo 236–397 je isti.

## Test na kopiji
Utvrditi u kom slučaju klijent zove KID i ima li tabela redove. Ako ima, uporediti red oslobođenog kupca sa KIR i naći dokumente koji imaju samo red usluga, a na stavkama imaju robu.
