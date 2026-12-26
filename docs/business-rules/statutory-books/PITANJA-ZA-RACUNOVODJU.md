# Pitanja za računovođu

Ovo su samo pitanja. Dokument ne tvrdi šta je propisano. Kartice opisuju šta kod radi.

Za svako pitanje dovoljan je kratak odgovor i, ako postoji, jedan primer dokumenta bez ličnih podataka.

**Prvih pet:** Q-01, Q-05, Q-13, Q-14, Q-18. Od njih zavisi najviše iznosa u prijavi.

## Datum i period

| # | Pitanje | Kartica |
|---|---|---|
| Q-01 | Po kom datumu dokument ulazi u poreski period: datum dokumenta, knjiženja ili prometa? Knjige nemaju svoj datum, a KEPU uvek koristi datum dokumenta. | [BR-FIN-001](BR-FIN-001.md) |
| Q-02 | Šta se radi kada se datum proknjiženog dokumenta promeni posle predate prijave? | [BR-FIN-001](BR-FIN-001.md) |
| Q-03 | Da li redni broj u KIR i KPR mora biti neprekidan i po datumu? ACIS prikazuje interni ID. | [BR-FIN-002](BR-FIN-002.md) |
| Q-04 | Da li KEPU počinje od broja 1 svake godine i da li su dozvoljeni prazni redovi sa brojem? | [BR-FIN-002](BR-FIN-002.md) |

## Izlazna strana (KIR)

| # | Pitanje | Kartica |
|---|---|---|
| Q-05 | Avans kupca: treba li osnovica da bude 0 ili puna? Koja je vrednost parametra 228 danas i od kada? | [BR-TAX-004](BR-TAX-004.md) |
| Q-06 | Kako se u knjizi vezuje storno avansa sa konačnim računom? Koji iznos se stornira: PDV avansa ili PDV konačnog računa? Proverite jedan avans za robu: u izvršenom primeru storno red izostaje. | [BR-TAX-004](BR-TAX-004.md) |
| Q-07 | Strani kupac: treba li osnovica u KIR da bude 0 (parametar 178) i da li ukupna naknada sme da sadrži PDV sa stavke (parametar 472)? | [BR-TAX-002](BR-TAX-002.md) |
| Q-08 | Kako se razlikuju izvoz, promet sa mestom u inostranstvu i domaće oslobođenje? ACIS u KIR nema odvojene kolone za osnov oslobođenja. | [BR-TAX-002](BR-TAX-002.md) |
| Q-09 | Ima li firma promet oslobođen **bez** prava na odbitak? Procedure tu kolonu nikada ne pune. | [BR-TAX-001](BR-TAX-001.md) |
| Q-10 | Knjiži li firma elektronske dopune? Ako da, kako treba da izgledaju osnovica i PDV? Bez parametra 486 red ima osnovicu 1.000 i PDV 33,33. | [BR-TAX-005](BR-TAX-005.md) |
| Q-11 | Primenjuje li firma oporezivanje razlike u ceni za bilo koju robu ili uslugu? | [BR-TAX-006](BR-TAX-006.md) |
| Q-12 | Šta znači region 3 i kako se tretira taj promet kada je parametar 134 uključen? Baza ne daje objašnjenje u procedurama. | [BR-TAX-001](BR-TAX-001.md) |
| Q-41 | Avans za usluge: vidite li u KIR više storno redova za isti dokument? Koliko storno redova treba da postoji i kako se višak danas uklanja? Svaki novi poziv dodaje još jedan red, a poziv za brisanje ga ne uklanja. | [BR-TAX-004](BR-TAX-004.md) |
| Q-42 | Kada se oslobođenom domaćem kupcu ipak obračuna PDV (`PDV_SE_PLACA`)? Isti iznos je tada u KIR i u osnovici i u oslobođenom prometu. Koji treba da ostane? | [BR-TAX-002](BR-TAX-002.md) |

