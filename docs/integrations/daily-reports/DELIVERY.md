# Slanje dnevnih izveštaja

**Status:** predlog, [ADR-0021](../../adr/0021-report-generation-and-delivery.md). Sadržaj izveštaja je u [REPORTS.md](REPORTS.md).

## Kako radi

1. Kada dođe vreme, program čita podatke dana, pravi PDF fajlove i u jednoj transakciji čuva izveštaj, fajlove i po jednu isporuku za svakog primaoca.
2. Drugi korak šalje isporuke koje čekaju. PDF se više ne pravi ponovo, pa svi primaoci i svi pokušaji imaju iste bajtove.
3. Svaki pokušaj se upisuje u dnevnik. Baza odbija njegovu izmenu i brisanje, ali to ne štiti od nekoga ko ima potpuna prava nad bazom.

Program ne pamti ništa između dva koraka. Može da se ugasi u svakom trenutku, a dva primerka mogu raditi istovremeno. Isporuka se preuzima na 5 minuta, a jedno slanje sme da traje najviše 2, pa je drugi primerak ne šalje u isto vreme.

## Raspored

| Podešavanje | Značenje |
|---|---|
| Izveštaji, prodavnice | Šta se šalje; bez navedenih prodavnica važi za sve |
| Dani | Poslovni dani koji se izveštavaju, ne dani slanja |
| Vreme | Lokalno vreme firme. U proleće se nepostojeći sat pomera za sat, u jesen važi prvi od dva ista sata |
| Prethodni dan | Jutarnji izveštaj o jučerašnjem danu |
| Od, do | Novi raspored nikada ne šalje dane pre početka |
| Čekanje | Koliko se čeka prodavnica koja nije zaključila dan |
| Grupe primalaca | Imenovane grupe; svaki primalac dobija svoju poruku i ne vidi ostale |

Šema `config/schemas/company.schema.json` već ima `operational.emailSchedules` sa poljima `report`, `time` i `recipientsRole`. Za ovo bi trebalo dodati `days`, `from`, `to`, `previousDay`, `waitMinutes` i `shops`. Šema nije menjana, jer se o tome odlučuje uz ADR-0021.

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
- PDF sa imenima kupaca treba da ide samo zaposlenima kojima je potreban. Koliko dugo se čuvaju PDF i dnevnik nije odlučeno (U-43).
- Za rad su potrebni šifrovana veza, prijava na server, tajna van repozitorijuma i ispravni SPF, DKIM i DMARC zapisi domena.
- Ako firma koristi Microsoft 365: prijava lozinkom za SMTP se kod postojećih firmi podrazumevano isključuje krajem januara 2027, pa treba planirati OAuth ([Microsoft](https://techcommunity.microsoft.com/blog/Exchange/updated-exchange-online-smtp-auth-basic-authentication-deprecation-timeline/4489835), pročitano 26.12.2026). Koju poštu firma koristi nije poznato (U-43). To može uticati i na ACIS ako šalje kroz Microsoft 365.
