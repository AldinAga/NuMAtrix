# Blizanci: početna (`RM_X`) i konačna (`X`) knjiženja

Baza drži dva uporedna skupa knjiženja. Ovaj dokument beleži gde se njihove tabele i kod razlikuju i šta to menja u novcu, zalihama i propisanim knjigama.

**Status:** razlika u tekstu koda je `VERIFIED` (DDL izvoz). Efekat u firmi je svuda `HYPOTHESIS`: zavisi od parametara, vrsta dokumenata i klijenta, koje DDL ne pokazuje.
**Dokaz efekta:** "izvršeno" = pokrenuto na praznoj Firebird 3 bazi sa sintetičkim redovima; "čitanje" = samo pročitano telo.
**Izvor:** DDL izvoz, tela bez komentara. K N = linija N u telu konačnog objekta, P N = linija N u telu početnog. Zadatak: TASK-0002-002.

## Najvažnije

1. **Blizanci nisu kopija jedan drugog.** Od 102 para tabela razlikuju se 52, a od 280 parova trigera, procedura i pogleda 68. Od 135 procedura koje obrađuju oba skupa, 72 imaju različite grane.
2. **Konačni finansijski ulaz čita tuđe zaglavlje.** `DNEVNIK_FIN_BIU0_RACUN_ULAZ` traži tip dokumenta i stope u `RM_ZAGLAVLJE` po ID-ju konačnog dokumenta. Ako takav red ne postoji, red od 1.000 ostaje sa vrednošću 0 (R-01).
3. **Početni finansijski ulaz gubi rabat.** Rabat unet posebnom izmenom nestaje pri sledećoj izmeni količine ili cene: nabavna vrednost je 2.000 umesto 1.800 (R-02).
4. **Tipovi 56 i 58:** isti red vredi 300/360 u konačnom, a 500/600 u početnom skupu; izlazni red u konačnom ima vrednost 0 iako količina izlazi (R-03).
5. **Uneta nabavna vrednost se u konačnom finansijskom izlazu čita iz pogrešnog polja:** 100 umesto 180 (R-04).
6. **Promena datuma u konačnom zaglavlju briše rok plaćanja** i prepisuje datum prometa i knjiženja; početno zaglavlje ih ne dira (R-06).
7. Novi sistem treba da ima **jedno** pravilo za oba stanja dokumenta. Koje je od dva ispravno, odlučuje računovođa (pitanja na kraju).

## Metod

```
python tools/metadata/rm_twins.py <putanja do DDL izvoza> --detail ALL
python -m unittest discover -s tools/metadata/tests
```

Alat uklanja komentare, prefiks `RM_`, oznaku skupa u pozivima, redosled iskaza `declare`, preimenovane lokalne promenljive i nadimke u pogledima, pa poredi iskaze.

| Poređenje | Parova | Različitih | Šta hvata |
|---|---:|---:|---|
| tabele istog imena | 102 | 52 | kolone, tipovi, default, ključevi, indeksi |
| tabele sa skraćenim imenom | 7 | 2 | isto, par je naveden ručno |
| trigeri, procedure, pogledi | 280 | 68 | dva objekta, `X` i `RM_X` |
| grane | 139 | 38 | uslovi (`if`, `while`) u jednoj rutini koja čita oba skupa |
| polovine | 135 | 72 | jedna rutina podeljena po oznaci `RM_DOKUMENT`, konačna naspram početne |
| ukršteno | 486 provereno | 18 | rutina jednog skupa koja čita ili piše tabele drugog |
| bez para | 66 | — | logika koja postoji samo na jednoj strani |

Prvo pokretanje alata dalo je 56, 273/71 i 142/60. Brojevi su se promenili jer su dodati: default iz domena (četiri tabele su time jednake), sedam parova sa skraćenim imenom, parovi pogleda sa nadimcima, i poređenja "polovine" i "ukršteno". Svaka izmena ima test. Prva verzija nije nalazila R-01, R-05 i R-08: alat je tamo namerno izjednačavao oznaku skupa i prefiks, a greška je baš u njima.

Poznata razlika (tipovi 56 i 58) nalazi se metodom: `DNEVNIK_BIU0_CENA_TARIFA` i `DNEVNIK_BIU0_RACUN` u oba spiska tipova.

### Ručna provera slepih tačaka

| Par | Alat kaže | Ručno |
|---|---|---|
| `DNEVNIK_FIN_BIU0_RACUN_ULAZ` | pozivi jednaki | skriven kvar: konačni šalje oznaku početnog skupa (R-01) |
| `DNEVNIK_BIU0_RACUN`, pozivi praga | jednaki | skriven kvar, već poznat kao [D-05](../business-rules/price-selection/SUMNJE.md) |
| `DNEVNIK_FIN` i `RM_DNEVNIK_FIN`, cena i tarifa | jednak drugi poziv | oba šalju oznaku 100 uz parametar 116, za razliku od `DNEVNIK` |
| `DNEVNIK_BIU0_NIVELACIJA` | razlika | samo vrsta 58/59 |
| `DNEVNIK_BI`, `ZAGLAVLJE_BU0`, `ZAGLAVLJE_BD0` | šum | samo redosled ili zapis; isto ponašanje |
| `FIN_NALOG_DNEVNIK_BD0_DEL_KN` | šum | isto ponašanje |
| pogledi `IZV_KIR`, `IZV_TRG_KNJIGA` | razlika | samo redosled spajanja i kolona |

## Razlike koje menjaju ponašanje

Redosled je po verovatnom uticaju: novac i PDV, zalihe, propisane knjige, ostalo.

### R-01 Konačni finansijski ulaz čita početno zaglavlje

- **Mesto:** `DNEVNIK_FIN_BIU0_RACUN_ULAZ` K 81, 124, 127, 130. Izvršeno.
- **Uslov:** svaki upis i izmena reda u `DNEVNIK_FIN`.
- **Konačni:** tip dokumenta, stopa PDV i PDV status partnera traže se sa oznakom 1, dakle u `RM_ZAGLAVLJE`, po ID-ju konačnog zaglavlja.
- **Početni:** isto čitanje, ali je `RM_ZAGLAVLJE` njegova tabela, pa je ispravno.
- **Primer:** tip 1, količina 10, cena 100, rabat 10 %, stopa 20 %.

| Stanje | Fakturna vrednost | Nabavna vrednost | Ulazni PDV |
|---|---:|---:|---:|
| početni | 1.000 | 900 | 180 |
| konačni, u `RM_ZAGLAVLJE` nema tog ID-ja | 0 | 0 | 0 |
| konačni, `RM_ZAGLAVLJE` ima tuđ dokument tipa 1 sa istim ID-jem | 1.000 | 900 | 180 |

- **Rizik:** rezultat zavisi od nepovezanog dokumenta. Ako tuđi dokument ima partnera sa drugim PDV statusom ili drugi tip, i PDV je pogrešan. Oba skupa koriste zasebne brojače ID-ja.
- **Test na kopiji:** naći redove `DNEVNIK_FIN` tipova 1, 3, 5, 23, 36, 62, 70 sa cenom i količinom različitom od 0 i vrednošću 0.
- **Otvoreno:** možda konačne finansijske redove upisuje klijent već izračunate, uz isključene trigere.

### R-02 Početni finansijski ulaz gubi rabat

- **Mesto:** `RM_DNEVNIK_FIN_BIU0_RACUN_ULAZ` P 784–882. Izvršeno.
- **Uslov:** ulazni red već ima cenu; korisnik zatim menja samo procenat rabata, pa u novoj izmeni količinu ili cenu.
- **Početni:** osnovica posle rabata računa se sa starim rabatima, a stari rabat 1 se zatim vraća u red. Iznos rabata je prvi put tačan, ali je zapisani procenat ponovo 0.
- **Konačni:** procenat ostaje onaj koji je unet.

| Korak | Konačni: rabat / nabavna vrednost | Početni: rabat / nabavna vrednost |
|---|---:|---:|
| 10 × 100, pa rabat 10 % | 100 / 900 | 100 / 900 |
| količina na 20 | 200 / 1.800 | **0 / 2.000** |
| cena na 200 | 400 / 3.600 | **0 / 4.000** |

