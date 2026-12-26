# Pitanja iz BATCH-0006

Nastavak spiska [PITANJA-ZA-RACUNOVODJU](statutory-books/PITANJA-ZA-RACUNOVODJU.md) (Q-01 do Q-42). Ovde su Q-43 do Q-144, bez ponavljanja. Ovo su samo pitanja; dokument ne tvrdi šta je propisano.

Dovoljan je kratak odgovor i, ako postoji, jedan primer dokumenta bez ličnih podataka. Prave platne liste ne slati.

## Prvih deset

Od njih zavisi najviše iznosa i odluka. Ostala mogu da sačekaju.

| # | Pitanje | Za koga |
|---|---|---|
| Q-54 | Kako se danas uplata povezuje sa računom: ručno, po pozivu na broj ili od najstarijeg računa? Pokažite jednu delimičnu uplatu i jednu uplatu za više računa. | računovođa |
| Q-43 | Šta u praksi znači zaključan nalog i ko sme da ga menja? Kada se period smatra zatvorenim i da li je ikada menjan posle predate prijave ili bilansa? | računovođa |
| Q-44 | Kako stavke dolaze u konačna knjiženja? Prenosom, ponovnim knjiženjem ili ručno? Treba li oba skupa da imaju iste brojeve i datume naloga (parametar 145)? | računovođa |
| Q-100 | Po čemu se prevoz, špedicija i carinski troškovi raspoređuju na artikle: po vrednosti, količini, težini, zapremini ili ručno? Da li je način isti za sve vrste troška? | vlasnik nabavke, računovođa |
| Q-64 | Kada račun prevoza stigne posle prijema, a deo robe je već prodat: da li se menja nabavna vrednost prijema, knjiži razlika ili se trošak vodi kao rashod? | računovođa |
| Q-76 | Po kojoj ceni, rabatu i nabavnoj ceni treba knjižiti povraćaj: sa prvobitnog računa ili današnjoj? Ko danas ispravlja cene? | računovođa i vlasnik procesa |
| Q-72 | Da li cena gotovog proizvoda na zalihi treba da sadrži samo materijal, ili i rad, energiju i druge troškove? Gde se rad sada dodaje? | računovođa |
| Q-104 | Kako se razdužuje materijal: posebnim dokumentom, automatski iz programa posle predajnice, ili jednom mesečno? Ko to radi? | vođa proizvodnje |
| Q-57 | Avans iskorišćen samo delom: koji iznos i PDV se vezuju za konačni račun i sa koliko decimala? Ima li razlika od nekoliko para između avansa i veze? | računovođa |
| Q-78 | Koristi li se modul zarada danas, za koliko vrsta radnog odnosa i ko pravi konačni obračun: ACIS ili spoljni program? | računovođa, vlasnik |

## Za računovođu, knjigovodstvo i obračun zarada

