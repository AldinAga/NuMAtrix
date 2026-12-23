# Izveštaj: BATCH-0007, paket za izolovanu kopiju baze

**Datum:** 23.12.2026. · **Status:** isporučen, čeka pregled vlasnika · **Otvara:** BATCH-0002, deo B (TASK-0002-010 do 013 i 015)

## Zaključak

Administrator dobija jedan ZIP i [uputstvo](../../tools/verification/isolated-copy/UPUTSTVO.txt) od četiri koraka: prekopira postojeći backup na računar bez mreže, pokrene dva fajla, preda jednu arhivu i obriše kopije. Ništa se ne instalira i ne treba nijedna lozinka. Ako backup ne postoji, uputstvo ga šalje firmi Art Computer ili vlasniku.

Ceo tok je isproban na izmišljenim podacima. **Na stvarnom backupu nije isproban.**

## Šta paket odgovara

| Korak | Pitanje | Zadatak |
|---|---|---|
| `sema` | Da li je struktura baze ista kao u izvozu koji imamo | 0002-010 |
| `podesavanja` | Koja su podešavanja uključena, 19 tabela | 0002-011 |
| `tabele`, `kontrole` | Koje se tabele koriste i koliko grešaka broje kontrole `ERR_*` | 0002-012 |
| `zalihe` | Koje se vrste dokumenata koriste i slaže li se stanje sa stavkama | 0002-013 |
| `brzina` | Prvi krug merenja: B-01, B-03, B-04, B-06 | 0002-015 |

TASK-0002-014 (20 snimljenih primera) nije obuhvaćen: za njega treba rad sa ljudima i starim programom.

## Zaštita

- Skripte rade samo nad bazom koju su same vratile, na računaru bez mreže i bez servera baze. Provera ne može da se isključi.
- Kopija je zaključana samo za čitanje. Merenje upisa koristi drugu, privremenu kopiju.
- Iz računara izlaze brojevi, procenti, vremena i nazivi podešavanja. Artikli i objekti imaju oznake, a iznosi i cene ostaju na računaru.
- Rezultati **ne idu u ovaj repozitorijum**, jer je javan. Mesto za njih je privatni razgovor projekta ili računar vlasnika, van foldera sa kodom.
- `expected/objects.csv` objavljuje nazive objekata baze i jednosmerne otiske koda, bez izvornog koda. Oko 1.600 naziva (ključevi, domeni, generatori) do sada nije bilo u repozitorijumu.

## Kako je provereno

| Provera | Rezultat |
|---|---|
| Automatski testovi | 58 za paket, na Linuxu i na Windowsu, 22 za `tools/governance`, 7 za `tools/metadata`; svi prolaze |
| Isporučeni paket na Windowsu (GitHub Actions), sopstveni Python i Firebird | odbija računar sa mrežom; ceo tok prolazi na izmišljenoj bazi |
| Puna struktura ACIS baze, 3.000 izmišljenih dokumenata | svih 6 koraka urađeno; 106 kontrolnih upita izmereno, 0 neuspelih |
| Obračun zaliha prema pravoj ACIS proceduri, nasumični podaci | 0 razlika, u svakom krugu oko 900 parova objekat i artikal |
| Oštećen, nepotpun, zamenjen ili star backup | svaki slučaj ima test: popravlja se sam ili se jasno imenuje |

Struktura se u probi razlikuje kod 56 objekata: 55 procedura je skraćeno samo zbog probe (nazivi duži od 31 znaka), a jedan okidač ima oštećen komentar u izvozu.

Pregledi: bezbednost, finansijski validator i nezavisni pregledač koda, u tri kruga. Svi obavezni nalazi su ispravljeni.

## Šta proba ne može da dokaže

- Da backup postoji, da je ceo i iz koje je verzije Firebirda.
- Koliko traju vraćanje i provere na stvarnoj veličini baze i da li je memorija računara dovoljna.
- Koliko su stari podaci neuredni. Paket ume da popravi stari zapis slova i preskoči duple ključeve, ali su primeri u probi veštački.
- Brzinu preko mreže i u starom programu. Mere se samo upiti u bazi.
- Ponašanje na računaru administratora: antivirus, prava, virtuelne mrežne kartice.
- Da u nazivima podešavanja nema imena osoba ili lozinke bez oznake. Zato uputstvo traži da ih čovek preleti pre predaje.

## Poznata ograničenja

- Poslednje cene i marže se ne porede sa stavkama.
- Preko oko 9 milijardi prosečna cena može da odstupi za 0,0001 zbog načina deljenja u Firebirdu.
- Ključ za „nepreneta" dokumenta je `HYPOTHESIS`: isti broj u dve godine se ne razlikuje.
- Kad je vraćanje išlo bez indeksa, paket uključuje i indekse koji su u produkciji možda bili isključeni.
- Uz numeraciju sa više korisnika brojevi se ponavljaju i u probi (111 od 150 sa pet korisnika). To je već poznata sumnja, a ne greška paketa.

## Izmene zajedničkih dokumenata, za koordinatora

| Dokument | Izmena |
|---|---|
| `PROJECT-STATUS.md`, `docs/HANDOVER.md` | BATCH-0007 isporučen; deo B čeka samo da administrator pokrene paket |
| `UNKNOWN-DATA.md`, U-01 | Put do odgovora je sada paket, umesto ručnog izvoza |
| `RISK-REGISTER.md` | Novi rizik: kopija sa ličnim podacima na računaru administratora. Mera: bez mreže, brisanje posle predaje, BitLocker |
| `docs/database/hard-coded-ids.md` (PR 4) | Zahtev za izvoz pet tabela pokriva korak `podesavanja` |
| `tools/verification/README.md`, BATCH-0002 | Link na paket; zadaci 010 do 013 i 015 koriste njegove rezultate |

## Potrebno od vlasnika

1. Pregled i spajanje PR 6.
2. Prosleđivanje paketa administratoru, sa otiskom ZIP-a poslatim odvojeno.

## Sledeći korak

Kad arhiva stigne, nastavlja se BATCH-0002, deo B.