- Uz stopu 20 % ulazni PDV je posle količine 20 u početnom 400, a u konačnom 360.
- **Test na kopiji:** redovi `RM_DNEVNIK_FIN` kojima je iznos rabata 1 veći od 0, a procenat rabata 1 jednak 0.

### R-03 Tipovi 56 i 58: ulaz ili izlaz

Poznata razlika. Pravila po trigeru su u [BR-DOC-007](../business-rules/line-calculation/BR-DOC-007.md), a protivrečnost po tabelama u [P-16](../business-rules/price-selection/PROTIVRECNOSTI.md). Ovde je izračunato šta biva sa redom.

- **Mesto:** `DNEVNIK_BIU0_CENA_TARIFA` K/P 151 i 269; `DNEVNIK_BIU0_RACUN` K/P 136; `DNEVNIK_BIU0_RACUN_DVA` K/P 127.
- **Konačni:** 56 i 58 su među ulaznim tipovima. Cena dolazi iz ulaznog cenovnika, a trigeri prodajne vrednosti se ne izvršavaju.
- **Početni:** 56 i 58 su među izlaznim tipovima. Cena dolazi iz izlaznog cenovnika, a prodajna vrednost se računa; količina se uzima iz kolone ulaza kada nije 0.
- **Izvršeno** sa ulaznom cenom 60/72, izlaznom 100/120 (bez/sa PDV), količinom 5 i svim parametrima 0. Red je prvo upisan, a količina uneta posebnom izmenom; jedan upis sa količinom 5 u početnom ostavlja prodajnu vrednost 0. Tipovi 56 i 58 daju isto.

| Red | Polje | Konačni | Početni |
|---|---|---:|---:|
| ulaz 5 | prodajna cena | 60 / 72 | 100 / 120 |
| | prodajna vrednost | 300 / 360 | 500 / 600 |
| | obračunati PDV | 60 | 100 |
| | vrednost pre rabata, bez PDV | 0 | 500 |
| | nabavna vrednost bez PDV | 300 | 300 |
| ulaz 5, zatim cena sa PDV na 180 | prodajna vrednost | 750 / 900 | 750 / 900 |
| | marža | 150 % | 0 % |
| izlaz 5 | prodajna i nabavna vrednost | **0** | 500 / 600 i 300 |

Posledice:

- Količina na stanju se menja isto u oba skupa ([BR-INV-001](../business-rules/stock-valuation/BR-INV-001.md)); razlikuje se vrednost. Izlazni red konačnog skupa skida robu bez vrednosti.
- Knjiga KEPU za robu uzima prodajnu vrednost sa PDV ([BR-FIN-005](../business-rules/statutory-books/BR-FIN-005.md), [BR-FIN-008](../business-rules/statutory-books/BR-FIN-008.md)). Za ulazni red tipa 58 to je 360 u konačnoj i 600 u početnoj knjizi.
- U ostalim parovima je drugačije. `DNEVNIK_FIN` oba skupa vodi 55 i 57 kao ulaz. U `DNEVNIK_PRIV` konačni (K 108, 144) vodi 55 i 57 kao ulaz, a 56 i 58 kao izlaz; početni (P 137, 168) obrnuto.
- Dopuna uz BR-DOC-007: odstupanje postoji već pri prvom upisu, ne tek pri izmeni marže.
- **Test na kopiji:** prebrojati redove tipova 55–58 po skupu i strani, pa uporediti par početni/konačni istog dokumenta.

### R-04 Nabavna vrednost u finansijskom izlazu

- **Mesto:** `DNEVNIK_FIN_BIU0_RACUN` K 267–284; početni P 355–377. Izvršeno.
- **Uslov:** tip 24, 26, 40 ili 63; korisnik menja nabavnu **vrednost**.
- **Konačni:** kao novu vrednost uzima nabavnu **cenu** iz istog reda. Isto važi za unos vrednosti sa PDV.
- **Početni:** uzima unetu vrednost.
- **Primer:** količina 2, stara cena 100.

| Unos | Konačni: cena / vrednost / sa PDV | Početni |
|---|---:|---:|
| vrednost 180 | 50 / 100 / 120 | 90 / 180 / 216 |
| vrednost sa PDV 216 | 41,6667 / 83,3334 / 100 | 90 / 180 / 216 |

### R-05 Konačni prenos rabata ide u početni dokument

- **Mesto:** `DNEVNIK_PRIV_AIU0_CENA_TARIFA` K 254, 260, 267, 274, 281. Čitanje.
- **Konačni:** rabate 1–5 upisuje u `RM_DNEVNIK_PRIV`, u red sa istim ID-jem. Konačni red ih ne dobija.
- **Početni:** `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` postavlja rabate u sopstveni red pre upisa.
- **Primer:** konačni privremeni dokument, red 5001, akcija 10 % na 1.000: konačni red ostaje 1.000, a početni red 5001 (drugi dokument, ako postoji) dobija rabat 10 %.
- **Rizik:** tiha izmena tuđeg dokumenta. Ako reda nema, ne javlja se greška.
- **Test na kopiji:** izmeniti konačni red i uporediti `RM_DNEVNIK_PRIV` sa istim ID-jem pre i posle.

### R-06 Datumi, rok i adresa u zaglavlju

- **Mesto:** `ZAGLAVLJE_BIU0` K 5–12 (postoji samo u konačnom skupu); `ZAGLAVLJE_AIU0` K 182–187, 289–306, 390, 400–406; `RM_ZAGLAVLJE_AIU0` P 258–266, 384–470, 596–607. Izvršeno.
- **Polazno stanje:** dokument 1. 6, promet, otpremnica i dokument dobavljača 28. 5, rok 30 dana, dospeće 1. 7. 2026.

| Izmena | Konačni | Početni |
|---|---|---|
| datum dokumenta na 5. 6. | datumi knjiženja, prometa, otpremnice i dokumenta partnera = 5. 6; dospeće 5. 6; rok **0** | ostali datumi, dospeće i rok ostaju |
| rok na 60 | dospeće 31. 7. | rok 60, dospeće ostaje **1. 7.** |
| partner, tip 1, rok dobavljača 45 | dospeće 12. 7, rok 41 | bez promene kada nema broja dokumenta dobavljača i otpremnice |
| partner, tip 2, rok kupca 90 | dospeće 26. 8, rok 86 (od datuma dokumenta partnera) | dospeće 30. 8, rok 90 (od datuma dokumenta) |
| adresa partnera na 9, parametar 158 nije 1 | adresa vraćena na 0 | adresa 9 ostaje |

- **Rizik:** datum prometa može uticati na poreski period (pitanje Q-01); dospeće ulazi u kamatu, kasa skonto i starost potraživanja.
- **Još, čitanje:** pri unosu dokumenta početni skup primenjuje način plaćanja partnera (P 507–546, parametri 210 i 211); konačni pri unosu ne učitava tip, pa to izostaje (K 109). Tip 8 ima izlazni rok samo u početnom (P 365). Zamenjeni izlazi za način plaćanja su [D-21](../business-rules/price-selection/SUMNJE.md).

### R-07 Osnovica pre rabata u konačnom finansijskom ulazu

- **Mesto:** `DNEVNIK_FIN_BIU0_RACUN_ULAZ` nigde ne upisuje fakturnu cenu i vrednost pre rabata; početni ih upisuje. Kolonu sabira `P_IZRAC_VRED_OPSTA_STOPA_DOK` 115–129 (`TABELA_VRSTA_ID` 15). Upis izvršen, zbir čitanje.
- **Primer:** isti red kao u R-01, sa ispravnim zaglavljem: konačni 0, početni 1.000. Zbir po opštoj stopi zato u konačnom može imati osnovicu 0 uz PDV 180.
- **Test na kopiji:** redovi evidencija PDV iz finansijskih dokumenata sa PDV različitim od 0 i osnovicom 0.

### R-08 Kurs konačnog dokumenta iz početnog zaglavlja

