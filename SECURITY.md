# Sigurnost

## Šta ne ulazi u repozitorij, projektni folder ni chat

Repozitorijum je javan od 23.12.2026, odlukom vlasnika. Sve što se pošalje smatra se trajno objavljenim, uključujući istoriju.

Lozinke, API ključevi (SEF, web), PIN i PAC smart kartica, certifikati (`.pfx`, `.p12`), backupi baza, lični i platni podaci, te originalni SQL eksporti. Isto važi za fontove i slike bez licence za objavljivanje, i za stvarne podatke firmi (PIB, računi, adrese lokacija) u `config/`. Ako tajna ipak dospije u Git, smatra se kompromitovanom: prvo se mijenja, pa se onda uklanja iz istorije.

## Nalazi o sadašnjem sistemu

Vode se privatno, van ovog repozitorijuma (odluka vlasnika, 26.12.2026). Ovde se ne upisuju ni nalazi ni pitanja iz kojih se vide.

## Zahtjevi za novi sistem

- Klijent se nikada ne spaja direktno na bazu, samo na backend preko TLS-a.
- Lični korisnički nalozi, uloge po funkciji i objektu, MFA za administratore i daljinski pristup.
- Lozinke samo kao Argon2id ili ekvivalentan hash. Tajne servisa u zaštićenom skladištu, ne u bazi.
- Audit u koji se samo dodaje: ko, kada, sa koje stanice, stara i nova vrijednost. Proknjižen dokument se stornira, ne briše.
- PIN smart kartice se ne upisuje u logove niti trajno čuva.
- Razdvojene okoline; u testnoj samo pseudonimizovani podaci.
- Backup 3-2-1 sa jednom kopijom van mreže i redovno isprobanim vraćanjem.
- Potpisani instalacioni paketi, provjera zavisnosti i skeniranje tajni u CI.

## Odvajanje firmi

- Firma se određuje pri prijavi na serveru, nikad iz zahteva klijenta. Brend nije zaštita.
- Svaka firma ima svoju bazu, nalog baze, ključeve, foldere, backup i audit. Nepoznata firma je greška.
- Server proverava dozvolu i aktivan modul; sakriveno dugme nije zaštita.
- Logo i šabloni koje firma otpremi smatraju se nepouzdanim. SVG sme da sadrži samo putanje.
- Podešavanja sadrže samo naziv tajne (`secret://...`), nikad vrednost.
- Pravila po slojevima i obavezni testovi: [TENANT-ISOLATION.md](docs/architecture/TENANT-ISOLATION.md).

## Lični podaci

Baza ima tabele za zarade, bolovanja, invalidnost, vjeroispovijest i nacionalnost radnika; popunjenost nije poznata. Neki od njih su posebne vrste podataka po Zakonu o zaštiti podataka o ličnosti. Prije kopiranja u testnu okolinu potrebna je odluka vlasnika o pseudonimizaciji i pristupu.
