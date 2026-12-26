# Pitanja: nova baza i prenos podataka

BATCH-0012, 26.12.2026. Uz svako pitanje stoji predlog, pa je dovoljno odgovoriti „može" ili napisati šta se menja. **Spiskove iz ACIS-a, imena i brojeve slati u privatni razgovor projekta, ne u ovaj repozitorijum, jer je javan.**

Do odgovora program za prenos ne pogađa: dokument čije značenje ne zna zadržava i ispisuje.

## Vlasnik

| # | Pitanje | Predlog |
|---|---|---|
| 1 | Koliko istorije treba u novom sistemu? | Tekuća i prethodna godina sa svim dokumentima. Starije ostaje u ACIS arhivi samo za čitanje, koliko traže zakonski rokovi |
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
| 20 | Kupuje li se od poljoprivrednika? | Odgovoreno 26.12.2026: ne. Ako se na kopiji ipak pojavi takva stavka, program je ispisuje |

## Administrator

| # | Pitanje | Zašto |
|---|---|---|
| 11 | Ima li svaka godina svoju bazu? (U-07) | Isti brojevi redova u dve godine moraju da dobiju nove oznake |
| 12 | Spisak vrsta dokumenata, objekata, artikala, tarifa, valuta i načina plaćanja, sa brojem upotreba | Svaka vrsta mora da dobije značenje pre prenosa |
| 13 | Koja je valuta u deviznim cenovnicima, i šta je valuta broj 1? | ACIS beleži samo „strana valuta" |
| 14 | Dimenzije artikala: centimetri ili milimetri? | ACIS ne beleži jedinicu |
| 15 | Vrednosti parametara 22, 79, 146, 171, 172 i 186 | Prodaja na komad, kurs, PDV kod promene cene, izbor cenovnika |
| 21 | Koriste li se akcije i posebne cene za kupce (tabele `AKCIJA_IZLAZ`)? | ACIS ih gleda pre svakog cenovnika, a prenos ih još ne obuhvata |
| 16 | Kada klijent preračunava trenutno stanje, i da li to neko pokreće ručno? | Objašnjava razlike između stanja i dokumenata |

Odgovori na 12, 14 i 15 mogu delom da se pročitaju iz izolovane kopije baze, čim stigne (U-01).
