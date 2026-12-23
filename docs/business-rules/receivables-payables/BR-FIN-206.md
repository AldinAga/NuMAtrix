# BR-FIN-206: Cesija

- **Proces / objekti:** `ZAGLAVLJE_CESIJA`, `VW_CESIJA`, `VW_CESIJA_DNEVNIK` i `RM_` parnjaci
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Cesija nema svoje iznose. To je red koji spaja **dve kompenzacije** (`KOMPENZ_Z_ID_JEDAN`, `KOMPENZ_Z_ID_DVA`); iznosi su u redovima tih kompenzacija. [pročitano]
2. Vrsta cesije je po komentaru kolone: 1 CEDENT (zatvaraju se kupac i dobavljač), 2 CESIONAR (dva kupca), 3 CESUS (dva dobavljača). Podrazumevana je 1. Ime vrste je posebno polje i ne prati promenu broja. [izvršeno]
3. Baza ne proverava da kompenzacije postoje, da su iznosi isti, ni da ista kompenzacija nije u drugoj cesiji. [izvršeno]
4. `VW_CESIJA_DNEVNIK` spaja red sa cesijom ako je kompenzacija na prvom **ili** drugom mestu. Kompenzacija u dve cesije daje svaki red dva puta. [izvršeno] Red bez partnera izostaje. [pročitano]
5. `VW_CESIJA` traži vrstu **768** i u konačnom i u početnom skupu. U početnom je 768 i kompenzacija, pa `RM_KOMPENZACIJA` i `VW_RM_CESIJA` prikazuju iste dokumente. U konačnom je kompenzacija 769. [izvršeno]
6. Cesija ne pravi redove naloga. [pročitano]

## Zaokruživanje
Nema obračuna.

## Parametri
Nema.

## Primer
Cesija 60 spaja kompenzacije 61 i 62. Kompenzacija 61 ima dva reda, 1.000 i 999.999 (zbir 1.000.999). Pošto je 61 upisana i u drugu cesiju, pogled vraća 4 reda i zbir **2.001.998**. Promena vrste na 2: broj 2, ime i dalje CEDENT.

## Dokazi
`VW_CESIJA` 33, `VW_RM_CESIJA` 33, `VW_CESIJA_DNEVNIK` 80–85, `ZAGLAVLJE_CESIJA` (samo triger za ID, bez stranih ključeva).

## Test na kopiji
Prebrojati dokumente vrste 768 i 769 u oba skupa i kompenzacije koje se nalaze u više od jedne cesije.