- **Mesto:** `DNEVNIK_FIN_BIU0_RACUN` K 395 i 509; `DNEVNIK_PLAN_BIU0_PRODAJA` K 424 i 540; `DNEVNIK_PONUDA_BIU0_IZLAZ` K 424 i 540; `DNEVNIK_PRIV_BIU0_IZLAZ` K 430 i 546. Čitanje.
- **Uslov:** izmena cene u stranoj valuti u redu izlaznog dokumenta.
- **Konačni:** kurs uzima iz `RM_ZAGLAVLJE` po ID-ju konačnog zaglavlja. **Početni:** iz svog zaglavlja.
- **Primer:** cena 100 EUR, kurs dokumenta 117, a tuđi početni dokument sa istim ID-jem ima 105: dinarska cena je 10.500 umesto 11.700. Ako takvog zaglavlja nema, preračun izostaje.
- `DNEVNIK` nema ovaj kvar ([BR-PRC-060](../business-rules/line-calculation/BR-PRC-060.md)).

### R-09 Naručene i rezervisane količine

- **Mesto:** `P_AZURIRAJ_NARUCENE_KOLICINE`, konačna polovina od 160, početna 36–47. Izvršeno. U bazi je poziva samo `P_AZURIRAJ_SVE_NAR_PO_OBJ`.
- **Primer:** interni nalog tipa 35, ulaz 10, iz objekta 1 u objekat 2. U ćelijama: naručen ulaz / izlaz.

| Parametri 534 / 535 | Konačni: objekat 1; 2 | Početni: objekat 1; 2 |
|---|---|---|
| 0 / 0 | 10/0; 0/0 | 0/10; 10/0 |
| 0 / 1 | 10/0; 0/0 | 0/0; 0/0 |
| 1 / 0 | 0/0; 10/0 | 10/0; 0/0 |
| 1 / 1 | 0/0; 10/0 | 0/0; 10/0 |

- Konačna polovina ne čita parametar 535, pa se skupovi slažu samo kada su oba parametra 1.
- Obrađeni nalozi se isključuju po povezanom dokumentu. Konačna polovina gleda samo vrstu 233, i to u `RM_ZAGLAVLJE` (165–169); početna gleda osam vrsta (234, 17, 48, 57, 226, 228, 418, 774).
- **Rizik:** pogrešna raspoloživa količina i dupla nabavka, ne knjigovodstvena vrednost.
- Srodno: `P_AZURIRAJ_REZERVACIJE` nema pozivaoca u bazi; `P_AZURIRAJ_TRENUTNO_STANJE` se razlikuje po objektu rezervacije ([BR-INV-004](../business-rules/stock-valuation/BR-INV-004.md)) i po redosledu zaključavanja ([BR-INV-008](../business-rules/stock-valuation/BR-INV-008.md)).

### R-10 Nabavna cena izlaza i trenutno stanje

- **Mesto:** `P_AZURIRAJ_TREN_STANJE_U_DOK` K 345, P 162. Poziva je `P_AZUR_NAB_C_ART_PO_OBJ`. Čitanje.
- **Uslov:** red dokumenta koji nije tip 1, 3, 5 ili 10; stanje artikla bez tog dokumenta je tačno 0, a ulaza je bilo.
- **Konačni:** prosečnu fakturnu i nabavnu cenu upisuje samo ako su ukupan ulaz i **obe** ukupne vrednosti veći od 0. **Početni:** dovoljan je ukupan ulaz veći od 0.
- **Primer:** prijem 10 kom vrednosti 0 / 0, zatim 10 kom fakturna 0 / nabavna cena 6, i sve izdato: konačni daje 6 (poslednji ulaz), početni 3 (prosek). Izvršeno. Ako je jedini prijem besplatan, oba daju 0.
- **Mesto:** `P_AZURIRAJ_TRENUTNO_STANJE` K 1341, P 480–486 i 640. Čitanje.
- **Konačni:** novi red stanja otvara samo ako je zaokružen ulaz ili izlaz različit od 0, ili je prodajna cena veća od 0. **Početni:** ne zaokružuje, a cena samo treba da nije 0. Kada izlaza nema, početni računa i prosečnu prodajnu cenu iz ukupnog ulaza.
- Osnovna pravila: [BR-INV-003](../business-rules/stock-valuation/BR-INV-003.md), [BR-INV-006](../business-rules/stock-valuation/BR-INV-006.md).

### R-11 Knjige: redovi koje jedan skup ima, a drugi nema

Pravila su u [BR-FIN i BR-TAX](../business-rules/statutory-books/README.md); ovde je samo ono što se dodaje ili precizira.

| Mesto | Konačni | Početni | Efekat |
|---|---|---|---|
| prazan red KEPU pri otvaranju dokumenta: `ZAGLAVLJE_AIU0` K 203–239, `RM_ZAGLAVLJE_AIU0` P 285 | uvek | preskače se kada je način plaćanja 2, bez obzira na parametar 136, koji se čita tek posle uslova (P 327–330) | gotovinski početni dokument nema red dok se ne proknjiži; vidi [BR-FIN-002](../business-rules/statutory-books/BR-FIN-002.md). Izvršeno |
| red KEPU iz naloga: `RM_FIN_NALOG_DNEVNIK_AIU0` P 88–91 | upisuje | preskače ako zaglavlje čiji je ID jednak ID-ju **stavke naloga** ima način plaćanja 2 (P 69–72) | uplata bilo kog dokumenta može izostati zbog tuđeg zaglavlja, a gotovinska ostati. Izvršeno; vidi i [S-40](../business-rules/statutory-books/SUMNJE.md) |
| trgovačka knjiga iz naloga: `FIN_NALOG_DNEVNIK_AIU0` K 18–73, `RM_FIN_NALOG_DNEVNIK_AIU0` P 143–200 | izmena oznake usluge ne menja red | menja i upisuje oznaku | red ostaje označen kao roba |
| brisanje iz trgovačke knjige: K 76, P 204 | stara oznaka za KEPU | prava oznaka | poznato: [S-40](../business-rules/statutory-books/SUMNJE.md) |
| `P_UPIS_U_KEPU_USLUGE` 394–405 | ima posebnu granu za tip 58 i za 6, 28, 37, 48, 55, 57 | nema | poznato: S-27 |
| `P_UPIS_U_KEPU_USLUGE`, izmena | ne upisuje storno PDV u zaduženje | upisuje | pri izmeni ostaje stari storno |
| `P_STORNIRAJ_PDV_U_KIR` 408 i 505 | osnovicu po nultoj stopi čita iz početnih redova | posebna procedura, čita svoje | storno konačne KIR sa tuđom ili praznom nultom osnovicom |
| pogledi `IZV_KPR` 145–152, `IZV_KID`, `IZV_KPR_TROSAK` | obavezno spajanje | neobavezno | red KPR sa nepostojećim partnerom, mestom ili objektom nestaje iz konačnog izveštaja; `ZAGLAVLJE` nema strani ključ na te tabele |

Ostalo iz ove grupe je već u [SUMNJE](../business-rules/statutory-books/SUMNJE.md): S-03, S-07, S-09, S-14, S-18, S-30, S-32, S-33. Poređenje ih potvrđuje i ne protivreči im.

### R-12 Numeracija dokumenata

- `ZAGLAVLJE_LIKVIDATURA_AIU0` K 38: broj se traži sa oznakom 1, u `RM_ZAGLAVLJE`. Nijedan blizanac ne gleda sopstvenu tabelu likvidature, pa se broj može ponoviti. Početni ne prosleđuje način plaćanja; na to mesto dolazi oznaka dnevne numeracije, a poslednji argument uzima podrazumevanu 0.
- `P_DODELI_BROJ_DOKUMENTA` 518–532: za gotovinu, uz parametar 285 = 1 i prvi broj, oba skupa proveravaju zauzetost samo u `RM_ZAGLAVLJE`. Konačni dokument može dobiti broj koji već postoji.
- `RM_ZAGLAVLJE_AIU0` P 143–154: početni bez parametra 158 = 1 numeriše bez linije prodaje, a uz oznaku `RELATIVNO` = 1 posle dodele broja izlazi iz trigera, pa preskače knjigu i rokove.
- Prefiks: konačni ga čita po ID-ju iz `NOMENKLATURA_DOK_PREFIKS` (K 58–77), početni kroz `P_PREFIKS_I_SUFIKS_DOKUMENTA`. Ista podešavanja mogu dati različitu oznaku.
- Sve čitanje. **Test na kopiji:** duplikati po vrsti, objektu i broju u `ZAGLAVLJE` i `ZAGLAVLJE_LIKVIDATURA`.

