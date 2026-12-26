# Sumnje na greške u starom sistemu

Nijedna nije ispravljena. Status svih: HYPOTHESIS.
„Model“ znači da je ponašanje dobijeno izvršavanjem procedure u sintetičkoj bazi (vidi README). „Izvršeno“ znači da je ponašanje dobijeno unosom dokumenta u praznu bazu napravljenu iz izvoza, zajedno sa trigerima. „Čitanje“ znači da kod nije izvršen.
Da li greška pogađa firmu zavisi od podataka i parametara koje nemamo.

| ID | Nalaz | Dokaz | Provera | Posledica | Kartica |
|---|---|---|---|---|---|
| D-01 | Rabat 5 se postavlja na stalnih 5 % | `P_NADJI_CENU_IZLAZ_PP` i `_KONTAKT`, linija 765 | model | Početni dokument, akcija sa rabatom 4: kupac dobija 5 % koji nije unet | 006 |
| D-02 | Rabat 5 se prenosi samo ako je rabat 4 > 0 | `P_IZRAC_CENU_ZA_IZLAZ`, linija 600 | model | Unet rabat 5 se gubi | 006 |
| D-03 | Konačni dokument ne dobija rabate 2–5 iz akcije | `P_IZRAC_CENU_ZA_IZLAZ`, linije 98–99 | model | Različita cena u početnom i konačnom dokumentu | 006 |
| D-04 | Prag upisuje rabat 1 u `PROC_RAB2` do `PROC_RAB5` | `DNEVNIK_BIU0_RACUN` 417–429 i 1229–1241; isto u `DNEVNIK_BIU0_RACUN_DVA`, `RM_DNEVNIK_BIU0_RACUN`, `RM_DNEVNIK_BIU0_RACUN_DVA`, `RM_DNEVNIK_PRIV_BIU0_IZLAZ`, `RM_DNEVNIK_PRIV_BIU0_IZLAZ_DVA` | čitanje | Akcija 10 % + 3 % postaje 10 % + 10 % | 012 |
| D-05 | Okidači konačnih redova traže prag sa `RM_DOKUMENT` = 1 | `DNEVNIK_BIU0_RACUN` 392 i 1210; `DNEVNIK_BIU0_RACUN_DVA` 708 | izvršeno (PRC-013 i proba sa tuđim dokumentom) | ID konačnog zaglavlja traži se u `RM_ZAGLAVLJE`: nema praga ili se koristi tuđi dokument | 012, 013 |
| D-06 | Kraj akcije po iznosu za INT računa se sa `OD_VREMENA` | `P_NADJI_C_IZL_INT_OBJ_ZA_IZN`, osam mesta od linije 191 | model | Akcija ne važi poslednjeg dana | 013 |
| D-07 | Cena akcije u stranoj valuti ne poštuje parametar 79 | `P_NADJI_CENU_IZLAZ_PP`, linije 301–317 | model | Uz obrnut kurs cena 0,85 umesto 11.720 | 010 |
| D-08 | Rang cene 1 i veći od 3 ne čitaju cenovnik | `P_IZRAC_CENU_ZA_IZLAZ`, linije 220–503 | model | Kupac dobija cenu iz stanja | 008 |
| D-09 | Vrste 7, 8 i 9 se ne traže | `P_NADJI_CENU_IZLAZ`, pozivi 170–951 | model | Akcije po distributeru, brendu i listi ne važe | 002 |
| D-10 | Uslov „nađeno“ dva puta proverava neto cenu | `P_NADJI_CENU_IZLAZ`, linija 182 i dalje | model | Neto i bruto iz različitih akcija; osnovica i cena sa PDV-om se ne slažu | 005 |
| D-11 | Uz 520 = 1 cena iz akcije „svi artikli“ poslovnog partnera se zaokružuje na 2 decimale | `P_NADJI_CENU_IZLAZ`, linije 71–72 | model | 99,9960 umesto 99,9900 po komadu | 007 |
| D-12 | Dve oznake objekta čitaju se u istu promenljivu; provera fakturne cene gleda nabavnu, i na ulazu | `P_IZRAC_CENU_ZA_IZLAZ`, linije 1064–1065 i 1116; `P_IZRAC_CENU_ZA_ULAZ`, linija 545 | model | Pogrešna nabavna vrednost izlaza i razlika u ceni | 014 |
| D-13 | Neto i bruto ulazne akcije su zamenjeni | `P_IZRAC_CENU_ZA_ULAZ`, linije 131–133 i 335–337 | model | Neto 120, bruto 100 | 016 |
| D-14 | Ulazni cenovnik nema uslov datuma | `P_IZRAC_CENU_ZA_ULAZ`, linije 181–210 i 385–414 | model | Buduća cena važi odmah | 015 |
| D-15 | Ulazna akcija grupe partnera je prazna procedura | `P_NADJI_CENU_ULAZ_PP_GRUPA` | model | Akcija nema efekta | 016 |
| D-16 | Ulazna akcija u valuti množi samo bruto | `P_NADJI_CENU_ULAZ_PP`, linije 340–353 i 1125–1138 | model | Neto 14.064, bruto 100 (zajedno sa D-13) | 016 |
| D-17 | Uz 122 = 1 ulazni uslov 2 važi za svako plaćanje | `P_NADJI_CENU_ULAZ_PP`, linije 98–100 | model | Pogrešan rabat nabavke | 016 |
| D-18 | Početni dokument šalje `RM_DOKUMENT` = 2 | `P_IZRAC_MARZU_ZA_IZLAZ` 69, `P_IZRAC_MARZU_ZA_ULAZ` 71, `P_IZRAC_NACPL_ZA_*` 64 | model (marža) | Marža i način plaćanja za INT ne važe u početnom dokumentu | 017, 018 |
| D-19 | Izlazna marža i način plaćanja za grupu partnera nemaju pozivaoca | `P_NADJI_MARZU_IZLAZ`, `P_NADJI_NACPL_IZLAZ` | model | Akcija nema efekta | 017, 018 |
| D-20 | Uz 116 = 1 cena je iz konačnih, a rabat i marža iz `RM_` tabela | `RM_DNEVNIK_BIU0_CENA_TARIFA`, linije 787–938 | delom model, delom čitanje | Mešanje dve politike cena | 021 |
| D-21 | Način plaćanja: zamenjeni izlazi i pogrešno zaglavlje | `ZAGLAVLJE_AIU0` 322–336; `RM_ZAGLAVLJE_AIU0` 488–504 | model (izlazi); čitanje (zaglavlje) | Greška pri upisu ili pogrešan način plaćanja | 018 |
| D-22 | Ulazni rok: zamenjeni izlazi u svih 20 poziva | `P_NADJI_ROK_ULAZ`, linije 55–135 | model | Greška konverzije kada je 127 = 1 | 019 |
| D-23 | Izlazni rok, početni dokument: objekat je NULL | `P_IZRAC_ROK_ZA_IZLAZ`, linije 84–103 | model | Rok iz stanja se preskače | 019 |
| D-24 | Uslovi dokumenta: gubi se rezultat ranijih nivoa; rok, marža i PDV su NULL | `P_NADJI_DOK_IZLAZ`; `P_NADJI_DOK_IZLAZ_PP` 73–82 i 270–278; `P_NADJI_DOK_ULAZ` 233–241 | model | Uz 123 = 1 okidač upisuje NULL u rok i fiksnu maržu zaglavlja, a na izlazu i u `PDV_SE_PLACA` | 020 |
| D-25 | Cena zaduženja u valuti se ne preračunava | `P_NADJI_CENU_PO_CENOVNIKU`, linije 710–723 | model | Zaduženje u pogrešnoj valuti | 022 |
| D-26 | Važenje akcije zavisi od sata servera, a isti datum akcije nema drugi kriterijum | `P_NADJI_CENU_IZLAZ_PP`, linije 232–266 | model (sat); čitanje (redosled) | Isti ulaz može dati različitu cenu | 004 |
| D-27 | Prag količine se poziva za tipove 8, 12, 20, koje procedura ne podržava | `RM_DNEVNIK_PRIV_BIU0_IZLAZ`, linije 310–317; `P_NADJI_C_IZL_ZA_KOLICINU`, linija 121 | čitanje | Prag nikada ne važi za te tipove | 012 |
| D-28 | Posebna akcija koja ima samo prag blokira opštu akciju | `P_NADJI_CENU_IZLAZ_PP`, linije 232–249 | model | Kupac ostaje bez opšteg rabata | 003 |
| D-29 | Objekat kupca se za zaduženje kontakta nikada ne učita, pa 186 nema učinak | `P_NADJI_CENU_PO_CENOVNIKU`, linije 57–64 i 75–86 | čitanje; obrazac potvrđen testom | Pogrešan cenovnik zaduženja uz 186 = 1 | 022 |
| D-30 | Pri unosu novog zaduženja cena se ne traži | `KONTAKT_ZADUZENJE_OBRACUN_BIU0`, linija 9 | čitanje | Zaduženje ostaje bez cene ako je ne upiše klijent | 022 |
| D-31 | Uz 520 = 1 na vraćenu cenu „svi artikli“ bez bruto cene dodaje se rabat firme ili grupe | `P_NADJI_CENU_IZLAZ`, linija 804 | model | Rabat 8 % umesto 0 na istu neto cenu 47,12 | 007 |

## Šta prvo proveriti na kopiji

1. Parametri: 79, 116, 119, 122, 123, 124, 126, 127, 159, 170, 171, 172, 186, 210, 211, 254, 259, 260, 520, 544. Oni odlučuju koje sumnje su aktivne.
2. Broj akcija sa: `RABAT_4` > 0; `RABAT_2` > 0 uz prag; `STRANA_VALUTA` = 1; vrstom 7, 8 ili 9; nosiocem 4.
3. Broj partnera i objekata kupca sa rangom 1 ili većim od 3.
4. Objekti kod kojih se dve oznake iz D-12 razlikuju.
