# BR-PAY-005: Bolovanje, porodiljsko i vrste po proseku

- **Proces / tip dokumenta:** `RM_RADNIK_ZARADA`, vrste zarade 26 i 27
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Nazivi vrsta 26 i 27 nisu u kodu. Vrsta 27 čita odluku o porodiljskom, a vrsta 26 odluku o bolovanju preko 30 dana.

1. Ako odluka važi na `DO_DATUMA` reda, njen bruto iznos **zamenjuje** mesečnu zaradu. Dalje važi formula iz BR-PAY-002, uključujući procenat vrste i koeficijent. `izvršeno`, za vrstu 26 i sa procentom 80 i koeficijentom 1,5 (108.000)
2. **Vrsta 27** primenjuje i procenat iz odluke. **Vrsta 26 ga ne primenjuje**, iako kolona postoji; zove se `PROECNAT_PO_RESENJU`, sa greškom u imenu. `izvršeno`
3. Kada nema odluke, vrsta 26 daje **punu ugovorenu zaradu**. Vrsta 27 uz mesečnu zaradu nema obračuna: ostaje upisani iznos, inače 0. Uz satnicu i vrsta 27 daje **punu zaradu**. `izvršeno`
4. Odluka se traži samo sa oznakom početnih knjiženja 0. Za vrstu 27 i radna jedinica mora biti 0. Prazna oznaka znači da odluka nije nađena. `izvršeno` za praznu oznaku kod vrste 27
5. Dve odluke koje važe istog dana prekidaju upis greškom. `izvršeno` za obe vrste
6. Uz ugovor sa satnicom, unos koristi odluku, ali svaka sledeća izmena koja preračunava red, i izmena napomene, vraća **redovnu satnicu**. Ne vraćaju je: izmena samo oznake obrađen, promena sati na 0 (izvršeno za vrstu 26) i ručni iznos. Promena vrste zarade na 26 ili 27 (i 26 u 27 ili obrnuto) koristi odluku nove vrste (90.000 → 63.000 i nazad). `izvršeno`
7. Oznaka „upisani iznosi su neto“ i bruto iznos po satu iz odluke se ne čitaju. `pročitano`
8. Bolovanje do 30 dana, odmor i ostale vrste po proseku baza ne računa. Komentar u trigeru kaže: prosek najviše 3 meseca računa klijent. Za bolovanje do 30 dana uzima se veće od proseka i osnovne zarade. To je `pročitano` iz komentara, a stvarno ponašanje `nije u bazi`.
9. `ODLUKA_O_BOLOVANJU` (do 30 dana) ne čita nijedna rutina. `pročitano`

## Zaokruživanje
Kao BR-PAY-002.

## Parametri
ID 26 i 27 u kodu. Podešavanja vrste: broj meseci za prosek i osnov za prosek (`ZARADA_VRSTA`); čita ih samo klijent (`zaključak`).

## Primer
Ugovorena zarada 160.000, pun fond, procenat vrste 100. Odluka: bruto 100.000, procenat 65.

| Slučaj | Vrsta 26 | Vrsta 27 |
|---|---:|---:|
| bez odluke | 160.000 | 0, ili ručno upisan iznos |
| sa odlukom | 100.000 | 65.000 |
| sa odlukom, 80 od 160 sati | 50.000 | 32.500 |

Satnica 1.000 i odluka 100.000, vrsta 26: unos 160 sati daje 100.000; promena na 80 sati daje 80.000 umesto 50.000.

Satnica 900, 176 sati, odluka 90.000, procenat 70, izmena samo napomene: vrsta 26 sa 90.000 na **158.400**, vrsta 27 sa 63.000 na **158.400**. Vrsta 27 bez odluke uz istu satnicu daje 158.400 odmah pri unosu.

## Dokazi
`RM_RADNIK_ZARADA_BIU0` 49–53, 84–100, 101–111, 351–356. Komentari: isti triger u obliku sa komentarima, 119–130. Primeri F1–F8, A8.

## Test na kopiji
Na kopiji uporediti redove vrsta 26 i 27 sa odlukama: postoji li odluka, koliki je procenat i odgovara li iznos. Pristup zdravstvenim podacima tek posle odluke o pseudonimizaciji (R-15).