### Glavna knjiga

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-43 | Šta u praksi znači zaključan nalog i ko sme da ga menja? Kada se period smatra zatvorenim i da li je ikada menjan posle predate prijave ili bilansa? | računovođa | Baza dozvoljava svaku izmenu, pa pravilo mora doći od vas | [BR-FIN-103](general-ledger/BR-FIN-103.md) |
| Q-44 | Kako stavke dolaze u konačna knjiženja? Prenosom, ponovnim knjiženjem ili ručno? Treba li oba skupa da imaju iste brojeve i datume naloga (parametar 145)? | računovođa | Određuje koji skup je glavna knjiga za migraciju; dopuna U-04 | [BR-FIN-101](general-ledger/BR-FIN-101.md) |
| Q-45 | Proveravate li redovno neuravnotežene naloge? Koja razlika se toleriše i na kojem kontu se zatvara? | računovođa | Baza je ne sprečava | [BR-FIN-102](general-ledger/BR-FIN-102.md) |
| Q-46 | Da li broj naloga treba da bude jedinstven po grupi, po grupi i objektu, i da počinje od 1 svake godine? Da li su rupe dozvoljene? | računovođa | Danas se isti broj može pojaviti više puta | [BR-FIN-100](general-ledger/BR-FIN-100.md) |
| Q-47 | Kako knjižite storno: negativnim iznosom na istoj strani ili na suprotnoj strani? Čemu služi oznaka `STORNO` na stavci? | računovođa | Oznaka ne menja zbir, a šema ima posebno polje za storno | [BR-FIN-102](general-ledger/BR-FIN-102.md) |
| Q-48 | Može li datum stavke da se razlikuje od datuma naloga? Koji od njih određuje period u bruto bilansu? | računovođa | Kolone su nezavisne | [BR-FIN-103](general-ledger/BR-FIN-103.md) |
| Q-49 | Koja konta smeju samo na jednu stranu i koja traže mesto troška, profitni centar ili objekat? Da li vas program danas upozorava? | računovođa | Podešavanje postoji, a baza ga ne proverava | [BR-FIN-103](general-ledger/BR-FIN-103.md) |
| Q-50 | Koja grupa naloga služi za početno stanje, a koje za zatvaranje i završna knjiženja? Kako se otvara nova godina? | računovođa | U isključenom kodu početno stanje je grupa sa `ID` 5 | [BR-FIN-104](general-ledger/BR-FIN-104.md) |
| Q-51 | Određujete li konta po artiklu, vrsti artikla ili objektu? Postoje li izuzeci? | računovođa | Generatori ukazuju na artikal i vrstu; ostali nivoi su možda prazni | [BR-FIN-108](general-ledger/BR-FIN-108.md) |
| Q-52 | Koje podatke koristite za bilans stanja, bilans uspeha i zaključni list: iz programa, iz Excela ili iz drugog alata? Možete li dati jednu zatvorenu godinu za poređenje? | računovođa | Obračun nije u bazi | [BR-FIN-110](general-ledger/BR-FIN-110.md) |
| Q-53 | Da li je kontni okvir menjan i kako su stare godine prikazane posle toga? | računovođa | Stavke čuvaju `ID` konta, pa promena oznake menja i stare izveštaje | [BR-FIN-109](general-ledger/BR-FIN-109.md) |

### Uplate i dugovanja

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-54 | Kako se danas uplata povezuje sa računom: ručno, po pozivu na broj ili od najstarijeg računa? Pokažite jednu delimičnu uplatu i jednu uplatu za više računa. | računovođa | Pravila nema u bazi, a novi sistem mora da ga ima | [BR-FIN-200](receivables-payables/BR-FIN-200.md) |
| Q-55 | Šta se radi sa preplatom i sa razlikom od nekoliko dinara? Postoji li dozvoljeno odstupanje pri zatvaranju? | računovođa | Tolerancija ne postoji u bazi | [BR-FIN-200](receivables-payables/BR-FIN-200.md) |
| Q-56 | Šta se radi kada se iznos ili konto računa promeni pošto je zatvoren uplatom? | računovođa | Baza to dozvoljava bez traga | [BR-FIN-200](receivables-payables/BR-FIN-200.md) |
| Q-57 | Avans iskorišćen samo delom: koji iznos i PDV se vezuju za konačni račun i sa koliko decimala? Ima li razlika od nekoliko para između avansa i veze? | računovođa | Baza čuva iznos sa PDV u celim dinarima | [BR-FIN-203](receivables-payables/BR-FIN-203.md) |
| Q-58 | Radi li firma kompenzacije i cesije? Ko proverava da su strane jednake i kako se knjiže? Priložite po jedan primer bez podataka partnera. | računovođa | Provera i knjiženje nisu u bazi | [BR-FIN-205](receivables-payables/BR-FIN-205.md), [BR-FIN-206](receivables-payables/BR-FIN-206.md) |
| Q-59 | Koji kurs važi za račun, a koji za uplatu u valuti: srednji, kupovni ili prodajni, i na koji dan? Ko knjiži kursnu razliku? | računovođa | Baza ne računa kursnu razliku | [BR-FIN-207](receivables-payables/BR-FIN-207.md), [BR-FIN-209](receivables-payables/BR-FIN-209.md) |
| Q-60 | Koristi li se funkcija za preuređenje kursa, sa kojim pragom i da li je posle nje neki kurs nestao? | računovođa | Može da obriše ispravan kurs | [BR-FIN-208](receivables-payables/BR-FIN-208.md) |
| Q-61 | Obračunava li se kamata kupcima? Kojom metodom i sa kojim zaokruživanjem? | računovođa | Obračun nije u bazi | [BR-FIN-210](receivables-payables/BR-FIN-210.md) |
| Q-62 | Kako se unosi izvod banke: ručno ili iz datoteke? U kom formatu i po čemu se prepoznaje partner? | računovođa | Uvoz nije u bazi | [BR-FIN-211](receivables-payables/BR-FIN-211.md) |
| Q-63 | Od kog datuma teče rok dobavljaču: od datuma njegovog računa, otpremnice ili prijema? Upisuje li se uvek broj računa dobavljača? | računovođa | Dva skupa računaju različito, a bez broja početni ne računa dospeće | [BR-FIN-201](receivables-payables/BR-FIN-201.md) |

