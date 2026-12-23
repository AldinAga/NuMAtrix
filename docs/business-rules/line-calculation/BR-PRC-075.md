# BR-PRC-075: Popis u režimu promene nabavnih cena komisiona

- **Proces / tip dokumenta:** `POPIS`; tip 10; `ZAGLAVLJE.NAPOMENA` = „KOMISION - PROMENA NABAVNIH CENA”
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Red se posle običnog obračuna (BR-PRC-070) dodatno računa kao nivelacija nabavne cene: stara = `FAK_CENA_*`, nova = `NAB_CENA_*`, q = `KOLICINA`.

1. D_SP = `NAB_VRED_SA_P` − q × `FAK_CENA_SA_P`; D_BP = `NAB_VRED_BEZ_P` − q × `FAK_CENA_BEZ_P`.
2. Osnovica, PDV, razlika i marža kao u BR-PRC-071 (modul 1, parametar 146).
3. Pri izmeni `NAB_CENA_*` nabavna vrednost je cena × `ULAZ`, a stara vrednost cena × `KOLICINA`.

Naziv režima je iz koda; poslovno značenje nije potvrđeno.

## Zaokruživanje
R4 iznosi, R2 marža.

## Parametri
146. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
q: `KOLICINA` = 10, `ULAZ` = 0; fakturna 80 / 96, `NAB_CENA_BEZ_P` = 90, st = 20, modul 1, 146 = 0. Upisano: `NAB_VRED_BEZ_P` 0.0000, `VRED_RAZLIKA_U_CENI` = 0 − 960 = -960.0000, PDV -192.0000, `MARZA` -100.00. Sa istom količinom na obe strane razlika bi bila 1080 − 960 = 120.0000.

## Dokazi
`POPIS` 151–159, 634–1000. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji naći dokumente sa ovom napomenom i proveriti da li je `ULAZ` = `KOLICINA`.

## Sumnja na grešku u postojećem kodu
Ako klijent popunjava samo `KOLICINA`, razlika i PDV su pogrešni. Uz to, izmena `NAB_CENA_SA_P` (790) za razliku koristi prodajnu umesto nabavne vrednosti. Kako klijent puni red: UNKNOWN.
