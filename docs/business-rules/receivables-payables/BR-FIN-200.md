# BR-FIN-200: Otvorena stavka i zatvaranje u finansijskom nalogu

- **Proces / objekti:** `FIN_NALOG_DNEVNIK`, `RM_FIN_NALOG_DNEVNIK`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
Red naloga ima šest polja za zatvaranje: `ID_REDA_ZA_ZATVARANJE`, `IZNOS_ZATVOREN`, `IZNOS_PREOSTALO`, `ZATVOREN`, `DATUM_ZATVARANJA` i `DATUM_PLACANJA` (dospeće).

1. **Baza ne zatvara stavke.** Nijedan triger ni procedura ne čita i ne upisuje ta polja u redu naloga; samo ih prikazuju pogledi. [pročitano] Upis uplate ne menja red računa. [izvršeno]
2. Pretpostavka: iznose upisuje klijent. Ne vidi se ni da li on zaista koristi ta polja, ili otvorene stavke računa svaki put iz `DUGUJE`, `POTRAZUJE` i `ZAGLAVLJE_ID`. [nije u bazi]
3. Baza ne sprečava ništa od sledećeg [sve izvršeno, oba skupa]:
   - da zbir uplata pređe iznos računa;
   - da `IZNOS_ZATVOREN` bude veći od iznosa samog reda;
   - vezu na red koji ne postoji, na samog sebe ili na konto drugog partnera;
   - izmenu iznosa i konta reda koji je označen kao zatvoren;
   - brisanje računa na koji pokazuju uplate. Veza tada ostaje na obrisani red.
4. Red ima mesto za **jednu** vezu. Jedna uplata za više računa zato traži više redova uplate ili zapis na strani računa. Koji smer klijent koristi, ne zna se. [zaključak]
5. `IZNOS_PREOSTALO` pri unosu dobija **0**, ne iznos stavke. Nula zato znači i „plaćeno“ i „nikada nije računato“. [izvršeno]

**Šta novi sistem mora sam da propiše, jer pravila u bazi nema:** ko vezuje uplatu sa računom i kojim redosledom (najstariji račun, poziv na broj, ručno), delimično plaćanje, preplatu, poništavanje veze, kursnu razliku pri zatvaranju i zabranu preko iznosa.

## Zaokruživanje
Iznosi su na 4 decimale. Tolerancija za „zatvoreno“ ne postoji u bazi.

## Parametri
Nema.

## Primer
| Korak | Red računa: duguje / zatvoreno / preostalo / zatvoren | Red uplate |
|---|---|---|
| račun 1.200 | 1.200 / 0 / **0** / 0 | – |
| uplata 500, veza na račun, zatvoreno 500 | 1.200 / 0 / 0 / 0, bez promene | 500 / 500 |
| još jedna uplata 900 na isti račun | 1.200 / 0 / 0 / 0 | prihvaćena; ukupno 1.400 |
| ručno označen zatvoren sa 1.200, pa iznos promenjen na 2.000 | 2.000 / 1.200 / 0 / 1 | – |

U poslednjem redu stvarno preostaje 800, a polje pokazuje 0. Stanje partnera posle prve uplate je 1.200 − 500 = 700; ono se dobija samo iz zbira strana.

## Dokazi
Trigeri `FIN_NALOG_DNEVNIK_BIU0` 26–142, `_AIU0` 18–87, `_AD0`, `_BD0_DEL_KN` i `RM_` parnjaci: rade sa knjigama i zbirom konta, ne sa zatvaranjem. Strani ključevi tabele: nalog, mesto zakupa i, samo u `RM_`, konto. Pretraga svih tela: polja za zatvaranje naloga nalaze se samo u pogledima (`IZV_FIN_DNEVNIK`, `VW_FIN_NALOG_DNEVNIK`, `ERR_*` i drugi). `ZATVOREN` u trigerima stavki dokumenta je druga oznaka ([rm-twins, R-16](../../database/rm-twins.md)).

Isti raspored polja imaju planski (`FIN_NALOG_PLAN_DNEVNIK`) i privremeni nalog (`FIN_NALOG_DNEV_PRIV`), takođe bez pravila. [pročitano]

Razlika skupova: ako klijent upiše NULL, ponašanje je isto; podrazumevana vrednost iznosa je 0 u oba.

## Test na kopiji
Prebrojati redove na kontima partnera sa popunjenim `ID_REDA_ZA_ZATVARANJE`, `IZNOS_ZATVOREN` <> 0 i `ZATVOREN` = 1. Ako ih nema, klijent računa otvorene stavke na drugi način. Ako ih ima: zbir vezanih uplata po računu uporediti sa iznosom računa i naći veze na nepostojeće redove. Zatim snimiti trace jednog zatvaranja u klijentu.
