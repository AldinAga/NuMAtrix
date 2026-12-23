# BR-TAX-001: KIR, roba: domaći obveznik

- **Proces / tip dokumenta:** `P_UPIS_U_KIR`, opšti slučaj
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Redosled cele procedure:

1. `NE_TREBA_KNJIGA` = 1: izlaz bez upisa.
2. Zbirovi robe; osnovica i PDV za opštu, posebnu i nultu stopu (BR-FIN-004).
3. Partner i region mesta partnera.
4. Avans, tip 63 (BR-TAX-004).
5. Napomena `ELEKTRONSKA DOPUNA` (BR-TAX-005), inače napomene posebnog oporezivanja (BR-TAX-006), inače oslobođeni kupac (BR-TAX-002), inače promet po nultoj stopi u `OSLOB_PROMETA_SA_PRAVOM_NA_ODB`.
6. Povraćaj, tip 4 i 24 (BR-TAX-007).
7. Upis po prvoj grani koja važi:
   - a) region 3, 134 = 1 i `PDV_SE_MOZE_ODBITI` = 0: pun iznos sa PDV;
   - b) strani ili oslobođeni kupac i `PDV_SE_PLACA` ≠ 1: BR-TAX-002;
   - c) inače pun iznos. Ako je `PDV_SE_MOZE_ODBITI` = 1, **PDV se upisuje kao 0**, a osnovica i naknada sa PDV ostaju.
8. Usluge u poseban red (BR-TAX-003), pa eventualni red u KPR.

| Kolona | Vrednost u grani c |
|---|---|
| `UK_NAKNADA_BEZ_P` | Σ prodajna vrednost posle rabata, bez PDV |
| `UK_NAKNADA_SA_P` | Σ prodajna vrednost posle rabata, sa PDV |
| `OSNOVICA_*`, `PDV_*` | po stopama |
| `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` | osnovica nulte stope |
| `UK_PROMET_SA_PRAVOM_NA_ODBITAK` | uvek `UK_NAKNADA_BEZ_P` |

`OSLOB_PROMETA_BEZ_PRAVA_NA_ODB`, `INO_NE_POSEDUJE_PRAVO` i `UK_PROMET_BEZ_PRAVA_NA_ODBITAK` ova procedura nikada ne puni. Sav promet sa nultom stopom zato izgleda kao promet sa pravom na odbitak.

Opis polja `PDV_SE_MOZE_ODBITI` u bazi govori o **ulaznim** dokumentima. Kod ga koristi i na izlazu, sa efektom suprotnim imenu.

## Zaokruživanje
`OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale. Primer: 100,4567 oslobođeno daje naknadu 100,4567 i oslobođeno 100,46.

## Parametri
134; ostali su u karticama BR-TAX-002 do 007.

## Primer
Roba 1.000 − 100 rabat po 20 %, 500 po 10 %, 100 po nultoj stopi:
bez PDV 1.500, sa PDV 1.730, osnovice 900 i 500, PDV 180 i 50, oslobođeno 100. Provera: 900 + 180 + 500 + 50 + 100 = 1.730.

Roba 1.000 po 20 %, `PDV_SE_MOZE_ODBITI` = 1: 1.000 / 1.200, osnovica 1.000, PDV **0**.

## Dokazi
`P_UPIS_U_KIR` 163–211, 346–349, 417, 441, 511–520 (izmena), 542, 556, 604–613 (unos), 1099 (usluge). Početni deo 625–1091. Opis polja: komentar kolone `ZAGLAVLJE.PDV_SE_MOZE_ODBITI`.

## Test na kopiji
Za mesec na kopiji: osnovica + PDV + oslobođeno + ino uporediti sa `UK_NAKNADA_SA_P` po dokumentu. Izlistati redove gde je `PDV_SE_MOZE_ODBITI` = 1 na izlaznom dokumentu.
