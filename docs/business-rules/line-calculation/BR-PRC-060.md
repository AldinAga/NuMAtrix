# BR-PRC-060: Strana valuta u redu

- **Proces / tip dokumenta:** svi tipovi sa kursom; `FAKT_*_EURO_*`, `FAK_*_EURO_BEZRAB_*`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Kurs K = `ZAGLAVLJE.KURS`. Za `VALUTA_ID` > 2, ako postoji srednji kurs u `KURS_DNEVNIK` na datum dokumenta, K = taj kurs. `RACUN` koristi samo kurs iz zaglavlja.
2. Ako parametar 79 nije 1: K = 1 / K, odsečeno na 8 decimala. Znači: uz 79 = 1 u zaglavlju su dinari za jedinicu valute, inače obrnuto.
3. Cena u valuti = R4(cena u dinarima / K).
4. Vrednost u valuti: `RACUN` i `RACUN_DVA` R4(cena u valuti × q); `KALKULACIJA` R4(vrednost u dinarima / K); `NIVELACIJA` R4(vrednost / K zaokružen na 4 decimale).
5. Unos u valuti: cena u dinarima = R4(cena u valuti × K), pa dalje kao unos dinarske cene. Unos vrednosti prvo daje cenu u valuti.
6. Bez kursa kolone u valuti se ne menjaju.
7. Osvežavanje bruto kolona u valuti (`RACUN`):

| Izmena | `FAKT_CENA_EURO_BEZ_PDV` | `FAKT_CENA_EURO_SA_PDV` |
|---|---|---|
| količina, pakovanje | R4(CBP / K) | R4(CSP / K) |
| `PROD_CENA_BEZ_P` | c = R4(CBP / K) | R4(c × (1 + st/100)), iz zaokružene c |
| `PROD_CENA_SA_P` | R4(s × 100 / (100 + st)), iz zaokružene s | s = R4(CSP / K) |
| `PROD_VRED_BEZ_P`, `PROD_VRED_SA_P` | ostaje stara | ostaje stara |

   Uz staru cenu ostaju stare i `FAKT_VRED_EURO_*`. Neto kolone `FAK_*_EURO_BEZRAB_*` se osvežavaju pri svakom obračunu neto cene, pa i tada. Popis, nivelacija i kalkulacija osvežavaju kolone u valuti i posle unosa vrednosti.

Kolone u valuti prate: na izlazu prodajnu cenu, na ulazu fakturnu cenu (vrsta 58, u `RM_` 59: prodajnu), u popisu i nivelaciji prodajnu. U popisu unos u valuti upisuje istu cenu kao prodajnu, fakturnu i nabavnu.

## Zaokruživanje
K na 8 decimala, iznosi R4. Količnik sa kursom ima 12 decimala, pa rezultat veći od oko 9.2 miliona jedinica valute izaziva grešku prekoračenja (deljenje vrednosti u `KALKULACIJA`).

## Parametri
79. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
79 = 1, K = 117.2, st = 20, cena 100 / 120.

- Izlaz, q = 3: cena u valuti 0.8532 / 1.0239, vrednost 2.5596 / 3.0717. Unos cene u valuti 1: cena 117.2000 / 140.6400, vrednost 351.6000. Unos neto cene u valuti 0.9: neto 105.4800, `PROC_RAB1` = 10.00.
- Ulaz, q = 10, fakturna 80: cena u valuti 0.6826, vrednost R4(800 / 117.2) = 6.8259 (a ne 0.6826 × 10 = 6.8260).
- Izlaz, q = 7, unos `PROD_VRED_BEZ_P` = 1500: cena 214.2857, ali `FAKT_CENA_EURO_BEZ_PDV` ostaje 0.8532 i `FAKT_VRED_EURO_BEZ_PDV` 5.9724 (treba 1.8284 i 12.7988). Neto kolone su nove: 1.8284 i 12.7988. Zatim `IZLAZ` = 8: cena u valuti i dalje 0.8532, vrednost 6.8256.
- Izlaz, unos `PROD_CENA_BEZ_P` = 100: 0.8532 / 1.0238. Unos `PROD_CENA_SA_P` = 120: 0.8533 / 1.0239.
- 79 = 0, `KURS` = 0.0085: K = 117.64705882, cena 100.5 → 0.8543.

## Dokazi
`RACUN` 183–199, 711–752, 825–925, 1140–1201; `RACUN_DVA` 160–190, 674; `KALKULACIJA` 1165–1248; `NIVELACIJA` 164–190, 883–912; `POPIS` 168–226. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji pročitati parametar 79 i uporediti vrednost u valuti sa cena × q po tipovima dokumenta.

## Sumnja na grešku u postojećem kodu
Unos prodajne vrednosti na izlazu ne menja bruto cenu i vrednost u valuti. Bruto kolone ostaju stare, neto su nove, i to traje i posle izmene količine. Izlaz i ulaz različito računaju vrednost u valuti. `RACUN_DVA` 674 u završnom koraku ponovo čita samo kurs iz zaglavlja, pa se za treću valutu dve kolone mogu izračunati različitim kursom. Prekoračenje kod velikih iznosa je potvrđeno na test bazi.
