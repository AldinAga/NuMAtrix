# Izbor cene: jedna specifikacija prioriteta

Zadatak TASK-0002-003. Status svega u ovom folderu: **HYPOTHESIS**. Opis je izveden iz DDL-a. Ništa nije izmereno na kopiji stvarne baze.

- [POKRIVENOST.md](POKRIVENOST.md): sve 64 procedure `P_NADJI_*`
- [PROTIVRECNOSTI.md](PROTIVRECNOSTI.md): gde slične procedure rade različito
- [SUMNJE.md](SUMNJE.md): sumnje na greške, D-01 do D-31

Obim: izabrana cena, rabat, marža, rok i način plaćanja. Pretvaranje u iznose reda, uključujući unos vrednosti i ručni unos cene, obrađuje zadatak 001.

## Jedinstvena tabela prioriteta

Čita se odozgo nadole. „Staje“ kaže šta prekida traženje. Brojevi u zagradi su vrste akcije.

| Korak | Izlazna cena | Ulazna cena |
|---|---|---|
| 1. Akcija po artiklu (samo ako je 170 = 1) | eksterni: kontakt, grupa kontakta, PP, PPG, firma; interni: \[PP, PPG ako je 544 = 1\], INT, firma\* | eksterni: PP, PPG†, firma; interni: INT, firma\* |
| 2. Akcija po ostalim vrstama | eksterni: PP, PPG, firma; interni: INT, firma\*; za svakog redom (2, 3, 4, 5, 6, 10) | eksterni: PP, PPG†, firma; interni: INT, firma\*; za svakog redom (2, 3, 4, 5) |
| Staje kod akcije | rabat 1 > 0 ili neto > 0 ‡ | neto cena ili rabat nije NULL; cena se koristi samo ako je bruto > 0 (D-13) |
| 3. Cenovnik | cenovnik objekta kupca (186), pa cenovnik kupca, inače najnoviji cenovnik objekta; rang 0, 2, 3 | najnoviji cenovnik objekta, bez uslova datuma |
| 4. Stanje | `PROD_CENA_*` objekta i artikla | isto |
| 5. Ništa | 0 | 0 |
| Naknadno | akcija po količini (259), pa po iznosu (260) zamenjuje cenu i rabate | nema |

Kada je 170 = 0, korak 1 ne postoji, a vrsta 1 je prva u koraku 2.
\* Firma se preskače za interni dokument ako je 159 = 1. † Procedura je prazna, pa korak nema efekta. ‡ Uz 520 = 1, na eksternom dokumentu, rezultat akcije „svi artikli“ poslovnog partnera se odlaže i traži se akcija grupe partnera. Ako se ne nađe, a odloženi rezultat nema ni rabat ni bruto cenu, traženje ide dalje do firme (BR-PRC-007).
Rabat iz koraka 1–2 ostaje i kada cena dođe iz koraka 3–4.

| Druga vrednost | Redosled | Staje | Uključuje je |
|---|---|---|---|
| Marža, izlaz | INT ili PP; firma (1–5) | nije NULL | 124 |
| Marža, ulaz | INT ili PP, PPG; firma (1–5) | nije NULL | 119 |
| Način plaćanja, izlaz | INT ili PP; firma; zatim partner | nije NULL | 210 |
| Način plaćanja, ulaz | INT ili PP, PPG; firma; zatim partner | nije NULL | 211 |
| Rok, izlaz | INT ili PP, PPG; firma; stanje; artikal | među akcijama: nije NULL; stanje i artikal samo ako je rok 0 ili NULL | 126 |
| Rok, ulaz | isto; u modelu daje grešku (D-22) | — | 127 |
| Uslovi dokumenta | u praksi samo firma, vrsta 5 | poslednji nivo | 123 |

## Kako ih koriste dve glavne procedure

