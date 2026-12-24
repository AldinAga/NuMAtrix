# BATCH-0004: merenje baze i arhitekture

**Datum:** 24.12.2026. · **Stanje:** čeka pregled vlasnika · **Zadaci:** [TASK-0004-001 do 005](../../tasks/BATCH-0004/)

Sve je mereno na izmišljenim podacima, na zasebnoj mašini. Produkcijski server nije korišćen, a kod za merenje nije deo buduće aplikacije.

## Preporuka

| Odluka | Preporuka | Šta je izmereno | Šta nedostaje pre prihvatanja |
|---|---|---|---|
| [ADR-0003](../adr/0003-modular-monolith-central-backend.md) centralni server aplikacije | **Prihvatiti pravac**, uz posebnu odluku o radu bez veze | Čuvanje dokumenta sa 50 stavki pri kašnjenju od 30 ms traje oko 5 s kada program sam šalje upite bazi, a ispod 0,1 s preko centralnog servera | Stvarno kašnjenje veze ([U-12](../../UNKNOWN-DATA.md)) i šta radnja mora da radi bez veze ([U-14](../../UNKNOWN-DATA.md)) |
| [ADR-0004](../adr/0004-dotnet-wpf-platform.md) C# i WPF | **Sačekati još jedan test** | Obična WPF tabela sa 128 kolona i 5.000 redova: strana dole za oko 0,1 s, unos količine 64 do 79 ms | Isti test na najstarijem računaru u firmi, sa pravom tastaturom ([U-17](../../UNKNOWN-DATA.md)) |
| [ADR-0005](../adr/0005-database-engine.md) baza | **PostgreSQL 18 za novi sistem**, ACIS ostaje na Firebirdu | Izveštaji su 2 do 6 puta, a čuvanje dokumenta 2 do 4 puta brži nego na Firebirdu 5. Kratki upiti su praktično jednaki. Povratak iz kopije prošao je na sve tri baze, a PostgreSQL se vraća i na izabrani trenutak | Potvrda na kopiji pravih podataka i ko će održavati PostgreSQL |
| [ADR-0006](../adr/0006-incremental-replacement.md) postepena zamena | **Prihvatiti**, sa dnevnim poređenjem kao obaveznim delom | Kopiranje samo novih redova nije primetilo nijednu od 3 izmenjene stare stavke; poređenje zbirova našlo je sve 3 | Odobrenje vlasnika; način čitanja iz ACIS-a |
| [ADR-0010](../adr/0010-money-and-rounding.md) novac i zaokruživanje | **Prihvatiti pravilo o decimalnom računanju**; redosled zaokruživanja PDV-a određuje računovođa | Obične binarne decimale daju drugačiji iznos na 3.713 od milion stavki | Pravilo računovođe i provera na stvarnim dokumentima |

Prihvatanje je odluka vlasnika. Nijedan status nije promenjen.

## Tri najvažnija nalaza

1. **Raspored podataka je važniji od izbora baze.** Kada se stanje čuva uz svaku promenu, umesto da se računa iz cele istorije, najprometniji artikal se nalazi za manje od 1 ms umesto za 130 do 260 ms. To važi na sve tri baze.
2. **Broj odlazaka preko mreže određuje brzinu u poslovnicama.** Isti dokument traži 168 odlazaka kada program sam radi sa bazom, a jedan preko centralnog servera. Zato promena baze sama ne bi ubrzala rad na daljinu.
3. **„Najveći broj plus jedan" pravi duple brojeve dokumenata** čim više ljudi radi istovremeno: sa 20 korisnika 867 do 899 od 1.000 na svim bazama. Zaključani brojač nije napravio nijedan. Isti način dodele pročitan je u kodu ACIS-a, a da li duplikati postoje u pravim podacima nije provereno.

## Šta ovo merenje ne dokazuje