### Nabavka

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-64 | Kada račun prevoza stigne posle prijema, a deo robe je već prodat: da li se menja nabavna vrednost prijema, knjiži razlika ili se trošak vodi kao rashod? | računovođa | Naknadna izmena prebacuje celu razliku na preostalu robu (BR-INV-007). | [BR-DOC-101](purchasing/BR-DOC-101.md) |
| Q-65 | Koji troškovi ulaze u nabavnu vrednost, a koji direktno u rashod? Da li neodbitni PDV troška ulazi u nabavnu vrednost? | računovođa | Neodbitni PDV se danas ne upisuje u posebnu kolonu. | [BR-DOC-102](purchasing/BR-DOC-102.md) |
| Q-66 | Kako se ispravlja pogrešno unet račun troška: izmenom iznosa ili brisanjem i novim unosom? Upisuje li se uvek datum dokumenta dobavljača? | knjigovodstvo | Izmena već obračunatog iznosa daje pogrešan PDV, a bez datuma je PDV 0. | [BR-DOC-102](purchasing/BR-DOC-102.md) |
| Q-67 | Koristi li se podela troška po mestima troška i šabloni? Šta se radi sa ostatkom kada procenti nisu tačno 100? | računovođa | Baza ne proverava zbir. | [BR-DOC-103](purchasing/BR-DOC-103.md) |
| Q-68 | Kod povraćaja dobavljaču: po kojoj ceni se roba vraća i šta se dešava sa prevozom plaćenim za vraćenu robu? Unosi li se količina kao novi red ili naknadno, i ko uključuje „iz prošle godine“? | računovođa, nabavka | Danas trošak ostaje na preostaloj robi, a znak količine zavisi od načina unosa. | [BR-DOC-107](purchasing/BR-DOC-107.md) |
| Q-69 | Koji kurs važi za uvoz robe: na dan fakture, prijema ili carinjenja? Da li je isti za robu, prevoz i carinsku osnovicu? | računovođa, špediter | Polje za carinski kurs postoji, ali ne utiče na obračun. | [BR-DOC-108](purchasing/BR-DOC-108.md) |
| Q-70 | Pokreće li neko masovno sređivanje kursa i da li se posle toga redovi ručno preračunavaju? | knjigovodstvo | Zaglavlje dobija nov kurs, a redovi ostaju po starom. | [BR-DOC-108](purchasing/BR-DOC-108.md) |
| Q-71 | Kada se carina po dokumentu razlikuje od carine obračunate po stopama, šta je merodavno za nabavnu vrednost i gde se knjiži razlika? | računovođa, špediter | Dva podatka nisu povezana u bazi. | [BR-DOC-109](purchasing/BR-DOC-109.md) |