### R-13 Isti broj parametra, drugo značenje

Uključuje uslov iz stanja partnera (marža i rok) u trigerima cene:

| Par | Izlazna marža | Izlazni rok | Ulazni rok |
|---|---:|---:|---:|
| `DNEVNIK_PRIV`, `DNEVNIK_PONUDA` (konačni) | 123 | 125 | **126** |
| `RM_DNEVNIK_PRIV`, `RM_DNEVNIK_PONUDA` (početni) | 124 | **126** | 127 |
| `DNEVNIK_PLAN`, oba | 123 | 125 | 126 |

- `DNEVNIK` u oba skupa koristi 124 / 126 / 127. `DNEVNIK_FIN` koristi **oba** rasporeda: 124 / 126 / 127 pre upisa (`..._BIU1_...`, `RM_..._BIU0_CENA_TARIFA`) i 123 / 125 / 126 posle upisa (`..._AIU0_CENA_TARIFA`). Mesta za `DNEVNIK_PRIV`: K 132, 157, 169; P 156, 181, 193. Čitanje.
- **Primer:** parametar 126 = 1, ostali 0. Početni privremeni dokument primenjuje akcijski rok za kupca, a konačni akcijski rok dobavljača.

### R-14 Privremeni dokumenti, ponude i planovi

Čitanje, osim gde piše „izvršeno“. Pretpostavka (`HYPOTHESIS`) je da se ne knjiže; procedure za zbir dokumenta ih ipak čitaju: `P_IZRACUNAJ_UK_VREDNOSTI_DOK` čita sve tri vrste, konačne i početne; `P_IZRAC_VRED_OPSTA_STOPA_DOK` planove i ponude u oba skupa, a od privremenih samo `RM_DNEVNIK_PRIV`. Daju cenu koju kupac vidi.

| Mesto | Konačni | Početni | Efekat |
|---|---|---|---|
| `DNEVNIK_PRIV_BIU0_IZLAZ` K 83, P 117 | računa vrednost za tipove 8, 12, 20, 26, 31, 34 | i za 43, 60, 77 | tip 43 u konačnom dobija cenu, ali ne vrednost |
| `DNEVNIK_PRIV_BIU0_POPIS`, tipovi 9 i 33: K 119, P 346 | pri izmeni količine od prodajne vrednosti oduzima nabavnu **cenu** | oduzima nabavnu **vrednost** | 5 × 100 uz nabavnu cenu 60: razlika u ceni 440 naspram 200 |
| `DNEVNIK_PRIV_BIU0_ULAZ` | tipovi 7, 35, 47 | i tip 78 | isto za tip 78 |
| cena reda `DNEVNIK_PRIV` | posle upisa, dodatnim izmenama | pre upisa; preskače zatvoren red; parametri 204 i 205 za količinu na stanju; evro | drugi redosled trigera, moguća druga cena |
| `DNEVNIK_PLAN_BIU0_PRODAJA` K 333, 341, 378, 386; P 346, 355, 393, 402 | rabati 4 i 5: nova vrednost | vraća staru vrednost | početni plan odbacuje uneti rabat 4 i 5, pa `PROD_V_BEZRAB_BEZP` ostaje 1.000. Konačni: isti rabat 10 % pa 12 % daje 900 pa 792, jer se prvih 10 % upisuje i u `PROC_RAB1`; rabat 4 = 10 % pa rabat 5 = 12 % daje 712,80. Izvršeno |
| `DNEVNIK_PLAN_BIU0_NABAVKA` K 576, P 595 | pri izmeni zavisnih troškova iz nabavne vrednosti ispadaju i fakturna vrednost i carina | ispada fakturna vrednost, carina ostaje | vrednost 1.000, trošak 100, carina 50: 100 naspram 150, umesto 1.150. Izvršeno |
| `DNEVNIK_PONUDA_BIU0_ULAZ` K 575, P 611 | ista grana kao u planu | grana se nikada ne izvršava | početna ponuda ostaje na 1.000: izmena troška i izmena carine nemaju efekta. Izvršeno |
| `DNEVNIK_PONUDA_BIU0_ULAZ` K 130–147 | reaguje na zavisne troškove, carinu, evro i pakete | grane postoje, ali ih ništa ne pokreće | posle takve izmene početna ponuda ostaje sa starom cenom |
| `DNEVNIK_PONUDA_BIU0_IZLAZ` K 87–90, P 96–98 | reaguje na procenat rabata 4 i 5 | ne reaguje | rabat upisan, cena ista |
| `RM_DNEVNIK_PONUDA_BIU0_ULAZ` P 91, 113, 338 | — | u opis porekla cene upisuje probne oznake | ostatak testiranja u podacima |

### R-15 Cena u redu `DNEVNIK`

Već opisano u [BR-DOC-007](../business-rules/line-calculation/BR-DOC-007.md) (tip 10, parametri 22 i 116, planska cena, provera delioca), [D-01, D-02, D-03, D-05, D-18, D-20, D-23](../business-rules/price-selection/SUMNJE.md) i [P-17](../business-rules/price-selection/PROTIVRECNOSTI.md). Poređenje dodaje:

- `P_NADJI_CENU_IZLAZ_PP` 765 i `P_NADJI_CENU_IZLAZ_KONTAKT` 765: početna polovina postavlja rabat 5 na stalnu vrednost 5, umesto na rabat iz akcije ([BR-PRC-006](../business-rules/price-selection/BR-PRC-006.md)). Menja cenu.
- `P_NADJI_ROK_ULAZ_PP_GRUPA` 54–503: uz parametar 122 = 1, u delu za posebne uslove početna grana visi na unutrašnjoj proveri umesto na oznaci skupa. Konačni dokument zato čita i početno zaglavlje i početne akcije, a početni tu ne dobija ništa. Opšti deo (od 505) je ispravan.
- `P_NADJI_ROK_ULAZ_FIRMA`: jedna provera broja akcija u jednoj polovini nema uslov po objektu, pa akcija drugog objekta može prekinuti traženje.
- `P_AZUR_FAK_C_SAR_ZAART` 128 i `P_AZUR_PROD_C_SAR_ZAART` 95: konačna polovina traži tarifu sa oznakom 1. U bazi ih zovu samo dve procedure koje niko ne poziva.

### R-16 Finansijski red: isključenje, zatvaranje, evro

- `RM_DNEVNIK_FIN_BIU0_RACUN` P 79–84: izlazi ako su trigeri isključeni ili je red zatvoren. Konačni nema tu proveru, pa izmena zatvorenog reda ponovo računa vrednosti.
- Početni računa i evro kolone, treću valutu (P 168–177) i deljenje kursom po parametru 79. Konačni ne računa.
- `RM_DNEVNIK_FIN_AIU0_CENA_TARIFA` P 59 upisuje nađenu tarifu u red; konačni je upisuje na drugim mestima (`DNEVNIK_FIN_BIU1_CENA_TARIFA` K 118, `DNEVNIK_FIN_AIU0_CENA_TARIFA` K 171). Čitanje.
- `ZATVOREN` ovde nije knjigovodstveno zaključavanje, nego privremena oznaka „ne preračunavaj“ koju postavljaju i brišu sami trigeri. Isto važi za R-14.

### R-17 Osnovna sredstva, troškovi, zarade

Čitanje; ova područja nemaju svoja pravila u `docs/business-rules`.

