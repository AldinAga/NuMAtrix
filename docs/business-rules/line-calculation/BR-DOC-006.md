# BR-DOC-006: Znak količine na povraćaju

- **Proces / tip dokumenta:** povraćaji: izlaz tipovi 4 i 37, ulaz tipovi 3 i 36; tip 11 uz parametar 240
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Izlaz (`RACUN`): ako je tip povraćaj, `IZ_PROSLE_GODINE` = 0 i `STORNO` = 0, svaka izmenjena količina različita od 0 postaje `IZLAZ` = −|`IZLAZ`|.
2. Ulaz (`KALKULACIJA`, `KALKULACIJA_DVA`): isto za `ULAZ`, pod istim uslovima. **Prazna vrednost (NULL) deluje kao 1:** ako je bilo koje od ta dva polja 1 ili prazno, znak se ne menja i povraćaj unet sa plusom ostaje pozitivan. Važi za tipove 3, 4, 36 i 37 (izvršeno, oba skupa). Isti uslov važi za unos preko pakovanja (tačke 5 i 6): tada paketi zadržavaju uneti znak. Kod tipa 11 (tačka 3) odlučuje samo `STORNO`. Isto navodi [BR-DOC-201](../claims/BR-DOC-201.md).
3. Tip 11 uz parametar 240 = 1: `ULAZ` postaje negativan. `RACUN` računa po `ULAZ` samo ako je `ULAZ` <> 0, inače po `IZLAZ`. `RACUN_DVA` uvek računa po `ULAZ`, i kad je 0.
4. Povraćaji 55, 57 (`RACUN`) i 56, 58 (`KALKULACIJA`) imaju posebnu oznaku i ne menjaju znak.
5. Unos preko pakovanja na izlazu ne koristi apsolutnu vrednost: broj paketa se množi sa −1, pa `IZLAZ` = paketi × komada u paketu. Druga izmena opet menja znak.
6. Unos preko pakovanja na ulazu: `KALKULACIJA` menja znak pre nego što iz pakovanja izračuna `ULAZ`, pa sve vrednosti računa sa znakom unetog broja. Zatim `KALKULACIJA_DVA` menja samo `ULAZ` u −|`ULAZ`|. Uz pozitivan broj pakovanja količina je negativna, a vrednosti i PDV pozitivni. Uz negativan broj sve je negativno. Sledeća izmena količine ili fakturne cene vraća ispravan znak.
7. Osim u tački 6, sve vrednosti reda imaju znak količine, a cene su pozitivne.
8. Tipovi 23 i 24 su u kodu označeni kao povraćaj, ali ih ne obrađuje nijedan od ovih trigera (BR-DOC-001), pa im se znak ne menja.

## Zaokruživanje
Bez dodatnog zaokruživanja; količina je na 4 decimale.

## Parametri
Parametar 240 = 1: tip 11 se knjiži kao negativan ulaz. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Tip 4, cene 100 / 120, 6 komada u paketu.

- `IZLAZ` = 5 → `IZLAZ` = -5.0000, `PROD_VRED_BEZ_P` = -500.0000, PDV = -100.0000.
- Isto, a `STORNO` ili `IZ_PROSLE_GODINE` je prazno ili 1 → `IZLAZ` = 5.0000, `PROD_VRED_BEZ_P` = 500.0000, PDV = 100.0000.
- `KOLICINA_U_PAKETIMA` = 2 → paketi -2.0000, `IZLAZ` = -12.0000.
- `KOLICINA_U_PAKETIMA` = -3 → paketi 3.0000, `IZLAZ` = 18.0000.

Ulaz, tip 3, fakturna 100 / 120, st = 20, 6 komada u paketu:

| Uneto | `ULAZ` | `FAK_VRED_BEZ_P` i `NAB_VRED_BEZ_P` | `PLACENI_PDV1` |
|---|---|---|---|
| `KOLICINA_U_PAKETIMA` = 2 | -12.0000 | 1200.0000 | 240.0000 |
| `KOLICINA_U_PAKETIMA` = -2 | -12.0000 | -1200.0000 | -240.0000 |
| `ULAZ` = 12 | -12.0000 | -1200.0000 | -240.0000 |

Tip 36 daje isto, ali uz broj 2 i `NAB_CENA_BEZ_P` = -100.0000.

Tip 11, 240 = 1, 79 = 1, kurs 117.2, `IZLAZ` = 5, `ULAZ` = 0: `PROD_VRED_BEZ_P` = 500.0000. Unos `FAKT_CENA_EURO_BEZ_PDV` = 1: cena 117.2000, a `PROD_VRED_BEZ_P` = 0.0000.

## Dokazi
`RACUN` 229–251, 257–329, 374–378; `RACUN_DVA` 190–194; `KALKULACIJA` 236–249, 494–530; `KALKULACIJA_DVA` 204–215. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji naći povraćaje sa pozitivnim `IZLAZ` i ulazne povraćaje gde `ULAZ` i `NAB_VRED_BEZ_P` nemaju isti znak. Proveriti da li su uneti preko pakovanja, i da li su `STORNO` ili `IZ_PROSLE_GODINE` prazni.

## Sumnja na grešku u postojećem kodu
1. Izlaz (tipovi 4, 37): kad korisnik unese negativan broj pakovanja, npr. ispravi prikazanu negativnu vrednost, povraćaj postaje prodaja (18 umesto -18). Pomera zalihu, prihod i PDV.
2. Ulaz (tipovi 3, 36): unos pozitivnog broja pakovanja daje negativnu količinu, a pozitivnu fakturnu i nabavnu vrednost i pozitivan ulazni PDV: 1200.0000 i 240.0000 umesto -1200.0000 i -240.0000. Pomera vrednost nabavke, vrednost zalihe i PDV.
3. Tip 11 uz 240 = 1: unos cene u valuti dok je količina u `IZLAZ`, a `ULAZ` = 0, briše sve prodajne vrednosti i PDV.
4. Povraćaj sa praznim `STORNO` ili `IZ_PROSLE_GODINE` povećava prodaju umesto da je umanji. Da li klijent ta polja uvek popuni, nije poznato.
