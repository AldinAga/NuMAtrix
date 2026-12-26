# Obračun reda dokumenta: trigeri `DNEVNIK` i `RM_DNEVNIK`

Zadatak TASK-0002-001. Opisuje kojim redom i kojom formulom trigeri računaju cene, vrednosti, rabate, maržu i PDV jednog reda.

**Status svih pravila: HYPOTHESIS.** Ponašanje je pročitano iz tela rutina i provereno pokretanjem trigera na praznoj, izolovanoj bazi. Nije mereno na kopiji stvarnih podataka. Vrednosti parametara u firmi su UNKNOWN.

## Kratko

1. Red se računa od jedne kolone: poslednje promenjene po redosledu trigera, ne one koju je korisnik poslednju uneo ([BR-DOC-002](BR-DOC-002.md)).
2. INSERT ne računa rabat, neto cenu ni izlazni PDV; to radi tek prva izmena ([BR-DOC-005](BR-DOC-005.md)).
3. Svaki međurezultat se zaokružuje na 4 decimale. Zato isti red ima drugačije poslednje decimale zavisno od unetog polja ([BR-PRC-050](BR-PRC-050.md), [BR-PRC-051](BR-PRC-051.md)).
4. Rutine za izbor cene (`P_IZRAC_CENU_*`, `P_NADJI_*`) ovde su ulaz; opisuje ih drugi zadatak.

## Zajednički obrazac

Trigeri `RACUN`, `KALKULACIJA`, `POPIS` i `NIVELACIJA` rade isto:

1. Izlaz bez obračuna ako je `ISKLJUCI_SVE_TRIGERE` = 1, `ZATVOREN` = 1 ili tip dokumenta ne odgovara.
2. Poređenje kolona redom; ostaje poslednja razlika.
3. Čitanje stope, statusa u PDV-u, pakovanja, kursa.
4. Grana za tu kolonu: ostale tri veličine iz unete ([BR-PRC-050](BR-PRC-050.md)), zatim rabat, PDV, razlika, valuta.
5. `ZATVOREN` = 1 posle svake uočene promene, i kad kolona nema granu ([BR-DOC-003](BR-DOC-003.md)). `NIVELACIJA` ga na kraju vraća na 0.

| Odstupanje | `RACUN` | `KALKULACIJA` (+`_DVA`) | `POPIS` | `NIVELACIJA` |
|---|---|---|---|---|
| Količina | `IZLAZ` (tip 11 uz 240: `ULAZ`) | `ULAZ` | `ULAZ` | `KOLICINA` |
| Četiri veličine | [BR-PRC-051](BR-PRC-051.md) za prodajnu | [BR-PRC-050](BR-PRC-050.md) | [BR-PRC-050](BR-PRC-050.md) | [BR-PRC-050](BR-PRC-050.md) |
| Osnovica obračunatog PDV-a | neto vrednost posle rabata | `PROD_VRED_BEZ_P` | `PROD_VRED_BEZ_P` | razlika nova − stara |
| Osnovica plaćenog PDV-a | `NAB_VRED_BEZ_P` na 2 decimale | fakturna − rabati, ili carinska | `NAB_VRED_BEZ_P` | `NAB_VRED_BEZ_P` |
| `VRED_RAZLIKA_U_CENI` | prodajna pre rabata − nabavna | prodajna − nabavna | prodajna − nabavna | nova − stara |
| `MARZA` | ne računa se | računa se | samo unos | računa se |
| Vrednost u valuti | cena u valuti × q | vrednost / kurs | cena u valuti × q | vrednost / kurs (4 decimale) |
| Proverava `ZATVOREN` | da | da; `_DVA` ne | da | da, pre tipa |

Tipovi dokumenta po trigeru su u [BR-DOC-001](BR-DOC-001.md), a razlike `RM_DNEVNIK` u [BR-DOC-007](BR-DOC-007.md).

## Tabele odlučivanja

Čitaju se odozdo: važi **najniži** red čija je kolona promenjena. „Nema grane” znači da se ništa ne računa, a izmena u istoj naredbi iznad tog reda se zanemaruje. Izraz „obe” znači kolone `_BEZ_P` i `_SA_P`.

### `CENA_TARIFA` (pozicija 1)

| Promena | Radnja | Kartica |
|---|---|---|
| `STORNO` = 1 u redu | izlaz pre svega: nema početnih cena | [BR-DOC-005](BR-DOC-005.md) |
| `ARTIKAL_ID` (ili prvi unos), `ARTIKAL_POD_ID` | početne cene, vrednosti, rok, marža; za pod-artikal tarifa ostaje | [BR-PRC-073](BR-PRC-073.md), [BR-PRC-074](BR-PRC-074.md) |
| `FISKALNO` | samo `ZATVOREN` = 1; ostali trigeri preskaču red | [BR-DOC-003](BR-DOC-003.md) |
| količina ili pakovanje uz parametar 69 = 1 | količina iz ambalaže | [BR-DOC-008](BR-DOC-008.md) |

### `RACUN` (pozicija 2)

