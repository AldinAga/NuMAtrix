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
4. `PDV_SE_PLACA` = 1 i `PDV_SE_NE_MOZE_ODBITI` = 1: kolone za odbitak se vraćaju na pun iznos, a kolone osnovice i PDV `*_NE_ODBITI` ostaju popunjene. Isti PDV je na oba mesta. Zbirna kolona `PDV_NE_ODBITI` je u konačnom dokumentu 0, a u početnom ostaje ceo PDV.
5. PDV plaćen carini kao zavisni trošak ide posebnim redom (BR-TAX-015).
6. Dokument bez partnera prolazi kroz ovu granu, jer uslov „strani = 0“ nije ispunjen kada je vrednost prazna (izvedeno, nije izvršeno).

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
178, 357.

## Primer
Uvoz: faktura 1.000, carinska osnovica 1.100, 20 % na stavci (PDV 200):

| Slučaj | Račun bez / sa | `PDV_ODBITI` | Osnovica / PDV |
|---|---|---|---|
| prvi upis, 357 = 0 | 1.100 / 1.100 | 0 | 0 / 0 |
| ponovno knjiženje, 357 = 0 | **1.000 / 1.000** | 0 | 0 / 0 |
| `PDV_SE_PLACA` = 1, 178 = 1 | 1.100 / 1.100 | 200 | 1.000 / 200 |

U trećem slučaju `UVOZ_BEZ_PDV` = `UVOZ_SA_PDV` = 1.000. Ako je uz to `PDV_SE_NE_MOZE_ODBITI` = 1, PDV 200 stoji i u `PDV_OPSTA_STOPA` i u `PDV_OPSTA_STOPA_NE_ODBITI`; `PDV_NE_ODBITI` je 0 u konačnom, a 200 u početnom.

## Dokazi
`P_UPIS_U_KPR` 511–518, 525–564 (551 vraća `PDV_NE_ODBITI` na 0; u početnom delu 1043–1067 toga nema), 635 (izmena), 716 (unos).

## Test na kopiji
Ponovo proknjižiti jedan uvoz na kopiji i uporediti račun. Izlistati uvoze kod kojih je račun različit od carinske osnovice.
