# BATCH-0004: merenje baze i arhitekture

**Datum:** 26.12.2026. · **Stanje:** čeka pregled vlasnika · **Zadaci:** [TASK-0004-001 do 005](../../tasks/BATCH-0004/)

Sve je mereno na izmišljenim podacima, na zasebnoj mašini. Produkcijski server nije korišćen, a kod za merenje nije deo buduće aplikacije.

## Preporuka

| Odluka | Preporuka | Šta je izmereno | Šta nedostaje pre prihvatanja |
|---|---|---|---|
| [ADR-0003](../adr/0003-modular-monolith-central-backend.md) centralni server aplikacije | **Zadržati pravac**, a prihvatiti ga kada se zna kako poslovnice danas rade i šta moraju bez veze | Pri kašnjenju od 30 ms dokument sa 50 stavki obično se čuva za manje od 0,1 s preko centralnog servera. Kada program sam šalje upite bazi, traje oko 5 s stavku po stavku, a 0,2 do 0,8 s kada ih šalje u grupi. Nisu mereni rad više radnji na jednom serveru ni varijanta sa procedurom u bazi | Stvarno kašnjenje veze (U-12), da li poslovnice rade direktno na centralnoj bazi (U-13) i šta moraju da rade bez veze (U-14), sve iz [liste pitanja](../../UNKNOWN-DATA.md) |
| [ADR-0004](../adr/0004-dotnet-wpf-platform.md) C# i WPF | **Sačekati još jedan test** | Obična WPF tabela sa 128 kolona i 5.000 redova: strana dole obično za oko 0,1 s, unos količine obično 64 do 79 ms, a sporiji unosi (p95) 95 do 111 ms | Isti test na najstarijem računaru u firmi, sa pravom tastaturom ([U-17](../../UNKNOWN-DATA.md)) |
| [ADR-0005](../adr/0005-database-engine.md) baza | **PostgreSQL 18 za novi sistem**, ACIS ostaje na Firebirdu | Kada radi jedan korisnik, duži izveštaji su oko 2 do 6 puta, a čuvanje dokumenta 2 do 4 puta brži nego na Firebirdu 5. Kada radi 20 korisnika, PostgreSQL je obično i dalje brži, ali je u sporijim slučajevima (p95) čuvanje podjednako, a liste i stanja su brži na Firebirdu 5. Prednost PostgreSQL-a su izveštaji, veća čuvanja i povratak na izabrani trenutak | Potvrda na kopiji pravih podataka i ko će održavati PostgreSQL |
| [ADR-0006](../adr/0006-incremental-replacement.md) postepena zamena | **Prihvatiti**, uz predlog dnevnog poređenja | Kopiranje samo novih redova nije primetilo nijednu od 3 izmenjene stare stavke; poređenje količina i vrednosti našlo je sve 3. Promenu datuma ili partnera ono ne vidi, a promenu cene vidi samo ako se menja neto vrednost | Odobrenje vlasnika; način čitanja iz ACIS-a |
| [ADR-0010](../adr/0010-money-and-rounding.md) novac i zaokruživanje | **Prihvatiti pravilo o decimalnom računanju**; način zaokruživanja, PDV po stavci ili na zbir i polazna cena su odluke računovođe | Računanje u binarnom zapisu (`double`) daje drugačiji iznos na 3.713 od milion stavki | Pravilo računovođe i provera na stvarnim dokumentima |

Prihvatanje je odluka vlasnika. Nijedan status nije promenjen.

## Tri najvažnija nalaza

1. **Raspored podataka je za svakodnevni rad važniji od izbora baze.** Kada se stanje čuva uz svaku promenu, stanje najprometnijeg artikla se dobija obično za manje od 1 ms. Kada se istorija sabira osam puta, bez odgovarajućih indeksa, traje 130 do 260 ms. Slično važi za liste i čuvanje dokumenta. Godišnji izveštaji od toga nisu brži i traže unapred pripremljene zbirove.
2. **Broj odlazaka preko mreže određuje brzinu u poslovnicama.** Isti dokument traži oko 160 do 170 odlazaka kada program šalje stavku po stavku, a jedan preko centralnog servera. Kod takvog čuvanja promena baze skoro ništa ne menja, dok bi se liste i unos artikla direktno iz PostgreSQL-a otvarali oko dva puta brže nego iz Firebirda.
3. **„Najveći broj plus jedan" pravi duple brojeve dokumenata** čim više ljudi radi istovremeno: sa 20 korisnika 867 do 899 od 1.000 na svim bazama. Zaključani brojač nije napravio nijedan. Isti način dodele pročitan je u kodu ACIS-a, a da li duplikati postoje u pravim podacima nije provereno.

## Šta ovo merenje ne dokazuje

- **Brzinu ACIS-a.** Oblik starih tabela i preračuna pročitan je iz izvoza baze, ali redosled poziva iz programa je pretpostavka. Stvarnu brzinu pokazuje tek snimak rada na kopiji ([U-01](../../UNKNOWN-DATA.md)).
- **Ponašanje pravih podataka.** Izmišljeni podaci nemaju greške, stare verzije redova ni stvaran raspored prometa.
- **Vašu vezu između objekata.** Kašnjenje od 10, 30 i 60 ms je zadato, bez gubitka paketa i bez enkripcije.
- **Vaš hardver.** Mereno je na deljenoj mašini sa 4 procesora, pa vredi odnos između rešenja, a ne sama vremena.
- **Broj korisnika koje server podnosi.** Test sa 20 istovremenih korisnika išao je direktno na bazu, bez centralnog servera, sa pauzama kraćim od 0,3 sekunde. To nije prognoza za radni dan.

Ograničenja svakog merenja su uz rezultate.

## Provere

| Provera | Rezultat |
|---|---|
| Isti odgovori na sve tri baze | 10 pitanja na dve veličine podataka u oba kruga, 168 merenja, bez razlike |
| Posle istovremenog rada: stanje jednako zbiru promena, duguje jednako potražuje, brojevi bez rupa i duplikata | Bez greške na sve tri baze; ostali odnosi, na primer knjiženja prema zbiru dokumenta, nisu provereni |
| Izgubljen odgovor servera | 20 od 20 dokumenata sačuvano tačno jednom i isti dokument vraćen pri ponavljanju, na svakoj bazi |
| Povratak iz rezervne kopije | Svaka vrednost u svakom redu 10 tabela ista kao u izvoru, na svakoj bazi |
| Ponovljivost | **Delimično.** Plan traži razliku ispod 10%. Preko veze sa kašnjenjem to ispunjava 131 od 132 merenja, a u lokalnim merenjima 127 od 236. Uz svaki odnos baza prikazan je raspon iz oba kruga |
| Nezavisan pregled | Šest nezavisnih pregleda u dva kruga, pa završna provera. Tražene su ispravke zaključaka, nekoliko brojeva i skripti, i sve su unete. Merenja nisu menjana, samo su dopunjena |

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
