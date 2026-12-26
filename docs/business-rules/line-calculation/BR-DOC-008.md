# BR-DOC-008: Količina i pakovanja

- **Proces / tip dokumenta:** svi robni tipovi
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Promena količine: `KOLICINA_U_PAKETIMA` = q / `U_PAKETU`, `KOLICINA_U_PALETAMA` = q / `U_PALETI`, `KOLICINA_U_KOM_PAKOVANJIMA` = q / `U_KOMERCIJALNOM_PAKOVANJU` (iz `ARTIKAL_PAKOVANJA`, samo ako je delilac > 0).
2. Promena jednog broja pakovanja: q = broj × komada, pa se računa kao promena količine. Ostala dva broja pakovanja se ne osvežavaju.
3. Na ulazu i popisu dobijena količina se zaokružuje na broj decimala iz parametara 207 (paket), 208 (paleta), 209 (komercijalno pakovanje). Na izlazu se ne zaokružuje.
4. Uz parametar 69 = 1 količinu i ambalažu vodi poseban deo u `CENA_TARIFA` (linije 975–1217); nije pokriven primerom.

## Zaokruživanje
`R4`; na ulazu i popisu dodatno na broj decimala iz `NUM_VREDNOST` parametara 207–209 (početno 0, ceo broj).

## Parametri
69, 207, 208, 209. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
Paket 6, paleta 60, komercijalno 12; `IZLAZ` = 7: paketi 1.1667, palete 0.1167, komercijalna 0.5833. `KOLICINA_U_PAKETIMA` = 2: `IZLAZ` = 12.0000.

## Dokazi
`RACUN` 257–371; `KALKULACIJA` 499–525; `POPIS` 228–311. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji uporediti q sa brojem paketa × `U_PAKETU` za sve redove.
