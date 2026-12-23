# Pitanja: potraživanja, obaveze i plaćanja

Samo pitanja; dokument ne tvrdi šta je propisano. Pitanja o knjiženju avansa u KIR su već Q-05, Q-06 i Q-41 u [zakonskim knjigama](../statutory-books/PITANJA-ZA-RACUNOVODJU.md), a o početku roka kupca pitanja 3 i 4 u [rm-twins](../../database/rm-twins.md). Brojevi su privremeni.

**Tri najvažnija:** RP-01, RP-02 i RP-05.

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| **RP-01** | Kako se danas uplata povezuje sa računom: ručno, po pozivu na broj ili od najstarijeg računa? Pokažite jednu delimičnu uplatu i jednu uplatu za više računa. | računovođa | Pravila nema u bazi, a novi sistem mora da ga ima | [200](BR-FIN-200.md) |
| **RP-02** | Upisuje li klijent `ID_REDA_ZA_ZATVARANJE`, `IZNOS_ZATVOREN` i `ZATVOREN` i u kom trenutku? Kako nastaje IOS: iz tih polja ili iz prometa? | Art Computer | Određuje da li se otvorene stavke mogu preneti iz podataka | [200](BR-FIN-200.md) |
| RP-03 | Šta se radi sa preplatom i sa razlikom od nekoliko dinara? Postoji li dozvoljeno odstupanje pri zatvaranju? | računovođa | Tolerancija ne postoji u bazi | [200](BR-FIN-200.md) |
| RP-04 | Šta se radi kada se iznos ili konto računa promeni pošto je zatvoren uplatom? | računovođa | Baza to dozvoljava bez traga | [200](BR-FIN-200.md) |
| **RP-05** | Avans iskorišćen samo delom: koji iznos i PDV se vezuju za konačni račun i sa koliko decimala? Ima li razlika od nekoliko para između avansa i veze? | računovođa | Baza čuva iznos sa PDV u celim dinarima | [203](BR-FIN-203.md) |
| RP-06 | Koji je dokument u vezi `ZAGLAVLJE_ID`, a koji `KREIRAN_OD_ZAGLAVLJE_ID`? Zašto je iznos sa PDV ceo broj? | Art Computer | Prenos veza avansa | [203](BR-FIN-203.md) |
| RP-07 | Radi li firma kompenzacije i cesije? Ko proverava da su strane jednake i kako se knjiže? Priložite po jedan primer bez podataka partnera. | računovođa | Provera i knjiženje nisu u bazi | [205](BR-FIN-205.md), [206](BR-FIN-206.md) |
| RP-08 | Zašto cesija u konačnom skupu ima vrstu 768, a kompenzacija 769, dok su u početnom obe 768? | Art Computer | Prepoznavanje dokumenata pri prenosu | [206](BR-FIN-206.md) |
| RP-09 | Koji kurs važi za račun, a koji za uplatu u valuti: srednji, kupovni ili prodajni, i na koji dan? Ko knjiži kursnu razliku? | računovođa | Baza ne računa kursnu razliku | [207](BR-FIN-207.md), [209](BR-FIN-209.md) |
| RP-10 | Koristi li se funkcija za preuređenje kursa, sa kojim pragom i da li je posle nje neki kurs nestao? | računovođa | Može da obriše ispravan kurs | [208](BR-FIN-208.md) |
| RP-11 | Radi li se sa više stranih valuta? Unosi li se kurs po valuti ili samo jedan? | vlasnik procesa | Jedna procedura poznaje samo jednu valutu | [207](BR-FIN-207.md) |
| RP-12 | Obračunava li se kamata kupcima? Kojom metodom i sa kojim zaokruživanjem? | računovođa | Obračun nije u bazi | [210](BR-FIN-210.md) |
| RP-13 | Da li program upozori na zabranjenog kupca ili prekoračen limit? Ko sme da odobri izuzetak? | vlasnik procesa | Baza to ne sprečava | [211](BR-FIN-211.md) |
| RP-14 | Šalju li se opomene, po kojoj starosti duga i u koliko koraka? Gde se beleži da je opomena poslata? | vlasnik procesa | Nema traga u bazi | [211](BR-FIN-211.md) |
| RP-15 | Kako se unosi izvod banke: ručno ili iz datoteke? U kom formatu i po čemu se prepoznaje partner? | računovođa | Uvoz nije u bazi | [211](BR-FIN-211.md) |
| RP-16 | Ko odobrava plaćanje dobavljaču i kako se sprečava dupli nalog banci? | vlasnik procesa | Više virmana za istu likvidaturu je dozvoljeno | [204](BR-FIN-204.md) |
| RP-17 | Koja je razlika između `PLACANJE_RACUNA` i `RM_PLACANJE_RACUNA` i zašto obe pokazuju na početno zaglavlje? Čita li servis zapis o brisanju pod imenom `PLACANJE_BON`? | Art Computer | Prenos plaćanja i ispravnost sinhronizacije | [202](BR-FIN-202.md) |
| RP-18 | Koristi li firma redovno mesečno zaduživanje kontakata sa odbijanjem dana odsustva? | vlasnik procesa | Ako ne, pravilo se ukida | [212](BR-FIN-212.md) |
| RP-19 | Od kog datuma teče rok dobavljaču: od datuma njegovog računa, otpremnice ili prijema? Upisuje li se uvek broj računa dobavljača? | računovođa | Dva skupa računaju različito, a bez broja početni ne računa dospeće | [201](BR-FIN-201.md) |
| RP-20 | Ako objekat kupca nema svoj rok, treba li da važi rok kupca? | vlasnik procesa | Danas rok dobavljača na objektu briše rok kupca | [201](BR-FIN-201.md) |
