# BR-FIN-208: Naknadno preuređenje kursa

- **Proces / objekti:** `P_PREUREDI_KURS`, `PREUREDI_KURS_KOMPENZACIJE`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
`P_PREUREDI_KURS` prolazi kroz period i menja polje `KURS` u jednom skupu (1 = početni, inače konačni): zaglavlje, kompenzacija, likvidatura, trošak, podela troška, nalog i planski nalog.

| Tabela | Datum za traženje kursa | Partner |
|---|---|---|
| zaglavlje, likvidatura | datum dokumenta | sa dokumenta |
| trošak | datum dokumenta partnera | sa troška |
| kompenzacija, podela troška | **datum unosa reda** | sa zaglavlja, odnosno troška |
| nalog, planski nalog | datum reda | partner čiji je to konto kupca, a ako ga nema, konto dobavljača |

1. **Prag > 0:** menja se kada je |novi − stari| / novi × 100 veće ili jednako pragu. Procenat se pre poređenja zaokružuje na **ceo broj**. Prazan stari kurs se ne menja. Razlika od 2,47 % zato ne prelazi prag 2,4, a 2,56 % prelazi prag 2,9. [izvršeno]
   **Prekid:** ako je stari kurs više od oko 10,2 puta veći od novog (razlika preko oko 922 %), računanje procenta prekida celu proceduru greškom prekoračenja i **nijedan red se ne menja**. Dovoljan je jedan takav red, na primer kurs upisan u pogrešnom smeru. Uz prag 0 ili manji procenat se ne računa, pa ove greške nema. [izvršeno, oba skupa]
2. **Prag 0 ili manji:** menjaju se samo redovi sa kursom 0 ili NULL. [izvršeno]
3. **Kurs nije nađen, prag > 0:** koristi se procenat prethodno obrađenog reda. Ako je on dostigao prag, dobar kurs se **briše (NULL)**; ako je red prvi, kurs ostaje. Rezultat zavisi od redosleda čitanja. [oba slučaja izvršena]
   Prethodni red može biti i iz **prethodne tabele**: zaglavlje iznad praga dovodi do brisanja kursa u prvom redu naloga. Isto važi kada je nađeni kurs 0; tada se dobar kurs prepisuje sa **0**, a ne sa NULL. Uz prag 0 i nenađen kurs, 0 postaje NULL. [izvršeno]
   Uz 219 = 1, vrstu kursa 3 i dokument sa partnerom, nenađen kurs je 0 ([BR-FIN-207](BR-FIN-207.md), tačka 4). Dobar kurs se tada prepisuje sa **0**, a ne sa NULL, a uz prag 0 nula ostaje 0. [izvršeno, oba skupa]
4. Dva partnera sa istim kontom kupca: procedura prekida sa greškom i ništa ne menja. Isto važi za konto dobavljača. [oba izvršena]
5. Planski nalog uz prag 0 ne traži partnera, nego koristi poslednjeg iz prethodnog koraka. [pročitano, oba skupa]
6. Iznosi se **ne preračunavaju**: ni cene u valuti na stavkama, ni druga valuta u nalogu. [izvršeno]
7. Dokument u trećoj valuti dobija opšti kurs iz `KURS`. [izvršeno]
8. Zaključan ili proknjižen dokument se ne preskače. [izvršeno]

`PREUREDI_KURS_KOMPENZACIJE` menja kurs u redovima naloga vezanim za dokumente vrste 768 i 769:
- radi **samo za početni skup**; za konačni ne radi ništa; [izvršeno]
- radi samo uz prag > 0 i samo za kurs tačno 0. Prazan kurs ostaje prazan. Prag veći od 100 zato ne menja ništa. [izvršeno]
- ako je nađeni kurs 0, ili uz 219 = 1 i vrstu 3 kursa za partnera nema, prekida se greškom deljenja nulom; prekida se i prekoračenjem kao u tački 1, i zbog reda koji ne bi menjala. [izvršeno]

Obe procedure nemaju pozivaoca u bazi; pretpostavka je da ih zove klijent.

## Zaokruživanje
Procenat na ceo broj, polovina naviše. Kurs se prepisuje sa 8 decimala.

## Parametri
219, preko izbora kursa ([BR-FIN-207](BR-FIN-207.md)).

## Primer
Srednji kurs 117,2 od 8. 5. Dokumenti redom: 110; 114,3; NULL; 0; i 100 od 3. 5, pre prvog kursa.

| Poziv | Rezultat |
|---|---|
| prag 5 | 117,2; 114,3; NULL; 117,2; **NULL** (bilo 100) |
| zatim prag 0 | 117,2; 114,3; 117,2; 117,2; NULL |
| prag 2,9, kurs 114,2 (stvarna razlika 2,56 %) | **117,2**, iako je 2,56 < 2,9 |
| prag 2,4, kurs 114,3 (stvarna razlika 2,47 %) | 114,3 ostaje, iako je 2,47 > 2,4 |
| prag 5, obrađuje se samo dokument od 3. 5. | 100 ostaje |
| prag 5, stari kurs 1.198 (922,18 %) | 117,2 |
| prag 5, stari kurs 1.199 (923,04 %) | **greška prekoračenja**; svi redovi ostaju stari |
| prag 5, novi 0,0085, stari 117,2 | **greška prekoračenja** |
| prag 5, dokumenti 90 / 1.300 / 95 | greška; sva tri ostaju nepromenjena |
| nalog 11.720, druga valuta 100, kurs 110; prag 5 | kurs 117,2; iznosi isti |
| dokument u valuti 3, `KURS_DNEVNIK` 105 | 117,2 |
| kompenzacija: dokument 10. 5, red unet 12. 5; prag 0 | 117,5 (kurs od 12. 5) |

## Dokazi
`P_PREUREDI_KURS`: 12 (celobrojni procenat), 33, 77, 121, 161, 205, 265, 336 i ista mesta u konačnom delu (računanje procenta koje može da prekine), 31–38 i svi isti blokovi (stari procenat), 43–57 (prag 0), 62–65 i 408–411 (datum unosa), 246–256 i 592–602 (partner po kontu), 353–360 i 700–707 (planski nalog). `PREUREDI_KURS_KOMPENZACIJE` 15–36 (30: deljenje nađenim kursom). Konačni i početni deo imaju iste primere i iste rezultate.

## Test na kopiji
**Ne pokretati na jedinoj kopiji.** Prvo prebrojati dokumente pre najstarijeg kursa, konta koja deli više partnera, kurseve 0 u `KURS` i dokumente čiji je kurs više od deset puta veći od važećeg. Zatim pokrenuti na zasebnoj kopiji i uporediti kurseve pre i posle.