### Proizvodnja

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-72 | Da li cena gotovog proizvoda na zalihi treba da sadrži samo materijal, ili i rad, energiju i druge troškove? Gde se rad sada dodaje? | računovođa | Baza u cenu predajnice stavlja samo materijal. Od odgovora zavise vrednost zalihe i zarada po proizvodu | [BR-PRD-001](production/BR-PRD-001.md) |
| Q-73 | Da li se predajnica vrednuje po planskoj ceni ili po normativu? Da li se cena predajnice preračunava po kursu? Kolike su vrednosti parametara 79, 119, 160, 161, 253, 264, 325 i 404? | računovođa, očitavanje na kopiji | Bira izvor cene; 253 i 264 zajedno daju 0, a 404 menja cenu bez vrednosti i zavisi od načina unosa | [BR-PRD-009](production/BR-PRD-009.md) |
| Q-74 | Kada kasno stigne faktura materijala, da li se menja cena već predatih proizvoda? | računovođa | Baza je ne menja | [BR-PRD-010](production/BR-PRD-010.md) |
| Q-75 | Imaju li neki materijali drugačiju poresku stopu od gotovog proizvoda? | računovođa, očitavanje na kopiji | Tada cena predajnice zavisi od toga da li je artikal upisan odmah ili naknadno | [BR-PRD-009](production/BR-PRD-009.md) |

### Reklamacije

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-76 | Po kojoj ceni, rabatu i nabavnoj ceni treba knjižiti povraćaj: sa prvobitnog računa ili današnjoj? Ko danas ispravlja cene? | računovođa i vlasnik procesa | Razlika u primeru: 156 umesto 120 za kupca, 77,6471 umesto 60 za zalihu | [BR-DOC-202](claims/BR-DOC-202.md) |
| Q-77 | Kako se daje umanjenje cene bez povraćaja robe i kojim dokumentom? | računovođa | Tip dokumenta nije utvrđen | [BR-DOC-203](claims/BR-DOC-203.md) |

### Zarade

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-78 | Koristi li se modul zarada danas, za koliko vrsta radnog odnosa i ko pravi konačni obračun: ACIS ili spoljni program? | računovođa, vlasnik | Odlučuje da li se zarade uopšte prave ili samo povezuju | [BR-PAY-001](payroll/BR-PAY-001.md) |
| Q-79 | Koristi li se za stopu i osnovice datum isplate ili period zarade? Šta kada je zarada za jun isplaćena u julu, a šifarnik promenjen 1.7? | računovođa | Dva skupa rade različito | [BR-PAY-007](payroll/BR-PAY-007.md) |
| Q-80 | Šta znači nula sati u redu zarade: poništavanje ili ručno upisan iznos bez sati? | obračun zarada | Komentar u kodu ukazuje na nameru, rezultat je sumnjiv | [BR-PAY-004](payroll/BR-PAY-004.md) |
| Q-81 | Nepuno radno vreme: je li ugovorena zarada upisana za puno ili za ugovoreno vreme? | računovođa | Od toga zavisi S-ZR-06 | [BR-PAY-002](payroll/BR-PAY-002.md) |
| Q-82 | Ima li radnika sa više važećih ugovora u istom mesecu? Kako se unosi promena zarade usred meseca? | obračun zarada | Baza uzima jedan ugovor | [BR-PAY-003](payroll/BR-PAY-003.md) |
| Q-83 | Bolovanje preko 30 dana: koji procenat važi i odakle se unosi? Šta se radi dok odluka nije stigla? | računovođa | Baza bez odluke daje punu zaradu | [BR-PAY-005](payroll/BR-PAY-005.md) |
| Q-84 | Kako se računa prosek za odmor i bolovanje do 30 dana: broj meseci, koja primanja ulaze, šta sa novim radnikom? | računovođa, Art Computer | Pravilo je samo u klijentu | [BR-PAY-005](payroll/BR-PAY-005.md) |
| Q-85 | Kako se deli obustava kada zarada nije dovoljna, kojim redom i postoji li granica? Ko umanjuje preostali dug? | računovođa | Baza nema granicu ni redosled | [BR-PAY-009](payroll/BR-PAY-009.md) |
| Q-86 | Na koliko decimala i u kom trenutku se zaokružuje: red, porez, doprinos, isplata? | računovođa, Art Computer | Stari redovi imaju razlike do 0,02 | [BR-PAY-002](payroll/BR-PAY-002.md) |
| Q-87 | Isplaćuje li se zarada iz više delova (akontacija, konačni)? Kako se porez i doprinosi dele između njih? | računovođa | Tabele to predviđaju, pravilo nije u bazi | [BR-PAY-001](payroll/BR-PAY-001.md) |
| Q-88 | Čemu služi kontrolni obračun i koristi li se? | računovođa | Kontrolni obračuni se sabiraju | [BR-PAY-008](payroll/BR-PAY-008.md) |
| Q-89 | Knjiži li se zarada u glavnu knjigu ručno ili automatski? Na kom nivou: radnik, radna jedinica, mesto troška? | računovođa | Obim veze sa kupljenim programom | [BR-PAY-001](payroll/BR-PAY-001.md) |