- **Brzinu ACIS-a.** Oblik starih tabela i preračuna pročitan je iz izvoza baze, ali redosled poziva iz programa je pretpostavka. Stvarnu brzinu pokazuje tek snimak rada na kopiji ([U-01](../../UNKNOWN-DATA.md)).
- **Ponašanje pravih podataka.** Izmišljeni podaci nemaju greške, stare verzije redova ni stvaran raspored prometa.
- **Vašu vezu između objekata.** Kašnjenje od 10, 30 i 60 ms je zadato, bez gubitka paketa i bez enkripcije.
- **Vaš hardver.** Mereno je na deljenoj mašini sa 4 procesora, pa vredi odnos između rešenja, a ne sama vremena.
- **Broj korisnika koje server podnosi.** Dvadeset istovremenih korisnika pravilo je pauze od 0,1 do 0,3 sekunde, što nije prognoza za radni dan.

Ograničenja svakog merenja su uz rezultate.

## Provere

| Provera | Rezultat |
|---|---|
| Isti odgovori na sve tri baze | 20 pitanja po krugu, 168 poređenja, bez razlike |
| Stanje, knjiženja i brojevi posle istovremenog rada | Bez greške na sve tri baze |
| Izgubljen odgovor servera | 20 od 20 dokumenata sačuvano tačno jednom, na svakoj bazi |
| Povratak iz rezervne kopije | Isti brojevi i zbirovi u 10 tabela, na svakoj bazi |
| Ponovljivost | **Delimično.** Plan traži razliku ispod 10%. Preko veze sa kašnjenjem to ispunjava 131 od 132 merenja, a u lokalnim merenjima 131 od 241. Zaključci se oslanjaju samo na razlike koje stoje u oba kruga |
| Nezavisan pregled | U toku |

## Isporučeno

| Šta | Gde |
|---|---|
| Rezultati i okruženje | [docs/benchmarks/BATCH-0004](../benchmarks/BATCH-0004/README.md) |
| Poređenje baza | [ENGINES.md](../benchmarks/BATCH-0004/ENGINES.md) |
| Direktna veza i centralni server | [ARCHITECTURE.md](../benchmarks/BATCH-0004/ARCHITECTURE.md) |
| Velika tabela u Windows programu | [CLIENT.md](../benchmarks/BATCH-0004/CLIENT.md) |
| Zaokruživanje, kopiranje i povratak podataka | [MONEY-FEED-RECOVERY.md](../benchmarks/BATCH-0004/MONEY-FEED-RECOVERY.md) |
| Kod za ponavljanje | [prototypes/architecture-bench](../../prototypes/architecture-bench/README.md) |

## Predložene izmene zajedničkih dokumenata

Nisu unete, da se izbegnu sukobi sa otvorenim pull requestovima.

| Dokument | Izmena |
|---|---|
| `PROJECT-STATUS.md` | Arhitektura: „izmereno na izmišljenim podacima, čeka odluku vlasnika i potvrdu na kopiji" umesto „ništa nije mereno" |
| `ROADMAP.md`, Faza 2 | Stavka o prototipu sa simuliranim kašnjenjem ima dokaz; ostale stavke ostaju otvorene |
| `DECISIONS.md` | U kolonu „Šta je potrebno" uneti poslednju kolonu iz tabele preporuka |
| `RISK-REGISTER.md` | R-06: dupli brojevi pri istovremenom radu ponovljeni na sve tri baze u izmišljenom testu. R-05: deljenje u Firebirdu odseca ostatak, u PostgreSQL-u zaokružuje. R-10: centralni server povećava zavisnost od veze |
| `docs/benchmarks/README.md` | Veza ka BATCH-0004 umesto „No measurement exists yet" |
| `docs/plans/BENCHMARK-PLAN.md` | Merenje kašnjenja bez `tc netem`; sopstveni posrednik je proveren |
| `docs/HANDOVER.md` | Stanje ovog paketa i sledeći korak |

## Sledeći korak

Kada stigne kopija baze, isti upiti se ponavljaju na pravim podacima i snima se rad ACIS programa. Do tada su najkorisniji izmereno kašnjenje između objekata i proba velike tabele na najstarijem računaru.
