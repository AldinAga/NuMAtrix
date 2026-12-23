# Protivrečnosti između sličnih procedura

Status svih redova: HYPOTHESIS. Tabela ne odlučuje koja je varijanta ispravna.
Reference na linije odnose se na tela bez komentara.

| ID | Pitanje | Varijanta A | Varijanta B | Kartica |
|---|---|---|---|---|
| P-01 | Šta znači vrsta akcije 5? | `CENU_IZLAZ_*`: grupa artikla; „svi“ je 10 | `C_IZL_*`, `CENU_ULAZ_*`, `MARZU_*`, `ROK_*`, `NACPL_*`, `DOK_*`: svi artikli | 002, 012, 016 |
| P-02 | Koliko vrsta postoji? | `CENU_IZLAZ_*`: listovi znaju 10, glavna poziva 1–6 i 10 | ostale porodice: 1–5 | 002 |
| P-03 | Kada traženje staje? | izlazna cena: rabat ili neto > 0 | ulazna cena, marža, način plaćanja, rok: vrednost nije NULL, pa i 0 zaustavlja; pragovi: nikada; `DOK_IZLAZ`: poslednji nivo briše prethodne | 002, 012, 016, 017, 020 |
| P-04 | Da li se traži grupa partnera? | izlazna cena, pragovi, ulazna marža, ulazni način plaćanja, rok: da | izlazna marža i izlazni način plaćanja: ne; ulazna cena: poziva se, ali je telo prazno | 016, 017, 018 |
| P-05 | Kako radi uslov plaćanja (122)? | izlazna cena, pragovi, `DOK_IZLAZ`: tabela `AKCIJA_USLOV` po prioritetu | ulazna cena i `DOK_ULAZ`: uslov 2 uvek važi; marža, rok, način plaćanja: samo plaćanje 2 | 003, 016, 017 |
| P-06 | Da li se gleda vreme? | izlazna i ulazna cena, pragovi, `DOK_*`: datum i vreme servera | marža, rok, način plaćanja: samo datum | 004, 017 |
| P-07 | Kako se računa kurs? | cenovnik: uz parametar 79 | akcija na izlazu: bez 79; akcija na ulazu: samo bruto; `CENU_PO_CENOVNIKU`: bez preračuna | 010, 016, 022 |
| P-08 | Da li budući cenovnik važi? | izlaz: ne | ulaz: da | 008, 015 |
| P-09 | Koji cenovnik ima prednost kod istog datuma? | izlaz: veći broj cenovnika | ulaz i `CENU_PO_CENOVNIKU`: nije određeno | 008, 015, 022 |
| P-10 | Cenovnik objekta kupca (186) | izlaz: `PP_OBJEKAT_CENOVNIK`, pa `PP_OBJEKAT` | `CENU_PO_CENOVNIKU`: samo `PP_OBJEKAT`, i to bez učinka za zaduženje kontakta (D-29); ulaz: ne postoji | 008, 022 |
| P-11 | Šta sabira prag? | firma (vrste 2–5): ceo dokument | PP, PPG, INT i firma za artikal: samo tekući red | 012, 013 |
| P-12 | Ko proverava da li su pragovi uključeni? | količina: procedura (259, tip, oznaka objekta) | iznos: samo okidač (260) | 012, 013 |
| P-13 | Parametri 159, 170 | izlazna i ulazna cena, pragovi, `DOK_IZLAZ`: čitaju se | marža, rok, način plaćanja: ne | 017, 018, 019 |
| P-14 | Kontakt i grupa kontakta | izlazna cena uz 170 = 1: imaju najviši prioritet | uz 170 = 0 i u svim drugim porodicama: ne postoje | 002 |
| P-15 | Koliko akcija se spaja na istom nivou? | izlazna cena: sve važeće | ulazna cena, marža, rok, način plaćanja: samo najnovija | 005, 016 |
| P-16 | Tipovi 55, 56, 57 i 58: ulaz ili izlaz? | `DNEVNIK`: 56 i 58 su ulaz, 55 i 57 izlaz; `DNEVNIK_FIN` i `RM_DNEVNIK_FIN`: obrnuto | `RM_DNEVNIK`: sva četiri su izlaz | 001, 015 |
| P-17 | Rabati 2–5 u konačnom dokumentu | akcija cene: ne vraćaju se | akcija praga: vraćaju se, ali se upisuju pogrešno (D-04) | 006, 012 |

Izvor za P-16: `DNEVNIK_BIU0_CENA_TARIFA`, linije 151 i 269; `RM_DNEVNIK_BIU0_CENA_TARIFA`, linije 151 i 269; `DNEVNIK_FIN_BIU1_CENA_TARIFA`, linije 138 i 247; `RM_DNEVNIK_FIN_BIU0_CENA_TARIFA`, linije 139 i 248. Ostali izvori su u karticama.
