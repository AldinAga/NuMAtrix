# BR-PAY-011: Učinak: količina, vreme, dodatak i grupa

- **Proces / tip dokumenta:** `RM_RADNIK_OPERACIJA_DNEVNIK` i `RADNIK_OPERACIJA_DNEVNIK`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Oznake: n = broj operacija, c = cena, t = planirano vreme operacije: vreme sa artikla (`ARTIKAL_OPERACIJA_RADA.VREME_KOLICINA_ZA_OPERACIJU`) ako je veće od 0, inače vreme iz `OPERACIJA_RADA`. `izvršeno`

1. **Pri unosu:** zarada = n × (c × f + c × f × procenat / 100 + dodatak). f = t ako se cena računa za vreme i t nije 0, inače 1. Dodatak je po operaciji, ne po danu. `izvršeno`
2. Planirano vreme reda = n × t. Uz n = 0 upisuje se t. `izvršeno`
3. Kada se promeni količina ili cena, početni skup računa ponovo istom formulom, ali f = staro vreme reda / stara količina. **Vreme reda se pri tome ne osvežava**, pa je od druge promene količine zarada pogrešna. `izvršeno`
4. Naknadna promena procenta ili dodatka ne menja zaradu dok se ne promeni količina ili cena. `izvršeno`
5. **Grupa:** ni zarada ni vreme se ne dele brojem radnika u grupi. Grana koja deli se nikada ne izvršava, jer se isti uslov proverava pre nje. Svaki član dobija pun iznos. `izvršeno`
6. Stvarno utrošeno vreme se pri unosu prepisuje: n × t kada se cena računa za vreme, inače t / n. Za grupu ostaje upisano. `izvršeno`
7. **Konačni skup** pri unosu ne računa ništa. Pri promeni količine je zarada = n × c, bez vremena, procenta i dodatka. `izvršeno`
8. **Prekoračenje:** kada je `PROMENA_ZARADE_PROCENAT` različit od 0, a zarada reda veća od oko **922** (izmereno 922,30–922,34), greška prekida unos i promenu količine ili cene, i bez cene za vreme. Važi i za negativan procenat. Granica ne zavisi od visine procenta i uključuje fiksni dodatak. Dodatak bez procenta nema tu granicu (55.000 prolazi). Naknadno postavljanje procenta prolazi, ali sledeća promena količine pada. `izvršeno`
9. Prenos učinka u red zarade `nije u bazi`. Ručno upisane sate i iznose u istom redu (`IZNOS_UKUPNO`, `SATI_UKUPNO`) triger ne koristi. `pročitano`

## Zaokruživanje
4 decimale, bez zaokruživanja na 2. I f se zaokružuje na 4 decimale, pa zarada može malo odstupiti: 2.487,8833 prema 2.487,9332. `izvršeno`

## Parametri
`BROJ_RADNIKA_U_GRUPI`, `CENA_RADA_SE_RACUNA_ZA_VREME`, vreme na artiklu (`ARTIKAL_OPERACIJA_RADA`) i vreme operacije u `OPERACIJA_RADA`.

## Primer
c = 50, t = 2.

| Slučaj | Zarada |
|---|---:|
| n = 10 | 500 |
| n = 10, procenat 10, dodatak 3 | 580 |
| n = 10, grupa od 4, dva člana uneta | **500 i 500** (podela bi dala po 125) |
| cena za vreme: unos 10; promena na 20; promena na 30 | 1.000; 2.000; **1.500** (unos 30 daje 3.000) |
| cena za vreme: unos 0; promena na 10; promena na 20 | 0; 1.000; **200** |
| konačni skup: unos 10; promena na 20, procenat 10 | 0; 1.000 |
| cena za vreme, vreme operacije 0, n = 10 | 500 |
| cena za vreme, operacija 2, na artiklu 5, n = 10 | 2.500 |
| procenat 10, cena bez vremena: n = 16; n = 17 | 880; **greška** |
| procenat 10, cena za vreme: n = 8; n = 9 | prolazi; **greška** |

## Dokazi
`RM_RADNIK_OPERACIJA_DNEV_AIU0` 206 i 239–261 (vreme), 298–359 (uslov 307; prekoračenje 307–333), 360–415 (nedostižno, uslov 362), 470–482; `RM_RADNIK_OPERACIJA_DNEV_BIU0` 8–69 (prekoračenje 33–52), 72–131; `RADNIK_OPERACIJA_DNEV_BIU0` 5–10. Primeri L1–L9, L13, L22–L23, L27–L29.

## Test na kopiji
Za redove sa cenom za vreme uporediti zaradu sa n × c × t. Za grupne operacije sabrati zaradu svih članova i uporediti sa vrednošću posla.