## Povraćaji i ispravke

| # | Pitanje | Kartica |
|---|---|---|
| Q-13 | Povraćaj kupca: umanjenje u KIR ili red u KPR (parametar 421)? | [BR-TAX-007](BR-TAX-007.md) |
| Q-14 | Povraćaj dobavljaču: umanjenje u KPR ili red u KIR (parametar 420)? Sa kojim znakom? | [BR-TAX-014](BR-TAX-014.md) |
| Q-15 | Za šta se koristi napomena `NOVI PROMET`? | [BR-TAX-007](BR-TAX-007.md) |
| Q-16 | Koji dokument je tip 55 i treba li da umanji odbitak? Koristi li se i za strane dobavljače i one van PDV? Kada se stavka unese ručno, u knjizi je osnovica 0, a PDV je iz nabavne cene na stavci (podrazumevano prosečne): vidite li takve redove? | [BR-TAX-013](BR-TAX-013.md) |
| Q-17 | U kom periodu se knjiži ispravka: u periodu originala ili u tekućem? | [BR-FIN-001](BR-FIN-001.md) |

## Ulazna strana (KPR)

| # | Pitanje | Kartica |
|---|---|---|
| Q-18 | Šta korisnik označava poljem `PDV_SE_MOZE_ODBITI`, a šta poljem `PDV_SE_NE_MOZE_ODBITI`? Prvo polje briše PDV iz knjige. | [BR-TAX-008](BR-TAX-008.md) |
| Q-19 | Treba li neodbitni PDV da ostane vidljiv sa osnovicom i stopom? | [BR-TAX-008](BR-TAX-008.md) |
| Q-20 | Avans dobavljaču: osnovica 0 ili puna (parametar 229)? | [BR-TAX-012](BR-TAX-012.md) |
| Q-21 | Uvoz: koji iznos je račun u KPR, carinska osnovica ili faktura (parametar 357)? Gde se vodi PDV plaćen carini? | [BR-TAX-011](BR-TAX-011.md) |
| Q-22 | Dobavljač van PDV: treba li nabavka da ide i u kolonu oslobođenih nabavki (parametar 343)? Treba li to da važi i za strane dobavljače? Kod sada ne pravi razliku. | [BR-TAX-009](BR-TAX-009.md) |
| Q-23 | **Odgovoreno 26.12.2026: firma ne kupuje od poljoprivrednika** (vlasnik), pa odgovor računovođe nije potreban. Ranije pitanje: Otkupljuje li firma od poljoprivrednika? Knjiži li se PDV nadoknada posebnim dokumentom pri isplati (parametar 246)? Koje se napomene tada upisuju i imaju li te stavke i običan PDV? Uz 246 = 0 ACIS na otkup od 1.000 upisuje račun 1.080 i odbitak 80 odmah pri knjiženju, a zakon odbitak vezuje za to da su nadoknada i roba plaćene (Zakon o PDV, čl. 34 st. 5): kada vi priznajete odbitak i koji iznos računa treba da stoji u knjizi? Šta u ACIS-u znači `U_PDVU` = 1 kod poljoprivrednika: nadoknada ili opredeljenje za PDV (čl. 34 st. 7)? | [BR-TAX-010](BR-TAX-010.md) |
| Q-24 | Kada je kupac poreski dužnik, kako se nabavka i obračunati PDV danas knjiže u obe knjige? | [BR-TAX-015](BR-TAX-015.md) |
| Q-40 | Robni ulaz sa zavisnim troškom (npr. prevoz): vidite li u KPR više redova istog dokumenta sa istim iznosima? Kako se to danas primećuje i ispravlja? Ponovno knjiženje robe prepisuje i red troška. | [BR-TAX-015](BR-TAX-015.md) |

## KEPU, trgovačka knjiga, KID i KPD

