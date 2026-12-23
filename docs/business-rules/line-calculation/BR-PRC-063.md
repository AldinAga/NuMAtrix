# BR-PRC-063: Zavisni troškovi nabavke

- **Proces / tip dokumenta:** `KALKULACIJA`, `KALKULACIJA_DVA`; `PROC_ZAVISNIH_TROSKOVA`, `VRED_ZAVISNIH_TROSKOVA`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Unos procenta: iznos = R4((`FAK_VRED_BEZ_P` − r1 − r2 − r3) × T), T = procenat / 100 odsečeno na 4 decimale.
2. Unos iznosa: procenat = R4(iznos × 100 / (`FAK_VRED_BEZ_P` − r1 − r2 − r3)).
3. Svaka druga izmena u `KALKULACIJA` (količina, cena, rabat): iznos = R4(`FAK_VRED_BEZ_P` × R2(procenat) / 100), bez odbijanja rabata. Zatim `KALKULACIJA_DVA` vidi promenjen iznos i po tački 2 računa novi procenat.
4. Trošak ulazi u nabavnu vrednost (BR-PRC-065). Rabati 4 i 5 se ne odbijaju u tačkama 1 i 2.

## Zaokruživanje
Iznos R4; procenat 4 decimale u koloni, ali 2 decimale kad ulazi u `P_IZRAC_RAB_OD_DOB`.

## Parametri
Nema parametara.

## Primer
q = 10, fakturna 100, rabat 10 %, `PROC_ZAVISNIH_TROSKOVA` = 5.

| Korak | Trošak | Procenat posle | `NAB_VRED_BEZ_P` |
|---|---|---|---|
| unos 5 % | 45.0000 | 5.0000 | 945.0000 |
| `ULAZ` = 10.0001 | 50.0005 | 5.5556 | 950.0095 |
| `ULAZ` = 10 | 55.6000 | 6.1778 | 955.6000 |
| `ULAZ` = 10.0001 | 61.8006 | 6.8667 | 961.8096 |

Treći red: 1000 × 5.56 / 100 = 55.6000; 55.6 × 100 / 900 = 6.1778.

## Dokazi
`KALKULACIJA_DVA` 260–282; `P_IZRAC_RAB_OD_DOB` 11, 169–171. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji: red sa rabatom i zavisnim troškom, tri puta izmeniti količinu tamo i nazad. Zatim po celoj bazi uporediti zbir troškova stavki sa troškom iz zaglavlja.

## Sumnja na grešku u postojećem kodu
Zavisni trošak raste pri svakoj izmeni reda sa rabatom, oko 1 / (1 − rabat) puta. Povećava nabavnu vrednost i vrednost zalihe, smanjuje maržu. Bez rabata odstupanje je samo zaokruživanje procenta na 2 decimale (3.3330 → 3.33).
