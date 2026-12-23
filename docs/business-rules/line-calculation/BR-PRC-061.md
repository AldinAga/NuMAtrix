# BR-PRC-061: Fakturna i neto cena na ulazu

- **Proces / tip dokumenta:** `KALKULACIJA`; izmena `ULAZ`, `FAK_CENA_*`, `FAK_VRED_*`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Fakturne kolone: BR-PRC-050 sa ulaznom stopom (`TARIFA_ULAZ_ID`). Dobavljač van PDV-a: cena sa PDV = cena bez PDV.
2. Rabati dobavljača: BR-PRC-062.
3. Neto (`FAK_C_BEZRAB_*`, `FAK_V_BEZRAB_*`): iz bruto cene i procenata, svaki korak R4.
4. Zatim redom carina (064), osnovica i ulazni PDV (069), nabavna vrednost (065), prodajna cena ili marža (066), valuta (060).

Unos neto cene ili vrednosti: ako je `PROC_RAB1` = 0, razlika postaje prvi rabat; inače, ako je `PROC_RAB2` = 0, drugi; inače treći. Četvrti i peti rabat se poništavaju. Uneta dinarska neto cena ili vrednost upisuje i zavisni trošak 0 (BR-PRC-063). `VRED_RAB1` = bruto − neto vrednost, `PROC_RAB1` = R2(rabat × 100 / bruto vrednost).

Izmena količine, fakturne cene ili vrednosti, tarife ili cene u valuti kad je `PROC_RAB1` = 0, a neki od rabata 2–5 nije: u `PROC_RAB1` se upisuje ukupni procenat svih rabata, a ostali procenti ostaju. Unos samog procenta rabata to ne radi.

## Zaokruživanje
R4 za iznose, R2 za procente.

## Parametri
Nema parametara.

## Primer
q = 10, st = 20, prodajna 120 / 144.

- `FAK_CENA_SA_P` = 99.99: cena bez PDV 83.3250, vrednosti 833.2500 / 999.9000, ulazni PDV 166.6500, `MARZA` = 44.01.
- Fakturna 117.2, unos `FAK_C_BEZRAB_BEZP` = 90: `VRED_RAB1` = 272.0000, `PROC_RAB1` = 23.21, `NAB_VRED_BEZ_P` = 900.0000.
- Fakturna 100, `PROC_RAB1` = 0, `PROC_RAB2` = 10. `ULAZ` = 11: `PROC_RAB1` = 10.00, `NAB_VRED_BEZ_P` = 990.0000. Vraćanje na `ULAZ` = 10: neto cena 81.0000, `NAB_VRED_BEZ_P` = 810.0000 (treba 900.0000).

## Dokazi
`KALKULACIJA` 150–194, 555–588, 633–661, 853–923, 924–1164. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Ponoviti na kopiji za sva četiri fakturna polja i četiri neto polja. Tražiti ulazne redove gde je `PROC_RAB1` jednak ukupnom procentu ostalih rabata.

## Sumnja na grešku u postojećem kodu
Dvostruki rabat dobavljača: uslov je `PROC_RAB1` = 0 i neki od rabata 2–5 <> 0. Prva izmena upiše ukupni procenat, druga ga obračuna još jednom. Umanjuje nabavnu vrednost, vrednost zalihe i ulazni PDV. Neto unos i zavisni trošak: BR-PRC-063.
