# Registar rizika

Vjerovatnoća i uticaj: N nizak, S srednji, V visok. Ocjene su stručna procjena, ne mjerenje.

| ID | Rizik | Dokaz | V | U | Mjera | Vlasnik |
|---|---|---|---|---|---|---|
| R-01 | ACIS ne podržava PDV režim od 1.1.2027. | Podrška nepoznata; propis na snazi | S | V | Odmah tražiti pisanu potvrdu i testirati u demo okruženju | Vlasnik |
| R-02 | Poslovna logika u starom klijentu ostane neotkrivena | Komentar u `RM_DNEVNIK_AD0`: ažuriranje zaliha prebačeno "u kod" 2013.; 594 tabele nema nijedna rutina u bazi | V | V | Snimanje SQL prometa na kopiji, posmatranje korisnika, testovi pariteta | Projekat |
| R-03 | Serverski OS bez sigurnosnih zakrpa | CentOS 7 bez podrške od 30.6.2024., Windows Server 2012 ESU istekao 13.10.2026. (verzije prijavio vlasnik) | V | V | Izolacija mreže, provjeren offline backup, plan zamjene hosta nezavisno od novog ERP-a | Vlasnik, administrator |
| R-04 | Pogrešno tumačenje odnosa početnih i konačnih knjiženja | Parametri i grupe naloga mogu isključiti dokumente iz konačnih knjiženja | S | V | Potvrda računovođe prije bilo kakvog dizajna finansija; novi sistem ne nudi isključivanje prometa iz evidencija bez odobrenog osnova | Vlasnik, računovođa |
| R-05 | Razlike u zaokruživanju | Redoslijed obračuna zavisi od toga koje je polje korisnik promijenio; miješaju se 2 i 4 decimale | V | V | ADR-0010, testovi za svako ulazno polje | Projekat |
| R-06 | Dupli brojevi dokumenata | `P_DODELI_BROJ_DOKUMENTA` računa `MAX+1`, a na `ZAGLAVLJE` i `RM_ZAGLAVLJE` nema UNIQUE ograničenja; na praznoj bazi dve istovremene transakcije dobile su isti broj ([proba](docs/database/document-numbering.md)) | S | V | Provjera duplikata na kopiji; u novom sistemu zaključana sekvenca i jedinstvenost u bazi | Projekat |
| R-07 | Loš kvalitet istorijskih podataka | 518 FK na 4.939 kolona sa `_ID`; 1 CHECK; rutine u bazi ne bacaju izuzetke | V | V | Profilisanje podataka prije migracije, karantin za neispravne redove | Projekat |
| R-08 | Slaba kontrola lozinki u starom sistemu | Više kolona za lozinke su obična tekstualna polja; jedan eksport sadrži pristupne podatke | S | V | Vidi [SECURITY.md](SECURITY.md), promjena lozinke baze | Vlasnik, administrator |
| R-09 | Spor između prava Art Computera i analize sistema | Ugovor nije dostavljen | S | V | Pravni pregled; specifikacija ponašanja umjesto kopiranja koda | Vlasnik, pravnik |
| R-10 | Prekid veze sa poslovnicom zaustavi prodaju | Topologija i offline zahtjevi nepoznati | S | V | Odluka U-14 prije ADR-0003; L-PFR lokalno; predlog je mali računar u radnji (ADR-0020) | Projekat |
| R-11 | Dvostruko pisanje tokom prelaza | Tipično za postepenu zamjenu | S | V | Jedan vlasnik po poslovnoj činjenici (ADR-0006), dnevno usaglašavanje | Projekat |
| R-12 | Obim preraste kapacitet | 173.763 linije SQL-a u bazi, plus klijent | V | V | Popis korištenih funkcija; ne prenositi neaktivno | Vlasnik, projekat |
| R-13 | Promjena propisa tokom razvoja | Više izmjena SEF, fiskalnih i PDV propisa u 2026. | V | S | Izolovani adapteri, mjesečna provjera zvaničnih izvora | Projekat |
| R-14 | Projekat zavisi od jedne osobe i jednog AI alata | Privatni projekat | S | V | Dokumentacija u repozitoriju, ponovljivi alati, vanjski pregled finansijskih dijelova | Vlasnik |
| R-15 | Testna kopija sadrži lične i platne podatke | Modul zarada ima 174 tabele | V | V | Pseudonimizacija prije korištenja, pristup po potrebi | Projekat |
| R-16 | Baza se ne može obnoviti iz SQL eksporta | Firebird 3.0.11 odbija 55 procedura iz eksporta zbog predugih naziva | S | V | Oslanjati se samo na provjeren `gbak` backup; probni restore u BATCH-0002 | Administrator |
| R-17 | Podaci jedne firme postanu vidljivi drugoj | Platforma je namenjena za više firmi; pravi backend još ne postoji | N | V | Posebna baza po firmi, provera na serveru, testovi izolacije (ADR-0013) | Projekat |
| R-18 | Priprema za druge kupce uspori zamenu ACIS-a | Obim proizvoda je proširen pre kraja Discovery faze | S | V | Samo tačke proširenja; druga firma tek posle dokazanog rada u prvoj | Vlasnik, projekat |
| R-19 | Font ili slika bez odgovarajuće licence | Licenca za Gotham Rounded nije dostavljena | S | S | Font se ne koristi i ne stavlja u repozitorijum dok licenca nije potvrđena; umesto njega Nunito sa otvorenom licencom | Vlasnik |
| R-20 | Šablon firme izostavi obavezan element računa | Provera šablona još ne postoji | S | V | Obavezni elementi dolaze iz paketa propisa; šablon bez njih se odbija | Projekat, računovođa |
| R-21 | Izmena podešavanja naruši knjiženja iz prošlosti | Zaokruživanje, vrednovanje i početak godine su podešavanja | S | V | Zaključavanje posle prvog knjiženja, odobrenje druge osobe (ADR-0014) | Računovođa, projekat |
| R-30 | Izveštaj sa imenima kupaca stigne pogrešnoj osobi | Dostavljeni ACIS PDF sadrži imena kupaca i zaposlenih | S | V | Imenovane grupe primalaca, poruka po osobi, u tekstu poruke samo zbirovi, rok čuvanja | Vlasnik, projekat |
| R-31 | Uprava odlučuje na osnovu nepotpunog dana ili izveštaja koji nije stigao | ACIS raspored slanja nema ishod; opšta tabela poslate pošte nema grešku ni broj pokušaja | S | S | Oznaka PRIVREMENO, dnevnik slanja, spisak problema, nadzor sa drugog mesta | Projekat |
| R-32 | Slanje pošte stane zbog promene prijave kod Microsofta | Prijava lozinkom se podrazumevano isključuje krajem januara 2027; pružalac pošte nepoznat | N | S | Proveriti pružaoca pošte (U-43), OAuth | Administrator |
| R-33 | Istekne fiskalna kartica ili radnja ostane bez ispravnog L-PFR-a | Rokovi kartica i rezervni uređaji nisu poznati (U-44) | S | V | Popis rokova i rezervni uređaj po radnji ([zaštitni element](docs/integrations/fiscalization/SECURITY-ELEMENT.md)) | Vlasnik, administrator |
| R-34 | Dupli dokument posle nejasnog ishoda slanja PFR-u, SEF-u ili eOtpremnici | Prekid posle slanja a pre odgovora ponovljen je u [lokalnim probama](docs/batches/BATCH-0005-REPORT.md) | S | V | Sačuvan ID zahteva i usaglašavanje statusa; fiskalni račun se ne šalje dvaput | Projekat |
| R-35 | Kopija baze sa ličnim podacima ostane na računaru administratora | Paket za izolovanu kopiju vraća punu bazu | S | V | Mašina bez mreže, BitLocker, brisanje posle predaje rezultata | Administrator |
| R-36 | Zeleni testovi na praznoj bazi shvate se kao dokaz za rad firme | Referentni skup je snimljen na izmišljenim podacima ([BATCH-0008](docs/batches/BATCH-0008-REPORT.md)) | S | V | Ponoviti snimanje na pravoj kopiji pre bilo kakvog zaključka | Projekat |
| R-37 | Vraćena baza deluje ispravno, a nije | Baza se u probi pokrenula i sa oštećenom kopijom ([BATCH-0010](docs/batches/BATCH-0010-REPORT.md)) | S | V | Kopija važi tek posle probe koja sve pročita i uporedi zbirove (ADR-0019) | Projekat, administrator |
| R-38 | Dva aktivna servera ili dva aktivna računara u istoj radnji | Rezervni računar sa starom kopijom u probi je drugi put iskoristio isti avans | N | V | Prebacivanje odlučuje čovek, tačan redosled preuzimanja (ADR-0019, ADR-0020) | Projekat |
| R-45 | Sajt proda robu koje nema | Između čitanja porudžbina i objave zalihe postoji razmak od jednog ciklusa; ponovljeno u [lokalnoj probi](docs/integrations/web-shop/SPEC.md) | S | S | Rezerva zalihe, ponovna objava posle svake porudžbine, čovek rešava sukob; bez korpe rizik ne postoji | Projekat |
| R-46 | Pogrešna ili nulta cena izađe na sajt | Izbor cene u ACIS-u završava nulom kada ništa ne nađe (BR-PRC-001) | S | V | Cena bez vrednosti se ne objavljuje, velika promena čeka čoveka (ADR-0026) | Projekat |
| R-47 | Precrtana cena na sajtu nije propisana prethodna cena | Zakon o trgovini, član 37; sajt prikazuje „Redovnu cenu" uz sniženja do 57 % | S | V | Pitanje za pravnika (U-64), istorija cena u ERP-u | Vlasnik, pravnik |
| R-48 | Porudžbina se izgubi jer poruka sa sajta nije stigla | Zvanično uputstvo ne opisuje ponavljanje i gasi slanje posle uzastopnih grešaka | S | V | ERP sam čita porudžbine; noćno poređenje | Projekat |
