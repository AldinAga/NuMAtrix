# BR-PRC-068: Unos nabavne cene na ulazu iz magacina

- **Proces / tip dokumenta:** `KALKULACIJA_DVA`; `INTERNI_DOK` = 1 ili tipovi 5, 27, 36, 58
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Unos jedne od četiri nabavne veličine računa ostale tri po BR-PRC-050 sa ulaznom stopom.
2. Prodajna cena ostaje; `VRED_RAZLIKA_U_CENI` = `PROD_VRED_BEZ_P` − `NAB_VRED_BEZ_P`; `MARZA` = R2(razlika × 100 / nabavna).
3. Ako je marža u dokumentu uvek nula: prodajna = nabavna, marža 0.
4. Plaćeni PDV i fakturna cena se ne menjaju.
5. Sledeća izmena fakturne strane ili količine ponovo računa nabavnu iz fakturne (BR-PRC-065), pa se unos gubi.
6. Na ostalim ulazima unos nabavne cene se upisuje bez obračuna.
7. Pošto `KALKULACIJA_DVA` radi i posle `KALKULACIJA`, na ovim dokumentima se nabavna cena bez PDV izvodi iz nabavne vrednosti sa PDV. To važi samo za izmene posle kojih su zavisni trošak, carina i osnovica ostali isti. Ako se neki od njih promenio, važi njegova grana (kasnija u redosledu) i nabavna vrednost bez PDV je po BR-PRC-065.

## Zaokruživanje
R4 iznosi, R2 marža.

## Parametri
Nema parametara.

## Primer
q = 10, prodajna 120, `INTERNI_DOK` = 1.

- `NAB_CENA_BEZ_P` = 90: vrednosti 900.0000 / 1080.0000, razlika 300.0000, `MARZA` 33.33.
- `NAB_VRED_SA_P` = 1000: cene 83.3333 / 100.0000, vrednost bez PDV 833.3330, `MARZA` 44.00.

Tačka 7: fakturna 80 / 96, rabat 10 %, q = 11: `FAK_VRED_BEZ_P` − rabat = 792.0000, a upisano `NAB_VRED_BEZ_P` = 806.6663 (iz 1056 − 88 = 968.0000 sa PDV). Isti red uz zavisni trošak 5 % (36.0000): `ULAZ` = 11 menja trošak na 44.0000, pa je `NAB_VRED_BEZ_P` = 880 − 88 + 44 = 836.0000.

## Dokazi
`KALKULACIJA_DVA` 813–892. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji za interne ulaze sa rabatom uporediti `NAB_VRED_BEZ_P` sa `FAK_VRED_BEZ_P` − rabati + troškovi.

## Sumnja na grešku u postojećem kodu
Zbog tačke 7 rabat na internom ulazu umanjuje nabavnu vrednost bez PDV za manje od svog iznosa (806.6663 umesto 792.0000), kad se zavisni trošak i carina ne menjaju. Pomera vrednost zalihe.