| Red | Promenjena kolona | Šta se računa | Kartica |
|---|---|---|---|
| 1 | `ULAZ`, `FAK_CENA_BEZ_P`, `IZLAZ` | sve vrednosti, rabati, neto, PDV, razlika, valuta, pakovanja | [BR-PRC-058](BR-PRC-058.md) |
| 2 | `FAK_VRED_BEZ_P` | ostale tri fakturne | [BR-PRC-050](BR-PRC-050.md) |
| 3 | `FAK_CENA_SA_P` | ostale tri fakturne | [BR-PRC-050](BR-PRC-050.md) |
| 4 | `FAK_VRED_SA_P` | ostale tri fakturne | [BR-PRC-050](BR-PRC-050.md) |
| 5 | `PROC_RAB1`–`5` | iznosi rabata, neto, PDV | [BR-PRC-052](BR-PRC-052.md), [BR-PRC-054](BR-PRC-054.md) |
| 6 | `VRED_RAB1`–`5` | procenti rabata, neto, PDV | [BR-PRC-053](BR-PRC-053.md) |
| 7 | `MARZA` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 8 | `VRED_RAZLIKA_U_CENI` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 9 | `PROD_CENA_BEZ_P` | prodajne, rabati, neto, PDV, razlika, valuta | [BR-PRC-051](BR-PRC-051.md), [BR-PRC-054](BR-PRC-054.md) |
| 10 | `PROD_VRED_BEZ_P` | isto, ali bruto cena i vrednost u valuti ostaju stare (neto u valuti se osvežava); rabati 4 i 5 postaju 0, a neto cena se i dalje računa sa starim 4 i 5 | [BR-PRC-051](BR-PRC-051.md), [BR-PRC-060](BR-PRC-060.md) |
| 11 | `PROD_CENA_SA_P` | kao red 9 | [BR-PRC-051](BR-PRC-051.md) |
| 12 | `PROD_VRED_SA_P` | kao red 10, i za valutu | [BR-PRC-051](BR-PRC-051.md), [BR-PRC-060](BR-PRC-060.md) |
| 13–16 | `NAB_CENA_BEZ_P`, `NAB_VRED_BEZ_P`, `NAB_CENA_SA_P`, `NAB_VRED_SA_P` | ostale tri nabavne, plaćeni PDV, razlika | [BR-PRC-050](BR-PRC-050.md), [BR-PRC-057](BR-PRC-057.md) |
| 17, 18 | `PLANSKA_CENA_BEZ_PDV`, `PLANSKA_CENA_SA_PDV` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 19–22 | `PROD_C_BEZRAB_BEZP`, `PROD_V_BEZRAB_BEZP`, `PROD_C_BEZRAB_SAP`, `PROD_V_BEZRAB_SAP` | ostale tri neto, `PROC_RAB1`, iznosi rabata, PDV | [BR-PRC-055](BR-PRC-055.md) |
| 23–25 | `KOLICINA_U_PAKETIMA`, `KOLICINA_U_PALETAMA`, `KOLICINA_U_KOM_PAKOVANJIMA` | količina, pa kao red 1 | [BR-DOC-008](BR-DOC-008.md) |

Izuzetak: vrsta 233 (u `RM_` 234), kad napomena zaglavlja nije „IZVOR ZBIRNI IZVESTAJ”: izmena prodajne vrednosti ne menja jediničnu cenu (`RACUN` 839–849). Nije pokriveno primerom.

### `RACUN_DVA` (pozicija 3)

Radi samo ako je kurs > 0 i `RACUN` nije uočio promenu nijedne svoje kolone. Dovoljna je i kolona bez grane, npr. `MARZA` ([BR-DOC-003](BR-DOC-003.md)).

| Red | Promenjena kolona | Šta se računa | Kartica |
|---|---|---|---|
| 1–4 | `FAK_C_EURO_BEZRAB_BEZP`, `FAK_V_EURO_BEZRAB_BEZP`, `FAK_C_EURO_BEZRAB_SAP`, `FAK_V_EURO_BEZRAB_SAP` | neto cena u dinarima, pa kao unos neto cene | [BR-PRC-055](BR-PRC-055.md), [BR-PRC-060](BR-PRC-060.md) |
| 5, 6 | `FAKT_CENA_EURO_BEZ_PDV`, `FAKT_CENA_EURO_SA_PDV` | prodajna cena u dinarima, pa kao unos cene | [BR-PRC-060](BR-PRC-060.md) |
| 7, 8 | `FAKT_VRED_EURO_BEZ_PDV`, `FAKT_VRED_EURO_SA_PDV` | cena u valuti, pa kao gore | [BR-PRC-060](BR-PRC-060.md) |

### `KALKULACIJA` (pozicija 4)

Svaka grana na kraju računa carinu, plaćeni PDV, nabavnu vrednost i prodajnu cenu ili maržu ([BR-PRC-061](BR-PRC-061.md)).

| Red | Promenjena kolona | Šta se računa prvo | Kartica |
|---|---|---|---|
| 1 | `ULAZ`, `FAK_CENA_BEZ_P`, `IZLAZ`, ili `STORNO` = 1 | fakturne, rabati iz procenata, neto | [BR-PRC-061](BR-PRC-061.md) |
| 2–4 | `FAK_VRED_BEZ_P`, `FAK_CENA_SA_P`, `FAK_VRED_SA_P` | isto | [BR-PRC-061](BR-PRC-061.md) |
| 5–8 | `FAK_C_BEZRAB_BEZP`, `FAK_V_BEZRAB_BEZP`, `FAK_C_BEZRAB_SAP`, `FAK_V_BEZRAB_SAP` | ostale tri neto, rabat iz razlike | [BR-PRC-061](BR-PRC-061.md) |
| 9 | `PROC_RAB1`–`5` | iznosi rabata | [BR-PRC-062](BR-PRC-062.md) |
| 10 | `VRED_RAB1`–`5` | procenti rabata | [BR-PRC-062](BR-PRC-062.md) |
| 11–14 | `FAKT_CENA_EURO_BEZ_PDV`, `FAKT_CENA_EURO_SA_PDV`, `FAKT_VRED_EURO_BEZ_PDV`, `FAKT_VRED_EURO_SA_PDV` | fakturna cena u dinarima | [BR-PRC-060](BR-PRC-060.md) |
| 15–17 | tri kolone pakovanja | količina, pa red 1 | [BR-DOC-008](BR-DOC-008.md) |
| 18 | `TARIFA_ULAZ_ID` | fakturne po novoj stopi | [BR-PRC-061](BR-PRC-061.md) |
| 19–22 | `FAK_C_EURO_BEZRAB_BEZP`, `FAK_V_EURO_BEZRAB_BEZP`, `FAK_C_EURO_BEZRAB_SAP`, `FAK_V_EURO_BEZRAB_SAP` | neto u dinarima, rabat iz razlike | [BR-PRC-061](BR-PRC-061.md) |

### `KALKULACIJA_DVA` (pozicija 5)

