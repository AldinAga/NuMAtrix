# BATCH-0012: nova baza i prenos podataka iz ACIS-a

**Datum:** 26.12.2026. · **Stanje:** predlog, čeka vlasnika · **Zadaci:** [TASK-0012-001 do 004](../../tasks/BATCH-0012/)

Ovo je predlog i mali probni program. Svi podaci su izmišljeni. Produkcijski server i podaci nisu korišćeni, a produkcijski kod nije pisan.

## Zaključak

Predložena je baza za artikle, cene, objekte, partnere, stanje robe i dokumente. Izmišljena firma je uneta u praznu ACIS bazu, preneta u novu i upoređena polje po polje: **nema nijedne neobjašnjene razlike**. To pokazuje da postupak radi, a ne da će stvarni podaci proći bez pitanja.

| Šta | Gde |
|---|---|
| Model baze i razlozi | [DATA-MODEL](../database/new-model/DATA-MODEL.md), [ADR-0022](../adr/0022-core-data-model-and-stock-movements.md) |
| Odakle dolazi svaki podatak | [MIGRATION-MAPPING](../database/new-model/MIGRATION-MAPPING.md), [ADR-0023](../adr/0023-migration-and-reconciliation.md) |
| Kako se prenos proverava | [RECONCILIATION](../database/new-model/RECONCILIATION.md) |
| Pitanja sa predlozima | [PITANJA-BATCH-0012](../database/new-model/PITANJA-BATCH-0012.md) |
| Probni program | [prototypes/data-model](../../prototypes/data-model/README.md) |

## Predlog ukratko

- Stanje robe se računa samo iz promena koje se ne mogu naknadno menjati. Greška se ispravlja novim dokumentom.
- Jedan dokument sa stanjima umesto dva skupa tabela, početnog i konačnog.
- Prenos ništa ne pogađa. Ako značenje šifre nije potvrđeno, ceo dokument se zadržava i ispisuje.
- Drugi program zatim poredi novu bazu sa ACIS-om. Do kraja probnog rada to se ponavlja svake noći.
- Model radi na PostgreSQL-u 18 i na Firebirdu 5, jer baza još nije izabrana.

## Provere

| Provera | Rezultat |
|---|---|
| Ispravni podaci, oba skupa knjiženja | 303 dokumenta i 853 stavke u svakom; 0 razlika; količina ista kao u ACIS-u na sva 243 mesta (artikal i objekat) |
| Podaci sa namernim greškama | Loši redovi su zadržani ili prijavljeni, a ostatak se i dalje slaže. Tri vrste greške ACIS nije ni dozvolio da se unesu |
| Namerno pokvarena nova baza | Svaka od 35 izmena otkrivena je baš onom proverom koja je za nju predviđena |
| Veći obim | 90.900 dokumenata i 255.900 stavki: prenos 49 sekundi, poređenje 85 sekundi, po jedno merenje na računaru u oblaku |
| Kolone | Svih 988 kolona iz 18 tabela ima upisanu odredbu; 138 se prenosi, a za 202 značenje nije poznato |

Izlaz programa: [results](../../prototypes/data-model/results/).

## Nalazi o ACIS-u

Ponovljeno na praznoj ACIS bazi sa izmišljenim podacima. Na stvarnim podacima nije provereno.

1. **Promena broja komada u paketu menja staro stanje robe**, jer ACIS i stare prodaje deli današnjim brojem.
2. Kada objekat ima poseban objekat za rezervacije, a dokument prazno polje drugog objekta, ACIS taj dokument bez upozorenja ne računa u stanje.
3. Uz jedno podešavanje, PDV kod promene cene računa se na iznos koji već sadrži PDV: 4,00 umesto 3,33 na razliku od 20,00.
4. Podrazumevana valuta je 0 u konačnom, a 1 u početnom skupu, pa valuta 1 možda znači da je niko nije izabrao.

## Šta nije dokazano

- Ništa nije probano na stvarnim podacima. Koje tabele i kolone firma koristi i dalje se ne zna (U-01).
- Poređenje ne može da otkrije pogrešno upisano značenje šifre. To potvrđuju ljudi (R-39).
- Za kolone koje se ne prenose, razlog je upisan prema nazivu, bez proučavanja svake.
- Obračun nabavne cene u novom sistemu, knjiženje, plaćanja, fiskalni računi i kupci iz maloprodaje nisu obuhvaćeni.
- Lista prihvaćenih razlika i plan konačnog prelaska nisu napravljeni.
- Testovi sa bazama ne rade na GitHubu, jer traže ACIS izvoz koji nije u repozitorijumu.

## Zavisnosti

Grana polazi od objedinjenih paketa 0002 do 0011 (PR 13). Koristi alat iz BATCH-0008 i pravila iz BATCH-0002 i 0006. PostgreSQL 18 nije odobren (ADR-0005).

## Sledeći korak

Kada stigne izolovana kopija i vlasnik odobri rad na njoj: popis šifara i kolona koje imaju podatke, zatim prvi prenos sa spiskom zadržanih redova.
