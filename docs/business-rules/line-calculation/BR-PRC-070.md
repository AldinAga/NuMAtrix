# BR-PRC-070: Red popisa

- **Proces / tip dokumenta:** `POPIS`; tip 10
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Isti obrazac kao BR-PRC-050 za sve tri cene, uz q = `ULAZ`.

| Uneto | Menja se |
|---|---|
| `ULAZ`, pakovanja, cena ili vrednost u valuti | sve vrednosti (fakturna, nabavna, prodajna), plaćeni i obračunati PDV, razlika |
| `FAK_CENA_*`, `FAK_VRED_*` | samo fakturne kolone |
| `PROD_CENA_*`, `PROD_VRED_*` | prodajne kolone, obračunati PDV, valuta, razlika |
| `NAB_CENA_*`, `NAB_VRED_*` | nabavne kolone, plaćeni PDV, razlika |
| `MARZA` | CBP = R4(stara nabavna × (1 + marža / 100)), zatim prodajne kolone; osnovica PDV-a = `PROD_VRED_BEZ_P` − stari `ULAZ` × stara `PLANSKA_CENA_BEZ_PDV` |

`OBRACUNATI_PDVi` = R4(`PROD_VRED_BEZ_P` × stopa i / 100). `PLACENI_PDVi` = R4(`NAB_VRED_BEZ_P` × stopa i / 100). `VRED_RAZLIKA_U_CENI` = `PROD_VRED_BEZ_P` − `NAB_VRED_BEZ_P`. `MARZA` se ne osvežava posle izmene cene.

Odstupanje od ostalih trigera: grane `PROD_VRED_BEZ_P`, `FAK_CENA_SA_P`, `FAK_VRED_*` i `MARZA` koriste staru količinu, ostale novu.

## Zaokruživanje
R4. Nabavna × marža / 100 se odseca na 6 decimala pre sabiranja (BR-PRC-067).

## Parametri
207, 208, 209, 79. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
st = 20, q = 12, nabavna 80, prodajna 120 / 144.

- `PROD_CENA_SA_P` = 149.99: CBP 124.9917, VBP 1499.9004, VSP 1799.8800, obračunati PDV 299.9801, razlika 539.9004.
- `NAB_VRED_SA_P` = 1000: CSP 83.3333, CBP 69.4444, VBP 833.3328, plaćeni PDV 166.6666.
- zatim `MARZA` = 25: CBP 86.8055, CSP 104.1666, VBP 1041.6660, razlika 208.3332.

## Dokazi
`POPIS` 104–148, 205–631. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Ponoviti na kopiji. Proveriti da li je `MARZA` u popisu ikad različita od 0.

## Sumnja na grešku u postojećem kodu
Obračun PDV-a kod unosa marže odbija plansku vrednost; ostale grane to ne rade. Ako je planska cena popunjena, PDV zavisi od toga koje je polje uneto.
