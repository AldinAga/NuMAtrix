# Pitanja: nova baza i prenos podataka

BATCH-0012, 26.12.2026. Uz svako pitanje stoji predlog, pa je dovoljno odgovoriti „može" ili napisati šta se menja. **Spiskove iz ACIS-a, imena i brojeve slati u privatni razgovor projekta, ne u ovaj repozitorijum, jer je javan.**

Do odgovora program za prenos ne pogađa: dokument čije značenje ne zna zadržava i ispisuje.

## Vlasnik

| # | Pitanje | Predlog |
|---|---|---|
| 1 | Koliko istorije treba u novom sistemu? | Odgovoreno 26.12.2026: nijedan stari dokument, novi sistem počinje prazan 2027, a sve ostalo ostaje u ACIS-u |
| 22 | Šta se prenosi kao početno stanje i kog dana se počinje? | Artikli, važeće cene i akcije, partneri, stanje robe, otvorene porudžbine i neplaćeni iznosi. Dan određujete vi; koordinator je pitanje već postavio |
| 23 | Popis pre početka: da li se roba broji veče pre prvog dana? | Da, a razlike se upisuju u ACIS pre preuzimanja stanja |
| 24 | Kreću li sve prodavnice istog dana? | Program sada otvara sve odjednom. Za kretanje jedne po jedne plan mora da se dopuni |
| 25 | Porudžbine sa uplaćenim avansom: završavaju li se u ACIS-u ili u novom sistemu? | Dok računovođa ne potvrdi kako se u konačan račun unosi avans iz ACIS-a, završiti ih u ACIS-u |
| 2 | Koje su prodavnice, magacini i proizvodnja od objekata u ACIS-u, i koji se više ne koriste? | Administrator pripremi spisak, vi označite |
| 3 | Koristi li se odvajanje robe za kupca (rezervacije) preko posebnog objekta u ACIS-u? | Prenosi se kao rezervacija, ne kao promet |
| 4 | Prodaje li se nešto na komad, a vodi u paketu? | Zadržati, ali da promena broja komada u paketu više ne menja staro stanje |
| 5 | Dva artikla sa istom šifrom, ili bez šifre: ko ih sređuje? | Osoba zadužena za artikle, u ACIS-u, pre prelaska. Dotle nova baza dodaje oznaku na šifru |

## Računovođa

| # | Pitanje | Predlog |
|---|---|---|
| 6 | Šta su početna, a šta konačna knjiženja, i po kojima se gleda stanje robe? (U-04) | Prvo preneti jedan skup i uporediti; koji, zavisi od odgovora |
| 7 | Šta znače oznake proknjižen, zaključan, zatvoren, storno i relativno na dokumentu? | Preneti ih kao podatak. Stanje se računa kao u ACIS-u, bez obzira na njih |
| 8 | Dokument se posle knjiženja ispravlja novim dokumentom, a ne izmenom starog. Prihvatljivo? | Da |
| 9 | PDV kod promene cene: u probi je ACIS za razliku od 20,00 sa PDV-om upisao PDV 4,00 umesto 3,33. To važi za jedno od podešavanja (parametar 146). Kako je u firmi? | Proveriti na kopiji |
| 10 | Ko prihvata razliku između ACIS-a i nove baze, i postoji li dozvoljeno odstupanje? | Vi, pismeno, bez odstupanja za količine i iznose |
| 17 | Koji su iznosi merodavni kod popisa? ACIS PDV računa od nabavne vrednosti, a pored nje drži i fakturnu | Nabavna vrednost, jer se samo ona slaže sa PDV-om |
| 18 | Kod uvoza: da li je kurs upisan kao broj dinara za jedan evro ili obrnuto? | Proveriti na nekoliko uvoznih dokumenata na kopiji |
| 19 | Prenos robe između objekata u ACIS-u nosi PDV, i to različit na dve strane. Treba li nam u izveštajima? | Ne prikazivati ga kao PDV za plaćanje |
| 26 | Koja konta su potraživanja od kupaca, obaveze prema dobavljačima, primljeni i dati avansi? | Proba koristi 204, 435, 430 i 150; pošaljite stvarni spisak |
| 27 | Zatvaraju li se uplate po računima u ACIS-u? | Ako ne, prenosi se tačan zbir po partneru, a računi i uplate ostaju kao odvojeni iznosi |
| 28 | Od koje maloprodajne vrednosti počinje knjiga: količina puta cena na taj dan, ili zbir starih dokumenata? | Količina puta cena, a razlika se knjiži u ACIS-u pre početka |
| 29 | Šta sa iznosom koji je ostao na artiklu bez količine? | Ne prenositi; vi ga rasknjižavate u ACIS-u |
| 20 | Kupuje li se od poljoprivrednika? | Odgovoreno 26.12.2026: ne. Ako se na kopiji ipak pojavi takva stavka, program je ispisuje |

