# BR-PAY-002: Iznos reda zarade: sati, dani i procenat

- **Proces / tip dokumenta:** `RM_RADNIK_ZARADA`, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Oznake: M = ugovorena mesečna zarada, S = satnica, p = procenat vrste zarade / 100, k = koeficijent (BR-PAY-003).

1. **Po satima, uz M:** iznos = M × p × (sati / sati u mesecu) × k. `izvršeno`
2. **Po satima, uz S:** iznos = S × p × sati × k. Satnica iz ugovora se upisuje u red preko unete pri unosu i pri izmeni koja ne menja sate, satnicu, iznos ni oznaku obrađen. Kada se promeni satnica, važi upisana; kada se promene sati, važi ona koja je već u redu (BR-PAY-004). `izvršeno`
3. **Po danima**, kada ugovor ima `UGOVORENI_DANI_SU_OSNOV_ZA_OBR` = 1: iznos = M × p × (dani rada / dani u mesecu) × k. Sama satnica tada daje 0, ako iznos nije ručno upisan. `izvršeno`
4. p važi samo ako vrsta zarade ima `RACUNA_SE_PROCENAT` = 1. Inače je p = 1. Vrsta bez podešavanja takođe ima p = 1. `izvršeno`
5. **`OSNOVNI_IZNOS` > 0 ima prednost nad M**: iznos = osnovni iznos × (sati / sati u mesecu). Procenat i koeficijent se tada **ne primenjuju**. I u obračunu po danima se uzima odnos sati. `izvršeno`
6. **Oba, i M i S:** pri unosu važi M. Pri sledećoj izmeni koja preračunava red, i pri izmeni napomene, važi S. Izuzetak je promena **vrste zarade**: tada opet važi M, do sledeće izmene. Vidi primere 4, 4a i 4b. `izvršeno`
7. Ne računa se ništa (ostaje upisani iznos) kada je:
   - `IZNOS_UPISAN_PO_RADNIM_LISTAMA` = 1, i kada se posle promene sati. `izvršeno`;
   - vrsta zarade ima posebnu cenu sata ili dana za konačna knjiženja veću od 0. `izvršeno` za cenu sata;
   - vrsta se računa na osnovu prosečne zarade, osim vrsta 26 i 27. `izvršeno`;
   - `DO_DATUMA` prazno; `izvršeno`;
   - ista izmena menja radnu jedinicu, čak i ako su promenjeni i sati. `izvršeno`
8. Vrsta zarade čiji naziv počinje sa „NEPLA“ (bez obzira na veličinu slova) dobija iznos 0, i kada nema `DO_DATUMA`. `izvršeno`. Izuzetak je iznos iz radnih lista: on **ostaje** (9.000 ostaje 9.000 pri unosu i izmeni). `izvršeno`. Izuzetak su i izlazi zbog posebne cene, proseka i radne jedinice. `pročitano`. Pravilo zavisi od teksta naziva.
9. Sati u mesecu 0, bez upozorenja: uz M nema obračuna i ostaje upisani iznos (0 ako ništa nije upisano); uz S se pri unosu iznos računa normalno (1.000 × 160 = 160.000). `izvršeno`. Kod obračuna po danima sa `OSNOVNI_IZNOS` isti slučaj prekida upis greškom deljenja nulom. `izvršeno`
10. `PROC_UGOV_RADNOG_VREMENA`, `UGOVORENI_PROCENAT_UTICE_NA_OBR` i `UKUPNO_DANA_ZA_MESEC` se čitaju, ali ne menjaju iznos. `izvršeno` za procenat i oznaku
11. Konačna tabela `RADNIK_ZARADA` nema ovaj triger. `pročitano`

## Zaokruživanje
- Rezultat se zaokružuje na 2 decimale, polovina naviše po apsolutnoj vrednosti.
- Odnos sati se pre množenja odseca na 8 decimala, a M, S i p se čuvaju u jednostrukoj preciznosti (oko 7 cifara). Zato iznos može odstupiti od tačnog.
- `izvršeno`: 1.500 slučajnih zarada od 60.000 do 400.000, fond 176 sati. Od tačnog računa odstupa 395 redova uz p = 1 i 493 uz p = 0,65, najviše 0,02.
- Uz koeficijent je odstupanje veće: izmereno do 0,08 za koeficijent do 3,5 (600 redova, odstupa 346); raste sa koeficijentom, pa gornja granica nije utvrđena. `izvršeno`
- Novi sistem treba da računa decimalno i zaokruži jednom, na kraju. Odstupanje od starog do 0,02 po redu, a uz koeficijent do 3,5 do 0,08, tada je očekivano u ovom opsegu. Za veći koeficijent toleranciju treba posebno izmeriti.

## Parametri
`ZARADA_OBRACUN_SETUP`: `PROCENAT`, `RACUNA_SE_PROCENAT`, `RACUNA_SE_KOEFICIJENT`. `ZARADA_VRSTA`: posebne cene, `RACUNA_SE_NA_OSNOVU_PROSECNE_Z`, naziv. Trigeru početnog skupa podešavanje daje konačna tabela `ZARADA_OBRACUN_SETUP`, ne `RM_ZARADA_OBRACUN_SETUP`.

## Primer
| # | Ulaz | Iznos |
|---|---|---:|
| 1 | M 160.000, 120 od 160 sati | 120.000 |
| 2 | isto, 160 sati, procenat 65 | 104.000 |
| 3 | isto kao 2, ali `OSNOVNI_IZNOS` 160.000 | 160.000 |
| 4 | M 200.000 i S 1.000, unos 160 sati; zatim 159; zatim opet 160 | 200.000; 159.000; 160.000 |
| 4a | isto, unos 160 sati; zatim samo napomena | 200.000; **160.000** |
| 4b | M 208.000 i S 900: unos 160 sati; napomena; vrsta sa 50 %; napomena | 208.000; 144.000; **104.000**; 72.000 |
| 5 | po danima, M 110.000, 11 od 22 dana | 55.000 |
| 6 | kao 5, `OSNOVNI_IZNOS` 110.000, 160 od 160 sati | 110.000 |
| 7 | M 300.000, procenat 65, pun mesec | 194.999,99 umesto 195.000 |
| 8 | M 100.000, ugovoreno radno vreme 50 %, oznaka da utiče na obračun | 100.000 |

## Dokazi
`RM_RADNIK_ZARADA_BIU0` 4–29 (tipovi), 31–53 (izlazi), 57–61, 64, 67–83, 112–127, 131–182, 234–250, 351–381, 435–499, 509–538; naziv 534–537. Primeri A1–A12, B8–B10, C1–C9, D5, H.

## Test na kopiji
Uporediti `IZNOS_UKUPNO` sa formulom za jedan zatvoren mesec, bez ličnih podataka. Prebrojati redove sa `OSNOVNI_IZNOS` > 0 i procentom različitim od 100, i ugovore koji imaju i M i S.
