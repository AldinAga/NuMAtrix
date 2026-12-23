# Pitanja: glavna knjiga

Brojevi su privremeni. Pitanja koja već postoje u [PITANJA-ZA-RACUNOVODJU](../statutory-books/PITANJA-ZA-RACUNOVODJU.md) (Q-01 do Q-42) nisu ponovljena; ovde se nadovezuju na Q-01, Q-02, Q-17 i Q-38.

**Tri najvažnija:** P-GL-01, P-GL-02 i P-GL-03.

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| P-GL-01 | **Kako se dokument pretvara u stavke naloga?** Koja rutina klijenta čita `KNJIZENJE_*`, kojim redom bira varijantu i konto (artikal, grupa, kategorija, vrsta; objekat; osnovni i sintetički) i gde upisuje razliku od zaokruživanja? | Art Computer | Bez toga se automatsko knjiženje ne može ponoviti | [BR-FIN-107](BR-FIN-107.md) |
| P-GL-02 | **Šta u praksi znači zaključan nalog i ko sme da ga menja?** Kada se period smatra zatvorenim i da li je ikada menjan posle predate prijave ili bilansa? | računovođa | Baza dozvoljava svaku izmenu, pa pravilo mora doći od vas | [BR-FIN-103](BR-FIN-103.md) |
| P-GL-03 | **Kako stavke dolaze u konačna knjiženja?** Prenosom, ponovnim knjiženjem ili ručno? Treba li oba skupa da imaju iste brojeve i datume naloga (parametar 145)? | računovođa | Određuje koji skup je glavna knjiga za migraciju; dopuna U-04 | [BR-FIN-101](BR-FIN-101.md) |
| P-GL-04 | Proveravate li redovno neuravnotežene naloge? Koja razlika se toleriše i na kojem kontu se zatvara? | računovođa | Baza je ne sprečava | [BR-FIN-102](BR-FIN-102.md) |
| P-GL-05 | Da li broj naloga treba da bude jedinstven po grupi, po grupi i objektu, i da počinje od 1 svake godine? Da li su rupe dozvoljene? | računovođa | Danas se isti broj može pojaviti više puta | [BR-FIN-100](BR-FIN-100.md) |
| P-GL-06 | Kako knjižite storno: negativnim iznosom na istoj strani ili na suprotnoj strani? Čemu služi oznaka `STORNO` na stavci? | računovođa | Oznaka ne menja zbir, a šema ima posebno polje za storno | [BR-FIN-102](BR-FIN-102.md) |
| P-GL-07 | Može li datum stavke da se razlikuje od datuma naloga? Koji od njih određuje period u bruto bilansu? | računovođa | Kolone su nezavisne | [BR-FIN-103](BR-FIN-103.md) |
| P-GL-08 | Koja konta smeju samo na jednu stranu i koja traže mesto troška, profitni centar ili objekat? Da li vas program danas upozorava? | računovođa | Podešavanje postoji, a baza ga ne proverava | [BR-FIN-103](BR-FIN-103.md) |
| P-GL-09 | Koja grupa naloga služi za početno stanje, a koje za zatvaranje i završna knjiženja? Kako se otvara nova godina? | računovođa | U isključenom kodu početno stanje je grupa sa `ID` 5 | [BR-FIN-104](BR-FIN-104.md) |
| P-GL-10 | Određujete li konta po artiklu, vrsti artikla ili objektu? Postoje li izuzeci? | računovođa | Generatori ukazuju na artikal i vrstu; ostali nivoi su možda prazni | [BR-FIN-108](BR-FIN-108.md) |
| P-GL-11 | Koje podatke koristite za bilans stanja, bilans uspeha i zaključni list: iz programa, iz Excela ili iz drugog alata? Možete li dati jednu zatvorenu godinu za poređenje? | računovođa | Obračun nije u bazi | [BR-FIN-110](BR-FIN-110.md) |
| P-GL-12 | Kada obrišete ili ispravite proknjižen dokument, ko briše ili stornira njegove stavke u nalogu? | vlasnik procesa | Baza ih ostavlja | [BR-FIN-111](BR-FIN-111.md) |
| P-GL-13 | U koju grupu naloga ide koja vrsta dokumenta i da li je jedan nalog po danu, po objektu ili po dokumentu? | vlasnik procesa | Pet mogućih izvora, bez redosleda | [BR-FIN-111](BR-FIN-111.md) |
| P-GL-14 | Da li je kontni okvir menjan i kako su stare godine prikazane posle toga? | računovođa | Stavke čuvaju `ID` konta, pa promena oznake menja i stare izveštaje | [BR-FIN-109](BR-FIN-109.md) |
| P-GL-15 | Dele li partneri isti konto kupca ili dobavljača? | vlasnik procesa | Promena naziva partnera menja naziv zajedničkog konta | [BR-FIN-109](BR-FIN-109.md) |
| P-GL-16 | Skenira li se barkod naloga i gde? | vlasnik procesa | Isti je u oba skupa | [BR-FIN-105](BR-FIN-105.md) |
| P-GL-17 | Postoje li redovi sa `ID` 0 u zaglavlju, objektu, korisniku i šifarnicima šeme po dogovoru i šta znače? | Art Computer | Od njih zavisi potpunost izveštaja i unos šeme | [BR-FIN-106](BR-FIN-106.md) |
| P-GL-18 | Koji su svi načini formiranja konta (komentar navodi 0 do 4) i šta znače vrednosti u `KNJIZENJE_USLOV` i `KNJIZENJE_KONTO_OPISNO`? | Art Computer | Potrebno za čitanje šeme | [BR-FIN-108](BR-FIN-108.md) |
| P-GL-19 | Zašto je isključeno održavanje `KONTO_TRENUTNO_STANJE` i čita li klijent te tabele? | Art Computer | Prazne tabele mogu dati prazan izveštaj | [BR-FIN-104](BR-FIN-104.md) |
| P-GL-20 | Kako klijent sprečava dupli broj pri istovremenom unosu i da li proverava zaključan nalog pre svakog upisa? | Art Computer | Razdvaja stvarnu grešku od pravila koje postoji van baze | [BR-FIN-100](BR-FIN-100.md) |