## Administrator

| # | Pitanje | Zašto |
|---|---|---|
| 11 | Ima li svaka godina svoju bazu? (U-07) | Isti brojevi redova u dve godine moraju da dobiju nove oznake |
| 12 | Spisak vrsta dokumenata, objekata, artikala, tarifa, valuta i načina plaćanja, sa brojem upotreba | Svaka vrsta mora da dobije značenje pre prenosa |
| 13 | Koja je valuta u deviznim cenovnicima, i šta je valuta broj 1? | ACIS beleži samo „strana valuta" |
| 14 | Dimenzije artikala: centimetri ili milimetri? | ACIS ne beleži jedinicu |
| 15 | Vrednosti parametara 22, 79, 146, 171, 172 i 186 | Prodaja na komad, kurs, PDV kod promene cene, izbor cenovnika |
| 21 | Koje vrste akcija i posebnih cena se koriste: za koga (kupac, grupa, svi, kontakt), na šta (artikal, grupa, dobavljač, proizvođač) i ima li popusta po količini ili iznosu? | Vlasnik je 26.12.2026. potvrdio da se koriste. Prenose se za kupca, grupu kupaca i sve, na artikal, grupu artikala ili sve artikle. Ostale program zadržava |
| 32 | Koji rok plaćanja važi: broj dana sa dokumenta, datum plaćanja sa dokumenta ili datum sa stavke naloga? | Broj dana sa dokumenta |
| 33 | Knjiže li se zatvaranja konta 31.12. pre nego što bi se uzelo početno stanje? | Početno stanje uzeti pre tih knjiženja, inače su svi saldi nula |
| 34 | Da li su svi računi i prijemi proknjiženi pre dana početka? | Program ispisuje šta nije; proknjižiti pre početka |
| 35 | Kod prodaje na komad ACIS umanjuje vrednost zalihe za punu cenu paketa po svakom komadu. Ispraviti vrednost pre početka? | Da, u ACIS-u, uz popis |
| 36 | Kako se u ACIS-u pravi isporuka, rezervacija i povraćaj za porudžbinu, i da li kupac posle povraćaja i dalje čeka robu? | Isporuka se pravi iz porudžbine; povraćaj ponovo otvara količinu, a program svaki takav slučaj ispisuje |
| 30 | Kako se u ACIS-u označava da je porudžbina završena? | Proba uzima polje „obrađen". Ako se ne popunjava, stare porudžbine bi se pojavile kao otvorene |
| 31 | Jesu li kupci u prodavnicama upisani kao partneri ili kao kontakti? | Kontakti još nisu u modelu, pa bi porudžbina ostala bez kupca |
| 16 | Kada klijent preračunava trenutno stanje, i da li to neko pokreće ručno? | Objašnjava razlike između stanja i dokumenata |

Odgovori na 12, 14, 15, 21, 26, 30 i 31 mogu delom da se pročitaju iz izolovane kopije baze, čim stigne (U-01).