## Za nabavku, prodaju, proizvodnju, magacin i vlasnika

### Glavna knjiga

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-90 | Kada obrišete ili ispravite proknjižen dokument, ko briše ili stornira njegove stavke u nalogu? | vlasnik procesa | Baza ih ostavlja | [BR-FIN-111](general-ledger/BR-FIN-111.md) |
| Q-91 | U koju grupu naloga ide koja vrsta dokumenta i da li je jedan nalog po danu, po objektu ili po dokumentu? | vlasnik procesa | Pet mogućih izvora, bez redosleda | [BR-FIN-111](general-ledger/BR-FIN-111.md) |
| Q-92 | Dele li partneri isti konto kupca ili dobavljača? | vlasnik procesa | Promena naziva partnera menja naziv zajedničkog konta | [BR-FIN-109](general-ledger/BR-FIN-109.md) |
| Q-93 | Skenira li se barkod naloga i gde? | vlasnik procesa | Isti je u oba skupa | [BR-FIN-105](general-ledger/BR-FIN-105.md) |

### Uplate i dugovanja

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-94 | Radi li se sa više stranih valuta? Unosi li se kurs po valuti ili samo jedan? | vlasnik procesa | Jedna procedura poznaje samo jednu valutu | [BR-FIN-207](receivables-payables/BR-FIN-207.md) |
| Q-95 | Da li program upozori na zabranjenog kupca ili prekoračen limit? Ko sme da odobri izuzetak? | vlasnik procesa | Baza to ne sprečava | [BR-FIN-211](receivables-payables/BR-FIN-211.md) |
| Q-96 | Šalju li se opomene, po kojoj starosti duga i u koliko koraka? Gde se beleži da je opomena poslata? | vlasnik procesa | Nema traga u bazi | [BR-FIN-211](receivables-payables/BR-FIN-211.md) |
| Q-97 | Ko odobrava plaćanje dobavljaču i kako se sprečava dupli nalog banci? | vlasnik procesa | Više virmana za istu likvidaturu je dozvoljeno | [BR-FIN-204](receivables-payables/BR-FIN-204.md) |
| Q-98 | Koristi li firma redovno mesečno zaduživanje kontakata sa odbijanjem dana odsustva? | vlasnik procesa | Ako ne, pravilo se ukida | [BR-FIN-212](receivables-payables/BR-FIN-212.md) |
| Q-99 | Ako objekat kupca nema svoj rok, treba li da važi rok kupca? | vlasnik procesa | Danas rok dobavljača na objektu briše rok kupca | [BR-FIN-201](receivables-payables/BR-FIN-201.md) |

### Nabavka

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-100 | Po čemu se prevoz, špedicija i carinski troškovi raspoređuju na artikle: po vrednosti, količini, težini, zapremini ili ručno? Da li je način isti za sve vrste troška? | vlasnik nabavke, računovođa | Baza ne raspoređuje. Isti prevoz daje prosek 110 ili 126,67 za isti artikal. | [BR-DOC-100](purchasing/BR-DOC-100.md) |
| Q-101 | Kako se vode delimične isporuke: ostaje li narudžbina otvorena i ko je zatvara? | nabavka | Sistem ne računa otvoreni ostatak. | [BR-DOC-105](purchasing/BR-DOC-105.md) |
| Q-102 | Ko održava carinske stope i kodove po artiklu, i od kog izvora? | nabavka, špediter | Istekla stopa daje carinu 0 bez poruke. | [BR-DOC-109](purchasing/BR-DOC-109.md) |
| Q-103 | Unose li se troškovi, carina i pakovanja već u narudžbinu, ponudu ili plan nabavke? | nabavka | U tim dokumentima obračun troška ne radi ispravno. | [BR-DOC-106](purchasing/BR-DOC-106.md) |

