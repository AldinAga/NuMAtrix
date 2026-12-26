# BR-FIN-013: KID, usluge

- **Proces / tip dokumenta:** `P_UPIS_U_KID_USLUGA`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Isto kao BR-FIN-012 za artikle vrste 9, uz razlike:

1. Čita se samo parametar 178; 472 nema efekta.
2. Strani i oslobođeni: pri prvom upisu `UK_NAKNADA_SA_P` i `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` = naknada **bez** PDV.
3. Pri ponovnom knjiženju konačnog dokumenta obe kolone dobijaju vrednost **sa** PDV. Početni dokument zadržava vrednost bez PDV. `PDV_SE_PLACA` se ne gleda, za razliku od KIR.
4. Red nastaje samo ako ima iznosa.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
178.

## Primer
Domaća usluga 200 bez PDV, 20 %: naknada 200 / 240, osnovica 200, PDV 40.

Usluga 1.000 bez PDV, 20 %, oslobođeni kupac: prvi upis 1.000 / 1.000, oslobođeno 1.000. Ponovno knjiženje: 1.000 / **1.200**, oslobođeno **1.200**.

## Dokazi
`P_UPIS_U_KID_USLUGA` 60–203 (izmena 109, unos 165), 204–344.

## Test na kopiji
Kao BR-FIN-012. Uporediti red pre i posle ponovnog knjiženja.
