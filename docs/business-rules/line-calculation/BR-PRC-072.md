# BR-PRC-072: Nivelacija: unos marže, razlike i stare cene

- **Proces / tip dokumenta:** `NIVELACIJA`; tip 15
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
| Uneto | Obračun |
|---|---|
| `MARZA` | nova CBP = R4(stara cena bez PDV × (1 + marža / 100)); zatim BR-PRC-071 |
| `VRED_RAZLIKA_U_CENI`, modul 1 ili osnovica sa PDV | `PROD_VRED_SA_P` = stara vrednost sa PDV + razlika; ostalo po BR-PRC-050; B = uneta razlika |
| `VRED_RAZLIKA_U_CENI`, ostalo | `PROD_VRED_BEZ_P` = stara vrednost bez PDV + razlika; cene po BR-PRC-050; B = uneta razlika. `PROD_VRED_SA_P` se ne upisuje i ostaje stara |
| `PLANSKA_CENA_SA_PDV` | planska cena bez PDV; B = stara `PROD_VRED_*` − stara količina × stara cena; PDV iz B; `MARZA` = R2(B / (stara količina × planska cena) × 100) |
| `PROD_C_BEZRAB_BEZP` ili `PROD_C_BEZRAB_SAP` (stara cena) | nova CBP = R4(uneta stara cena bez PDV × (1 + stara marža / 100)); B = nova vrednost − stara količina × prethodna stara cena. `VRED_RAZLIKA_U_CENI` u modulu 1 = nova vrednost sa PDV − q × `PROD_C_BEZRAB_SAP` u trenutku obračuna: nova kad je uneta ta kolona, prethodna kad je uneta `PROD_C_BEZRAB_BEZP` |

Izmena fakturne ili nabavne cene menja samo te kolone i plaćeni PDV.

## Zaokruživanje
R4 iznosi, R2 marža. Cena × marža / 100 se odseca na 6 decimala pre sabiranja; vidi primer za negativnu maržu u BR-PRC-067.

## Parametri
146. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
q = 10, stara cena 100 / 120, st = 20, modul 1, 146 = 0.

- `MARZA` = 10: nova 110.0000 / 132.0000, razlika 120.0000, PDV 24.0000.
- `VRED_RAZLIKA_U_CENI` = 100: VSP 1300.0000, CSP 130.0000, CBP 108.3333, VBP 1083.3330, `MARZA` 8.33, PDV 20.0000.

Izmena stare cene, modul 2, q = 10, stara = nova = 120 / 144, marža 0: `PROD_C_BEZRAB_SAP` = 120 → stara i nova cena su 100.0000, a upisano `VRED_RAZLIKA_U_CENI` = -200.0000, PDV -40.0000, `MARZA` -20.00.

Zatim, modul 2, stara i nova cena 100 / 120, `VRED_RAZLIKA_U_CENI` = 100: `PROD_VRED_BEZ_P` = 1100.0000, cene 110.0000 / 132.0000, ali `PROD_VRED_SA_P` ostaje 1200.0000 (treba 1320.0000).

Unos `PLANSKA_CENA_SA_PDV` = 132 uz staru cenu 120 i novu 150 (marža 25.00): `MARZA` postaje 22.73; u modulu 1 `VRED_RAZLIKA_U_CENI` postaje -1200.0000.

## Dokazi
`NIVELACIJA` 641–688, 689–724, 726–774, 776–881. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji tražiti redove nivelacije gde je stara cena jednaka novoj, a razlika ili PDV nisu 0.

## Sumnja na grešku u postojećem kodu
1. Ispravka stare cene upisuje razliku i PDV koji ne postoje: stara i nova cena su iste, a razlika je -200.0000. U modulu 1 zavisi od unete kolone (146 = 0): unos `PROD_C_BEZRAB_SAP` = 120 daje razliku 0.0000 i PDV -48.0000; unos `PROD_C_BEZRAB_BEZP` = 100 daje razliku -240.0000 i PDV -48.0000, jer se razlika računa pre nego što se osveži stara cena sa PDV (`NIVELACIJA` 776–810).
2. Modul 1 uz 146 = 1: uneta razlika 100 (sa PDV) koristi se kao osnovica bez PDV, pa je PDV 20.0000 i `MARZA` 10.00, dok bi isti red po BR-PRC-071 dao 16.6666 i 8.33.
3. Unos `PLANSKA_CENA_SA_PDV` u modulu 1 (`NIVELACIJA` 647–686) upisuje `VRED_RAZLIKA_U_CENI` = −(q × stara cena sa PDV): za q = 10 i staru cenu 144 to je -1440.0000. Unos menja i `MARZA`, jer je delilac planska, a ne stara cena (675–687); to važi u svim modulima.
4. Kad je osnovica bez PDV i modul nije 1, unos razlike ne osvežava `PROD_VRED_SA_P` (740–757): 1200.0000 umesto 1320.0000. Vrednost ostaje pogrešna do sledeće izmene količine ili prodajne cene.