Poredi stanje posle `KALKULACIJA`, pa se pokreće i kad je kolonu promenila `KALKULACIJA`, a ne korisnik.

| Red | Promenjena kolona | Šta se računa | Kartica |
|---|---|---|---|
| 1, 2, 3 | `MARZA`, `MARZA_NA_FAK_CENU`, `VRED_RAZLIKA_U_CENI` | prodajne, obračunati PDV | [BR-PRC-067](BR-PRC-067.md) |
| 4–7 | `PROD_CENA_BEZ_P`, `PROD_VRED_BEZ_P`, `PROD_CENA_SA_P`, `PROD_VRED_SA_P` | ostale prodajne, marža, PDV | [BR-PRC-067](BR-PRC-067.md) |
| 8–11 | `NAB_CENA_BEZ_P`, `NAB_VRED_BEZ_P`, `NAB_CENA_SA_P`, `NAB_VRED_SA_P` | samo ulaz iz magacina | [BR-PRC-068](BR-PRC-068.md) |
| 12, 13 | `PLANSKA_CENA_BEZ_PDV`, `PLANSKA_CENA_SA_PDV` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 14–17 | četiri kolone `PROD_*_BEZRAB_*` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 18, 19 | `PROC_ZAVISNIH_TROSKOVA`, `VRED_ZAVISNIH_TROSKOVA` | trošak, nabavna, marža | [BR-PRC-063](BR-PRC-063.md) |
| 20–22 | `PROC_CARINSKOG_TROSKA`, `CARINSKI_TROSAK`, `CARINSKA_OSNOVICA` | carina, plaćeni PDV, nabavna, marža | [BR-PRC-064](BR-PRC-064.md) |
| 23, 24 | `PROC_TROSKA_ZA_OBRACUN_PDV_A`, `IZNOS_TROSKA_ZA_OBRACUN_PDV_A` | trošak, plaćeni PDV, nabavna, marža | [BR-PRC-064](BR-PRC-064.md) |
| 25 | `TARIFA_ULAZ_ID` | nema grane | [BR-DOC-002](BR-DOC-002.md) |

### `POPIS` (pozicija 6)

| Red | Promenjena kolona | Šta se računa | Kartica |
|---|---|---|---|
| 1 | `ULAZ` | sve vrednosti i PDV | [BR-PRC-070](BR-PRC-070.md) |
| 2–5 | `FAK_CENA_BEZ_P`, `FAK_VRED_BEZ_P`, `FAK_CENA_SA_P`, `FAK_VRED_SA_P` | fakturne | [BR-PRC-070](BR-PRC-070.md) |
| 6, 7 | `PROC_RAB1`–`3`, `VRED_RAB1`–`3` (4 i 5 se ne porede) | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 8 | `MARZA` | prodajne iz nabavne | [BR-PRC-070](BR-PRC-070.md) |
| 9–12 | `PROD_CENA_BEZ_P`, `PROD_VRED_BEZ_P`, `PROD_CENA_SA_P`, `PROD_VRED_SA_P` | prodajne, PDV, razlika, valuta | [BR-PRC-070](BR-PRC-070.md) |
| 13–16 | `NAB_CENA_BEZ_P`, `NAB_VRED_BEZ_P`, `NAB_CENA_SA_P`, `NAB_VRED_SA_P` | nabavne, plaćeni PDV, razlika | [BR-PRC-070](BR-PRC-070.md) |
| 17, 18 | `PLANSKA_CENA_*` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 19–22 | `FAKT_CENA_EURO_*`, `FAKT_VRED_EURO_*` | ista cena za prodajnu, fakturnu i nabavnu | [BR-PRC-060](BR-PRC-060.md) |
| 23–25 | tri kolone pakovanja | količina, pa red 1 | [BR-DOC-008](BR-DOC-008.md) |
| 26 | `KOLICINA` | samo u režimu komisiona; obračunati PDV se ne upisuje | [BR-PRC-075](BR-PRC-075.md) |
| 27–30 | četiri kolone `FAK_*_EURO_BEZRAB_*` | nema grane | [BR-DOC-002](BR-DOC-002.md) |

### `NIVELACIJA` (pozicija 7)

| Red | Promenjena kolona | Šta se računa | Kartica |
|---|---|---|---|
| 1 | `KOLICINA` | sve vrednosti, razlika, PDV; marža samo u modulu 1 uz 146 <> 1 | [BR-PRC-071](BR-PRC-071.md) |
| 2–5 | `FAK_CENA_BEZ_P`, `FAK_VRED_BEZ_P`, `FAK_CENA_SA_P`, `FAK_VRED_SA_P` | fakturne | [BR-PRC-050](BR-PRC-050.md) |
| 6, 7 | `PROC_RAB1`–`3`, `VRED_RAB1`–`3` (4 i 5 se ne porede) | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 8 | `MARZA` | nova cena, razlika, PDV | [BR-PRC-072](BR-PRC-072.md) |
| 9–12 | `PROD_CENA_BEZ_P`, `PROD_VRED_BEZ_P`, `PROD_CENA_SA_P`, `PROD_VRED_SA_P` | nove cene, razlika, PDV, marža | [BR-PRC-071](BR-PRC-071.md) |
| 13–16 | `NAB_CENA_BEZ_P`, `NAB_VRED_BEZ_P`, `NAB_CENA_SA_P`, `NAB_VRED_SA_P` | nabavne, plaćeni PDV | [BR-PRC-050](BR-PRC-050.md) |
| 17 | planska bez PDV | uslov greškom gleda `PROD_C_BEZRAB_BEZP`, pa ga red 19 uvek prekrije; grana se ne izvršava | [BR-DOC-002](BR-DOC-002.md) |
| 18 | `PLANSKA_CENA_SA_PDV` | planska bez PDV, PDV iz starih vrednosti; `MARZA` prema planskoj ceni; razlika u modulu 1 postaje negativna stara vrednost | [BR-PRC-072](BR-PRC-072.md) |
| 19, 20 | `PROD_C_BEZRAB_BEZP`, `PROD_C_BEZRAB_SAP` | stara i nova cena, razlika, PDV | [BR-PRC-072](BR-PRC-072.md) |
| 21, 22 | `PROD_V_BEZRAB_BEZP`, `PROD_V_BEZRAB_SAP` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 23–26 | četiri kolone `FAK_*_EURO_BEZRAB_*` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 27, 28 | `FAKT_CENA_EURO_BEZ_PDV`, `FAKT_CENA_EURO_SA_PDV` | nova cena u dinarima, pa kao red 9 odnosno 11 | [BR-PRC-060](BR-PRC-060.md) |
| 29, 30 | `FAKT_VRED_EURO_BEZ_PDV`, `FAKT_VRED_EURO_SA_PDV` | nema grane | [BR-DOC-002](BR-DOC-002.md) |
| 31 | `VRED_RAZLIKA_U_CENI` | nova cena, PDV, marža; `PROD_VRED_SA_P` samo u modulu 1 | [BR-PRC-072](BR-PRC-072.md) |

