# Slanje dnevnih izveštaja

**Status:** predlog, [ADR-0021](../../adr/0021-report-generation-and-delivery.md). Sadržaj izveštaja je u [REPORTS.md](REPORTS.md).

## Kako radi

1. Kada dođe vreme, program čita podatke dana, pravi PDF fajlove i u jednoj transakciji čuva izveštaj, fajlove i isporuku. Svaki red spiska ima svoj izveštaj.
2. Drugi korak šalje isporuke koje čekaju. PDF se više ne pravi ponovo, pa svi pokušaji imaju iste bajtove. Dva primaoca mogu imati različite brojke samo ako se podatak promenio između njihovih vremena.
3. Svaki pokušaj se upisuje u dnevnik. Baza odbija njegovu izmenu i brisanje, ali to ne štiti od nekoga ko ima potpuna prava nad bazom.

Program ne pamti ništa između dva koraka. Može da se ugasi u svakom trenutku, a dva primerka mogu raditi istovremeno. Isporuka se preuzima na 5 minuta, a jedno slanje sme da traje najviše 2, pa je drugi primerak ne šalje u isto vreme.

## Spisak primalaca

Vlasnik je 26.12.2026. tražio da u podešavanjima SuperAdministratora sam unosi mejlove i korisnike koji dobijaju izveštaje. Ekran i program za slanje koriste isti spisak: [ReportRecipients.cs](../../../prototypes/white-label/NexORIS.Core/ReportRecipients.cs). Jedan red je jedan primalac.

| Podešavanje | Značenje |
|---|---|
| Primalac | Korisnik ili upisana adresa. Korisniku se adresa čita u trenutku slanja, a blokiran korisnik ne dobija ništa |
| Uključen | Isključen red ne šalje ništa |
| Izveštaji | Ugovori, pazar, zbirni pregled; bar jedan |
| Prodavnice | Izabrane, ili sve, uključujući one koje se kasnije otvore |
| Dani | Poslovni dani koji se izveštavaju, ne dani slanja |
| Vreme | Lokalno vreme firme. U proleće se nepostojeći sat pomera za sat, u jesen važi prvi od dva ista sata |
| Prethodni dan | Jutarnji izveštaj o jučerašnjem danu |

Koliko se čeka prodavnica koja nije zaključila dan i koliko dana unazad se šalje posle zastoja podešava se jednom, za sve.

### Šta izmena menja

| Izmena | Posledica |
|---|---|
| Novi ili ponovo uključen red | Počinje od sledećeg izveštaja, ništa unazad. Ako privremeni izveštaj već jeste poslat, konačni ipak stiže |
| Drugi korisnik ili druga adresa | Uvek novi red. Tako nova osoba ne dobija ranije izveštaje sa imenima kupaca |
| Drugo vreme | Izveštaj dana se ne gubi i ne ponavlja. Ako je novo vreme već prošlo, a izveštaj nije poslat, ide odmah |
| Drugi izveštaji ili prodavnice | Važi za sve što se od tada napravi, pa i za zakasnele i konačne izveštaje |
| Uklonjen, isključen, blokiran ili sužen, ili je korisniku promenjena adresa | Već napravljena poruka koja čeka se povlači i ne pravi se ponovo za taj dan, osim konačnog izveštaja posle privremenog. Poruka čije je slanje već počelo ne može da se zaustavi |
| Korisnik je bez adrese ili blokiran kada izveštaj treba da se napravi | Izveštaj čeka 24 sata od svog termina, zatim se dan upisuje kao neposlat. Posle dužeg zastoja programa to može biti odmah |

Svako čuvanje ostaje kao verzija sa osobom i vremenom. Ako je neko drugi u međuvremenu sačuvao spisak, čuvanje se odbija. Čuva samo osoba sa dozvolom `reports.recipients.manage`. Baza odbija izmenu i brisanje verzija, ali ni to ne štiti od nekoga ko ima potpuna prava nad bazom.

Pri unosu ekran upozorava kada izveštaj sa imenima kupaca ide na upisanu adresu, kada korisnik nema adresu i kada bi ista adresa dobila isti izveštaj dva puta.

Polje `operational.emailSchedules` u `config/schemas/company.schema.json` ovim postaje suvišno. Šema nije menjana, jer se o tome odlučuje uz ADR-0021.

## Privremeni i konačni izveštaj

