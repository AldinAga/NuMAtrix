# Nezavisna procjena tehnologija

Stanje podrške provjereno 23.12.2026. na zvaničnim stranicama. Ocjene su stručni sud, ne rezultat mjerenja. Konačan izbor slijedi nakon prototipa u fazi 2.

## Preporuka

**C# na .NET 10 LTS za klijent, backend i servise; WPF za klijent; PostgreSQL 18 kao vodeći kandidat za novu bazu, sa Firebirdom 5 kao kontrolnim kandidatom.** Sigurnost u izbor .NET-a i WPF-a je visoka, a u izbor baze srednja, jer zavisi od benchmarka.

## Klijent i jezik

| Opcija | Za | Protiv | Ocjena |
|---|---|---|---|
| **C# + WPF, .NET 10** | Zrele tabele za brz unos, štampa, smart kartice, `decimal` tip, zvaničan Firebird provider, velik izbor programera | Samo Windows; za napredne tabele vjerovatno plaćena komponenta | **Preporuka** |
| C# + WinUI 3 | Noviji izgled | Slabije tabele za gust unos podataka, manje iskustva u ERP-u | Rezerva |
| C# + Avalonia | Više platformi | Ta prednost ovdje nije potrebna | Ne |
| Delphi (VCL) | Vjerovatno blizak tehnologiji starog klijenta, vrlo brz desktop | Skupe licence, manje programera | Ne |
| Rust | Odličan za sistemske komponente | Nezreo ekosistem za velike poslovne forme; sporiji razvoj; brzina ERP-a rijetko zavisi od jezika | Ne za ERP. Moguć za usku komponentu ako mjerenje pokaže potrebu |

.NET 10 ima podršku do 14.11.2028. .NET 11 je STS i njegova podrška završava istog dana, pa ne donosi prednost. Prelazak na sljedeći LTS treba planirati unaprijed. ([Microsoft](https://dotnet.microsoft.com/en-us/platform/support/policy))

## Baza

| Kriterij | PostgreSQL 18 | Firebird 5 | Ostati na Firebirdu 3 |
|---|---|---|---|
| Podrška | Do 14.11.2030. | Aktivna grana, bez objavljenog datuma kraja | Još dobija ispravke (3.0.14, april 2026.), kraj nije objavljen |
| Izvještaji nad velikim podacima | Vrlo dobro, paralelni upiti, particije | Dobro, djelimično paralelno | Ograničeno |
| Oporavak na tačan trenutak | Ugrađen (WAL) | Inkrementalni `nbackup`, replikacija | Inkrementalni `nbackup` |
| Prelaz sa ACIS-a | Potrebno mapiranje tipova i kodiranja | Najlakši | Bez prelaza |
| Dostupnost stručnjaka | Velika | Mala | Mala |
| Uvođenje | Drugi sistem za održavanje | Isto znanje kao danas | Nema |

PostgreSQL 19 objavljen je 19.11.2026. i prerano ga je birati. ([PostgreSQL](https://www.postgresql.org/support/versioning), [Firebird](https://firebirdsql.org/en/server-packages/))

ACIS baza se **ne konvertuje** i ne nadograđuje u sklopu ovog projekta. Nova baza ima novu šemu.

## Ostalo

| Potreba | Prijedlog | Napomena |
|---|---|---|
| Backend | ASP.NET Core kao Windows servis ili na Linuxu | gRPC ili HTTP/JSON odlučuje prototip preko VPN-a |
| Pristup podacima | EF Core za obične operacije, Dapper ili čist SQL za izvještaje i obračune | |
| Čitanje ACIS-a | `FirebirdSql.Data.FirebirdClient` 10.3.4 | Zadnja stabilna verzija je iz novembra 2025. |
| PDF i izvještaji | Poređenje dvije biblioteke u prototipu | Provjeriti licencu za komercijalnu upotrebu |
| Zakazani poslovi | Vlastiti radni servis sa zapisom u bazi | |
| Praćenje | OpenTelemetry i strukturisani logovi | |
| Testovi | xUnit, testovi nad stvarnom bazom u kontejneru | |

## Šta bi promijenilo preporuku

- Poslovnice moraju dugo raditi bez veze: potreban je lokalni čvor, pa jednostavnost iste baze na oba mjesta dobija na težini.
- Benchmark pokaže da Firebird 5 zadovoljava sve ciljeve sa manjim operativnim rizikom.
- Radne stanice imaju Windows verzije koje .NET 10 ne podržava (U-17).
