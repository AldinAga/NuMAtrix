# Plan benchmark testiranja

Mjeri se **isključivo na izolovanoj kopiji**. Nijedan test, trace ni upit ne pokreće se na produkciji.

## Šta želimo saznati

1. Koliko je ACIS brz danas, da bi postojao pošten cilj.
2. Da li je usko grlo baza, mreža ili klijent.
3. Koja baza i raspodjela logike odgovaraju novom sistemu.

## Okolina

Kopija vraćena preko `gbak`, na mašini što sličnijoj serveru. Zapisati: verziju Firebirda, `firebird.conf`, veličinu stranice i keša, CPU, RAM, disk i stanje statistike indeksa. Testovi se rade na dvije mreže: lokalno i sa simuliranim VPN kašnjenjem i propusnošću izmjerenim na stvarnim lokacijama (`tc netem`). Kopija vraćena iz backupa ima svježe indekse i nema starih verzija redova, pa je brža od produkcije. To treba navesti uz svaki rezultat.

## Hipoteze iz DDL-a

| ID | Radnja | Zašto je sumnjiva |
|---|---|---|
| B-01 | Lista dokumenata za period i objekat | `ZAGLAVLJE` nema indeks po datumu ni objektu |
| B-02 | Unos dokumenta sa 1, 50 i 200 stavki | Do sedam trigera po stavci, uz pozive do 46 procedura |
| B-03 | Preračun stanja za artikal sa mnogo prometa | Procedura sabira cijelu istoriju artikla u objektu |
| B-04 | Zalihe po objektu, svi artikli | `RM_TRENUTNO_STANJE` nema indeks po artiklu i objektu |
| B-05 | Izmjena matičnih podataka, npr. 1.000 artikala | Svaka izmjena broji redove u `SINHRONIZACIJA_IZMENE` upitom `LIKE` bez indeksa; generator je na 481.676 |
| B-06 | Dodjela broja dokumenta, 1, 5 i 20 istovremenih korisnika | `MAX+1` bez zaključavanja i jedinstvenosti |
| B-07 | KIR/KPR i kartica konta za mjesec i godinu | Duge procedure bez indeksa po datumu |
| B-08 | Mješovito opterećenje: unos, kasa i izvještaj istovremeno | Realan radni dan |

## Mjere

- Trajanje: p50, p95, p99 i najduže, najmanje 30 ponavljanja, posebno za hladan i topao keš
- Broj upita i mrežnih krugova po radnji (Trace API)
- Čitanja stranica, sekvencijalna i indeksna čitanja (`MON$` tabele, plan upita)
- Sukobi i greške pri istovremenom radu
- Trajanje backupa i vraćanja

## Poređenje kandidata

Isti podaci, isti hardver i ista radnja kroz: ACIS na Firebirdu 3 (referenca), Firebird 5 i PostgreSQL 18. Za nove kandidate mjeri se i pozivanje kroz backend. Podešavanja se zapisuju, a svaki kandidat dobija jednako vrijeme za podešavanje. Koristi se dizajn sa odgovarajućim indeksima, jer se ne poredi loša šema sa dobrom.

## Pravila odluke

- Razlika manja od 20% na p95 smatra se nevažnom; tada odlučuju održavanje i rizik.
- Kandidat koji ne prođe test vraćanja iz backupa ispada bez obzira na brzinu.
- Dodavanje indeksa u postojeći ACIS može biti brza korist, ali samo uz saglasnost Art Computera i test na kopiji.

## Acceptance kriteriji

- [ ] Dva nezavisna izvršenja razlikuju se manje od 10% na p50
- [ ] Skripte i sirovi rezultati su u repozitoriju, bez stvarnih podataka
- [ ] Za svaku sporu radnju poznat je uzrok, ne samo vrijeme
- [ ] Vlasnik potvrdio da izabrane radnje odgovaraju stvarnim problemima
