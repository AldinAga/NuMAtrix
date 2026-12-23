# Zarade: pitanja

Ovo su samo pitanja; dokument ne tvrdi šta je propisano. Brojevi su privremeni. Tri najvažnija su podebljana. Za odgovor ne slati prave platne liste ni lične podatke.

| # | Pitanje | Za koga | Zašto je važno | Kartica |
|---|---|---|---|---|
| P-ZR-01 | **Koristi li se modul zarada danas, za koliko vrsta radnog odnosa i ko pravi konačni obračun: ACIS ili spoljni program?** | računovođa, vlasnik | Odlučuje da li se zarade uopšte prave ili samo povezuju | [BR-PAY-001](BR-PAY-001.md) |
| P-ZR-02 | **Koje formule klijent koristi za bruto iz neta, neto iz bruta, najnižu i najvišu osnovicu i srazmeru poreskog umanjenja?** | Art Computer | U bazi ih nema; bez njih nema pouzdanog poređenja sa starim obračunom | [BR-PAY-001](BR-PAY-001.md) |
| P-ZR-03 | **Radi li proizvodnja po učinku? Ako radi grupa, unosi li se svakom članu puna količina ili njegov deo?** | proizvodnja | Od toga zavisi da li je S-ZR-24 stvarna preplata | [BR-PAY-011](BR-PAY-011.md) |
| P-ZR-04 | Kada klijent prenosi obračun iz početnog u konačni skup, i mogu li se posle toga menjati redovi zarade? | Art Computer | Zaključavanje i istorija | [BR-PAY-004](BR-PAY-004.md) |
| P-ZR-05 | Koristi li se za stopu i osnovice datum isplate ili period zarade? Šta kada je zarada za jun isplaćena u julu, a šifarnik promenjen 1.7? | računovođa | Dva skupa rade različito | [BR-PAY-007](BR-PAY-007.md) |
| P-ZR-06 | Šta znači nula sati u redu zarade: poništavanje ili ručno upisan iznos bez sati? | obračun zarada | Komentar u kodu ukazuje na nameru, rezultat je sumnjiv | [BR-PAY-004](BR-PAY-004.md) |
| P-ZR-07 | Šta klijent upisuje u `OSNOVNI_IZNOS`: iznos pre ili posle procenta? | Art Computer | Od toga zavisi S-ZR-05 | [BR-PAY-002](BR-PAY-002.md) |
| P-ZR-08 | Nepuno radno vreme: je li ugovorena zarada upisana za puno ili za ugovoreno vreme? | računovođa | Od toga zavisi S-ZR-06 | [BR-PAY-002](BR-PAY-002.md) |
| P-ZR-09 | Ima li radnika sa više važećih ugovora u istom mesecu? Kako se unosi promena zarade usred meseca? | obračun zarada | Baza uzima jedan ugovor | [BR-PAY-003](BR-PAY-003.md) |
| P-ZR-10 | Bolovanje preko 30 dana: koji procenat važi i odakle se unosi? Šta se radi dok odluka nije stigla? | računovođa | Baza bez odluke daje punu zaradu | [BR-PAY-005](BR-PAY-005.md) |
| P-ZR-11 | Kako se računa prosek za odmor i bolovanje do 30 dana: broj meseci, koja primanja ulaze, šta sa novim radnikom? | računovođa, Art Computer | Pravilo je samo u klijentu | [BR-PAY-005](BR-PAY-005.md) |
| P-ZR-12 | Kako se deli obustava kada zarada nije dovoljna, kojim redom i postoji li granica? Ko umanjuje preostali dug? | računovođa | Baza nema granicu ni redosled | [BR-PAY-009](BR-PAY-009.md) |
| P-ZR-13 | Na koliko decimala i u kom trenutku se zaokružuje: red, porez, doprinos, isplata? | računovođa, Art Computer | Stari redovi imaju razlike do 0,02 | [BR-PAY-002](BR-PAY-002.md) |
| P-ZR-14 | Isplaćuje li se zarada iz više delova (akontacija, konačni)? Kako se porez i doprinosi dele između njih? | računovođa | Tabele to predviđaju, pravilo nije u bazi | [BR-PAY-001](BR-PAY-001.md) |
| P-ZR-15 | Čemu služi kontrolni obračun i koristi li se? | računovođa | Kontrolni obračuni se sabiraju | [BR-PAY-008](BR-PAY-008.md) |
| P-ZR-16 | Knjiži li se zarada u glavnu knjigu ručno ili automatski? Na kom nivou: radnik, radna jedinica, mesto troška? | računovođa | Obim veze sa kupljenim programom | [BR-PAY-001](BR-PAY-001.md) |
| P-ZR-17 | Dobijaju li prodavci ili monteri zaradu po dokumentu? Koji način ima prednost ako su popunjena dva? | prodaja, montaža | Kod i komentar se ne slažu | [BR-PAY-012](BR-PAY-012.md) |
| P-ZR-18 | Menja li se cena operacije po datumu i čuva li se stara cena? | proizvodnja | Baza ne gleda datum | [BR-PAY-010](BR-PAY-010.md) |
| P-ZR-19 | Prenose li se neiskorišćeni dani odmora u sledeću godinu i do kada? | kadrovi | Baza sabira sve godine | [BR-PAY-013](BR-PAY-013.md) |
| P-ZR-20 | Koje se osetljive kolone (zdravlje, sindikat, veroispovest, nacionalnost, porodica) stvarno popunjavaju, po kom osnovu i ko im pristupa? | vlasnik, pravnik | Šta se prenosi, šta briše i kako se pseudonimizuje kopija | [BR-PAY-001](BR-PAY-001.md) |
| P-ZR-21 | Unosi li se procenat dodatka na učinak i javlja li program grešku kod većih iznosa? | proizvodnja, obračun zarada | Baza prekida unos kada je zarada reda sa procentom veća od oko 922 | [BR-PAY-011](BR-PAY-011.md) |
