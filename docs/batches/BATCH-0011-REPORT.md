# Izveštaj: BATCH-0011, dnevni izveštaji na mejl

**Datum:** 26.12.2026. · **Status:** isporučen, čeka pregled vlasnika

## Zaključak

Prototip pravi tri dnevna izveštaja u PDF-u, u izgledu koji je vlasnik odobrio, i šalje ih po rasporedu u test sanduče na istom računaru. Svi podaci su izmišljeni. Ovo nije produkcijski kod i nije povezano sa ACIS-om.

| Izveštaj | Sadržaj |
|---|---|
| Dnevni pregled ugovora, po prodavnici | Zamena za ACIS „Spisak ugovora sa stavkama": ugovori, stavke, prodavci, dobavljači |
| Dnevni pazar, po prodavnici | Kase, načini plaćanja, PDV |
| Zbirni dnevni pregled | Sve prodavnice na jednoj strani, sa svim upozorenjima |

![Primer](../integrations/daily-reports/images/ugovori.png)

- [Šta znači svaka brojka](../integrations/daily-reports/REPORTS.md)
- [Raspored, ponovni pokušaji i dnevnik slanja](../integrations/daily-reports/DELIVERY.md)
- [ADR-0021](../adr/0021-report-generation-and-delivery.md), predlog
- [Prototip i komande](../../prototypes/daily-reports/README.md)

## Šta je nađeno u ACIS-u

- Baza ima raspored slanja sa primaocima i danima, ali program koji šalje nije dostavljen.
- Tabela `POSLAT_MAIL` čuva poslatu poštu sa prilozima. Ako su u njoj i dnevni izveštaji, kopija baze sadrži stvarne primerke za poređenje.
- U dostavljenom PDF-u nedostaju slova č i ć, a dugački nazivi su odsečeni. Novi izveštaji to ispravljaju.
- Pri ručnoj izmeni pazara ACIS sam pomera iznose između načina plaćanja i stopa PDV-a. Zbirovi mogu ostati jednaki, pa se takva greška vidi samo poređenjem sa fiskalnim uređajem.

## Šta je provereno

| Provera | Rezultat |
|---|---|
| Testovi prototipa | 72 od 72 prolazi (Linux) |
| Nezavisan pregled koda | Prvi krug: 3 blokirajuća nalaza. Drugi krug: odobreno, uz 5 manjih nalaza. Oni su zatim ispravljeni i provereni testovima, bez trećeg pregleda |
| Nezavisna provera brojki | Prvi krug: 4 blokirajuća nalaza. Drugi krug: 2 ispravke. Treći krug: brojke potvrđene, bez neobjašnjene razlike |

Najvažnije greške koje su pregledi našli: dva primerka programa mogla su da pošalju istu poruku, privremeni izveštaj mogao je da stigne posle konačnog, a dve tvrdnje o ACIS bazi bile su netačne. Sve su ispravljene, a greške u programu imaju test.

## Ograničenja

- Ništa nije upoređeno sa stvarnim izveštajem. Veza polja sa ACIS tabelama je pretpostavka do dobijanja kopije baze (U-01).
- Nije isproban pravi server za poštu, šifrovana veza, prijava, ni rad na Windowsu.
- Robni izveštaj je samo opisan.
- Specijalizovani agenti su radili samo preglede. Ostalo je uradila glavna sesija.

## Zavisnosti

- **PR 3:** izgled, fontovi i brending. Ova grana polazi od njega.
- **PR 4 i PR 5:** pravila BR-PRC-054 i BR-DOC-201.
- **PR 8:** preporuka za PostgreSQL 18 nije odobrena. Prototip koristi SQLite kao zamenu.

## Potrebno od vlasnika

| Šta | Oznaka |
|---|---|
| Koje izveštaje ACIS danas šalje, kome i kada | U-40 |
| Kada je dan u prodavnici zaključen | U-41 |
| Pravila za storno, povraćaje, više prodavaca i prevoz, sa računovođom | U-42 |
| Ko je pružalac pošte i koliko se čuvaju izveštaji | U-43 |

## Rizici

R-30 do R-32 u [registru rizika](../../RISK-REGISTER.md).

## Sledeći korak

Na kopiji baze pogledati `POSLAT_MAIL` i raspored slanja, pa jedan stvarni dan uporediti sa novim izveštajem.
