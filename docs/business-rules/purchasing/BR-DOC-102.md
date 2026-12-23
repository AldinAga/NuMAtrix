# BR-DOC-102: Račun zavisnog troška: osnovica i PDV

- **Proces / tip dokumenta:** `ZAGLAVLJE_TROSAK_BIU0` i `RM_` parnjak; upis u KPR je u BR-TAX-015
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Pri unosu novog reda ništa se ne računa, i kada je iznos poslat. Računa tek izmena, i to po **poslednjoj** promenjenoj koloni u redosledu trigera. (izvršeno)
2. Preduslovi: partner različit od 0 i `NE_RACUNAJ_OSTALE_IZNOSE` različito od 1. Inače ostaje tačno ono što je upisano. (izvršeno za drugi uslov, pročitano za prvi)
3. Stopa je važeća opšta stopa na dan `DATUM_DOK_PP`, ne datum knjiženja ni prometa. (pročitano)
4. Firma i partner u PDV-u, `PDV_SE_MOZE_ODBITI` = 1 (izvršeno):

| Upisano | Uslov | Rezultat |
|---|---|---|
| neto N | bruto je bio 0 | bruto = N × (1 + st), PDV = razlika, osnovica = N |
| bruto B | neto je bio 0 | neto = R2(B × 100 / (100 + st)), PDV = razlika, osnovica = neto |
| neto N | bruto već postoji | bruto **ostaje**; PDV = bruto − N; osnovica = PDV × 100 / st |
| bruto B | neto već postoji | **ništa se ne računa** |
| PDV za odbitak | bruto već postoji | neto = bruto − PDV; osnovica = PDV × 100 / st |
| osnovica opšte stope O | – | PDV = O × st; ostatak ide u posebnu stopu: osnovica = neto − O, PDV = ukupno − PDV opšte |

5. `PDV_SE_MOZE_ODBITI` = 0: neto i bruto se izračunaju, ali PDV, osnovica i `PDV_NE_ODBITI` su 0. Iznos PDV-a nije zapisan ni u jednoj koloni. (izvršeno)
6. Partner van PDV-a koristi kolone `*_DOBNEUPDV`. I tu se bruto uvećava za opštu stopu, a `OSLOBODJENE_NABAVKE` zavisi od toga šta je uneto: posle neta je **bruto**, posle bruta je **neto**. (izvršeno)
7. Uvoz: samo početni skup, uz parametar 728 = 1 i `UVOZ` = 1, prepisuje osnovicu i PDV u `UVOZ_*`. (izvršeno; razlika je i u [rm-twins](../../database/rm-twins.md))
8. Rok i datum plaćanja: početni skup računa jedno iz drugog. Konačni ima formule, ali ih ništa ne pokreće. (izvršeno za rok)

## Zaokruživanje
Unos bruta: 2 decimale. Ostale grane: 4 decimale. R2 = zaokruživanje na 2 decimale.

## Parametri
728 (samo početni). Vrednost u firmi nije poznata.

## Primer
Stopa 20 % je izmišljen podatak tarife.

| Koraci | Neto | Bruto | PDV za odbitak | Osnovica |
|---|---:|---:|---:|---:|
| neto 400 | 400 | 480 | 80 | 400 |
| bruto 100 | 83,33 | 100 | 16,67 | 83,33 |
| neto 400, pa ispravka na 500 | 500 | **480** | **−20** | **−100** |
| bruto 480, pa ispravka na 600 | **400** | 600 | **80** | **400** |
| neto 400, pa osnovica opšte 300 | 400 | 480 | 80 | 300, posebna 100 sa PDV 20 |
| neto 400, bez prava na odbitak | 400 | 480 | 0 | 0 |

U petom redu PDV posebne stope je 20 na osnovicu 100, jer je razlika do ukupnog PDV-a, a ne obračun po stopi.

Partner van PDV-a: neto 400 daje 480 i oslobođeno 480; bruto 480 daje 400 i oslobođeno 400.

## Dokazi
Konačni: 19, 41, 52–61 (stopa), 62–89 (bruto), 90–148 (neto), 149–168 (PDV), 184–210 (van PDV-a), 211–221 (stope), 222–230 (rok, bez okidača jer 21–40 ne prate te kolone). Početni: 43–44, 70, 324–333. Primer E4, 13 kombinacija u oba skupa.

## Test na kopiji
Izbrojati račune troška kod kojih neto + PDV nije bruto, kod kojih je PDV negativan i gde PDV nije osnovica × stopa. Za partnere van PDV-a uporediti `OSLOBODJENE_NABAVKE` sa neto i bruto iznosom.
