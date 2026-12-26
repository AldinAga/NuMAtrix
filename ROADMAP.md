# Roadmap i acceptance kriteriji

Faze nemaju datume jer obim poslovne logike nije izmjeren. Procjena je rezultat faze 1. Prelazak u sljedeću fazu odobrava vlasnik, pisano.

## Faza 0: Bootstrap
**Rezultat:** repozitorij, kanonska dokumentacija, provjerena naslijeđena analiza.

- [x] Inventar svih objekata reprodukovan nezavisnim alatom iz originalnog DDL-a
- [x] Sve razlike u naslijeđenoj analizi zapisane
- [x] Registri rizika i nepoznatih podataka postoje
- [ ] Vlasnik pregledao i prihvatio dokumentaciju

## Faza 1: Discovery
**Rezultat:** poznato je šta sistem radi, ko ga koristi i gdje se logika izvršava.

- [ ] Katalog upoređen sa RDB$ tabelama na izolovanoj kopiji, 0 neobjašnjenih razlika
- [ ] Svaka od 934 tabele označena kao korištena, neaktivna ili nepoznata, na osnovu stvarnih podataka
- [ ] Vrste dokumenata u upotrebi popisane i potvrđene sa korisnicima
- [ ] Svaki korišteni parametar ima opisano značenje
- [ ] Za svaki ključni proces poznato: ko ga radi, koji ekran, koje tabele, koji izvještaj
- [ ] Mapa modula potvrđena sa vlasnicima procesa
- [ ] Sva pitanja sa oznakom P1 u [UNKNOWN-DATA.md](UNKNOWN-DATA.md) zatvorena

## Faza 2: Baseline i Architecture Validation
**Rezultat:** ponašanje starog sistema je mjerljivo, a arhitektura dokazana prototipom.

- [ ] Testna okolina se podiže iz backupa po dokumentovanom postupku
- [ ] Referentni skup dokumenata pokriva svaku vrstu dokumenta u upotrebi, sa graničnim slučajevima
- [ ] Rezultati ACIS-a snimljeni i ponovljivi: dva uzastopna izvršenja daju isti rezultat
- [ ] Baseline performansi izmjeren prema [planu](docs/plans/BENCHMARK-PLAN.md)
- [ ] Prototip klijent, backend i baza izmjeren na mreži sa simuliranim VPN kašnjenjem
- [ ] ADR-0003 do ADR-0006 i ADR-0010 prihvaćeni ili odbijeni na osnovu mjerenja
- [x] Odluka o radu poslovnice bez veze donesena ([ADR-0020](docs/adr/0020-store-node-and-single-writer.md), vlasnik, 26.12.2026)
- [ ] Testovi izolacije firmi prolaze na izabranoj bazi, a ADR-0013 do ADR-0016 su prihvaćeni ili odbijeni
- [ ] Administrator je isprobao izmenu i vraćanje brenda, a računovođa potvrdio koja podešavanja se zaključavaju

**Tek nakon ove faze počinje produkcijski kod.**

## Faza 3: Temelji i pilot samo za čitanje
**Rezultat:** korisnici vide artikle, zalihe i kartice u novoj aplikaciji.

- [ ] Zalihe po artiklu i objektu jednake ACIS-u: količina bez razlike, vrijednost bez razlike u okviru pravila zaokruživanja
- [ ] Poređenje automatsko, svaki dan, najmanje 30 uzastopnih dana bez neobjašnjene razlike
- [ ] Nova aplikacija tehnički ne može pisati u ACIS bazu
- [ ] Prijava, uloge i audit rade i testirani su
- [ ] Aplikacija radi pod brendom Numatrix samo iz podešavanja; pretraga koda ne nalazi uslov vezan za firmu
- [ ] p95 vrijeme odziva nije lošije od baseline-a

## Faza 4: Prvi tok koji piše
**Rezultat:** jedan ograničen tok prelazi u novi sistem u jednom objektu.

- [ ] Paralelni rad kroz najmanje jedan puni mjesečni obračun
- [ ] Zalihe, KIR/KPR, KEPU i finansijski nalozi slažu se sa ACIS-om; računovođa potpisao
- [ ] Povratak na ACIS isproban, bez gubitka dokumenata
- [ ] Brojevi dokumenata bez duplikata pod istovremenim opterećenjem
- [ ] Izmišljena druga firma postavljena bez nove verzije programa

## Faza 5: Fiskalizacija i SEF
**Rezultat:** zakonske integracije rade u novom sistemu.

- [ ] Zvanični testni scenariji za ESIR prolaze u razvojnom okruženju Poreske uprave
- [ ] Odobrenje ESIR-a pribavljeno, ili se koristi već odobreni ESIR
- [ ] Prekid veze ili struje u bilo kojem koraku ne stvara dupli ni izgubljen račun
- [ ] SEF: svaki dokument ima usaglašen status, ponovljeno slanje ne pravi duplikat
- [ ] Računovođa potvrdio PDV evidencije za cijeli poreski period

## Faza 6: Finansije, proizvodnja, zarade
- [ ] Bruto bilans, kartice konta i PDV evidencije jednaki ACIS-u za zatvoren period
- [ ] Obračun zarada jednak za najmanje tri uzastopna mjeseca, uključujući bolovanja i obustave
- [ ] Istorijski podaci dostupni za zakonski rok čuvanja

## Faza 7: Gašenje ACIS-a
- [ ] Nijedan proces ne zavisi od ACIS-a najmanje jedan puni mjesečni ciklus
- [ ] Arhiva samo za čitanje, izvoz provjeren, restore isproban
- [ ] Oporavak od havarije isproban u dogovorenim RPO i RTO vrijednostima
- [ ] Vlasnik i računovođa pisano odobrili

Priprema za druge kupce ide uporedo i ne pomera ove faze: [put do komercijalnog proizvoda](docs/product/COMMERCIALIZATION-ROADMAP.md).

WooCommerce integracija može početi nakon faze 4, kada zalihe i cijene imaju pouzdan izvor.
