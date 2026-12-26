# BR-PAY-006: Razlika u iznosu i u procentu

- **Proces / tip dokumenta:** `RM_RADNIK_ZARADA`, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Promena iznosa razlike računa procenat: razlika × 100 / iznos reda. `izvršeno`
2. Promena procenta računa iznos razlike: iznos reda × procenat / 100. `izvršeno`
3. Kada se promene oba, važi iznos razlike. `izvršeno`
4. Razlika se **ne dodaje** u `IZNOS_UKUPNO`. `izvršeno`. Kako ulazi u bruto `nije u bazi`.
5. Pri unosu novog reda druga vrednost se ne računa: procenat 10 daje razliku 0. `izvršeno`
6. Kada se kasnije promeni iznos reda, razlika ostaje stara. `izvršeno`
7. Iznos reda 0 ili manji: ništa se ne računa. `pročitano`
8. Za red čiji je iznos upisan po radnim listama razlika se ne računa: procenat 10 daje razliku 0. `izvršeno`

## Zaokruživanje
Procenat se čuva na 2 decimale, razlika na 4. Nema posebnog zaokruživanja.

## Parametri
Nema.

## Primer
| Korak, iznos reda 160.000 | Razlika | Procenat |
|---|---:|---:|
| unos sa procentom 10 | 0 | 10 |
| procenat na 5 | 8.000 | 5 |
| sati na pola, iznos reda 80.000 | 8.000 | 5 |
| razlika na 1.000 | 1.000 | 1,25 |
| razlika 2.000 i procenat 50 zajedno | 2.000 | 2,5 |

## Dokazi
`RM_RADNIK_ZARADA_BIU0` 509–533. Primeri G1–G5.

## Test na kopiji
Prebrojati redove kod kojih razlika nije jednaka iznosu × procenat / 100.