## Skala i zaokruživanje po koloni

Način je svuda isti: dodela u kolonu zaokružuje polovinu od nule (10.00005 → 10.0001, −10.00005 → −10.0001; provereno na Firebird 3).

| Kolone | Skala | Dodatno | Kartica |
|---|---|---|---|
| `FAK_CENA_*`, `NAB_CENA_*`, `FAK_C_BEZRAB_*` | 4 | – | [BR-PRC-050](BR-PRC-050.md), [BR-PRC-061](BR-PRC-061.md), [BR-PRC-065](BR-PRC-065.md) |
| `PROD_CENA_SA_P`, `PROD_C_BEZRAB_SAP` | 4 | na izlazu parametar 565 | [BR-PRC-051](BR-PRC-051.md), [BR-PRC-054](BR-PRC-054.md) |
| `PROD_CENA_BEZ_P`, `PROD_C_BEZRAB_BEZP` | 4 | – | [BR-PRC-051](BR-PRC-051.md), [BR-PRC-054](BR-PRC-054.md) |
| `FAK_VRED_*`, `NAB_VRED_*`, `FAK_V_BEZRAB_*`, `PROD_VRED_BEZ_P`, `PROD_V_BEZRAB_BEZP` | 4 | – | [BR-PRC-050](BR-PRC-050.md) do [BR-PRC-065](BR-PRC-065.md) |
| `PROD_VRED_SA_P`, `PROD_V_BEZRAB_SAP` | 4 | na izlazu parametar 566 | [BR-PRC-051](BR-PRC-051.md), [BR-PRC-054](BR-PRC-054.md) |
| `PROC_RAB1`–`5`, `MARZA`, `MARZA_NA_FAK_CENU` | 2 | – | [BR-PRC-053](BR-PRC-053.md), [BR-PRC-066](BR-PRC-066.md) |
| `PROC_CARINSKOG_TROSKA`, `PROC_TROSKA_ZA_OBRACUN_PDV_A` | 2 | izračunati procenat prvo na 4, pa na 2: 3.56495 → 3.5650 → 3.57 | [BR-PRC-064](BR-PRC-064.md) |
| `PROC_ZAVISNIH_TROSKOVA` | 4 | koristi se na 2 decimale u `KALKULACIJA` | [BR-PRC-063](BR-PRC-063.md) |
| `VRED_RAB1`–`5`, `VRED_ZAVISNIH_TROSKOVA`, `CARINSKI_TROSAK`, `IZNOS_TROSKA_ZA_OBRACUN_PDV_A`, `VRED_RAZLIKA_U_CENI` | 4 | – | [BR-PRC-052](BR-PRC-052.md), [BR-PRC-063](BR-PRC-063.md), [BR-PRC-064](BR-PRC-064.md) |
| `CARINSKA_OSNOVICA` | 4 | iz `KALKULACIJA` stiže na 2 decimale | [BR-PRC-064](BR-PRC-064.md) |
| `OBRACUNATI_PDV1`–`3`, `_POLJ`, `_ZBIRNO` | 4 | – | [BR-PRC-057](BR-PRC-057.md), [BR-PRC-067](BR-PRC-067.md), [BR-PRC-071](BR-PRC-071.md) |
| `PLACENI_PDV1`–`3`, `_POLJOP`, `_ZBIRNO` | 4 | na izlazu osnovica na 2; `PLACENI_PDV2` na 2 | [BR-PRC-057](BR-PRC-057.md), [BR-PRC-069](BR-PRC-069.md) |
| `FAKT_*_EURO_*`, `FAK_*_EURO_BEZRAB_*` | 4 | kurs na 8 | [BR-PRC-060](BR-PRC-060.md) |
| `PLANSKA_CENA_*` | 4 | – | [BR-PRC-070](BR-PRC-070.md), [BR-PRC-073](BR-PRC-073.md) |
| `ULAZ`, `IZLAZ`, `KOLICINA`, `KOLICINA_U_*` | 4 | 207–209 na ulazu i popisu | [BR-DOC-008](BR-DOC-008.md) |

Činjenice o Firebird-u (dijalekt 3), proverene na praznoj bazi:

- Množenje i deljenje daju skalu jednaku zbiru skala; deljenje odseca. `NUMERIC(5,2)` / 100 zadržava 2 decimale, pa je 2.50 / 100 = 0.02 ([BR-PRC-064](BR-PRC-064.md)).
- Cena (4 decimale) × procenat (2 decimale) / 100 se odseca na 6 decimala. Kad se taj iznos oduzima (rabat, negativna marža), poslednja decimala cene može biti veća za 0.0001 ([BR-PRC-054](BR-PRC-054.md), [BR-PRC-061](BR-PRC-061.md), [BR-PRC-067](BR-PRC-067.md)).
- Međurezultat je 64-bitni. Deljenje kursom (4 + 8 decimala) prijavljuje grešku kad je količnik veći od oko 9.2 miliona. Množenje cena × 20 % prijavljuje grešku kad je količina × cena veća od oko 9 × 10^10.
- `NUMERIC(5,2)` prihvata i 9999.00, pa marža ±9999 ne izaziva grešku.
- Poređenje sa NULL nikad nije tačno, pa promena iz NULL ili u NULL ne pokreće obračun.

