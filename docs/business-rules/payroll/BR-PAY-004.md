# BR-PAY-004: Ponovni obračun i ručna izmena reda

- **Proces / tip dokumenta:** `RM_RADNIK_ZARADA`, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Pri **unosu** se ručno upisan iznos zameni izračunatim ako postoji ugovor i obračun ima ulaz. Ručni iznos **ostaje** uz satnicu i 0 sati, po danima uz 0 dana ili bez mesečne zarade, i uz mesečnu zaradu kada je fond sati 0. `izvršeno`
2. Ručna izmena iznosa u postojećem redu se prihvata. Koliko traje zavisi od vrste ugovora:

   | Ugovor | Sledeća bilo koja izmena reda, npr. napomena |
   |---|---|
   | mesečna zarada po satima, bez satnice u redu | ručni iznos ostaje |
   | satnica | **ručni iznos se briše**, računa se iznova |
   | mesečna zarada po danima | **ručni iznos se briše**, računa se iznova |
   | mesečna zarada i satnica zajedno | **iznos se menja**: računa se po satnici; posle promene vrste zarade po mesečnoj zaradi, do sledeće izmene |

   `izvršeno`
3. Izmena koja menja samo `URADJEN_OBRACUN` ne preračunava. `izvršeno`
4. Posle toga **ništa ne štiti obrađeni red**. Izmena napomene uz satnicu preračunava ga po satnici koja je trenutno u ugovoru. `izvršeno`
5. Promena ugovora ili šifarnika sama ne menja postojeće redove. `izvršeno`. Kod satnice nova vrednost iz ugovora ulazi pri izmeni koja ne menja sate, satnicu, iznos ni oznaku obrađen. Ako se promene sati, još važi stara satnica iz reda; satnica upisana ručno traje do sledeće takve izmene. `izvršeno`. Kod mesečne zarade po satima ni čuvanje reda ne primenjuje nov ugovor; potrebna je izmena iz tačke 9. `izvršeno`. Kod zarade po danima nov ugovor ulazi pri prvoj sledećoj izmeni reda, i napomene (36.000 → 40.500). `izvršeno`
6. Promena broja sati kod obračuna po satima, odnosno dana kod obračuna po danima, na **0 ne menja iznos**: ostaje stari, i kada je ručno upisan (`izvršeno`). Komentar u kodu kaže da je to namerno propuštanje slučaja kada korisnik želi nulu. Unos **novog** reda sa 0 sati uz mesečnu zaradu po satima daje 0, i preko ručno upisanog iznosa. Uz satnicu, i po danima uz 0 dana, ručno upisan iznos ostaje, a bez njega je 0. `izvršeno`
7. Satnica uneta u novi red bez ugovora ne daje iznos. Iznos nastaje tek kada se sati ili satnica promene. `izvršeno`
8. Dva uzastopna čuvanja bez izmene daju isti iznos ako su ugovor i šifarnici isti. `zaključak` iz tačaka 2 i 5. Izuzetak je red sa mesečnom zaradom i satnicom, tačka 2
9. **Mesečna zarada po satima**, dok je satnica u redu 0, posle unosa se preračunava samo pri promeni sati, satnice u redu ili vrste zarade. Ne preračunava je promena samo fonda sati, `OSNOVNI_IZNOS`, ugovora ili datuma. `izvršeno`. Promena vrste zarade briše ručni iznos. `izvršeno`
10. Satnica u redu veća od 0 ima prednost i uz mesečnu zaradu, pri promeni sati i pri svakoj sledećoj izmeni koja preračunava red, i napomene; ručni iznos se tada briše. Promena vrste zarade vraća obračun na mesečnu zaradu. Promena satnice na 0 daje iznos 0. `izvršeno`

## Zaokruživanje
Kao BR-PAY-002.

## Parametri
Nema.

## Primer
| Korak, satnica 1.000, 160 sati | Iznos |
|---|---:|
| unos | 160.000 |
| ručno | 150.000 |
| izmena napomene | 160.000 |
| oznaka obrađen; satnica u ugovoru postaje 1.200 | 160.000 |
| izmena napomene obrađenog reda | **192.000** |

Mesečna zarada 160.000 i 80 od 160 sati: 80.000. Sati se promene na 0: iznos ostaje **80.000**. Isto po danima: 55.000 za 11 dana ostaje i za 0 dana.

| Slučaj | Iznosi redom |
|---|---|
| satnica u ugovoru sa 1.000 na 1.200, sati na 100, zatim napomena | 100.000; 120.000 |
| satnica 1.500 upisana u red, 160 sati, zatim napomena | 240.000; 160.000 |
| mesečna 160.000, fond sati sa 160 na 200 | 160.000 ostaje |
| mesečna 160.000, ručno 150.000, zatim vrsta zarade sa 50 % | 80.000 |
| satnica 900 u redu uz mesečnu zaradu, sati na 80 | 72.000 |
| mesečna 96.000, satnica 500 u redu, 160 sati; ručno 1.111; napomena; vrsta sa 50 % | 80.000; 1.111; 80.000; 48.000 |
| satnica, ručno 7.000, unos sa 0 sati | 7.000 ostaje |

## Dokazi
`RM_RADNIK_ZARADA_BIU0` 134–138, 188–198, 228–250, 320–324, 389–398, 419–440, 465. Primeri A2–A3, A10–A12, B1–B7, B11–B12, C3–C5.

## Test na kopiji
Na kopiji naći obrađene redove čiji se iznos ne slaže sa dnevnikom obračuna i redove sa 0 sati i iznosom različitim od 0.
