# BR-PRC-058: Promena količine i razlika u ceni na izlazu

- **Proces / tip dokumenta:** `RACUN`; izmena `IZLAZ`, `ULAZ`, `FAK_CENA_BEZ_P`, pakovanja
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Redom:

1. Znak i pakovanja (BR-DOC-006, BR-DOC-008).
2. Fakturna i nabavna vrednost iz nove cene bez PDV (BR-PRC-050).
3. Akcijska cena za količinu, ako je uključena (BR-PRC-059).
4. Prodajne vrednosti iz stare cene (BR-PRC-051), rabati (052), neto (054), PDV (057).
5. `VRED_RAZLIKA_U_CENI` = `PROD_VRED_BEZ_P` − `NAB_VRED_BEZ_P`. To je razlika pre rabata.
6. `FAKT_VRED_EURO_*` = `FAKT_CENA_EURO_*` × q.

`MARZA`, `PLANSKA_CENA_*` i `PROD_CENA_BEZ_P` se ne menjaju.

## Zaokruživanje
R4 na svakoj koloni.

## Parametri
240, 259, 260, 79. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Cene: prodajna 83.3333 / 100, nabavna 60 / 72, fakturna 58 / 69.6, p1 = 10, q = 7, st = 20: `PROD_VRED_BEZ_P` 583.3331, `VRED_RAB1` 58.3333, neto cena 75.0000 / 90.0000, neto vrednost 525.0000 / 630.0000, obračunati PDV 105.0000, `NAB_VRED_BEZ_P` 420.0000, plaćeni PDV 84.0000, `VRED_RAZLIKA_U_CENI` 163.3331.

## Dokazi
`RACUN` 254–517 (razlika: 512, 604). Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji uporediti `VRED_RAZLIKA_U_CENI` sa neto prodajna − nabavna za redove sa rabatom.

## Sumnja na grešku u postojećem kodu
Razlika u ceni ne uzima u obzir rabat: 163.3331 umesto stvarnih 525 − 420 = 105.0000. Izveštaj zarade koji sabira ovu kolonu precenjuje zaradu.
