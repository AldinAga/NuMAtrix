# BR-DOC-202: Cena, rabat i nabavna cena na povraćaju

- **Proces / tip dokumenta:** povraćaj kupca, tip 4 (konačni i početni skup)
- **Status:** HYPOTHESIS (kod pročitan; primer izvršen na praznoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan; pitanja su u [PITANJA](../PITANJA-BATCH-0006.md)
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Povraćaj prolazi kroz isti izbor cene kao nova prodaja, čak i kada je `ZAGLAVLJE_ID` popunjen (izvršeno).
2. Redosled za prodajnu cenu: akcije i cenovnik koji važe na **datum povraćaja**, zatim trenutna prodajna cena iz zbirne tabele zaliha. Detalji su u karticama [price-selection](../price-selection/README.md). Cena sa računa se ne traži.
3. Rabat sa računa se ne prenosi. Povraćaj dobija rabat samo ako ga daje važeća akcija ili ga upiše klijent (izvršeno bez akcije).
4. Nabavna cena je trenutna prosečna cena objekta, po [BR-INV-006](../stock-valuation/BR-INV-006.md). Cena po kojoj je komad razdužen pri prodaji se ne traži.
5. Cene se mogu naknadno ručno izmeniti. Tada povraćaj zadržava upisane vrednosti (izvršeno). Ne vidi se da li klijent sam prepisuje cene sa računa (nije u bazi). Komentar u `VRSTA_DOKUMENTA` pominje klijentsku radnju koja menja nabavne cene uz izbor izvornog dokumenta.
6. Autor sistema u komentaru kolone `IZ_PROSLE_GODINE` sam postavlja pitanje koju nabavnu cenu treba koristiti i ostavlja ga bez odgovora. Zato namera nije poznata.
7. Artikal bez cene i bez stanja: sve cene su 0, bez poruke (izvršeno).
8. PDV reda se računa iz ove cene. Upis u knjige: [BR-TAX-007](../statutory-books/BR-TAX-007.md).

## Zaokruživanje
Cene i vrednosti su na 4 decimale. Prosek 77,6471 je zaokružen, pa se zaliha posle povraćaja može pomeriti za 0,0001.

## Parametri
Povraćaj nema svoj parametar za izbor cene. Važe parametri iz BR-INV-006 i iz price-selection.

## Primer
**A. Cena.** Ulaz 10 × 60 (prodajna 100). Prodaja 3 komada. Ulaz 10 × 90 (prodajna 130). Prosek je 77,6471. Kupac vraća 1 komad:

| | Prodaja, po komadu | Povraćaj iz trigera | Povraćaj po ceni prodaje |
|---|---:|---:|---:|
| prodajna bez PDV | 100 | −130 | −100 |
| PDV | 20 | −26 | −20 |
| sa PDV | 120 | −156 | −120 |
| nabavna | 60 | −77,6471 | −60 |
| razlika u ceni | 40 | −52,3529 | −40 |

Prodat i vraćen komad ostavlja razliku u ceni od **−12,3529** umesto 0, a kupcu se priznaje 156 umesto 120.

**B. Rabat.** Cena 100 / 120, prodaja uz rabat 10 %: neto 90, PDV 18, ukupno 108. Povraćaj: neto −100, PDV −20, ukupno **−120**. Posle ručnog upisa rabata 10: −90, −18, −108.

**C. Cenovnik.** Od 1.1. važi 100, od 1.6. važi 130. Prodaja 15.5. ima cenu 100, a povraćaj 15.6. cenu **130**.

## Dokazi
`DNEVNIK_BIU0_CENA_TARIFA` 269–276 i 725–748; `RM_DNEVNIK_BIU0_CENA_TARIFA` 748–764; `P_IZRAC_CENU_ZA_IZLAZ` 91–101, 537–565 i 1018–1052. Razlika u ceni je izračunata iz izvršenih vrednosti.

## Test na kopiji
Za povraćaje sa popunjenom vezom uporediti prodajnu cenu, rabat i nabavnu cenu sa istim artiklom na izvornom računu. Udeo razlika pokazuje da li klijent prepisuje cene.
