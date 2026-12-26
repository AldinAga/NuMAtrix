# BR-PAY-001: Šta baza računa, a šta ne

- **Proces / tip dokumenta:** obračun zarade, tip dokumenta 44
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Baza računa samo **ulaz** u obračun: iznos reda po vrsti zarade, učinak, zaradu po dokumentu, iznos pogodnosti i ostatak odmora. `izvršeno`
2. Pri unosu zaglavlja obračuna baza prepisuje stopu poreza, poresko umanjenje i osnovice iz šifarnika (BR-PAY-007). Ne primenjuje ih ni na jedan red. `pročitano`
3. Bruto, minuli rad, topli obrok, regres, prevoz, doprinose, porez, olakšice, neto, obustave i iznos za isplatu **nijedna rutina u bazi ne računa niti upisuje**. Tabele `RM_ZARADA_DNEVNIK`, `ZARADA_DNEVNIK`, dnevnici poreza, doprinosa i obustava i `*_OBRACUN_KONACNO` dobijaju samo ID. `pročitano`; da ih puni klijent je `zaključak`.
4. Procedure `P_IZRAC*` uprkos imenu samo **sabiraju** upisane redove i ništa ne upisuju. `izvršeno`
5. Redosled koji se vidi iz baze:

   | Korak | Gde | Dokaz |
   |---|---|---|
   | ugovor, odluke, šifarnici | klijent ili korisnik | nije u bazi |
   | učinak po operaciji | triger, početni skup | izvršeno |
   | prenos učinka i radnih lista u red zarade | – | nije u bazi |
   | iznos reda zarade | triger, početni skup | izvršeno |
   | zaglavlje obračuna: stopa, umanjenje, osnovice | triger, oba skupa | izvršeno |
   | bruto, doprinosi, porez, neto, obustave, isplata | – | nije u bazi |
   | zbirovi i kontrola obustava | procedure | izvršeno |
   | prenos iz početnog u konačni, zaključavanje, nalozi za plaćanje, prijava, knjiženje | – | nije u bazi |

6. Red zarade i obračun nisu povezani pravilom: baza ne proverava da je zbir redova jednak brutu radnika. `pročitano`
7. Tabela za bolovanje preko 30 dana, porodiljsko i red zarade ima oznaku `URADJEN_OBRACUN`. Nijedna rutina je ne postavlja niti sprečava izmenu obrađenog reda (BR-PAY-004). `pročitano`, izmena `izvršeno`

## Zaokruživanje
Iznosi u dnevnicima imaju 4 decimale. Kolona `ZAOKRUZIVANJE` u podešavanju (0 bez, 1 dve decimale, 2 ceo broj, prema komentaru) postoji, ali je baza ne čita.

## Parametri
Bez uticaja u bazi. Svi šifarnici stopa su ulaz za klijenta; spisak je u [README](README.md#konfiguracija-čiji-sadržaj-je-potreban).

## Primer
Za obračun sa dva izmišljena radnika (bruto 1.000 i 2.000) procedura vraća bruto 3.000. Broj redova dnevnika je pre i posle poziva isti.

## Dokazi
`data/catalog/dependencies.csv`: nema rutine sa upisom u tabele `ZARADA_*` i `RM_ZARADA_*`, osim generatora ID. `P_IZRACUNAJ_ZARADE_UKUPNO` 180–218 i 383–431; `RM_RADNIK_ZARADA_BIU0`; `RM_POREZ_UMANJENJE_BI0`.

## Test na kopiji
Snimiti SQL klijenta (trace) za jedan mesec jednog izmišljenog radnika: od unosa sati do isplate. To je jedini izvor za formulu bruto–neto.