| Mesto | Konačni | Početni |
|---|---|---|
| `DNEVNIK_UPOTREBA_PRIV_BIU0_OS` K 220, `RM_DNEVNIK_UPOTR_PRIV_BIU0_OS` P 337, poreska amortizacija | ispravka vrednosti ostaje stara | stara ispravka + nova amortizacija, sa gornjom granicom; parametri 523 i 525 |
| `P_NADJI_GRUPU_PORESKE_AMORT` 31–35 / 51–55 | čita osnovu grupe, ali je triger ne koristi: K 212 uvek računa od sadašnje vrednosti | osnovu grupe ne čita; koristi osnovu upisanu kod artikla |
| `DNEVNIK_UPOTREBA_AIU0_CEN_TA` K 76, P 83–106 | uvek ulaz 1 | izlaz 1 za tipove 6 i 36, ulaz 1 za 5 i 37 |
| `ZAGLAVLJE_TROSAK_BIU0` | ne preračunava uvoz | preračunava uz parametar 728 = 1 i oznaku uvoza |
| `ZAGLAVLJE_TROSAK_PODELA_BIU0` K 38–51, P 38–52 | izmena iznosa bez PDV menja samo procenat; iznos sa PDV ostaje stari | menja i drugi iznos, sve na 2 decimale |
| `RADNIK_OPERACIJA_DNEV_BIU0` K 5–10, P 11–126 | samo količina × vrednost operacije, pri izmeni količine | širi obračun učinka |
| `POREZ_UMANJENJE_BI0` | stopa, umanjenje i osnovice po obračunskom periodu; vrsta radnog odnosa uvek 1 | po datumu isplate; vrsta radnog odnosa iz zaglavlja |

Primer za poresku amortizaciju: nabavna vrednost 100.000, sadašnja 40.000, stopa 10 %. Ako je nabavna vrednost izabrana kao osnova samo na grupi, oba skupa daju 4.000. Ako je izabrana kod artikla, konačni daje 4.000, a početni 10.000. Izvršeno. Pun iznos važi kada je od poslednje promene prošlo najmanje 360 dana; inače se računa srazmerno (P 315). Ako je zadat najmanji broj godina, amortizacija se računa tek kada se taj broj premaši, i tada u punom iznosu, bez srazmere (P 277).

Primer za podelu troška: račun 1.000 / 1.200, podela 500 / 600, iznos bez PDV se menja na 300. Konačni ostaje 300 / 600, početni daje 300 / 360.

## Razlike u tabelama sa posledicom

- **Zaokruživanje zarada.** `RADNIK_ZARADA_OSNOVNO`: koeficijenti u konačnoj imaju 2, u početnoj 4 decimale. Koeficijent 1,2345 na 100.000 daje 123.000 naspram 123.450. `RADNIK_ZARADA.SATI_UKUPNO` je u konačnoj ceo broj, pa se 7,5 sati ne može zapisati.
- **`KEPU` nema primarni ključ** u konačnoj, a u početnoj ima. Baza ne sprečava dvostruki ID u propisanoj knjizi.
- **`PLACANJE_RACUNA.ZAGLAVLJE_ID`** i `PLACANJE_RACUNA_NOVCANICE.ZAGLAVLJE_ID` u konačnoj imaju strani ključ na `RM_ZAGLAVLJE`. Plaćanje dokumenta koji postoji samo u `ZAGLAVLJE` baza odbija (izvršeno).
- **`ZAGLAVLJE_INO`**: ID partnera i JCD-a su u konačnoj tekst i datum, u početnoj brojevi. Prenos broja u datumsku kolonu ne može uspeti.
- **`DNEVNIK_PLAN`**: rabati 2 i 3 "na bruto" su u konačnoj procenat, a u početnoj oznaka 0/1. `DNEVNIK` u oba skupa koristi oznaku.
- **Bez stranog ključa u konačnoj:** konto u `FIN_NALOG_DNEVNIK`, grupa naloga u `FIN_NALOG`, vrsta u `ZAGLAVLJE`, artikal u `CENOVNIK_DNEVNIK`. **Bez ključa u početnoj:** artikal i objekat u `RM_TRENUTNO_STANJE`. Tu treba tražiti siročad pre migracije.
- **Mesto troška i dimenzije** (`DNEVNIK`, `ZAGLAVLJE_TROSAK_PODELA`): podrazumevano 0 u konačnoj, 1 u početnoj. Isti neunet podatak pada u dve grupe izveštaja.
- **`ZAGLAVLJE_DODATNI_POD`**: strani ključ konačne visi na liniji prodaje, a pokazuje na linije otkupa.
- **`ZARADA_OBRACUN_KONACNO`**: 14 kolona (olakšice, krizni porez, konačni porez i doprinosi) postoji samo u početnoj, pa se pri prenosu gube.
- **Pogledi `VW_AK_MARZA_*`, `VW_ZAGLAVLJE_RADNIK_ZARADA` i `VW_IZV_FIN_SPECIFIKACIJA`** razlikuju se u spajanju ili kolonama. Obavezno spajanje izostavlja red bez povezanog podatka.

## Vrste dokumenata koje odgovaraju jedna drugoj

Kod potvrđuje par kada oba blizanca u istoj grani imaju po jednu od dve vrste. Naziv i poslovno značenje nisu u DDL-u ([U-02](../../UNKNOWN-DATA.md)).

| Konačna | Početna | Dokaz | Jačina |
|---:|---:|---|---|
| 309 | 308 | `DNEVNIK_BIU0_RACUN`, rabat na cenu sa PDV | jaka |
| 7 | 30 | isto | jaka |
| 233 | 234 | isto; `P_AZURIRAJ_NARUCENE_KOLICINE` | jaka |
| 58 | 59 | `KALKULACIJA`, `KALKULACIJA_DVA`, `NIVELACIJA` | jaka |
| 1 | 17 | `KALKULACIJA`, cena sa PDV kao glavna | jaka |
| 6 | 29 | isto | jaka |
| 199 | 198 | isto; planska cena; `RM_DNEVNIK_PRIV_BIU0_ULAZ` P 364, 959 | jaka |
| 76 | 77 | `DNEVNIK_UPOTREBA_BIU0_SI` | srednja |
| 84 | 85 | isto | srednja |
| 206 | 207 | zaglavlje izveštaja o knjiženju | srednja |
| 769 | 768 | zaglavlje kompenzacije | srednja |
| 237 | 236 | zaglavlje troška | srednja |
| 182 | 183 | `P_DODELI_BR_FIN_NALOGA` 58, 65 | srednja |
| 2, 4, 770 | 32, 33, 610 | samo položaj u spisku, `DNEVNIK_PRIV_BIU0_IZLAZ` K 177, P 367 | slaba |

- U istom slabom spisku 233 stoji naspram 378, što se kosi sa 233/234. Taj spisak nije dokaz.
- ID vrste (npr. 58) i ID **tipa** dokumenta (npr. 58 u R-03) su različite šifre.
- **Pravi izvor je tabela `VRSTA_DOKUMENTA_POC_KON`** (početna vrsta → konačna vrsta). Čitaju je procedure za cene, npr. `P_NADJI_CENU_IZLAZ` 99–108, kada dobiju oznaku 100. `KEPU_AI0` par traži drugačije: početna vrsta se zove kao konačna sa prefiksom `RM_`. Sadržaj obe tabele treba izvesti sa kopije i proveriti da daju iste parove.

## Bezopasne razlike

| Grupa | Zašto ne menja rezultat |
|---|---|
| tabele, generatori i oznaka skupa 0/1 | svaki blizanac radi nad svojim tabelama, osim gde je navedeno (R-01, R-05, R-08, R-12, `PLACANJE_RACUNA`, i `ZARADA_PRIMANJA_OB_SETUP_BI` koji uzima početni generator) |
| `NOSIOC_AKCIJE` / `NOSIOC_AKCIJE_ID`, `BROJ_MESECI` / `BBROJ_MESECI`, `DNEVNIK_ID` / `RM_DNEVNIK_ID` | samo ime; važno za mapiranje pri migraciji |
| domen `DN_ID DEFAULT 0` / `DN_ID_NULL` | isti ceo broj, ista podrazumevana 0 |
| default naveden u tabeli ili dolazi iz domena | isti rezultat pri upisu (`DNEVNIK_FIN`, `DNEVNIK_PONUDA`, `DNEVNIK_PRIV`, `ZAGLAVLJE_TROSAK`) |
| tabele akcija, default datuma "danas" samo u početnoj | bitno samo ako klijent ne pošalje datum; u konačnoj ostaje NULL |
| redosled deklaracija, zagrade, imena promenljivih, ograničenje na jedan red pri čitanju po ključu | isti put izvršavanja |
| `DNEVNIK_BIU0_RACUN` K 264, dodatni uslov za storno | ponavlja spoljni uslov |
| `P_NADJI_C_IZL_*`, `P_NADJI_CENU_*`: tekst porekla cene | menja se natpis, ne cena; izuzetak je rabat 5 u R-15 |
| pogledi `IZV_KIR`, `IZV_TRG_KNJIGA`, `ERR_SVI_DOKUMENTI`, `ERR_NE_FORMIRANI_FIN_DOK` | samo redosled spajanja i kolona |
| pogledi `IZV_DNEVNIK`, `IZV_KPD`, `VW_AKC_*` | jedna strana ima kolone više; zajedničke su iste |
| `P_NADJI_NACPL_IZLAZ_PP_GRUPA`, nosilac akcije 4 / 1 | nema pozivaoca (D-19) |