| Stanje | Šta se dešava |
|---|---|
| Sve prodavnice su zaključile dan | Šalje se u zakazano vreme |
| Neka nije | Čeka se do isteka roka, pa idu izveštaji sa oznakom PRIVREMENO u naslovu poruke, nazivu fajla i svakom PDF-u |
| Zatim je zaključila | Jednom ide verzija 2 sa oznakom „konačno" |
| Privremeni još čeka slanje kada nastane konačni | Privremeni se više ne šalje i u dnevniku ima oznaku „superseded". Samo poruka čije je slanje već počelo može stići u isto vreme |
| Dan ni posle 24 sata nije zaključen | Upisuje se u spisak problema. Konačni izveštaj ide kad god dan bude zaključen |
| Podatak je ispravljen posle konačnog izveštaja | Prototip ne šalje ništa. Da li treba, odlučuje vlasnik (U-41) |

## Ishod pokušaja

| Ishod | Primer | Sledeći korak |
|---|---|---|
| Prihvaćeno | Server je preuzeo poruku | Kraj |
| Privremeno | Server zauzet ili nedostupan | Ponovo posle 1, 5, 15, 30, 60, 120, 240 i 480 minuta, zatim neuspešno |
| Trajno | Adresa ne postoji | Odmah neuspešno, ostali primaoci nisu zadržani |
| Nepoznato | Veza pukla pre odgovora ili je program stao tokom slanja | Ponovo, najviše 9 pokušaja ukupno, sa istom oznakom poruke (`Message-ID`) |

Posle ishoda „nepoznato" primalac može dobiti istu poruku više puta, u najgorem slučaju 9, ako server svaki put primi poruku a nikad ne potvrdi. To se ne može potpuno sprečiti kod e-pošte. Izabrano je da izveštaj radije stigne više puta nego nijednom. Takva isporuka je na spisku problema označena kao „možda nije isporučeno".

**„Prihvaćeno" ne znači pročitano, pa ni isporučeno.** Server može poruku odbiti kasnije, posebnom porukom pošiljaocu. Prototip ne čita takve odbijenice; za rad je potrebno sanduče koje neko prati.

## Posle zastoja

Program šalje propuštene dane, najviše 7 unazad, sa napomenom da kasne. Broj dana je podešavanje, najmanje 1. Starije upisuje kao preskočene, da se praznina vidi.

Spisak problema sadrži neuspešne isporuke, preskočene dane, nezaključene dane i izveštaje koji nisu napravljeni na vreme. Ako ceo program stoji, sam sebe ne može prijaviti: potreban je nadzor sa drugog mesta.

## Bezbednost i privatnost

- Prototip prihvata samo adrese koje se završavaju na `.test` i server na istom računaru. Provera postoji u podešavanjima i još jednom neposredno pre slanja.
- Tekst poruke ima samo zbirne brojke. Imena kupaca su samo u PDF-u.
- PDF sa imenima kupaca treba da ide samo zaposlenima kojima je potreban. Program upozorava na upisanu adresu, ali je ne zabranjuje. Koliko dugo se čuvaju PDF i dnevnik nije odlučeno (U-43).
- Za rad su potrebni šifrovana veza, prijava na server, tajna van repozitorijuma i ispravni SPF, DKIM i DMARC zapisi domena.
- Ako firma koristi Microsoft 365: prijava lozinkom za SMTP se kod postojećih firmi podrazumevano isključuje krajem januara 2027, pa treba planirati OAuth ([Microsoft](https://techcommunity.microsoft.com/blog/Exchange/updated-exchange-online-smtp-auth-basic-authentication-deprecation-timeline/4489835), pročitano 26.12.2026). Koju poštu firma koristi nije poznato (U-43). To može uticati i na ACIS ako šalje kroz Microsoft 365.

### Obavezno pre rada sa stvarnim podacima

Iz nezavisne bezbednosne provere, BATCH-0015. Prototip ovo ne radi:

1. Proveriti prava primaoca, a ne samo da li je aktivan: ko izgubi pravo na ugovore ili pređe u drugu prodavnicu ne sme više da ih dobija.
2. Slanje imena kupaca na upisanu adresu: druga potvrda identiteta i odobrenje druge osobe, ili izričito pravilo vlasnika.
3. Upisanu adresu uporediti sa nalozima, jer blokiran korisnik sada može da dobija poštu kroz drugi red sa istom adresom.
4. Oznaka korisnika pripada jednoj osobi zauvek i ne prelazi na drugu.
5. Trag po ADR-0018: posebna prava aplikacije nad bazom, pečati na drugom mestu, zapis i o odbijenim pokušajima.
6. Brisanje ličnih podataka: adrese ostaju u starim verzijama i dnevniku, a rok nije odlučen (U-43).
7. Spisak problema prikazuje cele adrese i tekst servera, pa ga sme videti samo osoba sa pravom na spisak.
8. Svaka firma ima svoj program za slanje i svoju bazu isporuka.