## Parametri

Vrednosti u firmi su UNKNOWN za sve.

| ID | Učinak u ovim trigerima |
|---|---|
| 22 | izlazne cene se dele sa `U_JEDINICI_MERE` |
| 69 | količina i ambalaža se vode u `CENA_TARIFA` |
| 79 | 1 = dinari za jedinicu valute; inače recipročno |
| 116 | drugi poziv za cenu (način plaćanja <> 2) |
| 119, 124 | podrazumevana marža na ulazu, izlazu |
| 126, 127 | rok plaćanja na izlazu, ulazu |
| 146 | osnovica PDV-a nivelacije u modulu 1 bez PDV |
| 160, 161, 374, 375, 500 | koja cena je ulazna: poslednja ili prosečna, nabavna ili fakturna |
| 207, 208, 209 | decimale količine iz pakovanja |
| 218 | rabat na vrednost sa ili bez PDV za vrste 7, 233, 309 |
| 240 | tip 11 kao negativan ulaz |
| 254 | rabati i za interne izlazne tipove |
| 259, 260 | akcija po količini, po iznosu |
| 264, 404 | normirana cena, kursna korekcija za vrste 58, 59 |
| 266, 267 | podrazumevana marža artikla po nazivu dokumenta |
| 325 | planska cena kao nabavna |
| 491 | upotreba carinskih stopa |
| 565, 566, 568, 569 | decimale i smer računanja iznosa sa PDV |

## Sumnje na greške u postojećem kodu

Nisu ispravljane. „Pokrenuto” = ponovljeno pokretanjem trigera na test bazi. „Pročitano” = samo iz tela rutine.

Redosled je po finansijskom učinku: prvo grupa (A do E), zatim udeo greške u vrednosti reda u primeru i trajanje. To je procena po jednom redu. Koliko se koji slučaj javlja u firmi nije mereno. Svi navedeni uslovi moraju da važe zajedno. Redovi 38–40 su dodati kasnije; stoje na svom mestu po učinku, a ostali brojevi nisu menjani.


### A. Pogrešan znak ili cela vrednost reda

| # | Greška | Potpun uslov | Primer | Pomera | Provera | Kartica |
|---|---|---|---|---|---|---|
| 1 | Povraćaj na izlazu: ispravka pakovanja menja znak | tip 4 ili 37; `ZAGLAVLJE.STORNO` = 0 i `IZ_PROSLE_GODINE` = 0 (prazno deluje kao 1); u jednu od tri kolone pakovanja unet negativan broj | -3 paketa po 6: `IZLAZ` 18 umesto -18 | zalihu, prihod, PDV | pokrenuto | [BR-DOC-006](BR-DOC-006.md) |
| 2 | Povraćaj na ulazu: vrednosti suprotnog znaka od količine | tip 3 ili 36; `ZAGLAVLJE.STORNO` = 0 i `IZ_PROSLE_GODINE` = 0 (prazno deluje kao 1); unet pozitivan broj pakovanja; traje do sledeće izmene količine ili cene | `ULAZ` -12, a nabavna +1200 i PDV +240 umesto -1200 i -240 | nabavnu, zalihu, PDV | pokrenuto | [BR-DOC-006](BR-DOC-006.md) |
| 3 | Dve kolone u jednoj naredbi: obračuna se samo poslednja | bilo koji tip; dve kolone sa liste istog trigera u jednom UPDATE. Ako poslednja nema granu, ne obračuna se nijedna | nabavna 600 za 10 komada, a količina 5 | sve vrednosti reda | pokrenuto | [BR-DOC-002](BR-DOC-002.md) |
| 4 | Tip 11: unos u valuti briše vrednosti | tip 11; 240 = 1; kurs > 0; količina u `IZLAZ`, `ULAZ` = 0; izmena kolone iz `RACUN_DVA` | prodajna 500 → 0 | iznos dokumenta, PDV | pokrenuto | [BR-DOC-006](BR-DOC-006.md) |
| 5 | Storno red na ulazu dobija rabat od 100 % | ulazni tip iz `KALKULACIJA`; INSERT sa `STORNO` = 1 u redu i poslatom fakturnom cenom <> 0; zatim bilo koja izmena | nabavna 1000 → 0, PDV 200 → 0 | nabavnu, zalihu, PDV | pokrenuto | [BR-DOC-005](BR-DOC-005.md) |
| 6 | Unos reda jednim INSERT-om: bez PDV-a i bez rabata | izlazni tip; INSERT sa količinom <> 0; posle nema nijedne izmene; ko upisuje ne popuni te kolone sam | PDV 0, neto cena bez rabata od 10 % | iznos računa, PDV | pokrenuto | [BR-DOC-005](BR-DOC-005.md) |

### B. Iznos računa i obračunati PDV

