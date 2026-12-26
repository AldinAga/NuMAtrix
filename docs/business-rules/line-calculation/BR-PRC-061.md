# BR-PRC-061: Fakturna i neto cena na ulazu

- **Proces / tip dokumenta:** `KALKULACIJA`; izmena `ULAZ`, `FAK_CENA_*`, `FAK_VRED_*`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Fakturne kolone: BR-PRC-050 sa ulaznom stopom (`TARIFA_ULAZ_ID`). Dobavljač van PDV-a: cena sa PDV = cena bez PDV.
2. Rabati dobavljača: BR-PRC-062.
3. Neto cena sa PDV (`FAK_C_BEZRAB_SAP`): n = `FAK_CENA_SA_P`; za svaki rabat n = R4(n − O6(n × p / 100)), a uz „na bruto” R4(n − O6(bruto cena sa PDV × p / 100)). O6 = odsecanje na 6 decimala. Neto cena bez PDV = R4(n × 100 / (100 + st)); vrednosti = R4(cena × q). Polazi se od cene sa PDV i kad je uneta cena bez PDV. Dobavljač van PDV-a: obe neto cene su n.
4. Zatim redom carina (064), osnovica i ulazni PDV (069), nabavna vrednost (065), prodajna cena ili marža (066), valuta (060).

Unos neto cene ili vrednosti: ako je `PROC_RAB1` = 0, razlika postaje prvi rabat; inače, ako je `PROC_RAB2` = 0, drugi; inače treći. Četvrti i peti rabat se poništavaju. Uneta dinarska neto cena ili vrednost upisuje i zavisni trošak 0 (BR-PRC-063). Neto vrednost je NV, a bruto `FAK_VRED_BEZ_P` je FV:

| Rabat koji se računa | Iznos | Osnovica procenta |
|---|---|---|
| prvi | FV − NV | FV |
| drugi | FV − r1 − NV | FV − r1; uz „na bruto” FV |
| treći | FV − r1 − r2 − NV | FV − r1 − r2; uz „na bruto” FV |

Procenat = R2(iznos × 100 / osnovica). Ako je neto cena jednaka bruto ceni, ili je bruto cena 0, svi rabati postaju 0.

Izmena količine, fakturne cene ili vrednosti, tarife ili cene u valuti kad je `PROC_RAB1` = 0, a neki od rabata 2–5 nije: u `PROC_RAB1` se upisuje ukupni procenat svih rabata, a ostali procenti ostaju. Unos samog procenta rabata to ne radi.

## Zaokruživanje
R4 za iznose, R2 za procente. Iznos rabata u ceni se odseca na 6 decimala pre oduzimanja.

## Parametri
Nema parametara.

## Primer
q = 10, st = 20, prodajna 120 / 144.

- `FAK_CENA_SA_P` = 99.99: cena bez PDV 83.3250, vrednosti 833.2500 / 999.9000, ulazni PDV 166.6500, `MARZA` = 44.01.
- q = 13.5, `PROC_RAB1` = 7.35, `PROC_RAB2` = 2.15, unos `FAK_CENA_SA_P` = 119.99: n = 111.1707, pa 108.7805; neto cena bez PDV 90.6504, neto vrednost 1223.7804. Obračun od cene bez PDV (99.9917) dao bi 1223.7818.
- Fakturna 100, `PROC_RAB1` = 10, unos `FAK_C_BEZRAB_BEZP` = 80: `VRED_RAB2` = 100.0000, `PROC_RAB2` = 11.11 (uz „na bruto” 10.00). Zatim unos 70 (bez „na bruto”): `VRED_RAB3` = 100.0000, `PROC_RAB3` = 12.50.
- Fakturna 117.2, unos `FAK_C_BEZRAB_BEZP` = 90: `VRED_RAB1` = 272.0000, `PROC_RAB1` = 23.21, `NAB_VRED_BEZ_P` = 900.0000.
- Fakturna 100, `PROC_RAB1` = 0, `PROC_RAB2` = 10. `ULAZ` = 11: `PROC_RAB1` = 10.00, `NAB_VRED_BEZ_P` = 990.0000. Vraćanje na `ULAZ` = 10: neto cena 81.0000, `NAB_VRED_BEZ_P` = 810.0000 (treba 900.0000).

## Dokazi
`P_IZRAC_FAK_VR_BEZ_RABAT`; `KALKULACIJA` 150–194, 555–588, 633–661, 853–923, 924–1164. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Ponoviti na kopiji za sva četiri fakturna polja i četiri neto polja. Tražiti ulazne redove gde je `PROC_RAB1` jednak ukupnom procentu ostalih rabata.

## Sumnja na grešku u postojećem kodu
Dvostruki rabat dobavljača: uslov je `PROC_RAB1` = 0 i neki od rabata 2–5 <> 0. Prva izmena upiše ukupni procenat, druga ga obračuna još jednom. Umanjuje nabavnu vrednost, vrednost zalihe i ulazni PDV. Neto unos i zavisni trošak: BR-PRC-063.
