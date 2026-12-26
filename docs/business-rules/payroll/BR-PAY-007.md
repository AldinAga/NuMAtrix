# BR-PAY-007: Stopa poreza, umanjenje i osnovice u zaglavlju obračuna

- **Proces / tip dokumenta:** `RM_ZARADA_OBRACUN_ZAGLAVLJE` i `ZARADA_OBRACUN_ZAGLAVLJE`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Pri unosu i izmeni triger upisuje četiri vrednosti iz šifarnika: stopu poreza (samo `STOPA1`), poresko umanjenje, najvišu i najnižu osnovicu.

1. Traži ih kada se promeni `OD_DATUMA` ili `DO_DATUMA`, ili kada je vrednost 0. `izvršeno`
2. Ručno upisana vrednost različita od 0 ostaje pri unosu. Nula se ne može zadržati ako šifarnik ima vrednost. `izvršeno`
3. Ako je samo jedna osnovica 0, zamenjuju se **obe**, i ručno upisana. `izvršeno`
4. Kada u šifarniku nema reda, upisuje se 0 bez greške. `izvršeno`
5. Dva skupa rade različito:

   | | Početni | Konačni |
   |---|---|---|
   | datum | datum isplate | red šifarnika mora da pokrije **ceo** period obračuna |
   | vrsta radnog odnosa | iz zaglavlja | uvek 1 |
   | promena datuma isplate | ne osvežava vrednosti dok nisu 0 | bez uticaja |
   | datum isplate prazan | sve 0 | bez uticaja |

   `izvršeno`
6. Period važenja se čita sa veze `ZARADA_POREZ_RADNI_ODNOS`, ne sa same stope. `STOPA2`, `STOPA3`, `OD_IZNOSA`, `DO_IZNOSA` i `FIKSNI_IZNOS_POREZA` triger ne čita. Vrsta zarade na vezi se ne proverava. Više redova koji odgovaraju: uzima se prvi, bez redosleda. `pročitano`
7. Baza **ne primenjuje** najnižu i najvišu osnovicu niti umanjenje na radnika, i ne srazmerava umanjenje po satima. `pročitano`; gde se to radi `nije u bazi`.

## Zaokruživanje
Stopa se čuva na 2 decimale, iznosi na 4.

## Parametri
`ZARADA_POREZ`, `ZARADA_POREZ_RADNI_ODNOS`, `ZARADA_POREZ_UMANJENJE`, `ZARADA_OSNOVICA`. ID vrste radnog odnosa 1 u konačnom trigeru.

## Primer
Izmišljeni šifarnik: do 30.6. stopa 11, umanjenje 1.000, osnovice 90.000 / 9.000; od 1.7. stopa 22, umanjenje 2.000, osnovice 80.000 / 8.000. Za radni odnos 2 stopa je 33 cele godine.

| Obračun | Početni | Konačni |
|---|---|---|
| jun, isplata 10.7, odnos 1 | 22 / 2.000 / 80.000 / 8.000 | 11 / 1.000 / 90.000 / 9.000 |
| isto, odnos 2 | 33 / 2.000 / 80.000 / 8.000 | 11 / 1.000 / 90.000 / 9.000 |
| 15.6. do 14.7, isplata 10.7 | 22 / 2.000 / 80.000 / 8.000 | **0 / 0 / 0 / 0** |
| prvi red, pa isplata na 28.6. | ostaje 22 / 2.000 / 80.000 / 8.000 | ostaje isto |
| prvi red, a ručno najviša 7 i najniža 0 | najviša 80.000, najniža 8.000 | 90.000 / 9.000 |

## Dokazi
`RM_POREZ_UMANJENJE_BI0` 11–24, 25–36, 37–49; `POREZ_UMANJENJE_BI0` 10–23, 24–34, 35–46. Razlika skupova je ukratko već u [rm-twins](../../database/rm-twins.md), R-17. Primeri I1–I8.

## Test na kopiji
Za sva zaglavlja uporediti četiri vrednosti sa šifarnikom na datum isplate i na period. Naći zaglavlja sa vrednošću 0.