| # | Greška | Potpun uslov | Primer | Pomera | Provera | Kartica |
|---|---|---|---|---|---|---|
| 7 | Akcije 259 i 260: rabati 2–5 dobijaju prvi; cena ne ulazi u obračun | 259 > 0: posle izmene količine; 260 > 0: posle izmene količine, prodajne cene ili vrednosti, i u valuti; akcija vrati cenu ili rabat. Pogrešan procenat: akcija ima rabat 2–5 različit od prvog | neto 810 umesto 684; uz 260 neto ostaje 1000 | iznos računa, PDV | pokrenuto | [BR-PRC-059](BR-PRC-059.md) |
| 8 | Unos iznosa rabata briše ostale ili ih duplira | unos `VRED_RAB1`–`5` kad red ima još neki rabat (za iznos 1: neki kasniji iznos <> 0). Dupliranje: obrađen je rabat 2–5, i na redu bez drugih rabata, pa sledi još jedna izmena | 5.56 % umesto 15 %; posle dupliranja 891 umesto 990 | iznos računa, PDV | pokrenuto | [BR-PRC-053](BR-PRC-053.md) |
| 9 | Rabat kupcu obračunat dvaput | `PROC_RAB1` = 0 i neki od rabata 2–5 <> 0; izmena prodajne cene ili vrednosti, i u valuti; zatim bilo koja izmena koja računa rabat | neto cena 89.10 umesto 99 | iznos računa, PDV | pokrenuto | [BR-PRC-054](BR-PRC-054.md) |
| 10 | Unos prodajne vrednosti briše rabate 4 i 5 iz reda | `PROC_RAB1` <> 0; rabat 4 ili 5 <> 0; unos `PROD_VRED_BEZ_P` ili `PROD_VRED_SA_P`; zatim izmena količine ili cene | neto cena 89.10, posle izmene 99 | iznos računa, PDV | pokrenuto | [BR-PRC-052](BR-PRC-052.md), [BR-PRC-054](BR-PRC-054.md) |
| 11 | Neto cena uz rabat 2 ili 3: rabat se odbije još jednom | `PROC_RAB2` ili `PROC_RAB3` <> 0; unos neto cene ili vrednosti; zatim izmena količine, cene ili rabata | neto 836 umesto 880 | iznos računa, PDV | pokrenuto | [BR-PRC-055](BR-PRC-055.md) |
| 12 | Oznaka „na bruto” i procenat: iznos i cena se ne slažu | rabat 2 ili 3; oznaka i procenat menjaju se u istoj naredbi. Sama izmena oznake ne računa ništa | neto 855 umesto 850 | iznos računa | pokrenuto | [BR-PRC-054](BR-PRC-054.md) |

### C. Nabavna vrednost, zaliha i plaćeni PDV

| # | Greška | Potpun uslov | Primer | Pomera | Provera | Kartica |
|---|---|---|---|---|---|---|
| 13 | Rabat dobavljača obračunat dvaput | `PROC_RAB1` = 0 i neki od rabata 2–5 <> 0; dve izmene količine, fakturne cene ili vrednosti, tarife ili cene u valuti | 810 umesto 900 | nabavnu, zalihu, PDV | pokrenuto | [BR-PRC-061](BR-PRC-061.md), [BR-PRC-062](BR-PRC-062.md) |
| 14 | Zavisni trošak raste | procenat troška <> 0; bar jedan od rabata 1–3 <> 0; izmena količine, fakturne cene ili vrednosti, `PROC_RAB*`, tarife ili cene u valuti; iznos troška se promeni; `CARINSKA_OSNOVICA` se ne promeni. Ne važi za unos `VRED_RAB*`. Uz promenu osnovice samo jedan skok | 45 → 50 → 55.6 → 61.8 uz rabat 10 %; bez gornje granice | nabavnu, zalihu, maržu | pokrenuto | [BR-PRC-063](BR-PRC-063.md) |
| 15 | Unos neto fakturne cene briše zavisni trošak | zavisni trošak <> 0; unos `FAK_C_BEZRAB_*` ili `FAK_V_BEZRAB_*` u dinarima. U valuti ne važi | trošak 45 → 0 (treba 40) | nabavnu, zalihu | pokrenuto | [BR-PRC-063](BR-PRC-063.md) |
| 16 | Iznosi rabata dobavljača se gube ili se ne slažu | unos `VRED_RAB2` (vraća se stara vrednost); `VRED_RAB3`–`5` bez oznake „na bruto” (procenat 0); `VRED_RAB3`–`5` sa oznakom (procenat se upiše i u `PROC_RAB1`, pa se rabat obračuna dvaput); `VRED_RAB2`–`5` kad je `PROC_RAB1` <> 0 (odbacuje se); `VRED_RAB1` kad je rabat 2 ili 3 <> 0 | posle `ULAZ` = 11: 992.75 umesto 1045 | nabavnu, PDV | pokrenuto | [BR-PRC-062](BR-PRC-062.md) |
| 17 | Carinska razlika se dodaje u nabavnu | strani dobavljač; stara `CARINSKA_OSNOVICA` veća od stare neto fakturne vrednosti; izmena u `KALKULACIJA` posle koje je nova osnovica jednaka staroj; bez obzira na 491 | 1340 umesto 1240 | nabavnu | pokrenuto | [BR-PRC-064](BR-PRC-064.md) |
| 38 | Unos iznosa carine dodaje fakturnu vrednost na već celu osnovicu | strani dobavljač; carinska stopa > 0; unos `CARINSKI_TROSAK` > 0, bez obzira na 491 | osnovica 2500 umesto 1500, PDV 530 umesto 330 | PDV; uz 491 = 1 i nabavnu | pokrenuto | [BR-PRC-064](BR-PRC-064.md) |
| 18 | Procenat carine vraćen na 0 uvećava osnovicu | 491 <> 1; `PROC_CARINSKOG_TROSKA` sa <> 0 na 0; `CARINSKI_TROSAK` <> 0 | osnovica 1105 umesto 1000, PDV 243.10 umesto 220 | nabavnu, PDV | pokrenuto | [BR-PRC-064](BR-PRC-064.md) |
| 19 | Procenat carine i troška za PDV gubi decimale | unos `PROC_CARINSKOG_TROSKA` (491 <> 1) ili `PROC_TROSKA_ZA_OBRACUN_PDV_A` koji nije ceo broj | 2.5 % → 2 % | osnovicu PDV-a, nabavnu | pokrenuto | [BR-PRC-064](BR-PRC-064.md) |
| 20 | Interni ulaz: rabat ne umanji nabavnu za pun iznos | `INTERNI_DOK` = 1 ili tip 5, 27, 36, 58; rabat <> 0; stopa PDV <> 0; izmena ne menja zavisni trošak ni carinu | 806.67 umesto 792 | nabavnu, zalihu | pokrenuto | [BR-PRC-068](BR-PRC-068.md) |
| 21 | Parametar 116: nabavna sa PDV iz cene bez PDV | ulazni tip; 116 = 1; način plaćanja <> 2; INSERT sa količinom <> 0; traje do prve izmene količine | 820 umesto 984 | nabavnu sa PDV | pokrenuto | [BR-PRC-073](BR-PRC-073.md) |
| 22 | Ulazni PDV posle izmene carine po izlaznoj tarifi | izmena carine, osnovice ili troška za PDV; `TARIFA_ID` i `TARIFA_ULAZ_ID` imaju različite stope | zavisi od stopa | PDV | pročitano | [BR-PRC-064](BR-PRC-064.md) |

