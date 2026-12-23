# BATCH-0002: Izolovana kopija i prvi dokazi o robno-materijalnom poslovanju

**Status:** prijedlog, čeka odobrenje vlasnika

## Dopuna 23.12.2026: rad je podeljen na dva dela

Prvobitni predlog je u celini čekao kopiju baze. Deo posla ipak može iz DDL-a, pa kopija više ne zadržava početak. Svi zadaci, izvršioci i recenzenti su na [tabli](../../tasks/BOARD.md).

| Deo | Zadaci | Uslov |
|---|---|---|
| **A: analiza koda baze i propisa** | TASK-0002-001 do 009: obračun stavke, razlike početnih i konačnih knjiženja, izbor cene, stanje i prosečna cena, numeracija, zakonske knjige, `ERR_*` pogledi, ugrađeni parametri, izvori za PDV 2027. | Samo odobrenje vlasnika |
| **B: provera na stvarnim podacima** | TASK-0002-010 do 015: RDB$ poređenje, izvoz konfiguracije, korišćenje tabela, matrica dokumenata, 20 primera, benchmark | Odobrenje i izolovana kopija (U-01) |

Rezultati dela A nose oznaku `HYPOTHESIS` dok ih deo B ne potvrdi. TASK-0002-008 daje administratoru tačan spisak za izvoz, a TASK-0002-009 je najhitniji zbog roka 1.1.2027. Predlog je da prvo krenu 009, 008, 004 i 003, najviše tri istovremeno.

## Zašto baš ovo

Iz DDL-a je izvučeno ono što se iz njega može pouzdano izvući. Svako naredno pitanje traži stvarnu konfiguraciju i podatke. Bez kopije bi svaki dalji dokument bio nagađanje.

## Potrebno od vlasnika

| # | Šta | Ko | Napomena |
|---|---|---|---|
| 1 | Backup MAIN i SUF baze vraćen na izolovanu mašinu | Administrator | Backup se ne šalje u projekat ni na internet |
| 2 | Spisak fajlova u ACIS direktoriju (samo nazivi, veličine i datumi) | Administrator | Zatvara U-06 i U-07 |
| 3 | Odluka o pseudonimizaciji i pristupu | Vlasnik | Prije korištenja podataka o zaradama i kupcima |
| 4 | Sat vremena sa računovođom i sat sa magacinom | Vlasnik | U-04 i vrste dokumenata |
| 5 | Pisani odgovor Art Computera o PDV 2027. | Vlasnik | Odmah, ne čeka batch |

## Obim

1. Tačna verzija Firebirda (K-10) i RDB$ provjera pomoću `tools/verification/rdb_inventory.sql` i poređenje sa katalogom
2. Izvoz konfiguracije bez ličnih podataka: parametri, vrste dokumenata, šeme knjiženja
3. Stvarni broj redova i popis korištenih, neaktivnih i nepoznatih tabela
4. Pokretanje 93 kontrolna pogleda `ERR_*` i popis pronađenih grešaka
5. Matrica dokumenata u upotrebi i njihov učinak na zalihe (koraci 1 i 2 iz [plana](../plans/INVENTORY-ANALYSIS-PLAN.md))
6. Prvih 20 snimljenih primjera i prvih 15 kartica pravila
7. Prvi krug benchmarka: B-01, B-03, B-04 i B-06

**Van obima:** produkcijski kod, pristup produkciji, dekompilacija klijenta, izbor konačne tehnologije.

## Acceptance kriteriji

- [ ] Svaki zadatak dela A prihvatio je recenzent koji nije učestvovao u radu, a kod rizika HIGH i validator
- [ ] 0 neobjašnjenih razlika između RDB$ tabela i kataloga
- [ ] Svaki parametar koji čita kod ima naziv, vrijednost i opis učinka
- [ ] Svaka vrsta dokumenta korištena u 2026. ima vlasnika, broj i učinak na zalihe
- [ ] Zbir stavki poređen sa `TRENUTNO_STANJE` i `RM_TRENUTNO_STANJE` za sve objekte, razlike popisane
- [ ] 20 primjera daje isti rezultat u dva uzastopna izvršenja
- [ ] Odnos početnih i konačnih knjiženja objašnjen i potvrđen od računovođe
- [ ] Rezultati benchmarka zapisani sa opisom okoline
- [ ] U repozitoriju nema ličnih podataka, tajni ni tuđeg izvornog koda

## Rizici

Kopija kasni (tada se radi samo tačka 5 kroz razgovore), stari klijent ne može raditi na testnoj kopiji zbog licence, ili kopija nema potpunu istoriju zbog godišnjih baza.

## Ako kopija nije moguća

Rezervni plan: administrator sam pokreće pripremljene upite na vlastitoj kopiji i dostavlja samo CSV rezultate koje je vlasnik pregledao.