### Proizvodnja

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-104 | Kako se razdužuje materijal: posebnim dokumentom, automatski iz programa posle predajnice, ili jednom mesečno? Ko to radi? | vođa proizvodnje | Baza to ne radi. Ako dokument izostane, isti materijal vredi dva puta | [BR-PRD-011](production/BR-PRD-011.md) |
| Q-105 | Kada se potroši više ili manje materijala nego u normativu, ko to vidi i gde se razlika knjiži? | vođa proizvodnje i računovođa | Baza ne poredi plan i stvarno | [BR-PRD-011](production/BR-PRD-011.md) |
| Q-106 | Kako se unosi otpad pri krojenju mebla, drveta i sunđera: u količini normativa ili posebno? | tehnolog | Normativ nema polje za otpad | [BR-PRD-002](production/BR-PRD-002.md) |
| Q-107 | Koristite li poluproizvode? Da li svaki dobija svoju predajnicu pre gotovog proizvoda? | vođa proizvodnje | Bez toga je njegov deo cene 0 | [BR-PRD-004](production/BR-PRD-004.md) |
| Q-108 | Koji normativi se koriste: proizvodnja, konačni, provera, trgovina, po elementu? Šta znači „provera“? | tehnolog, Art Computer | Pet jednakih tabela; bazni obračun čita samo jednu | [BR-PRD-003](production/BR-PRD-003.md) |
| Q-109 | Kada kupac izabere drugi mebl ili kožu, kako se to odražava na utrošak i cenu? | vođa proizvodnje | Izbor se čuva po elementu, ali ga baza ne koristi za cenu ni zalihu | [BR-PRD-003](production/BR-PRD-003.md) |
| Q-110 | Popunjavate li na normativu procente za energiju, rad, ostale troškove i maržu? Ko gleda ukupan iznos? | tehnolog, komercijala | Obračun ima više grešaka; ako se ne koristi, ukida se | [BR-PRD-006](production/BR-PRD-006.md), [BR-PRD-007](production/BR-PRD-007.md) |
| Q-111 | Kada se radni nalog smatra završenim i šta se tada proverava? | vođa proizvodnje | Baza prihvata predajnicu i na zatvoren nalog | [BR-PRD-012](production/BR-PRD-012.md) |
| Q-112 | Da li treba čuvati stare verzije normativa? | tehnolog, računovođa | Posle izmene stara cena ne može da se ponovi | [BR-PRD-010](production/BR-PRD-010.md) |
| Q-113 | Da li je namerno da se pri dodavanju operacije na proizvod količina uvek vraća na 1? | tehnolog, Art Computer | Prepisuje unos korisnika | [BR-PRD-008](production/BR-PRD-008.md) |

### Reklamacije

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-114 | Gde se danas vode reklamacije: u ACIS-u, u svesci, u tabeli ili u drugom programu? Možemo li dobiti prazan obrazac? | vlasnik procesa (prodavnica) | Servisni modul u bazi deluje neupotrebljeno | [BR-DOC-204](claims/BR-DOC-204.md) |
| Q-115 | Otvara li se svake godine nova baza? Kako se tada unosi povraćaj robe prodate prošle godine i ko označava „iz prošle godine“? Unosi li se tada količina sa plusom ili minusom? Koriste li se tipovi 55 do 58 i koji je od njih povraćaj kupca? | vlasnik procesa, Art Computer | Veza sa računom tada možda nije moguća, a znak količine zavisi od oznake | [BR-DOC-200](claims/BR-DOC-200.md), [BR-DOC-201](claims/BR-DOC-201.md) |
| Q-116 | Kako se unosi zamena: povraćaj i nov račun, ili jedan račun sa minusom? | prodavnica | Menja knjige i fiskalni postupak | [BR-DOC-203](claims/BR-DOC-203.md) |
| Q-117 | Gde fizički i u programu stoji vraćena neispravna roba dok se ne odluči? | magacin | Baza je odmah vraća u prodajnu zalihu | [BR-DOC-203](claims/BR-DOC-203.md) |
| Q-118 | Gde se čuvaju broj i vreme prvobitnog fiskalnog računa pri refundaciji? Koji se dokazi traže od kupca? | prodavnica, Art Computer | Kolone za broj i vreme fiskalnog računa postoje u `RM_ZAGLAVLJE_VEZA_PU`, a referentni dokument u `RM_ZAGLAVLJE_REF_DOK`, ali su oba brojača 0 | [BR-DOC-200](claims/BR-DOC-200.md) |
| Q-119 | Kojoj robi pripada 920 serijskih brojeva i proverava li ih iko pri povraćaju? | magacin | Ne vide se na dokumentima | [BR-DOC-206](claims/BR-DOC-206.md) |
| Q-120 | Kako se trošak reklamacije prebacuje na dobavljača ili proizvodnju? | nabavka, proizvodnja | Nema veze u bazi | [NEDOSTACI](claims/NEDOSTACI.md) |

