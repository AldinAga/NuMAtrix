# BR-FIN-209: Preračun u drugu valutu na dokumentu i u nalogu

- **Proces / objekti:** stavke dokumenta; `DUGUJE_DRUGA_VALUTA`, `POTRAZUJE_DRUGA_VALUTA`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Preračun na stavci dokumenta opisuje [BR-PRC-060](../line-calculation/BR-PRC-060.md). Uz 79 = 1 kurs iz zaglavlja je broj dinara za jedinicu valute. Inače se prvo računa 1 / kurs na 8 decimala. [izvršeno]
2. Pogrešan smer kursa se ne prepoznaje. Kurs 117,2 uz 79 = 0 daje iznos pomnožen umesto podeljen, a kod velike cene prekid sa greškom prekoračenja. [prekid izvršen]
3. Promena kursa u zaglavlju **ne menja** stavke. One ostaju po starom kursu do sledeće izmene stavke. [izvršeno]
4. U nalogu baza ne računa drugu valutu iz kursa, ni kada je parametar 220 = 1. Oba polja upisuje klijent. [izvršeno]
5. Kursna razlika između računa i uplate se ne računa nigde u bazi. [pročitano]

## Zaokruživanje
1 / K se **odseca** na 8 decimala, cena u valuti se zaokružuje na 4. Kod malog recipročnog kursa ostaje samo šest značajnih cifara. Dodatno, isti kurs zapisan obrnuto (0,00853242) nije tačno 1 / 117,2.

## Parametri
79 (smer kursa), 220 (bez učinka).

## Primer
Cena 1.000.000, količina 10:

| 79 | Kurs | Cena u valuti | Vrednost u valuti |
|---|---|---|---|
| 1 | 117,2 | 8.532,4232 | 85.324,232 |
| 0 | 0,00853242 | 8.532,42 | 85.324,20 |
| 0 | 117,2 | greška prekoračenja | – |

Razlika prva dva reda je 0,032 na vrednosti. Ako se zatim kurs prvog dokumenta promeni na 100, a potom procedurom na 117,2, stavka i dalje ima 8.532,4232.
Nalog: duguje 11.720, kurs 117,2, 220 = 1: druga valuta **0**, a ne 100.

## Dokazi
`DNEVNIK_BIU0_RACUN` 185–200 i 724; `RM_DNEVNIK_BIU0_RACUN` 191; `FIN_NALOG_DNEVNIK_BIU0` 17–25 i `RM_` 19–27 (prazna grana). Trigeri zaglavlja nemaju polje `KURS`. Konačni i početni daju isto. Drugi skup kao izvor kursa: [rm-twins, R-08](../../database/rm-twins.md).

## Test na kopiji
Pročitati 79 i uporediti red veličine kurseva u zaglavljima (oko 100 ili oko 0,01). Uporediti vrednost u valuti sa vrednošću u dinarima i kursom zaglavlja; razlike pokazuju kurs menjan posle unosa.
