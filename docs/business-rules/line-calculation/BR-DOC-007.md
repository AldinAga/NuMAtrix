# BR-DOC-007: Odstupanja RM_DNEVNIK od DNEVNIK

- **Proces / tip dokumenta:** `RM_DNEVNIK` (blizanci svih osam trigera)
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Telo je isto, osim sledećeg:

| Triger | `DNEVNIK` | `RM_DNEVNIK` |
|---|---|---|
| svi | oznaka 0 pri pozivu pomoćnih rutina, tabele bez prefiksa | oznaka 1, tabele `RM_*` |
| `CENA_TARIFA` | tipovi 56, 58 su ulazni | tipovi 56, 58 su izlazni |
| `CENA_TARIFA`, tip 10 | bez 374/375: nabavna i fakturna cena = izabrana ulazna | nabavna = prosečna, fakturna = poslednja |
| `CENA_TARIFA`, parametar 116 | drugi poziv sa oznakom 0 | drugi poziv sa oznakom 100 |
| `CENA_TARIFA`, parametar 22 | vrste 4, 7, 9, 10, 13, 28, 30, 32, 33, 35, 45, 46, 233, 234, 254, 255, 308, 309, 711, 743 | vrste 28, 30, 32, 33, 35, 46, 234, 254, 308, 711 |
| `CENA_TARIFA`, planska cena | vrste 58, 59, 199 | vrste 58, 59, 198 |
| `RACUN`, `RACUN_DVA` | bez tipova 56, 58 | i tipovi 56, 58; količina iz `ULAZ` ako nije 0 |
| `RACUN` rabat na cenu sa PDV | vrste 309, 7, 233 | vrste 308, 30, 234 |
| `RACUN`, izmena vrednosti | neto = cena po formuli | ako je svih pet rabata 0, neto = bruto |
| `KALKULACIJA` | vrsta 58; cena sa PDV glavna za vrste 1, 6, 199 | vrsta 59; vrste 17, 29, 198 |
| `KALKULACIJA_DVA` | vrsta 58; bez provere delioca kod carinske osnovice | vrsta 59; delilac 0 se proverava |
| `NIVELACIJA` | vrsta 58 | vrsta 59 |

Posledica za tipove 56 i 58 postoji već pri prvom upisu reda. U `DNEVNIK` početna cena dolazi iz `P_IZRAC_CENU_ZA_ULAZ`, a `RACUN` se ne izvršava: neto vrednost ostaje 0, a red sa količinom u `IZLAZ` ima vrednosti 0. U `RM_DNEVNIK` cena dolazi iz `P_IZRAC_CENU_ZA_IZLAZ`; INSERT računa vrednosti iz `IZLAZ`, pa red sa količinom u `ULAZ` ima vrednosti 0 do prve izmene količine.

Posle toga, za `RM_` tipove 56 i 58: cene i rabat računa `RM_..._RACUN`, a maržu `RM_..._KALKULACIJA_DVA`.

## Zaokruživanje
Isto kao u osnovnom trigeru.

## Parametri
Parametri 22, 116, 374, 375. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Tip 56 (58 isto), ulazna cena 60 / 72, izlazna 100 / 120, st = 20, svi parametri 0:

| Korak | Kolona | `DNEVNIK` | `RM_DNEVNIK` |
|---|---|---|---|
| INSERT sa `ULAZ` = 5 | `PROD_CENA_BEZ_P` | 60.0000 | 100.0000 |
| | `PROD_VRED_BEZ_P` / `NAB_VRED_BEZ_P` | 300.0000 / 300.0000 | 0.0000 / 0.0000 |
| INSERT sa 0, zatim `ULAZ` = 5 | `PROD_VRED_BEZ_P` / `PROD_VRED_SA_P` | 300.0000 / 360.0000 | 500.0000 / 600.0000 |
| | `PROD_V_BEZRAB_BEZP` | 0.0000 | 500.0000 |
| | `OBRACUNATI_PDV1` | 60.0000 | 100.0000 |
| | `NAB_VRED_BEZ_P` | 300.0000 | 300.0000 |
| zatim `PROD_CENA_SA_P` = 180 | `PROD_VRED_BEZ_P` | 750.0000 | 750.0000 |
| | `PROD_V_BEZRAB_BEZP` | 0.0000 | 750.0000 |
| | `MARZA` | 150.00 | 0.00 |
| INSERT sa 0, zatim `IZLAZ` = 5 | `PROD_VRED_BEZ_P` / `NAB_VRED_BEZ_P` | 0.0000 / 0.0000 | 500.0000 / 300.0000 |

Izmena marže:

`RM_DNEVNIK`, tip 56, ulaz 5, prodajna 100 / 120, nabavna 60. Izmena `MARZA` = 30:

- `PROD_CENA_BEZ_P` = R4(60 × 1.30) = 78.0000, `PROD_VRED_BEZ_P` = 390.0000.
- `PROD_C_BEZRAB_BEZP` ostaje 100.0000: neto cena je veća od bruto cene.

## Dokazi
`RM_DNEVNIK_BIU0_CENA_TARIFA` 151, 269, 587, 708, 902; `RM_DNEVNIK_BIU0_RACUN` 136, 813; `RM_DNEVNIK_BIU0_RACUN_DVA` 127; `RM_DNEVNIK_BIU0_KALKULACIJA_DVA` 137. Poređeno skriptom, posle normalizacije prefiksa. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji naći `RM_` redove tipa 56 i 58 sa neto cenom većom od bruto cene.

## Sumnja na grešku u postojećem kodu
1. Isti red tipa 56 ili 58 ima različitu cenu, vrednost i PDV u početnom i konačnom skupu već od prvog upisa: 300 / 360 prema 500 / 600.
2. Neslaganje neto i bruto cene na `RM_` tipovima 56/58 posle izmene marže ili razlike u ceni.