### Zarade

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-121 | Radi li proizvodnja po učinku? Ako radi grupa, unosi li se svakom članu puna količina ili njegov deo? | proizvodnja | Od toga zavisi da li je S-ZR-24 stvarna preplata | [BR-PAY-011](payroll/BR-PAY-011.md) |
| Q-122 | Dobijaju li prodavci ili monteri zaradu po dokumentu? Koji način ima prednost ako su popunjena dva? | prodaja, montaža | Kod i komentar se ne slažu | [BR-PAY-012](payroll/BR-PAY-012.md) |
| Q-123 | Menja li se cena operacije po datumu i čuva li se stara cena? | proizvodnja | Baza ne gleda datum | [BR-PAY-010](payroll/BR-PAY-010.md) |
| Q-124 | Prenose li se neiskorišćeni dani odmora u sledeću godinu i do kada? | kadrovi | Baza sabira sve godine | [BR-PAY-013](payroll/BR-PAY-013.md) |
| Q-125 | Koje se osetljive kolone (zdravlje, sindikat, veroispovest, nacionalnost, porodica) stvarno popunjavaju, po kom osnovu i ko im pristupa? | vlasnik, pravnik | Šta se prenosi, šta briše i kako se pseudonimizuje kopija | [BR-PAY-001](payroll/BR-PAY-001.md) |
| Q-126 | Unosi li se procenat dodatka na učinak i javlja li program grešku kod većih iznosa? | proizvodnja, obračun zarada | Baza prekida unos kada je zarada reda sa procentom veća od oko 922 | [BR-PAY-011](payroll/BR-PAY-011.md) |

## Za Art Computer

### Glavna knjiga

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-127 | Kako se dokument pretvara u stavke naloga? Koja rutina klijenta čita `KNJIZENJE_*`, kojim redom bira varijantu i konto (artikal, grupa, kategorija, vrsta; objekat; osnovni i sintetički) i gde upisuje razliku od zaokruživanja? | Art Computer | Bez toga se automatsko knjiženje ne može ponoviti | [BR-FIN-107](general-ledger/BR-FIN-107.md) |
| Q-128 | Postoje li redovi sa `ID` 0 u zaglavlju, objektu, korisniku i šifarnicima šeme po dogovoru i šta znače? | Art Computer | Od njih zavisi potpunost izveštaja i unos šeme | [BR-FIN-106](general-ledger/BR-FIN-106.md) |
| Q-129 | Koji su svi načini formiranja konta (komentar navodi 0 do 4) i šta znače vrednosti u `KNJIZENJE_USLOV` i `KNJIZENJE_KONTO_OPISNO`? | Art Computer | Potrebno za čitanje šeme | [BR-FIN-108](general-ledger/BR-FIN-108.md) |
| Q-130 | Zašto je isključeno održavanje `KONTO_TRENUTNO_STANJE` i čita li klijent te tabele? | Art Computer | Prazne tabele mogu dati prazan izveštaj | [BR-FIN-104](general-ledger/BR-FIN-104.md) |
| Q-131 | Kako klijent sprečava dupli broj pri istovremenom unosu i da li proverava zaključan nalog pre svakog upisa? | Art Computer | Razdvaja stvarnu grešku od pravila koje postoji van baze | [BR-FIN-100](general-ledger/BR-FIN-100.md) |