## Logika samo na jednoj strani

Od 133 `RM_` tabele, 102 imaju blizanca istog imena, a još 7 parova ima drugačija imena. Ostale postoje samo kao početne: SEF i eFaktura, otpremnica, pošiljka, ugovor, putni nalog, rezervacija, radni nalog servisa. Status slanja na SEF zato visi samo na početnom dokumentu.

| Objekat | Strana | Šta radi | Drugi skup |
|---|---|---|---|
| `FIN_NALOG_DNEVNIK_BIU0` | konačna | upis u KEPU i deo trgovačke knjige pre upisa stavke (K 26–143) | isti posao radi `RM_FIN_NALOG_DNEVNIK_AIU0`, posle upisa; razlike u R-11 |
| `KEPU_AI0` | konačna | uz parametar 144 preuzima redni broj iz početne knjige, namerno čita `RM_ZAGLAVLJE` i `RM_KEPU` | nema; uporediti [BR-FIN-002](../business-rules/statutory-books/BR-FIN-002.md) |
| `ZAGLAVLJE_BIU0` | konačna | prepisuje datume (R-06) | nema |
| `ZAGLAVLJE_AIU0` | obe | par je `RM_ZAGLAVLJE_AIU0`; razlike u R-06, R-11, R-12 | — |
| `DNEVNIK_PRIV_AIU0_CENA_TARIFA` | konačna | cena posle upisa (R-05) | `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF`, pre upisa |
| `RM_DNEVNIK_PRIV_BI0_ULAZ_DVA`, `_BIU0_IZLAZ_DVA`, `_BIU0_NIVELACIJA` | početna | drugi prolaz za ulaz i izlaz, nivelacija | konačni to nema; privremena nivelacija se ne računa |
| `RM_FIN_NALOG_AIU0` | početna | uz parametar 145 = 1 pravi ili ažurira konačni nalog iste grupe i broja | nema obrnutog smera |
| `RM_DNEVNIK_BD0` | početna | uz parametar 69 = 1 briše ambalažu sa redom | u konačnom ambalaža može ostati bez reda |
| `RM_DNEVNIK_AD0` | početna | ništa; telo je prazno | bez razlike |
| `RM_AK*` i `RM_AKCIJA_*`, `_AU0` i `_BU0` | početna | numeracija akcija; promena objekta briše broj | konačne akcije bez automatskog broja |
| `RM_AKCIJA_IZLAZ_DNEVNIK_BIU1`, `RM_AKCIJA_MARZA_ULAZ_DNEV_BIU0` | početna | preračun akcijske cene bez/sa PDV | u konačnoj obe cene daje klijent, ili jedna ostaje 0 |
| `PLACANJE_RACUNA_AIU0`, `_BD0` | konačna | dnevnik sinhronizacije; brisanje se beleži pod imenom druge tabele (`PLACANJE_BON`) | nema |
| `RADNIK_POGODNOST_BIU0` | konačna | iznos iz šifarnika pogodnosti | nema |
| `RM_RADNIK_ZARADA_BIU0`, `RM_RADNIK_OPERACIJA_DNEV_AIU0`, `RM_ZAGLAVLJE_RADNIK_ZARADA_BIU0` | početna | obračun zarade; prvi čita konačni setup `ZARADA_OBRACUN_SETUP` | konačna zarada se u bazi ne računa |
| `RM_DNEVNIK_UPOTREBA_PRIV_AIU0` | početna | ažuriranje posle upisa privremene upotrebe | nema |
| `RM_ZAGLAVLJE_BARKOD_BU0`, `ZAGLAVLJE_BARKOD_BU3` | obe | samo početni pravi barkod pre knjiženja, uz parametar 610 | konačni ga pravi tek pri knjiženju |
| 6 trigera `_BI` / `_BI0` koji samo dodeljuju ID | obe | drugačije ime | isto ponašanje |
| pogledi `ERR_RM_*` (6), `VW_RM_*` (13) | početna | kontrole i pregledi početnog skupa | parovi kontrola su u [err-views](err-views.md) |

## Poređenje tabela: svih 102 para

U tabeli je "—" kada default ne postoji (upis bez vrednosti daje NULL). 50 parova je jednako, 52 se razlikuju.

