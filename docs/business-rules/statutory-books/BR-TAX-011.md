# BR-TAX-011: KPR: strani dobavljač i uvoz

- **Proces / tip dokumenta:** `STRANI` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Račun bez PDV i sa PDV su **isti iznos** V, u kolonama domaćeg dobavljača u PDV:
   - prvi upis: V = `CARINSKA_OSNOVICA`, uvek;
   - ponovno knjiženje: V = `CARINSKA_OSNOVICA` ako je 357 = 1, inače fakturna vrednost − rabati.
2. 178 = 1: `UVOZ_BEZ_PDV` = `UVOZ_SA_PDV` = fakturna vrednost − rabati. `UVOZ_PDV` je uvek 0.
3. `PDV_SE_PLACA` = 1: upisuju se osnovice, PDV po stopama i `PDV_ODBITI`. Inače su 0.
4. `PDV_SE_PLACA` = 1 i `PDV_SE_NE_MOZE_ODBITI` = 1: kolone za odbitak se vraćaju na pun iznos, a kolone osnovice i PDV `*_NE_ODBITI` ostaju popunjene. Isti PDV je na oba mesta. Uz `PDV_SE_PLACA` = 0 kolone za odbitak su 0, a `*_NE_ODBITI` ostaju popunjene. Zbirna kolona `PDV_NE_ODBITI` je u konačnom dokumentu 0, a u početnom ostaje ceo PDV.
5. 343 = 1 i `U_PDVU` = 0: `OSLOBODJENE_NABAVKE` = fakturna vrednost **sa PDV** − rabati, na 2 decimale. Važi za svaku kombinaciju ostalih polja. Strani dobavljač sa `U_PDVU` = 1 to ne dobija; ostala pravila su mu ista (S-44).
6. 244 i `PDV_SE_MOZE_ODBITI` nemaju efekta.
7. PDV plaćen carini kao zavisni trošak ide posebnim redom (BR-TAX-015).
8. Dokument bez partnera prolazi kroz ovu granu, jer uslov „strani = 0“ nije ispunjen kada je vrednost prazna (izvedeno, nije izvršeno).

## Zaokruživanje
`OSLOBODJENE_NABAVKE` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale.

## Parametri
178, 343, 357.

## Primer
Uvoz: faktura 1.000, carinska osnovica 1.100, 20 % na stavci (PDV 200):

| Slučaj | Račun bez / sa | `PDV_ODBITI` | Osnovica / PDV |
|---|---|---|---|
| prvi upis, 357 = 0 | 1.100 / 1.100 | 0 | 0 / 0 |
| ponovno knjiženje, 357 = 0 | **1.000 / 1.000** | 0 | 0 / 0 |
| `PDV_SE_PLACA` = 1, 178 = 1 | 1.100 / 1.100 | 200 | 1.000 / 200 |

U trećem slučaju `UVOZ_BEZ_PDV` = `UVOZ_SA_PDV` = 1.000. Ako je uz to `PDV_SE_NE_MOZE_ODBITI` = 1, PDV 200 stoji i u `PDV_OPSTA_STOPA` i u `PDV_OPSTA_STOPA_NE_ODBITI`; `PDV_NE_ODBITI` je 0 u konačnom, a 200 u početnom.

Faktura 2.000, carinska osnovica 2.200, 20 % na stavci, prvi upis; račun je uvek 2.200 / 2.200:

| `PDV_SE_PLACA` | `PDV_SE_NE_MOZE_ODBITI` | `PDV_ODBITI` | Osnovica / PDV | `*_NE_ODBITI` | `PDV_NE_ODBITI` konačni / početni |
|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 / 0 | 0 / 0 | 0 / 0 |
| 0 | 1 | 0 | 0 / 0 | 2.000 / 400 | 0 / 400 |
| 1 | 0 | 400 | 2.000 / 400 | 0 / 0 | 0 / 0 |
| 1 | 1 | **400** | 2.000 / 400 | 2.000 / 400 | 0 / 400 |

Uz 343 = 1 i `U_PDVU` = 0 svaki red dobija i `OSLOBODJENE_NABAVKE` = **2.400**, više od samog računa.

## Dokazi
`P_UPIS_U_KPR` 363–369 (343, bez provere da li je dobavljač strani), 511–518, 525–564 (551 vraća `PDV_NE_ODBITI` na 0; u početnom delu 1043–1067 toga nema), 635 (izmena), 716 (unos).

## Test na kopiji
Ponovo proknjižiti jedan uvoz na kopiji i uporediti račun. Izlistati uvoze kod kojih je račun različit od carinske osnovice.