### Uplate i dugovanja

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-132 | Upisuje li klijent `ID_REDA_ZA_ZATVARANJE`, `IZNOS_ZATVOREN` i `ZATVOREN` i u kom trenutku? Kako nastaje IOS: iz tih polja ili iz prometa? | Art Computer | Određuje da li se otvorene stavke mogu preneti iz podataka | [BR-FIN-200](receivables-payables/BR-FIN-200.md) |
| Q-133 | Koji je dokument u vezi `ZAGLAVLJE_ID`, a koji `KREIRAN_OD_ZAGLAVLJE_ID`? Zašto je iznos sa PDV ceo broj? | Art Computer | Prenos veza avansa | [BR-FIN-203](receivables-payables/BR-FIN-203.md) |
| Q-134 | Zašto cesija u konačnom skupu ima vrstu 768, a kompenzacija 769, dok su u početnom obe 768? | Art Computer | Prepoznavanje dokumenata pri prenosu | [BR-FIN-206](receivables-payables/BR-FIN-206.md) |
| Q-135 | Koja je razlika između `PLACANJE_RACUNA` i `RM_PLACANJE_RACUNA` i zašto obe pokazuju na početno zaglavlje? Čita li servis zapis o brisanju pod imenom `PLACANJE_BON`? | Art Computer | Prenos plaćanja i ispravnost sinhronizacije | [BR-FIN-202](receivables-payables/BR-FIN-202.md) |

### Nabavka

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-136 | Klijent: kojim naredbama i redosledom upisuje trošak na redove, ko dobija ostatak od zaokruživanja i da li koristi `FORMULA` i `P_IZRACUNAJ_PROC_ZAV_TR`? | Art Computer | Bez toga se pravilo ne može preneti ni proveriti. | [BR-DOC-100](purchasing/BR-DOC-100.md) |
| Q-137 | Koji dokument se koristi za prijem po narudžbini i šta su vrste 17, 48, 57, 226, 228, 234, 418 i 774? | Art Computer, nabavka | Samo ove vrste zatvaraju narudžbinu u početnom skupu. | [BR-DOC-105](purchasing/BR-DOC-105.md) |

### Proizvodnja

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-138 | Zašto pogledi traže da radni nalog ima finansijski nalog? | Art Computer | Nalog bez njega nije vidljiv | [BR-PRD-012](production/BR-PRD-012.md) |

### Reklamacije

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-139 | Prepisuje li klijent cenu, rabat i nabavnu cenu sa računa kada se izabere izvorni dokument? Proverava li vraćenu količinu? | Art Computer | Baza to ne radi | [BR-DOC-201](claims/BR-DOC-201.md), [BR-DOC-202](claims/BR-DOC-202.md) |
| Q-140 | U kojoj jedinici je `GARANTNI_ROK` i štampa li se garantni list? | Art Computer, prodaja | Broj nema jedinicu | [BR-DOC-205](claims/BR-DOC-205.md) |

### Zarade

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-141 | Koje formule klijent koristi za bruto iz neta, neto iz bruta, najnižu i najvišu osnovicu i srazmeru poreskog umanjenja? | Art Computer | U bazi ih nema; bez njih nema pouzdanog poređenja sa starim obračunom | [BR-PAY-001](payroll/BR-PAY-001.md) |
| Q-142 | Kada klijent prenosi obračun iz početnog u konačni skup, i mogu li se posle toga menjati redovi zarade? | Art Computer | Zaključavanje i istorija | [BR-PAY-004](payroll/BR-PAY-004.md) |
| Q-143 | Šta klijent upisuje u `OSNOVNI_IZNOS`: iznos pre ili posle procenta? | Art Computer | Od toga zavisi S-ZR-05 | [BR-PAY-002](payroll/BR-PAY-002.md) |

## Za pravnika

### Reklamacije

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| Q-144 | Koji rokovi i koji podaci su obavezni u evidenciji reklamacija za nameštaj? Od kog dana teku i kada miruju? Molimo tekst iz Službenog glasnika. | pravnik | Imamo samo napomenu koja nije iz zvaničnog glasila. Bez potvrde se rok ne sme ugraditi | [NEDOSTACI](claims/NEDOSTACI.md) |
