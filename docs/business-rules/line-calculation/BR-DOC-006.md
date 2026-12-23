# BR-DOC-006: Znak količine na povraćaju

- **Proces / tip dokumenta:** povraćaji: tipovi 3, 4, 23, 24, 36, 37
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Izlaz (`RACUN`): ako je tip povraćaj, dokument nije iz prošle godine i nije storno, svaka izmenjena količina različita od 0 postaje `IZLAZ` = −|`IZLAZ`|.
2. Ulaz (`KALKULACIJA`, `KALKULACIJA_DVA`): isto za `ULAZ`, samo ako je `ZAGLAVLJE.STORNO` = 0.
3. Tip 11 uz parametar 240 = 1: obračun ide po koloni `ULAZ`, koja postaje negativna.
4. Povraćaji 55, 57 (`RACUN`) i 56, 58 (`KALKULACIJA`) imaju posebnu oznaku i ne menjaju znak.
5. Unos preko pakovanja na izlazu ne koristi apsolutnu vrednost: broj paketa se množi sa −1, pa `IZLAZ` = paketi × komada u paketu. Druga izmena opet menja znak.
6. Sve vrednosti reda dobijaju znak količine; cene ostaju pozitivne.

## Zaokruživanje
Bez dodatnog zaokruživanja; količina je na 4 decimale.

## Parametri
Parametar 240 = 1: tip 11 se knjiži kao negativan ulaz. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Tip 4, cene 100 / 120, 6 komada u paketu.

- `IZLAZ` = 5 → `IZLAZ` = -5.0000, `PROD_VRED_BEZ_P` = -500.0000, PDV = -100.0000.
- `KOLICINA_U_PAKETIMA` = 2 → paketi -2.0000, `IZLAZ` = -12.0000.
- `KOLICINA_U_PAKETIMA` = -3 → paketi 3.0000, `IZLAZ` = 18.0000.

## Dokazi
`RACUN` 229–251, 257–329; `KALKULACIJA` 246; `KALKULACIJA_DVA` 204–214. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji naći povraćaje sa pozitivnim `IZLAZ` i proveriti da li su uneti preko pakovanja.

## Sumnja na grešku u postojećem kodu
Kad korisnik na povraćaju ispravi broj paketa krenuvši od prikazane negativne vrednosti, povraćaj postaje prodaja (18 umesto -18). Pomera zalihu, prihod i PDV.
