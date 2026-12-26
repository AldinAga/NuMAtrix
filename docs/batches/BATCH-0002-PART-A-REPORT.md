# Izveštaj: BATCH-0002, deo A

**Datum:** 23.12.2026. · **Status:** isporučen, čeka pregled vlasnika · **Deo B:** čeka izolovanu kopiju baze (U-01)

## Zaključak

Svih devet zadataka koji ne traže kopiju baze je urađeno. Pravila obračuna, cena, zaliha i zakonskih knjiga sada su zapisana u 94 kartice i proverena na praznoj Firebird bazi sa izmišljenim podacima. Nađene su ozbiljne sumnje na greške u starom sistemu, ali **nije poznato da li pogađaju stvarne podatke**: to zavisi od podešavanja i klijenta, koje nemamo.

## Hitno: PDV od 1.1.2027.

- Promena važi od perioda januar 2027. Odluka o odlaganju nije pronađena.
- Preliminarnu prijavu sastavlja SEF iz podataka koje već ima i ona se ne može ručno menjati.
- Prethodni porez i zbirna evidencija maloprodaje moraju biti u SEF-u do **12. u mesecu**. Bez toga u prijavi nema odbitka, odnosno nema PDV-a prodavnica.
- Potrebna je pisana potvrda Art Computera da ACIS ovo podržava. Detalji: [VAT-2027](../compliance/VAT-2027.md).

## Rezultati

| Zadatak | Rezultat | Status |
|---|---|---|
| 001 Obračun stavke | [34 kartice](../business-rules/line-calculation/README.md) | prihvaćen |
| 002 Početni i konačni skup | [Poređenje](../database/rm-twins.md): 52 od 102 para tabela i 68 od 280 parova rutina se razlikuju | prihvaćen |
| 003 Izbor cene | [22 kartice](../business-rules/price-selection/README.md) | prihvaćen |
| 004 Stanje i prosečna cena | [8 kartica](../business-rules/stock-valuation/README.md) | prihvaćen |
| 005 Numeracija | [Dokument i proba](../database/document-numbering.md) | prihvaćen |
| 006 Zakonske knjige | [30 kartica, 53 sumnje](../business-rules/statutory-books/README.md) | prihvaćen |
| 007 Kontrole `ERR_*` | [93 pogleda](../database/err-views.md) | prihvaćen |
| 008 Brojevi upisani u kod | [94 parametra, 68 vrsta, 57 tipova](../database/hard-coded-ids.md); raniji broj od 49 vrsta je ispravljen | prihvaćen |
| 009 PDV 2027. | [Pregled propisa](../compliance/VAT-2027.md) | čeka računovođu |

## Najvažnije sumnje na greške u ACIS-u

| Sumnja | Primer | Gde |
|---|---|---|
| Dva korisnika istovremeno dobiju isti broj dokumenta | oba dobila broj 1 | [numeracija](../database/document-numbering.md) |
| Povraćaj kupca uz parametar 421 = 1: PDV opšte stope u KPR računa se dva puta | S-01 | [sumnje](../business-rules/statutory-books/SUMNJE.md) |
| Storno avansa u nekim slučajevima se ne upisuje u KIR | S-13 | isto |
| Naknadna ispravka nabavke prebacuje vrednost na preostalu zalihu | 700 umesto 520 | [zalihe](../business-rules/stock-valuation/README.md) |
| Isti posao daje različite iznose u početnom i konačnom skupu | 2.000 umesto 1.800 | [poređenje](../database/rm-twins.md) |
| Prazan rezultat kontrole ne znači da greške nema | najmanje 13 pogleda | [kontrole](../database/err-views.md) |

## Kako je provereno

- Svaki zadatak je pregledao agent koji ga nije pisao. Zadatke o novcu, PDV-u i zalihama proverio je i poseban finansijski validator. Skoro svaka oblast je tražila ispravke, i svi nalazi su uneti.
- Poslednja nasumična poređenja kartica i starog koda: 6.561 korak obračuna stavke, 24.000 knjiženja KIR i KPR, 10.000 u KEPU i trgovačkoj knjizi, bez razlike.
- Završna provera je otkrila da je ponovno pokretanje stare skripte vratilo 14 kartica na stariju verziju. Vraćene su i ponovo potvrđene.
- Testovi: 22 za `tools/metadata`, 22 za `tools/governance`, `validate.py` bez grešaka.

## Šta nije provereno

- Ništa na stvarnim podacima. Sva pravila ostaju `HYPOTHESIS` do dela B.
- Šta radi klijentski program i koje procedure poziva.
- Zarade i osnovna sredstva su samo pregledani, bez sopstvenih kartica.
- Dejstvo oko 34 od 94 parametra nije nezavisno potvrđeno.

## Potrebno od vlasnika

1. Pisana potvrda Art Computera za PDV 2027. Rok je pre 1.1.2027.
2. Računovođa: prvo pet pitanja, Q-01, Q-05, Q-13, Q-14 i Q-18, iz [spiska](../business-rules/statutory-books/PITANJA-ZA-RACUNOVODJU.md).
3. Administrator: izolovana kopija baze i [izvoz pet tabela](../database/hard-coded-ids.md#zahtev-za-izvoz).

## Sledeće

Deo B (TASK-0002-010 do 015) kada kopija bude spremna. Prvo izvoz podešavanja, jer on pokazuje koje od sumnji uopšte mogu da se dogode.

`PROJECT-STATUS.md` i `docs/HANDOVER.md` menja otvoreni BATCH-0003, pa se zbog sukoba ažuriraju posle njegovog spajanja.
