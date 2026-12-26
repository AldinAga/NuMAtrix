# BR-PRC-059: Akcija po količini i po iznosu

- **Proces / tip dokumenta:** `RACUN` posle promene količine (259, 260), prodajne cene ili vrednosti (260); `RACUN_DVA` (samo 260)
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Parametar 259 > 0: posle promene količine zove se `P_NADJI_C_IZL_ZA_KOLICINU`. Ako vrati cenu, upisuje se u `PROD_CENA_*`; ako vrati rabate, upisuju se procenti. Obračun zatim koristi nove procente, ali staru cenu.
2. Parametar 260 > 0: posle obračuna količine, prodajne cene ili prodajne vrednosti (i cene ili vrednosti u valuti) zove se `P_NADJI_C_IZL_ZA_IZNOS`. Posle izmene rabata, neto ili nabavne cene se ne zove. Cena i procenti se upišu, a vrednosti se ne računaju ponovo.
3. U oba slučaja rabati 2–5 dobijaju procenat prvog rabata.

Kako rutine biraju cenu nije predmet ove kartice.

## Zaokruživanje
Bez posebnog zaokruživanja; procenat 2 decimale.

## Parametri
259, 260. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Cena 100 / 120, q = 10, st = 20.

- 259 = 1, akcija: cena 80 / 96, rabat 10 i 5. Upisano: `PROC_RAB1` = 10, `PROC_RAB2` = 10 (treba 5), `PROD_CENA_BEZ_P` = 80.0000, `PROD_CENA_SA_P` = 120.0000 (stara), `PROD_VRED_BEZ_P` = 1000.0000, neto vrednost 810.0000. Očekivano po akciji: R4(80 × 0.9 × 0.95) × 10 = 684.0000.
- 259 = 1, isti red, zatim `IZLAZ` = 11: neto cena 64.8000 (od 80), a `PROD_VRED_BEZ_P` = 1100.0000 (od 100), jer se bruto računa iz stare cene sa PDV 120. Ako objekat ima `PROD_CENA_SAP_JE_PODRAZUMEVANA` <> 1, bruto je 880.0000.
- 260 = 1, akcija: cena 80 / 96, rabat 10 i 5; unos `PROD_CENA_BEZ_P` = 110 na redu sa q = 10: upisana cena 80.0000, a `PROD_VRED_BEZ_P` i neto vrednost ostaju 1100.0000.
- 260 = 1, akcija: rabat 10 i 5. Upisano: `PROC_RAB1` = `PROC_RAB2` = 10, `VRED_RAB1` = 0.0000, neto vrednost 1000.0000.

## Dokazi
`RACUN` 388–431, 517, 823, 924, 1202–1243; `RACUN_DVA` 355, 700–750. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji pročitati parametre 259 i 260. Ako su uključeni, naći redove čija `CENA_FORMIRANA` potiče iz akcije i proveriti q × cena.

## Sumnja na grešku u postojećem kodu
Tri greške koje menjaju iznos računa: rabati 2–5 dobijaju prvi rabat; cena iz akcije 259 ne ulazi u obračun; akcija 260 ne menja vrednosti dok se red ponovo ne izmeni, i pri tome prepisuje cenu koju je korisnik upravo uneo. Dejstvo zavisi od vrednosti parametara.
