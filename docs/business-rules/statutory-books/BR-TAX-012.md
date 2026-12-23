# BR-TAX-012: KPR: avans, storniranje i elektronska dopuna

- **Proces / tip dokumenta:** tip 62; napomene `STORNIRANJE PDV-A` i `ELEKTRONSKA DOPUNA`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. **Avans, tip 62:** osnovice 0, osim ako je 229 = 1. Račun i PDV ostaju.
2. **`STORNIRANJE PDV-A`** (tačna napomena, svaki tip): svi iznosi dobijaju suprotan znak. Kada je 229 = 0, osnovice i račun bez PDV su 0, pa ostaje samo negativan PDV.
3. **`ELEKTRONSKA DOPUNA`**, samo konačni dokument: `OSLOBODJENE_NABAVKE` = fakturna vrednost sa PDV − rabati; osnovice, PDV i `PDV_ODBITI` = 0. Početni dokument nema ovo pravilo i upisuje pun odbitak.

Storno nema vezu sa originalnim avansom ni sa konačnim računom.

## Zaokruživanje
`OSLOBODJENE_NABAVKE` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale.

## Parametri
229.

## Primer
1.000 bez PDV, 20 %, 229 = 0:

| Slučaj | Račun bez / sa | `PDV_ODBITI` | Osnovica / PDV |
|---|---|---|---|
| avans | 1.000 / 1.200 | 200 | 0 / 200 |
| storniranje avansa | 0 / −200 | −200 | 0 / −200 |
| elektronska dopuna, konačni | 1.000 / 1.200 | 0 | 0 / 0, oslobođene nabavke 1.200 |
| elektronska dopuna, početni | 1.000 / 1.200 | 200 | 1.000 / 200 |

## Dokazi
`P_UPIS_U_KPR` 372–386, 389–407, 409–457. Odsustvo dopune u početnom delu: poređenje polovina skriptom.

## Test na kopiji
Za jedan avans dobavljaču pratiti: avans, storniranje i konačni račun. Uporediti zbir PDV sa PDV konačnog računa i zabeležiti razliku. Šta je ispravno potvrđuje računovođa.
