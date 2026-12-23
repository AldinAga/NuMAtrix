# Sigurnost

## Šta ne ulazi u repozitorij, projektni folder ni chat

Lozinke, API ključevi (SEF, web), PIN i PAC smart kartica, certifikati (`.pfx`, `.p12`), backupi baza, lični i platni podaci, te originalni SQL eksporti. Ako tajna ipak dospije u Git, smatra se kompromitovanom: prvo se mijenja, pa se onda uklanja iz istorije.

## Nalazi iz BATCH-0001

| ID | Nalaz | Oznaka | Preporuka |
|---|---|---|---|
| S-01 | `SefTabeleIzOsnovneBaze.sql` nije redigovan: zaglavlje sadrži internu adresu servera, putanju baze i pristupne podatke administratorskog naloga. Lozinka ima fabrički oblik. Naslijeđeni elaborat tvrdi da su ti podaci uklonjeni. | VERIFIED | Ukloniti zaglavlje iz fajla, provjeriti lozinku na serveru i promijeniti je u dogovoru sa Art Computerom |
| S-02 | Kolone za lozinke korisnika, SEF, web i sinhronizaciju su obični `VARCHAR`, a komentari opisuju podrazumijevanu lozinku. Iz DDL-a se ne vidi jesu li vrijednosti šifrovane. | VERIFIED (tip), UNKNOWN (sadržaj) | Provjeriti na kopiji, bez iznošenja vrijednosti |
| S-03 | Eksport nema uloga ni dozvola. Moguće je da se klijenti spajaju zajedničkim nalogom. | HYPOTHESIS | Provjeriti `RDB$USER_PRIVILEGES` i `MON$ATTACHMENTS` na kopiji |
| S-04 | Serverski operativni sistemi više nemaju redovne zakrpe. | REPORTED (verzije) | R-03 |
| S-05 | Port baze ne smije biti dostupan izvan VPN-a. Stanje nepoznato. | UNKNOWN | Administrator potvrđuje pravila zaštitnog zida |

Promjenu lozinke baze ne raditi bez Art Computera: klijenti i servisi je mogu imati upisanu u konfiguraciji, pa bi nepripremljena promjena zaustavila rad.

## Zahtjevi za novi sistem

- Klijent se nikada ne spaja direktno na bazu, samo na backend preko TLS-a.
- Lični korisnički nalozi, uloge po funkciji i objektu, MFA za administratore i daljinski pristup.
- Lozinke samo kao Argon2id ili ekvivalentan hash. Tajne servisa u zaštićenom skladištu, ne u bazi.
- Audit u koji se samo dodaje: ko, kada, sa koje stanice, stara i nova vrijednost. Proknjižen dokument se stornira, ne briše.
- PIN smart kartice se ne upisuje u logove niti trajno čuva.
- Razdvojene okoline; u testnoj samo pseudonimizovani podaci.
- Backup 3-2-1 sa jednom kopijom van mreže i redovno isprobanim vraćanjem.
- Potpisani instalacioni paketi, provjera zavisnosti i skeniranje tajni u CI.

## Lični podaci

Baza ima tabele za zarade, bolovanja, invalidnost, vjeroispovijest i nacionalnost radnika; popunjenost nije poznata. Neki od njih su posebne vrste podataka po Zakonu o zaštiti podataka o ličnosti. Prije kopiranja u testnu okolinu potrebna je odluka vlasnika o pseudonimizaciji i pristupu.