| Pitanje | `P_IZRAC_CENU_ZA_IZLAZ` | `P_IZRAC_CENU_ZA_ULAZ` |
|---|---|---|
| Tabele akcija | `AKCIJA_IZLAZ`, `AKCIJA_IZLAZ_DNEVNIK` | `AKCIJA_ULAZ`, `AKCIJA_ULAZ_DNEVNIK` |
| Rabati | početni: do pet; konačni: samo prvi | samo prvi |
| Način plaćanja | uslov akcije (122); izbor cenovnika (171, 172) | izbor cenovnika (171, 172); uslov akcije ne čita zaglavlje |
| Marža | ne računa je; okidač posebno zove `P_IZRAC_MARZU_ZA_IZLAZ` | ne računa je; okidač zove `P_IZRAC_MARZU_ZA_ULAZ` |
| Nabavna i fakturna cena | prosečna ili poslednja (BR-PRC-014) | obe, uz isto pravilo od 75 % |

Obe procedure poziva 12 okidača `*_CENA_TARIFA` nad `DNEVNIK*` i `RM_DNEVNIK*`, kada se artikal prvi put upiše ili promeni.
Tipovi u glavnim okidačima (`TIP_DOKUMENTA`):

| Okidač | Ulaz | Izlaz |
|---|---|---|
| `DNEVNIK_BIU0_CENA_TARIFA` | 1, 3, 5, 10, 15, 27, 36, 56, 58, 62 | 2, 4, 6, 11, 28, 37, 48, 55, 57, 63 |
| `RM_DNEVNIK_BIU0_CENA_TARIFA` | 1, 3, 5, 10, 15, 27, 36, 62 | 2, 4, 6, 11, 28, 37, 48, 55, 56, 57, 58, 63 |

Značenje tipova je u konfiguraciji koju nemamo.

## Svi ulazi koji menjaju cenu

Ista cena se može ponoviti samo ako su isti i svi ovi ulazi:

- **Red:** artikal, `ARTIKAL_POD_ID`, količina, iznos sa PDV-om.
- **Zaglavlje:** objekat, vrsta dokumenta, datum, partner, kontakt, objekat kupca, način plaćanja, način isporuke, kurs.
- **Matični podaci:** proizvođač, kategorija, dobavljač, grupa i nad-artikal; grupa i rang partnera; oznake objekta; tarifa.
- **Skriveno:** sat servera; ostali redovi istog dokumenta (prag firme); fizički redosled akcija istog datuma; `RM_DOKUMENT` (0, 1, 100).

| Parametar | Dejstvo u kodu |
|---|---|
| 79 | da li se kurs koristi direktno (1) ili obrnuto |
| 116 | početni dokument dobija cenu iz konačnih tabela |
| 119, 124 | marža po akciji, ulaz i izlaz |
| 122 | posebni uslovi akcija |
| 123 | uslovi dokumenta |
| 126, 127 | rok po akciji, izlaz i ulaz |
| 159 | za interne dokumente ne važe uslovi firme |
| 170 | akcija po artiklu ima prednost (podrazumevano 1) |
| 171, 172 | cenovnik po načinu plaćanja |
| 186 | cenovnici po objektima kupca |
| 210, 211 | način plaćanja po akciji, izlaz i ulaz |
| 254 | rabati iz akcije važe i za tipove 6, 28, 37, 48, 57, 58 |
| 259, 260 | akcije po količini i po iznosu |
| 266, 267 | uobičajena marža artikla na ulazu |
| 325 | planska cena kao nabavna na izlazu |
| 520 | akcija „svi artikli“ poslovnog partnera ustupa mesto akciji grupe partnera |
| 544 | interni dokument koristi i akcije partnera |

Opisi su izvedeni iz naziva promenljivih i koda. Stvarne vrednosti nisu poznate.

## Primeri po vrsti unosa

Unos se odnosi na akciju, ne na red dokumenta. Stopa je 20 %, cena iz stanja 200/240.

| Uneto | Neto | Bruto | Rabat | Kartica |
|---|---|---|---|---|
| Cena bez PDV-a 83,3250 | 83,3250 | 99,9900 | 0 | 011 |
| Cena sa PDV-om 99,99 | 83,3250 | 99,9900 | 0 | 011 |
| Rabat 5 %, cenovnik 100/120 | 100,0000 | 120,0000 | 5,00 | 001 |
| Marža 20 % | cena se ne menja u ovom koraku | | | 017 |
| Vrednost reda | obrađuje zadatak 001 | | | — |

## Kartice