### D. Nivelacija i popis

| # | Greška | Potpun uslov | Primer | Pomera | Provera | Kartica |
|---|---|---|---|---|---|---|
| 39 | Režim komisiona: `NAB_CENA_SA_P` upisuje celu staru vrednost kao razliku; `KOLICINA` ne osvežava PDV; `FAK_CENA_*` računa razliku i PDV iz različitih cena | tip 10; napomena režima komisiona; izmena te kolone, i kad je `ULAZ` = `KOLICINA`; za `NAB_CENA_SA_P` modul 1 | razlika -1152 umesto 48 | razliku, PDV | pokrenuto | [BR-PRC-075](BR-PRC-075.md) |
| 23 | Ispravka stare cene upisuje nepostojeću razliku i PDV | tip 15; izmena `PROD_C_BEZRAB_BEZP` ili `PROD_C_BEZRAB_SAP`. U modulu 1 pogrešan je PDV, a uz unos `PROD_C_BEZRAB_BEZP` i razlika (-240) | razlika -200, PDV -40 umesto 0 | razliku, PDV | pokrenuto | [BR-PRC-072](BR-PRC-072.md) |
| 24 | Unos planske cene upisuje negativnu staru vrednost kao razliku | tip 15; modul 1; izmena `PLANSKA_CENA_SA_PDV` | razlika 300 → -1200 | razliku | pokrenuto | [BR-PRC-072](BR-PRC-072.md) |
| 25 | Popis u režimu komisiona meša `ULAZ` i `KOLICINA` | tip 10; napomena režima komisiona; `ULAZ` <> `KOLICINA` | razlika -960 umesto 120 | razliku, PDV | pokrenuto | [BR-PRC-075](BR-PRC-075.md) |
| 26 | PDV na osnovicu koja već sadrži PDV | tip 15; modul 1; 146 <> 1 | 60 umesto 50 | PDV | pokrenuto | [BR-PRC-071](BR-PRC-071.md) |
| 27 | Unos razlike ne osvežava vrednost sa PDV | tip 15; modul <> 1; izmena `VRED_RAZLIKA_U_CENI` | `PROD_VRED_SA_P` 1200 umesto 1320 | vrednost sa PDV | pokrenuto | [BR-PRC-072](BR-PRC-072.md) |
| 28 | Razlika sa PDV kao osnovica bez PDV | tip 15; modul 1; 146 = 1; izmena `VRED_RAZLIKA_U_CENI` | PDV 20 umesto 16.67 | PDV | pokrenuto | [BR-PRC-072](BR-PRC-072.md) |

### E. Izveštajne kolone, prekid rada i zaokruživanje

| # | Greška | Potpun uslov | Primer | Pomera | Provera | Kartica |
|---|---|---|---|---|---|---|
| 29 | Tipovi 56, 58: početni i konačni red se razlikuju | tip 56 ili 58. Od prvog upisa: cena, vrednost i PDV iz ulazne (`DNEVNIK`) odnosno izlazne cene (`RM_DNEVNIK`). Posle izmene marže, razlike ili nabavne cene u `RM_DNEVNIK`: neto cena veća od bruto | 300 / 360 prema 500 / 600; neto 100, bruto 78 | iznos dokumenta, PDV | pokrenuto | [BR-DOC-007](BR-DOC-007.md) |
| 30 | Parametar 116: neto vrednost iz prvog, cena iz drugog poziva | izlazni tip; 116 = 1; način plaćanja <> 2; pozivi vrate različitu cenu; INSERT sa količinom <> 0; do prve izmene | 1000 umesto 2000 | neto vrednost | pokrenuto | [BR-PRC-074](BR-PRC-074.md) |
| 31 | `VRED_RAZLIKA_U_CENI` na izlazu ne odbija rabat | izlazni tip; bilo koji rabat <> 0 | 163.33 umesto 105 | izveštaj zarade | pokrenuto | [BR-PRC-058](BR-PRC-058.md) |
| 32 | Nivelacija: `FAK_V_BEZRAB_SAP` iz cene u valuti (272) | tip 15; izmena `KOLICINA` | zavisi od kursa | fakturnu neto vrednost | pročitano | [BR-PRC-071](BR-PRC-071.md) |
| 33 | Nivelacija: promena količine daje pogrešnu maržu | tip 15; modul 1; 146 <> 1; izmena `KOLICINA` | 16.67 umesto 8.33 | maržu | pokrenuto | [BR-PRC-071](BR-PRC-071.md) |
| 34 | Rabat 5 ne odbija rabat 4 u iznosu | `PROC_RAB4` i `PROC_RAB5` <> 0; `RABAT5_NA_BRUTO` <> 1; izmena `PROC_RAB*` | 85.50 umesto 76.95 | iznos rabata | pokrenuto | [BR-PRC-052](BR-PRC-052.md) |
| 35 | Deljenje nulom | ulazni tip; `VRED_RAB1` jednak celoj fakturnoj vrednosti, bez ostalih rabata | greška, UPDATE se odbija | prekida rad | pokrenuto | [BR-PRC-062](BR-PRC-062.md) |
| 36 | `MARZA_NA_FAK_CENU` postaje NULL | ulazni tip; stara prodajna cena <> 0; izmena zavisnog troška ili carine u `KALKULACIJA_DVA` | 20.00 → NULL | izveštaj | pokrenuto | [BR-PRC-066](BR-PRC-066.md) |
| 40 | Unos prodajne vrednosti ne menja bruto cenu u valuti | izlazni tip iz `RACUN`; kurs > 0; unos `PROD_VRED_BEZ_P` ili `PROD_VRED_SA_P`; traje do unosa cene | 0.8532 umesto 1.8284 | iznos u valuti | pokrenuto | [BR-PRC-060](BR-PRC-060.md) |
| 37 | Vrednost u valuti: različita formula na ulazu i izlazu | kurs > 0 | 6.8259 prema 6.8260 | poslednje decimale | pokrenuto | [BR-PRC-060](BR-PRC-060.md) |

