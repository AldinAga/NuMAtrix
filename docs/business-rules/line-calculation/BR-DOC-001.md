# BR-DOC-001: Redosled trigera i tip dokumenta

- **Proces / tip dokumenta:** svi dokumenti; `DNEVNIK` i `RM_DNEVNIK`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Trigeri rade pre upisa reda, redom po poziciji. Svaki prvo proverava `ISKLJUCI_SVE_TRIGERE` (BR-DOC-004), zatim tip dokumenta iz `VRSTA_DOKUMENTA.TIP_DOKUMENTA`. Izuzetak je `CENA_TARIFA`: ona pre svega izlazi ako je kolona `STORNO` samog reda = 1 (linija 103), pa takav red ne dobija početne cene. To nije `ZAGLAVLJE.STORNO`.

| Poz. | Triger | Tipovi dokumenta |
|---|---|---|
| 0 | `DNEVNIK_BI` (samo INSERT) | svi: dodeljuje `ID`, `TARIFA_ID`, `TARIFA_ULAZ_ID`, `CARINSKA_STOPA_ID` |
| 1 | `CENA_TARIFA` | ulazni 1, 3, 5, 10, 15, 27, 36, 56, 58, 62; izlazni 2, 4, 6, 11, 28, 37, 48, 55, 57, 63 |
| 2 | `RACUN` | 2, 4, 6, 11, 28, 37, 48, 49, 55, 57, 63 |
| 3 | `RACUN_DVA` | kao `RACUN` |
| 4 | `KALKULACIJA` | 1, 3, 5, 27, 36, 56, 58, 62 |
| 5 | `KALKULACIJA_DVA` | kao `KALKULACIJA` |
| 6 | `POPIS` | 10 |
| 7 | `NIVELACIJA` | 15; za sve tipove vraća `ZATVOREN` na 0 (BR-DOC-003) |

Tip 49 ima račun, ali nema početne cene. Tip koji nije u tabeli nema nikakav obračun u ovim trigerima. Poslovni nazivi tipova nisu izvedeni iz ID-a.

## Zaokruživanje
Nema iznosa.

## Parametri
Nema parametara.

## Primer
Unos stavke za artikal sa ulaznim uslovima: prodajna cena 100 / 120. Tip 2: `PROD_CENA_BEZ_P` = 100.0000. Tip 49: `PROD_CENA_BEZ_P` = 0.0000, jer `CENA_TARIFA` ne obrađuje tip 49. Tip 2 uz `STORNO` = 1 u redu: takođe 0.0000.

## Dokazi
`CENA_TARIFA` 103, 331, 689; `RACUN` 136; `RACUN_DVA` 127; `KALKULACIJA` 147; `KALKULACIJA_DVA` 128; `DNEVNIK_BI` 10. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Za svaki tip dokumenta na kopiji uneti stavku, pa zabeležiti koje kolone su popunjene.
