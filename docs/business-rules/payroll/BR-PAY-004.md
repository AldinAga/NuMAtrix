# BR-PAY-004: Ponovni obračun i ručna izmena reda

- **Proces / tip dokumenta:** `RM_RADNIK_ZARADA`, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Pri **unosu** se ručno upisan iznos uvek zameni izračunatim, ako postoji ugovor. `izvršeno`
2. Ručna izmena iznosa u postojećem redu se prihvata. Koliko traje zavisi od vrste ugovora:

   | Ugovor | Sledeća bilo koja izmena reda, npr. napomena |
   |---|---|
   | mesečna zarada po satima | ručni iznos ostaje |
   | satnica | **ručni iznos se briše**, računa se iznova |
   | mesečna zarada po danima | **ručni iznos se briše**, računa se iznova |

   `izvršeno`
3. Izmena koja menja samo `URADJEN_OBRACUN` ne preračunava. `izvršeno`
4. Posle toga **ništa ne štiti obrađeni red**. Izmena napomene uz satnicu preračunava ga po satnici koja je trenutno u ugovoru. `izvršeno`
5. Promena ugovora ili šifarnika ne menja postojeće redove dok se red ne sačuva. `izvršeno`
6. Promena broja sati ili dana na **0 ne menja iznos**: ostaje stari. Komentar u kodu kaže da je to namerno propuštanje slučaja kada korisnik želi nulu. Unos novog reda sa 0 sati daje 0. `izvršeno`
7. Satnica uneta u novi red bez ugovora ne daje iznos. Iznos nastaje tek kada se sati ili satnica promene. `izvršeno`
8. Dva uzastopna čuvanja bez izmene daju isti iznos ako su ugovor i šifarnici isti. `zaključak` iz tačaka 2 i 5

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

## Dokazi
`RM_RADNIK_ZARADA_BIU0` 134–138, 188–198, 228–250, 320–324, 389–398, 419–440, 465. Primeri A2–A3, A10–A12, B1–B7, B11–B12, C3–C5.

## Test na kopiji
Na kopiji naći obrađene redove čiji se iznos ne slaže sa dnevnikom obračuna i redove sa 0 sati i iznosom različitim od 0.
