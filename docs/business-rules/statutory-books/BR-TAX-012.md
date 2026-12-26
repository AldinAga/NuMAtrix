# BR-TAX-012: KPR: avans, storniranje i elektronska dopuna

- **Proces / tip dokumenta:** tip 62; napomene `STORNIRANJE PDV-A` i `ELEKTRONSKA DOPUNA`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. **Avans, tip 62:** osnovice 0, osim ako je 229 = 1. Račun i PDV ostaju.
2. **`STORNIRANJE PDV-A`** (tačna napomena, svaki tip): iznosi dobijaju suprotan znak. Kada je 229 = 0, osnovice, račun bez PDV, nabavna vrednost i prodajna vrednost bez PDV su 0, pa ostaje negativan PDV. `PRODAJNA_VREDNOST_SA_P` se ne poništava, samo menja znak. Izuzeci (S-47):
   - dobavljač sa `U_PDVU` = 0 i 343 = 1: `OSLOBODJENE_NABAVKE` ostaje **pozitivno**, za obe vrednosti 229;
   - strani dobavljač: račun je pri prvom upisu **pozitivna** carinska osnovica, a pri ponovnom negativna fakturna vrednost, ili 0 uz 229 = 0. Uz 357 = 1 ostaje carinska;
   - tip 55: znak se menja dva puta, pa PDV ostaje pozitivan.
3. **`ELEKTRONSKA DOPUNA`**, samo konačni dokument: `OSLOBODJENE_NABAVKE` = fakturna vrednost sa PDV − rabati; osnovice, PDV po stopama i `PDV_ODBITI` = 0. Početni dokument nema ovo pravilo i upisuje pun odbitak. Rabat se oduzima bez PDV (S-51). Izuzeci u konačnom (S-46):
   - strani dobavljač uz `PDV_SE_PLACA` = 1: `PDV_ODBITI` **ostaje pun**, bez osnovice i PDV po stopi;
   - `PDV_SE_NE_MOZE_ODBITI` = 1, domaći dobavljač u PDV: `PDV_NE_ODBITI` ostaje pun, a kolone `*_NE_ODBITI` su 0;
   - dobavljač van PDV: i `PDV_NE_ODBITI` je 0, pa PDV sa stavki nije ni u jednoj koloni PDV.
4. Oznake `PDV_SE_NE_MOZE_ODBITI` i `PDV_SE_MOZE_ODBITI` se primenjuju posle ovih pravila (BR-TAX-008, 009, 011).

Storno nema vezu sa originalnim avansom ni sa konačnim računom.

## Zaokruživanje
`OSLOBODJENE_NABAVKE` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale.

## Parametri
229, 343, 357.

## Primer
1.000 bez PDV, 20 %, 229 = 0:

| Slučaj | Račun bez / sa | `PDV_ODBITI` | Osnovica / PDV |
|---|---|---|---|
| avans | 1.000 / 1.200 | 200 | 0 / 200 |
| storniranje avansa | 0 / −200 | −200 | 0 / −200 |
| elektronska dopuna, konačni | 1.000 / 1.200 | 0 | 0 / 0, oslobođene nabavke 1.200 |
| elektronska dopuna, početni | 1.000 / 1.200 | 200 | 1.000 / 200 |

Izuzeci, 2.000 bez PDV, 20 %, carinska osnovica 2.200, konačni dokument, 229 = 0:

| Slučaj | Račun bez / sa | `PDV_ODBITI` | `PDV_NE_ODBITI` | Osnovica / PDV | Oslobođene nabavke |
|---|---|---|---|---|---|
| storniranje, van PDV, 343 = 1 | 0 / 0 | 0 | −400 | 0 / 0 | **2.400** |
| isto, 229 = 1 | −2.000 / −2.400 | 0 | −400 | 0 / 0 | **2.400** |
| storniranje, strani, plaća se, prvi upis | **2.200 / 2.200** | −400 | 0 | 0 / −400 | 0 |
| isto, ponovo | 0 / 0 | −400 | 0 | 0 / −400 | 0 |
| storniranje, tip 55, domaći u PDV | 0 / 400 | 400 | 0 | 0 / 400 | 0 |
| dopuna, strani, plaća se | 2.200 / 2.200 | **400** | 0 | 0 / 0 | 2.400 |
| dopuna, strani, ne plaća se | 2.200 / 2.200 | 0 | 0 | 0 / 0 | 2.400 |
| dopuna, domaći u PDV, ne može se odbiti | 2.000 / 2.400 | 0 | **400** | 0 / 0 | 2.400 |
| dopuna, van PDV | 2.000 / 2.400 | 0 | **0** | 0 / 0 | 2.400 |

Dopuna, fakturna 2.200, rabat 200: račun 2.000 / 2.400, oslobođene nabavke **2.440**.

## Dokazi
`P_UPIS_U_KPR` 363–369 (oslobođene nabavke pre promene znaka), 372–386, 389–407 (plaćeni PDV nije poništen, samo kopija), 409–457, 539–551 i 716 (strani). Odsustvo dopune u početnom delu: poređenje polovina skriptom.

## Test na kopiji
Za jedan avans dobavljaču pratiti: avans, storniranje i konačni račun. Uporediti zbir PDV sa PDV konačnog računa i zabeležiti razliku. Šta je ispravno potvrđuje računovođa.