| Tabela (početna ima prefiks `RM_`) | Ishod | Razlika (konačna / početna) |
|---|---|---|
| AKCIJA_IZLAZ | ime kolone, default | NOSIOC_AKCIJE / NOSIOC_AKCIJE_ID; DATUM: — / 'NOW' |
| AKCIJA_IZLAZ_DNEVNIK | default | KRAJ_AKCIJE, POCETAK_AKCIJE: — / 'NOW' |
| AKCIJA_MARZA_IZLAZ | ime kolone, default | NOSIOC_AKCIJE / NOSIOC_AKCIJE_ID; DATUM: — / 'NOW' |
| AKCIJA_MARZA_IZLAZ_DNEVNIK | default | KRAJ_AKCIJE, POCETAK_AKCIJE: — / 'NOW' |
| AKCIJA_MARZA_ULAZ | default | DATUM: — / 'NOW' |
| AKCIJA_MARZA_ULAZ_DNEVNIK | default | KRAJ_AKCIJE, POCETAK_AKCIJE: — / 'NOW' |
| AKCIJA_ULAZ | ime kolone, default | NOSIOC_AKCIJE / NOSIOC_AKCIJE_ID; DATUM: — / 'NOW' |
| AKCIJA_ULAZ_DNEVNIK | default | KRAJ_AKCIJE, POCETAK_AKCIJE: — / 'NOW' |
| AK_DOK_IZLAZ | default | DATUM: — / 'NOW' |
| AK_DOK_IZLAZ_DNEVNIK | default | KRAJ_AKCIJE, POCETAK_AKCIJE: — / 'NOW' |
| AK_DOK_ULAZ | default | DATUM: — / 'NOW' |
| AK_DOK_ULAZ_DNEVNIK | default | KRAJ_AKCIJE, POCETAK_AKCIJE: — / 'NOW' |
| AK_NACINPL_IZLAZ | default | DATUM: — / 'NOW'; DATUM_RADA: 'NOW' / — |
| AK_NACINPL_ULAZ | default | DATUM: — / 'NOW' |
| AK_NACPL_IZLAZ_DNEVNIK | default | DATUM_RADA: 'NOW' / — |
| AK_NACPL_ULAZ_DNEVNIK | jednako |  |
| AK_ROK_IZLAZ | default | DATUM: — / 'NOW' |
| AK_ROK_IZLAZ_DNEVNIK | jednako |  |
| AK_ROK_ULAZ | default | DATUM: — / 'NOW' |
| AK_ROK_ULAZ_DNEVNIK | jednako |  |
| BILANS_STANJA | jednako |  |
| BILANS_STANJA_NOVI | tip | OPIS: DN_TEKST(100) / DN_TEKST(1000) |
| BILANS_USPEHA | jednako |  |
| BILANS_USPEHA_NOVI | tip | OPIS: DN_TEKST(100) / DN_TEKST(1000) |
| CENOVNIK | jednako |  |
| CENOVNIK_DNEVNIK | ključ | samo početna: strani ključ ARTIKAL_ID → ARTIKAL, strani ključ CENOVNIK_ID → CENOVNIK |
| CENOVNIK_DNEVNIK_PLAN | jednako |  |
| DNEVNIK | default | KORISNIK_ID, MESTO_TROSKA_ID, MESTO_TROSKA_POD_ID, PORTFOLIO_ID, PORTFOLIO_POD_ID, PROFITNI_CENTAR_ID, PROFITNI_CENTAR_POD_ID, PROJEKAT_ID, RADNA_JEDINICA_ID, RADNA_JEDINICA_POD_ID: 0 / 1; SERIJA: — / '' |
| DNEVNIK_AMBALAZA | ime kolone | DNEVNIK_ID / RM_DNEVNIK_ID |
| DNEVNIK_CASSASCONTO | jednako |  |
| DNEVNIK_CASSA_UPLATA | jednako |  |
| DNEVNIK_ELEMENT | default | ARTIKAL_ELEMENT_ID, MATERIJAL_ID: — / 0; NAPOMENA: — / '' |
| DNEVNIK_FIN | jednako | deklarisani defaulti se razlikuju, ali isti daje domen |
| DNEVNIK_KAMATA | default | KAMATNA_STOPA, KONFORMNA_STOPA, KONFORMNI_KOEFICIJENT: — / 0 |
| DNEVNIK_PLACANJE | jednako |  |
| DNEVNIK_PLAN | tip | RABAT2_NA_BRUTO, RABAT3_NA_BRUTO: DN_PROCENAT / FIB$BOOLEAN |
| DNEVNIK_PONUDA | jednako | deklarisani defaulti se razlikuju, ali isti daje domen |
| DNEVNIK_PRILOG | jednako |  |
| DNEVNIK_PRIV | jednako | deklarisani defaulti se razlikuju, ali isti daje domen |
| DNEVNIK_STATUS | jednako |  |
| DNEVNIK_S_BR | default | SERIJA: — / '' |
| DNEVNIK_UPOTREBA | ime kolone | BROJ_MESECI / BBROJ_MESECI |
| DNEVNIK_UPOTREBA_PRIV | ime kolone, default, ključ | BROJ_MESECI / BBROJ_MESECI; BROJ_GODINA: — / 0; samo konačna: strani ključ ZAGLAVLJE_ID → ZAGLAVLJE |
| DNEVNIK_USLOVI_PROMETA | jednako |  |
| DNEVNI_IZVESTAJ | jednako |  |
| FIN_NALOG | ključ | samo početna: strani ključ FIN_GRUPA_NALOGA_ID → FIN_NALOG_GRUPA |
| FIN_NALOG_DNEVNIK | tip, ključ | FIN_NALOG_ID: DN_ID / DN_ID_NULL; samo početna: strani ključ KONTO_ID → KONTO |
| FIN_NALOG_DNEV_PRIV | jednako |  |
| FIN_NALOG_PLAN | ključ | samo početna: strani ključ FIN_GRUPA_NALOGA_ID → FIN_NALOG_GRUPA |
| FIN_SPECIFIKACIJA | jednako |  |
| FIN_SPECIFIKACIJA_DNEVNIK | jednako |  |
| KEPU | ključ | samo početna: primarni ključ ID |
| KID | jednako |  |
| KIR | jednako |  |
| KPD | jednako |  |
| KPR | jednako |  |
| PLACANJE_RACUNA | default, tip | DATUM_PLACANJA: 'NOW' / —; NOVCANICA_S_BROJ, VRACENA_NOVCANICA_S_BROJ: '' / —; NOVCANICA_ID, VRACENA_NOVCANICA_ID: DN_ID / DN_ID_NULL; strani ključ u obe pokazuje na RM_ZAGLAVLJE |
| RADNIK_OBUSTAVA | jednako |  |
| RADNIK_OLAKSICA | jednako |  |
| RADNIK_OPERACIJA_DNEVNIK | tip | OPERACIJA_RADA_ID: DN_ID_NULL / DN_ID; PROMENA_ZARADE_PROCENAT: DN_PROCENAT / DN_PROCENAT_2 |
| RADNIK_POGODNOST | tip | KURS_BANKE: DN_IZNOS / DN_KURS |
| RADNIK_ZARADA | default, tip | MESEC: 0 / —; BROJ_KALENDARSKIH_DANA: DN_ID_NULL / DN_INT; SATI_UKUPNO: DN_INT / DN_PROCENAT_2 |
| RADNIK_ZARADA_OSNOVNO | tip | KOEFICIJENT_OPSTI, KOEFICIJENT_OSNOVNI, KOEFICIJENT_OSTALI_USLOVI, KOEFICIJENT_POSEBNI_USLOVI_RADA, KOEFICIJENT_RUKOVODECA_FUNKCIJA, KOEFICIJENT_SPECIJALIZACIJA, KOEFICIJENT_ZVANJE: DN_PROCENAT / DN_PROCENAT_2; UGOVORENA_CENA_RADA_ZA_SAT: DN_IZNOS(10_2) / DN_IZNOS |
| RADNIK_ZARADA_OSTALO | jednako |  |
| RESURS_CENOVNIK | jednako |  |
| RESURS_CENOVNIK_DNEVNIK | jednako |  |
| STATISTICKI_ANEKS | jednako |  |
| STATISTICKI_ANEKS_NOVI | tip | OPIS: DN_TEKST(100) / DN_TEKST(1000) |
| TEKST_U_DOKUMENTU | jednako |  |
| TRENUTNO_STANJE | ključ | samo konačna: strani ključ ARTIKAL_ID → ARTIKAL, strani ključ OBJEKAT_ID → OBJEKAT |
| ZAGLAVLJE | default, tip, ključ | MEHANIZACIJA_ID, PROJEKAT_ID, TRANSPORT_ID, VALUTA_ID: 0 / 1; NACIN_PLACANJA_ID: DN_ID / DN_ID_NULL; samo početna: strani ključ VRSTA_DOKUMENTA_ID → VRSTA_DOKUMENTA |
| ZAGLAVLJE_CESIJA | jednako |  |
| ZAGLAVLJE_DODATNI_POD | tip, ključ | LINIJA_2_OTKUPA_ID, LINIJA_3_OTKUPA_ID, LINIJA_OTKUPA_ID: DN_ID / DN_ID_NULL; samo konačna: strani ključ LINIJA_3_PRODAJE_ID → LINIJA_3_OTKUPA; samo početna: strani ključ LINIJA_3_OTKUPA_ID → LINIJA_3_OTKUPA |
| ZAGLAVLJE_INO | tip | JCD_IZLAZ_ID: DN_DATUM / DN_ID_NULL; JCD_ULAZ_ID: DN_TEKST(50) / DN_ID_NULL; POSLOVNI_PARTNER_ID: DN_TEKST(13) / DN_ID_NULL |
| ZAGLAVLJE_KOMPENZACIJA | default | DATUM_DOKUMENTA_POVERIOC: — / 'NOW' |
| ZAGLAVLJE_LIKVIDATURA | jednako |  |
| ZAGLAVLJE_RADNA_LISTA | jednako |  |
| ZAGLAVLJE_RADNIK | jednako |  |
| ZAGLAVLJE_RADNIK_ZARADA | jednako |  |
| ZAGLAVLJE_SERVIS_IZDATNICA | kolona | samo konačna: NAPOMENA, RADNIK_PREDAO; samo početna (7): DATUM_IZDAVANJA, NAPOMENA_IZDATNICA, PRIJEM_ID, RADNIK_IZDAO, RADNI_NALOG_ID, ROBU_PREUZEO, VREME_IZDAVANJA |
| ZAGLAVLJE_SERVIS_PRIJEM | tip, kolona, ključ | OPIS: DN_TEKST(70) / DN_NAPOMENA; samo konačna: NAPOMENA; samo početna (22): BROJ_PREDJENIH_KILOMETARA, DATUM_ISTEKA_GARANCIJE, DEFEKT_KOD, DOBRA_VOLJA_POSTOJI, DODATNI_TROSAK_IZNOS, DODATNI_TROSAK_OPIS, GARANCIJA_IMA, GARANCIJA_OPISNO, KOLICINA_GORIVA, LEGALAN_SOFTVER, MODEL, NACIN_PLACANJA_ID, NAPOMENA_PRIJEM, RADNI_NALOG_PREGLEDAO_ID, SERIJSKI_BROJ_ID, SERVISNA_KNJIZICA_IMA, STARI_DELOVI_SE_VRACAJU, TUDJI_ARTIKAL, ZAVRSNA_KONTROLA_DATUM, ZAVRSNA_KONTROLA_KILOMETARA, ZAVRSNA_KONTROLA_URADIO_ID, ZAVRSNA_KONTROLA_VREME; samo konačna: primarni ključ ID |
| ZAGLAVLJE_SLIKA | jednako |  |
| ZAGLAVLJE_STATUS | jednako |  |
| ZAGLAVLJE_TEKST | jednako |  |
| ZAGLAVLJE_TROSAK | jednako | deklarisani defaulti se razlikuju, ali isti daje domen |
| ZAGLAVLJE_TROSAK_PODELA | default | MESTO_TROSKA_ID, MESTO_TROSKA_POD_ID, PORTFOLIO_ID, PORTFOLIO_POD_ID, PROFITNI_CENTAR_ID, PROFITNI_CENTAR_POD_ID, RADNA_JEDINICA_ID, RADNA_JEDINICA_POD_ID: 0 / 1 |
| ZAGLAVLJE_VEZA | jednako |  |
| ZAGL_VEZA_KON_AVANS | ključ | samo konačna: strani ključ ID_ZAGLAVLJA_IZV_O_KNJIZENJU → ZAGLAVLJE |
| ZAKLJUCNI_LIST | jednako |  |
| ZARADA_DNEVNIK | jednako |  |
| ZARADA_DOPRINOS_DNEVNIK | default | ZARADA_VRSTA_ID: 0 / — |
| ZARADA_DOPRINOS_SETUP | jednako |  |
| ZARADA_NAKNADA_DNEVNIK | jednako |  |
| ZARADA_NAKNADA_OBR_SETUP | jednako |  |
| ZARADA_OBRACUN_KONACNO | kolona | samo početna (14): DEFINISANA_RAZLIKA, DOPRINOSI_POSLODAVAC_KONACNO, DOPRINOSI_RADNIK_KONACNO, KRIZNI_POREZ_OSNOVICA, KRIZNI_POREZ_PROCENAT, OLAKSICA_DOPRINOSI_POSL_IZNOS, OLAKSICA_DOPRINOSI_POSL_PROC, OLAKSICA_DOPRINOSI_RADNIK_IZN, OLAKSICA_DOPRINOSI_RADNIK_PROC, OLAKSICA_POREZ_IZNOS, OLAKSICA_POREZ_PROCENAT, OPSTINSKI_PRIREZ, POREZ_KONACNO, UMANJENJE_OSNOVICE_NETO_ZARADA |
| ZARADA_OBRACUN_SETUP | jednako |  |
| ZARADA_OBRACUN_ZAGLAVLJE | kolona | samo početna (2): ZAHTEV_ZA_PLACANJE_ZAVRSEN, ZAHTEV_ZA_PREUZIMANJE_ZAVRSEN |
| ZARADA_OBUSTAVA_DNEVNIK | kolona | samo početna (1): PROCENAT |
| ZARADA_OLAKSICA_DNEVNIK | jednako |  |
| ZARADA_POGODNOST_DNEVNIK | jednako |  |
| ZARADA_POREZ_DNEVNIK | jednako |  |
| ZARADA_PRIMANJA_OBR_SETUP | kolona | samo konačna: PORESKO_UMANJ_SE_NE_PRIMENJUJE |

