# BR-PRC-075: Popis u režimu promene nabavnih cena komisiona

- **Proces / tip dokumenta:** `POPIS`; tip 10; `ZAGLAVLJE.NAPOMENA` = „KOMISION - PROMENA NABAVNIH CENA”
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Red se računa kao nivelacija nabavne cene: stara = `FAK_CENA_*`, nova = `NAB_CENA_*`, q = `KOLICINA`. To rade samo grane iz tabele. Ostale (`ULAZ`, pakovanja, `PROD_*`, valuta) rade kao običan popis (BR-PRC-070): razlika = prodajna − nabavna, PDV na prodajnu vrednost, a marža ostaje od prethodnog obračuna.

1. D_SP = `NAB_VRED_SA_P` − q × `FAK_CENA_SA_P`; D_BP = `NAB_VRED_BEZ_P` − q × `FAK_CENA_BEZ_P`.
2. Osnovica, PDV, razlika i marža kao u BR-PRC-071 (modul 1, parametar 146).
3. Pri izmeni `NAB_CENA_*` nabavna vrednost je cena × `ULAZ`, a stara vrednost cena × `KOLICINA`.

| Izmena | Upisuje se |
|---|---|
| `NAB_CENA_*`, `NAB_VRED_*` | nabavne, razlika, PDV, marža. Za `NAB_CENA_SA_P` u modulu 1 razlika = −(q × `FAK_CENA_SA_P`) |
| `KOLICINA` | nabavne i fakturne vrednosti sa novom količinom, razlika. Obračunati PDV ostaje stari. Marža samo u modulu 1 uz 146 <> 1, sa starom količinom u deliocu |
| `MARZA` | nova `NAB_CENA_BEZ_P` = R4(`FAK_CENA_BEZ_P` × (1 + marža / 100)); vrednosti = cena × stara `KOLICINA`; razlika, PDV |
| `FAK_CENA_BEZ_P`, `FAK_CENA_SA_P` | nova `NAB_CENA_BEZ_P` = R4(nova fakturna × (1 + stara marža / 100)); razlika prema novoj fakturnoj, a PDV prema staroj. Marža = razlika prema staroj / (stara `KOLICINA` × nova fakturna cena) |

Naziv režima je iz koda; poslovno značenje nije potvrđeno.

## Zaokruživanje
R4 iznosi, R2 marža.

## Parametri
146. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
q: `KOLICINA` = 10, `ULAZ` = 0; fakturna 80 / 96, `NAB_CENA_BEZ_P` = 90, st = 20, modul 1, 146 = 0. Upisano: `NAB_VRED_BEZ_P` 0.0000, `VRED_RAZLIKA_U_CENI` = 0 − 960 = -960.0000, PDV -192.0000, `MARZA` -100.00. Sa istom količinom na obe strane razlika bi bila 1080 − 960 = 120.0000.

Redom na istom redu, `ULAZ` = `KOLICINA` = 10:

| Izmena | `NAB_VRED_BEZ_P` | Razlika | PDV | `MARZA` |
|---|---|---|---|---|
| `ULAZ` = 10, nabavna 80 | 800.0000 | 400.0000 | 240.0000 | 0.00 |
| `NAB_CENA_BEZ_P` = 90 | 900.0000 | 120.0000 | 24.0000 | 12.50 |
| `KOLICINA` = 12 | 1080.0000 | 144.0000 | 24.0000 | 15.00 |
| `NAB_CENA_SA_P` = 120 | 1000.0000 | -1152.0000 | 9.6000 | 4.17 |
| `FAK_CENA_BEZ_P` = 70 | 875.0280 | 42.0336 | -20.3933 | -10.12 |

U prvom redu razlika je prodajna − nabavna (1200 − 800), ne nivelacija.

## Dokazi
`POPIS` 151–159, 634–1000. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji naći dokumente sa ovom napomenom i proveriti da li je `ULAZ` = `KOLICINA`.

## Sumnja na grešku u postojećem kodu
Ako klijent popunjava samo `KOLICINA`, razlika i PDV su pogrešni. Kako klijent puni red: UNKNOWN.

Greške i kad su količine iste ili uneta druga kolona (vrednosti iz tabele u primeru):

1. `NAB_CENA_SA_P` u modulu 1 (790): umesto nove nabavne vrednosti koristi se prodajna promenljiva, koja je u toj grani 0. Razlika je cela stara vrednost sa minusom: -1152.0000 umesto 1200 − 1152 = 48.0000.
2. `KOLICINA`: obračunati PDV se izračuna, ali se ne upiše: 24.0000 umesto 28.8000. Nova razlika se deli starom količinom: 15.00 umesto 12.50.
3. `FAK_CENA_*`: razlika i PDV dolaze iz različitih starih cena, pa mogu imati suprotan znak (42.0336 i -20.3933). Marža meša obe: -101.9664 / 1008 = -10.12 %.
4. Izmena `ULAZ` posle nivelacije prepisuje razliku i PDV običnim obračunom popisa.
