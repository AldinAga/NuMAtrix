# BR-INV-004: Poslednja ulazna cena i marže

| Polje | Sadržaj |
|---|---|
| Proces | Potpuni preračun: `NABAVNA_CENA_*`, `FAKTURNA_CENA_*`, `PROD_CENA_*`, `POSLEDNJA_ULAZNA_MARZA`, `PROSECNA_ULAZNA_MARZA` |
| Status | HYPOTHESIS |
| Odluka | nije doneta |

## Pravilo: izbor dokumenta

1. Među dokumentima artikla u objektu naći najveći `DATUM_DOKUMENTA`.
2. Među dokumentima tog datuma uzeti najveći `ID` zaglavlja.
3. Uzeti jednu njegovu stavku tog artikla (`ROWS 1` bez `ORDER BY`). Ako ih je više, izbor nije određen.

Preskaču se zaglavlja čija `NAPOMENA` sadrži tekst `IZLAZNA NIVELACIJA`. Isti postupak se izvodi dva puta:

| Prolaz | Tipovi dokumenta | Puni |
|---|---|---|
| Prvi | 1, 5, 10, 15, 56, 58 | nabavnu, fakturnu i prodajnu |
| Drugi | 1, 5, 10, 56, 58 | nabavnu i fakturnu (prepisuje prvi prolaz), tip i maržu |

Komentar u kodu navodi da drugi prolaz izostavlja nivelacije, dakle tip 15. Prodajna cena zato može doći iz nivelacije, a nabavna ne. Ako drugi prolaz ne nađe red, ostaju cene iz prvog. Ako nijedan ne nađe red, cene su 0.

**Razlika skupova.** Kada postoji objekat za rezervacije `R`, `RM_` u oba prolaza traži `INT_OBJEKAT_ID <> R`. Konačni skup u drugom prolazu traži `INT_OBJEKAT_ID = R`. Ako takvog dokumenta nema, ostaju cene iz prvog prolaza, a poslednja marža je NULL.

## Pravilo: marže

`POSLEDNJA_ULAZNA_MARZA` je `MARZA` nađene stavke. Samo za tip 10 (popis, prema komentaru), kada je marža 0 ili NULL i nabavna cena veća od nule, računa se `100 × (prodajna - nabavna) / nabavna`, bez poreza.

`PROSECNA_ULAZNA_MARZA = 100 × (Σ PROD_VRED_BEZ_P - Σ NAB_VRED_BEZ_P) / Σ NAB_VRED_BEZ_P`, po **svim** stavkama, i ulaznim i izlaznim. U `Σ NAB_VRED_BEZ_P` korekcija iz BR-INV-005 ulazi dva puta.

Ako je apsolutna vrednost 1000 ili više, upisuje se 999. Bez nabavne vrednosti prosečna marža je 0, a poslednja je NULL ako nema ulaza.

## Zaokruživanje

Cene se prepisuju. Marže se upisuju u `DECIMAL(5,2)`.

## Dokazi

| Deo | `RM_` | Konačni |
|---|---|---|
| Prosečna marža | 253–266 | od 964 |
| Prvi prolaz | 267–344 | od 978 |
| Drugi prolaz | 345–422 | od 1056; `= R` u 1066, 1075, 1091 |
| Marža popisa | 426–444 | od 1137 |

## Primeri

| Slučaj | Rezultat |
|---|---|
| Ulaz tip 1: nabavna 100, prodajna 150; kasnije tip 15: nabavna 90, prodajna 180 | nabavna 100, prodajna 180 |
| Tip 10: nabavna 100, prodajna 150, marža 0 | poslednja marža 50,00 |
| Ulaz 10 (nabavna 100, prodajna 150) i korekcija +50 | prosečna marža (1500 - 1100) / 1100 = 36,36. Sa korekcijom jednom bila bi 42,86 |

## Test na kopiji

Prebrojati dokumente u kojima se isti artikal javlja više puta sa različitom cenom. Uporediti poslednju cenu oba skupa u objektima sa rezervacijama.