| Kartica | Naziv |
|---|---|
| [BR-PRC-001](BR-PRC-001.md) | Redosled izvora izlazne cene |
| [BR-PRC-002](BR-PRC-002.md) | Redosled nosilaca i vrsta akcije za izlaznu cenu |
| [BR-PRC-003](BR-PRC-003.md) | Uslov akcije: način plaćanja ili isporuke |
| [BR-PRC-004](BR-PRC-004.md) | Važenje akcije u vremenu i izbor između više akcija |
| [BR-PRC-005](BR-PRC-005.md) | Spajanje vrednosti iz više akcija |
| [BR-PRC-006](BR-PRC-006.md) | Do pet rabata iz akcije |
| [BR-PRC-007](BR-PRC-007.md) | Akcija „svi artikli“ kao najniži prioritet |
| [BR-PRC-008](BR-PRC-008.md) | Izbor cenovnika i ranga cene |
| [BR-PRC-009](BR-PRC-009.md) | Poseban cenovnik po načinu plaćanja |
| [BR-PRC-010](BR-PRC-010.md) | Cena u stranoj valuti |
| [BR-PRC-011](BR-PRC-011.md) | Dopuna neto ili bruto cene iz akcije |
| [BR-PRC-012](BR-PRC-012.md) | Akcija po količini |
| [BR-PRC-013](BR-PRC-013.md) | Akcija po iznosu |
| [BR-PRC-014](BR-PRC-014.md) | Nabavna i fakturna cena uz izlaznu cenu |
| [BR-PRC-015](BR-PRC-015.md) | Redosled izvora ulazne cene |
| [BR-PRC-016](BR-PRC-016.md) | Ulazna akcija |
| [BR-PRC-017](BR-PRC-017.md) | Marža po akciji |
| [BR-PRC-018](BR-PRC-018.md) | Način plaćanja po akciji |
| [BR-PRC-019](BR-PRC-019.md) | Rok plaćanja |
| [BR-PRC-020](BR-PRC-020.md) | Uslovi na nivou dokumenta |
| [BR-PRC-021](BR-PRC-021.md) | Početni dokument sa cenom iz konačnih tabela |
| [BR-PRC-022](BR-PRC-022.md) | Cena iz cenovnika za zaduženje kontakta |

## Firebird činjenice koje utiču na rezultat

- Deljenje NUMERIC vrednosti daje zbir skala i odseca višak. `1 / DECIMAL(18,8)` ima 8 decimala.
- Dodela u manju skalu zaokružuje na najbliže, polovina od nule.
- Poređenje sa NULL nije tačno, pa se izvršava ELSE grana. Izlazni parametar bez početne vrednosti je NULL.
- `SELECT … INTO` bez reda ne menja promenljive. Dve kolone u istu promenljivu: ostaje druga.
- Upis teksta, i praznog, u INTEGER prekida izvršavanje greškom.

## Kako je provereno

- Sve 64 procedure, dve glavne i devet pratećih prevedene su u novoj, praznoj bazi na Firebirdu 3.0.11, sa samo onim tabelama koje koriste. Podaci su izmišljeni. Pun DDL nije izvršavan i okidači nisu učitani.
- Za taj model uklonjena su NOT NULL ograničenja, a 15 imena dužih od 31 znaka je skraćeno. Tela procedura nisu menjana na drugi način.
- Primeri iz kartica imaju 146 poređenja očekivane i dobijene vrednosti. Sva su prošla. Izuzetak je treći red primera u BR-PRC-021, koji je izveden čitanjem.
- Model potvrđuje šta kod radi sa izmišljenim podacima. Ne potvrđuje šta se dešava u firmi, pa status ostaje HYPOTHESIS.

## Ograničenja

- Ne vidimo parametre, akcije, cenovnike ni logiku klijenta. Klijent može da promeni cenu pre ili posle okidača.
- Firebird 3.0.11 odbija imena duža od 31 znaka, a 55 rutina u izvozu ih ima. Izvoz je zato verovatno sa novije verzije servera nego što projekat pretpostavlja (HYPOTHESIS). To treba proveriti, jer novija verzija može drugačije da obradi prekoračenje brojeva.
- Okidači pragova, rabata i zaglavlja su pročitani, ne izvršeni.
- Nije analizirano kopiranje akcija iz `RM_` u konačne tabele.