| # | Pitanje | Kartica |
|---|---|---|
| Q-25 | Koju knjigu firma vodi po objektu: KEPU, trgovačku ili obe? | [BR-FIN-010](BR-FIN-010.md) |
| Q-26 | Vodi li se zaduženje po prodajnoj vrednosti sa PDV u svim objektima? Koji objekti su bez PDV ili po nabavnim cenama? | [BR-FIN-005](BR-FIN-005.md) |
| Q-27 | Treba li razduženje da bude pre ili posle rabata (parametar 223), i za robu i za usluge? | [BR-FIN-009](BR-FIN-009.md) |
| Q-28 | Ulaze li usluge u knjigu evidencije prometa? | [BR-FIN-009](BR-FIN-009.md) |
| Q-29 | Šta ide u kolonu „uplata na račun“: bezgotovinski računi, svi računi poznatim kupcima ili uplate pazara? | [BR-FIN-006](BR-FIN-006.md) |
| Q-30 | Interni izlaz i otpis: negativno zaduženje ili razduženje (parametri 234, 240, 251)? | [BR-FIN-008](BR-FIN-008.md) |
| Q-31 | Koji objekti treba da imaju drugi red za razliku u ceni i PDV i zašto? | [BR-FIN-007](BR-FIN-007.md) |
| Q-32 | Šta su KID i KPD i ko ih koristi? | [BR-FIN-012](BR-FIN-012.md) |
| Q-38 | Unose li se uplate iz finansijskih naloga u KEPU ili trgovačku knjigu? Ako da, nestaju li posle ponovnog knjiženja računa? | [BR-FIN-003](BR-FIN-003.md) |

## Priprema za 2027.

| # | Pitanje | Kartica |
|---|---|---|
| Q-33 | Ko danas dodeljuje oznaku POPDV reda i proverava li se pre predaje? | [BR-TAX-016](BR-TAX-016.md) |
| Q-34 | Kako se u jednom dokumentu sa dve stope ili oslobođenim delom danas popunjava POPDV? | [BR-TAX-016](BR-TAX-016.md) |
| Q-35 | Mogu li se knjige upotrebiti kao kontrola preliminarne prijave iz SEF-a i koja odstupanja se tolerišu? | [BR-TAX-016](BR-TAX-016.md) |
| Q-36 | Kako se avansi iz 2026. zatvaraju računima iz 2027.? [VAT-2027](../../compliance/VAT-2027.md), V-17, navodi da za deo naplaćen ili plaćen do 31.12.2026. važe stara pravila. Kako taj deo označiti i odvojiti u knjizi? | [BR-TAX-004](BR-TAX-004.md) |
| Q-37 | Treba li zaokruživati na 2 decimale po stavci, po stopi ili po dokumentu? Knjige čuvaju 4 decimale, osim nekih kolona na 2. | [BR-FIN-004](BR-FIN-004.md) |
| Q-39 | Iz čega se danas pravi zbirna evidencija za maloprodaju (V-22): iz KEPU, iz KIR ili iz fiskalnih izveštaja? | [BR-FIN-006](BR-FIN-006.md) |

## Pitanja za Art Computer

1. Kojim redom klijent poziva procedure za knjige i da li ih ponavlja pri svakoj izmeni?
2. Ko popunjava `RBR_U_KNJIZI` u trgovačkoj knjizi?
3. Gde se obračunava POPDV: baza nema takvu rutinu?
4. Šta zamenjuje oznake `OBRAZAC_POPDV_RED_KIR` i `OBRAZAC_POPDV_RED_KPR` od januara 2027?
5. Šta su tipovi dokumenata 55, 56, 57, 58 i 62? Da li je tip 24 račun ili odobrenje? Komentari u bazi se ne slažu.
6. Šta znače vrednosti 0, 1 i 3 za `INP_BRISI_RED` pri storniranju avansa i za koji dokument se procedura poziva: avans ili konačni račun?
7. Kada se na stavci finansijskog naloga postavlja oznaka za KEPU: pri unosu ili naknadnom izmenom?
