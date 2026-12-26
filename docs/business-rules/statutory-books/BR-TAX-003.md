# BR-TAX-003: KIR, usluge

- **Proces / tip dokumenta:** `P_UPIS_U_KIR_USLUGA`; red sa `RED_USLUGA` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Isti redosled kao za robu (BR-TAX-001), sa razlikama:

1. Nema pravila za povraćaj: usluge ostaju u KIR i kada je 421 = 1.
2. 472 nema efekta.
3. Strani kupac i `PDV_SE_PLACA` = 0, konačni dokument: prvi upis `UK_NAKNADA_SA_P` = bez PDV, a **ponovno knjiženje = sa PDV**. Isto za oslobođenog domaćeg. Početni dokument ostaje na iznosu bez PDV. Uz `PDV_SE_PLACA` = 1 važi grana domaćeg kupca: puna naknada, osnovica i PDV od prvog upisa. Oslobođeni domaći i tada zadržava ceo promet u koloni oslobođenog (S-42).
4. Ponovno knjiženje u grani stranog kupca i u grani regiona 3 upisuje `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` = 0, dok prvi upis unosi izračunatu vrednost.
5. Red nastaje samo ako ima iznosa.
6. Ako dokument ima samo usluge, u KIR ostaje i red robe sa nulama.
7. Uz napomenu `NOVI PROMET` i 421 = 0 procedura se ne poziva (BR-TAX-007).

## Zaokruživanje
`OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se zaokružuje na **2 decimale**, polovina od nule. Ostale kolone ostaju na 4 decimale. Primer: 100,4567 oslobođeno daje naknadu 100,4567 i oslobođeno 100,46.

## Parametri
134, 178, 228, 486, 501.

## Primer
Usluga 200 bez PDV, 20 %, domaći kupac: 200 / 240, osnovica 200, PDV 40.

Usluga 1.000 bez PDV, 20 %, strani kupac: prvi upis 1.000 / 1.000; ponovno knjiženje 1.000 / **1.200**, PDV 0.

Usluga 2.000 bez PDV, 20 %, oslobođeni domaći, `PDV_SE_PLACA` = 1: 2.000 / 2.400, osnovica 2.000, PDV 400, oslobođeno **2.000**.

## Dokazi
`P_UPIS_U_KIR_USLUGA` 295–306 (oslobođeno), 340–342 (uslov), 319 i 441 (region 3), 362–383 (izmena), 484–505 (unos), početni 554–994. Poziv: `P_UPIS_U_KIR` 1099.

## Test na kopiji
Na kopiji ponovo proknjižiti jednu uslugu stranom kupcu i uporediti red pre i posle.
