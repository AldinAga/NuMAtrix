# BR-PAY-011: Učinak: količina, vreme, dodatak i grupa

- **Proces / tip dokumenta:** `RM_RADNIK_OPERACIJA_DNEVNIK` i `RADNIK_OPERACIJA_DNEVNIK`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Oznake: n = broj operacija, c = cena, t = planirano vreme operacije.

1. **Pri unosu:** zarada = n × (c × f + c × f × procenat / 100 + dodatak). f = t ako se cena računa za vreme, inače 1. Dodatak je po operaciji, ne po danu. `izvršeno` za f = 1 sa dodatkom i f = t bez dodatka
2. Planirano vreme reda = n × t. Uz n = 0 upisuje se t. `izvršeno`
3. Kada se promeni količina ili cena, početni skup računa ponovo istom formulom, ali f = staro vreme reda / stara količina. **Vreme reda se pri tome ne osvežava**, pa je od druge promene količine zarada pogrešna. `izvršeno`
4. Naknadna promena procenta ili dodatka ne menja zaradu dok se ne promeni količina ili cena. `izvršeno`
5. **Grupa:** ni zarada ni vreme se ne dele brojem radnika u grupi. Grana koja deli se nikada ne izvršava, jer se isti uslov proverava pre nje. Svaki član dobija pun iznos. `izvršeno`
6. Stvarno utrošeno vreme se pri unosu prepisuje: n × t kada se cena računa za vreme, inače t / n. Za grupu ostaje upisano. `izvršeno`
7. **Konačni skup** pri unosu ne računa ništa. Pri promeni količine je zarada = n × c, bez vremena, procenta i dodatka. `izvršeno`
8. Prenos učinka u red zarade `nije u bazi`. Ručno upisane sate i iznose u istom redu (`IZNOS_UKUPNO`, `SATI_UKUPNO`) triger ne koristi. `pročitano`

## Zaokruživanje
4 decimale, bez zaokruživanja na 2.

## Parametri
`BROJ_RADNIKA_U_GRUPI`, `CENA_RADA_SE_RACUNA_ZA_VREME` i vreme operacije u `OPERACIJA_RADA`.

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

## Dokazi
`RM_RADNIK_OPERACIJA_DNEV_AIU0` 298–359 (uslov 307), 360–415 (nedostižno, uslov 362), 470–482; `RM_RADNIK_OPERACIJA_DNEV_BIU0` 8–69, 72–131; `RADNIK_OPERACIJA_DNEV_BIU0` 5–10. Primeri L1–L9, L13, L22–L23, L27–L29.

## Test na kopiji
Za redove sa cenom za vreme uporediti zaradu sa n × c × t. Za grupne operacije sabrati zaradu svih članova i uporediti sa vrednošću posla.