Parovi sa skraćenim imenom:

| Konačna | Početna | Ishod |
|---|---|---|
| KNJIGA_PRIHODA_I_RASHODA | KNJIGA_PRIHODA_I_RASHODA_RM | jednako |
| KNJIGA_TRGOVACKA | KNJIGA_TRGOVACKA_RM | jednako |
| KONTO_TRENUTNO_STANJE | KONTO_RM_TRENUTNO_STANJE | jednako |
| ZARADA_OBUSTAVA_OBRACUN | RM_ZARADA_OBUSTAVA_OBRAC | jednako |
| ZARADA_PRIMANJA_DNEVNIK | RM_ZARADA_PRIMANJA_DNEV | jednako |
| DNEVNIK_CASSASCONTO_DETALJI | RM_DNEVNIK_CASSASCONTO_DET | default datuma rada |
| FIN_NALOG_PLAN_DNEVNIK | RM_FIN_NALOG_PLAN_DNEV | `FIN_NALOG_ID`: NULL naspram 0 |

## Pitanja za računovođu

1. Koji skup je osnov za zakonske knjige i PDV prijavu, a koji služi samo za rad? Da li se početni dokument ikada predaje kao zvaničan? (U-04)
2. Šta su u praksi dokumenti tipa 55, 56, 57 i 58, i da li red treba da nosi nabavnu ili prodajnu vrednost? Pokazati po jedan primer iz oba skupa.
3. Kada se datum dokumenta ispravi, treba li da se promene datum prometa i dospeće (konačni) ili da ostanu (početni)?
4. Od kog datuma teče rok kupca: od datuma dokumenta ili od datuma dokumenta partnera?
5. Da li se finansijski ulazni računi (`DNEVNIK_FIN`) unose u početnom skupu? Da li se rabat ponekad unosi naknadno?
6. Treba li gotovinski dokument da dobije red u KEPU odmah pri otvaranju?
7. Koja osnova poreske amortizacije važi po grupama: nabavna ili sadašnja vrednost?
8. Da li su brojevi likvidature ikada bili dupli?
9. Kolika je nabavna cena izlaza posle besplatnog prijema ili prijema bez vrednosti (R-10)?
10. Menja li se nabavna vrednost ručno na finansijskim izlaznim dokumentima (R-04)?
11. Koje uplate iz naloga pripadaju knjizi KEPU (R-11; vidi Q-38)?
12. Ulaze li carina i zavisni troškovi u nabavnu vrednost (R-14)?
13. Važe li stope za zarade po obračunskom periodu ili po datumu isplate, i sa koliko decimala se vode koeficijenti (R-17)?

## Pitanja za Art Computer

1. Ko prenosi početni dokument u konačni: klijent, servis ili procedura? Prenosi li izračunate vrednosti uz isključene trigere, ili ih baza računa ponovo?
2. Da li je oznaka početnog skupa u `DNEVNIK_FIN_BIU0_RACUN_ULAZ`, u prenosu rabata `DNEVNIK_PRIV` i pri čitanju kursa namerna? Računa li se da oba zaglavlja imaju isti ID?
3. Da li je `VRSTA_DOKUMENTA_POC_KON` potpuna i važi li za sve module?
4. Zašto parametar 126 znači ulazni rok u jednom, a izlazni u drugom skupu?
5. Zašto konačni skup ne zna za SEF i eFakturu?
6. Da li je grana za posebne uslove u `P_NADJI_ROK_ULAZ_PP_GRUPA` poznata greška?

## Ograničenja

- **Nije mereno na kopiji.** Broj pogođenih dokumenata nije poznat ([U-01](../../UNKNOWN-DATA.md)).
- Izvršeno je: R-01 do R-04, R-06, R-09 i upis iz R-07, sa sintetičkim redovima i parametrima 0 osim gde piše. U R-03 je traženje cene zamenjeno stalnim cenama. Ostalo je pročitano.
- Klijent može da računa vrednosti sam ili da isključi trigere. Tada kvar postoji u kodu, ali ne i u podacima.
- Alat poredi tekst iskaza i traži najbliži par. Ne dokazuje jednako ponašanje: zajednička greška oba blizanca nije razlika. Provera "ukršteno" hvata samo pogrešan skup. Ne prijavljuje strani ključ koji pokazuje na drugi skup, pogrešan generator, ni upit nad drugim skupom unutar `IF (EXISTS(...))`. Objekte sa nastavkom `_RM` ne uparuje; 11 takvih parova pogleda nije poređeno alatom.
- 72 različite polovine su pregledane po iskazima, a detaljno su praćene one koje diraju cenu, zalihe i knjige. Zarade i osnovna sredstva su pregledani ukratko.
- Značenje brojeva vrsta, tipova i parametara nije pretpostavljeno.
