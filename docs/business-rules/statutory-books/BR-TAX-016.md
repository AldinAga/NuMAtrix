# BR-TAX-016: Oznaka POPDV reda u knjigama

- **Proces / tip dokumenta:** KIR, KPR, KID, KPD; `OBRAZAC_POPDV_RED_KIR`, `OBRAZAC_POPDV_RED_KPR`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Knjiga ne čuva broj POPDV reda. Čuva dva ID-a: `NAPOMENE_ZA_PDV_U_KIR_ID` i `NAPOMENE_ZA_PDV_U_KPR_ID`.
2. Procedure ih prepisuju sa zaglavlja dokumenta, bez provere i bez izvođenja iz tipa, stope ili partnera.
3. Pogledi `IZV_KIR`, `RM_IZV_KIR`, `IZV_KPR`, `IZV_KID`, `IZV_KPD` i parnjaci preko tih ID-eva čitaju tekst `NAPOMENE_ZA_PDV_U_KNJIZI.OBRAZAC_POPDV_RED` i prikazuju ga kao `OBRAZAC_POPDV_RED_KIR` i `OBRAZAC_POPDV_RED_KPR`.
4. Jedna oznaka važi za ceo red: za obe stope, oslobođeni deo i ino deo zajedno. Red robe i red usluga dobijaju istu oznaku.
5. Oznake na stavkama (`DNEVNIK.NAPOMENE_ZA_PDV_U_*_ID`) procedure ne čitaju.
6. Istoimene tekstualne kolone na zaglavlju i trošku nijedna rutina u bazi ne puni niti čita za knjige.
7. Dokument bez oznake prolazi: ID ostaje 0, a pogled daje prazno.

## Zaokruživanje
Nema iznosa.

## Parametri
Nema.

## Primer
Račun ima robu 900 po 20 % i 500 po 10 %, PDV 180 i 50. Zaglavlje ima KIR oznaku 7 i KPR oznaku 8 (izmišljeni ID-evi). Red KIR ima obe oznake i jedan tekst POPDV reda, iako sadrži dve stope.

## Dokazi
`P_UPIS_U_KIR` 169 i upisi 420–613; `P_UPIS_U_KPR` 201; `P_UPIS_U_KPD` 67; `P_UPIS_U_KID` 77. Pogled `IZV_KIR`: dva spoljna spajanja na `NAPOMENE_ZA_PDV_U_KNJIZI`. Kopiranje ID-eva je izvršeno za sve četiri knjige; pogled je pročitan.

## Test na kopiji
Izlistati redove KIR i KPR bez oznake po mesecu. Uporediti zbir po oznaci sa predatim POPDV za isti mesec.