Manje sumnje su samo u karticama: [BR-PRC-055](BR-PRC-055.md) (zaokruživanje neto cene), [BR-PRC-057](BR-PRC-057.md), [BR-PRC-064](BR-PRC-064.md) (brisanje ručno unete osnovice, deljenje nulom), [BR-PRC-065](BR-PRC-065.md), [BR-PRC-069](BR-PRC-069.md), [BR-PRC-070](BR-PRC-070.md), [BR-PRC-071](BR-PRC-071.md) (dve izmene odjednom), [BR-PRC-074](BR-PRC-074.md) (marža).

## Kartice

| ID | Naziv |
|---|---|
| [BR-DOC-001](BR-DOC-001.md) | Redosled trigera i tip dokumenta |
| [BR-DOC-002](BR-DOC-002.md) | Poslednja promenjena kolona određuje obračun |
| [BR-DOC-003](BR-DOC-003.md) | ZATVOREN kao jednokratna brava |
| [BR-DOC-004](BR-DOC-004.md) | ISKLJUCI_SVE_TRIGERE gasi obračun reda |
| [BR-DOC-005](BR-DOC-005.md) | Unos reda ne pokreće obračun vrednosti |
| [BR-DOC-006](BR-DOC-006.md) | Znak količine na povraćaju |
| [BR-DOC-007](BR-DOC-007.md) | Odstupanja RM_DNEVNIK od DNEVNIK |
| [BR-DOC-008](BR-DOC-008.md) | Količina i pakovanja |
| [BR-PRC-050](BR-PRC-050.md) | Osnovna veza cene i vrednosti, bez i sa PDV |
| [BR-PRC-051](BR-PRC-051.md) | Prodajna cena na izlazu pre rabata |
| [BR-PRC-052](BR-PRC-052.md) | Rabat kupcu: procenti u iznose |
| [BR-PRC-053](BR-PRC-053.md) | Rabat kupcu: iznos u procenat |
| [BR-PRC-054](BR-PRC-054.md) | Neto prodajna cena i vrednost |
| [BR-PRC-055](BR-PRC-055.md) | Unos neto cene određuje rabat |
| [BR-PRC-056](BR-PRC-056.md) | Osnovica rabata: vrednost bez ili sa PDV |
| [BR-PRC-057](BR-PRC-057.md) | PDV na izlaznom redu |
| [BR-PRC-058](BR-PRC-058.md) | Promena količine i razlika u ceni na izlazu |
| [BR-PRC-059](BR-PRC-059.md) | Akcija po količini i po iznosu |
| [BR-PRC-060](BR-PRC-060.md) | Strana valuta u redu |
| [BR-PRC-061](BR-PRC-061.md) | Fakturna i neto cena na ulazu |
| [BR-PRC-062](BR-PRC-062.md) | Rabat dobavljača |
| [BR-PRC-063](BR-PRC-063.md) | Zavisni troškovi nabavke |
| [BR-PRC-064](BR-PRC-064.md) | Carina i troškovi za osnovicu PDV-a |
| [BR-PRC-065](BR-PRC-065.md) | Nabavna cena i vrednost na ulazu |
| [BR-PRC-066](BR-PRC-066.md) | Prodajna cena pri izmeni ulaza |
| [BR-PRC-067](BR-PRC-067.md) | Unos marže, razlike ili prodajne cene na ulazu |
| [BR-PRC-068](BR-PRC-068.md) | Unos nabavne cene na ulazu iz magacina |
| [BR-PRC-069](BR-PRC-069.md) | Ulazni PDV u redu |
| [BR-PRC-070](BR-PRC-070.md) | Red popisa |
| [BR-PRC-071](BR-PRC-071.md) | Nivelacija: razlika i PDV |
| [BR-PRC-072](BR-PRC-072.md) | Nivelacija: unos marže, razlike i stare cene |
| [BR-PRC-073](BR-PRC-073.md) | Početne cene ulaznog reda |
| [BR-PRC-074](BR-PRC-074.md) | Početne cene izlaznog reda |
| [BR-PRC-075](BR-PRC-075.md) | Popis u režimu promene nabavnih cena komisiona |

## Kako je provereno

- Poređenje `DNEVNIK` i `RM_DNEVNIK` skriptom, posle normalizacije prefiksa. Pročitani su svi trigeri osnovnog skupa i sve razlike.
- Svih 16 trigera i pomoćne rutine za obračun prevedeni su na praznoj Firebird 3 bazi. Rutine za izbor cene, tarife i kursa zamenjene su zadatim vrednostima.
- Svaki primer je izračunat dva puta: skriptom iz formula kartice i pokretanjem trigera. Oba rezultata se slažu sa tekstom kartice.

## Ograničenja

- Klijentski program nije viđen: ne zna se koje kolone šalje zajedno, ko upisuje `ISKLJUCI_SVE_TRIGERE` i da li sam računa neku kolonu.
- Vrednosti parametara, stopa i vrsta dokumenata firme nisu poznate. Učinak većine grešaka zavisi od njih.
- Bez primera su: ambalaža uz parametar 69, vrsta 233 uz izmenu vrednosti, vrste 58 i 59 sa normiranom cenom, treća valuta, parametri 325, 374, 375, 404, 500, poljoprivrednik označen kao u PDV-u, tipovi 55, 57, 62, 63.
- Ostali trigeri nad istim tabelama (posle upisa, zaključavanje, zalihe) nisu predmet ovog dokumenta.
