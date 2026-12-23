# Nabavka: narudžbina, prijem, zavisni troškovi, uvoz

Zadatak: TASK-0006-003. Status svih pravila: HYPOTHESIS. Ovo nije poresko ni carinsko mišljenje.

## Ukratko

1. **Baza ne raspoređuje zavisne troškove na redove robe.** Račun prevoza ostaje u svojoj tabeli, a nabavna cena i prosek se ne menjaju dok neko ne upiše trošak na svaki red. Pretpostavka: to radi klijent. Osnova raspodele nije poznata.
2. Kada je trošak na redovima, zbir se slaže: roba 4.000 + prevoz 400 = zaliha 4.400. U primeru sa valutom: 58.600 + carina 5.860 + prevoz 1.000 = 65.460.
3. Baza ne proverava da li je zbir na redovima jednak računu troška. Izmena količine posle raspodele kvari zbir bez poruke.
4. Povraćaj dobavljaču ne vraća zavisni trošak: on ostaje na preostaloj robi. Red unet odmah sa količinom ostaje pozitivan i povećava zalihu.
5. Otvorena količina po narudžbini se ne računa: delimičan prijem ili zatvara celu narudžbinu ili je uopšte ne umanjuje.
6. Promena kursa u zaglavlju ne menja redove, a istekla carinska stopa daje carinu 0 bez poruke. Ukupno 27 sumnji: [SUMNJE](SUMNJE.md). Pitanja: [PITANJA](../PITANJA-BATCH-0006.md).

## Oznake

- `izvršeno`: dobijeno pokretanjem stvarnih trigera i procedura na praznoj bazi sa izmišljenim redovima.
- `pročitano`: iz tela rutine ili definicije tabele. `zaključak`: izvedeno iz toga.
- `nije u bazi` i `pretpostavka`: vidi se samo u klijentu ili stvarnim podacima.
- „Neto“ je bez PDV, „bruto“ sa PDV. Početni skup = `RM_` tabele, konačni = bez prefiksa.
- E1 do E18 su primeri iz skripte zadatka, koja nije u Git-u. Stope, kursevi i iznosi su izmišljeni.

## Mapa objekata

| Objekti | Kartica |
|---|---|
| `ZAGLAVLJE_TROSAK`, `ZAGLAVLJE_TROSAK_BIU0` i `RM_` parnjaci | 100, 102; upis u KPR: [BR-TAX-015](../statutory-books/BR-TAX-015.md) |
| `ZAGLAVLJE_TROSAK_PODELA`, `_PODELA_BIU0` i `RM_`; `TROSAK_PODELA_SABLON`, `_DETALJI` | 103 |
| `ZAVISNI_TROSAK_VRSTA`, `ZBIRNI_TROSAK_DNEVNIK` | 100 |
| `P_IZRACUNAJ_PROC_ZAV_TR`, pogledi `TROSAK`, `TROSAK_DNEVNIK`, `IZV_KPR_TROSAK`, `ERR_NE_PROKNJ_TROSAK_PODELA`, `ERR_ROB_DOK_UL_BEZ_NABC` i početni parnjaci | 104 |
| `DNEVNIK_BIU0_KALKULACIJA`, `_DVA` i `RM_` | 101; formule: [BR-DOC-001 do 008](../line-calculation/README.md), BR-PRC-060 do 069 |
| `DNEVNIK_PLAN_BIU0_NABAVKA`, `DNEVNIK_PONUDA_BIU0_ULAZ`, `DNEVNIK_PRIV_BIU0_ULAZ` i `RM_`; `RM_DNEVNIK_PRIV_BI0_ULAZ_DVA` | 106; razlike skupova: [R-14](../../database/rm-twins.md) |
| `DNEVNIK_FIN_BIU0_RACUN_ULAZ` i `RM_` | 106 (samo trošak); ostalo R-01 i R-07 |
| `P_AZURIRAJ_NARUCENE_KOLICINE`, `P_AZURIRAJ_SVE_NAR_PO_OBJ`, `ZAGLAVLJE_VEZA`, `ARTIKAL_NARUDZBENICE_VEZA` | 105 |
| `P_PRONADJI_KURS`, `P_PREUREDI_KURS`, `P_KURS_POSLEDNJE_NAB_CENE`, `KURS`, `KURS_DNEVNIK`, `POSLOVNI_PARTNER_KURS` | 108 |
| `P_PRONADJI_ID_CARINSKE_STOPE`, `P_NADJI_CARINSKU_STOPU`, `CARINSKA_STOPA`, `ARTIKAL_CARINSKA_STOPA`, `ARTIKAL_CARINSKI_KOD`, `ZAGLAVLJE_INO`, `INO_*`, `SPEDITER_USLUGA`, `REZIM_UVOZA` | 109 |
| Trigeri `*_BI` ovih tabela | samo dodela ID-ja; `DNEVNIK_BI` je u 109 |

Van obima:

| Objekti | Razlog |
|---|---|
| `UGOVOR_OBEZBEDJENJE`, `RM_ZAGLAVLJE_UGOVOR` | samo evidencija obezbeđenja; osim dodele ID-ja nijedna rutina ih ne koristi. `ZARADA_UGOVOR_VRSTA` pripada zaradama |
| `TROSAK_VRSTA_KONTO`, `TROSAK_VRSTA_NAD`, `TROSAK_VRSTA_NAD_GRUPA` i njihovi pogledi | šifarnik vrsta troška za konta; ne utiče na iznose u ovim karticama |
| `WEB_NARUDZBA`, `WEB_NARUDZBA_DETALJI` | po nazivu web narudžbine, nisu deo ulazne narudžbine; nisu ispitane |
| Izbor ulazne cene | [price-selection](../price-selection/README.md) |
| `PREUREDI_KURS_KOMPENZACIJE` | kompenzacije, nije nabavka |
| Prijem usluga, plan i ponuda prodaje, rezervacije | drugi zadaci |
| Knjiženje troška u glavnu knjigu | kontiranje, drugi zadatak |

`ARTIKAL_NARUDZBENICE_VEZA` povezuje uopšteni artikal iz narudžbine sa stvarnim; nijedna rutina je ne koristi, pa prijem zamenskog artikla ne umanjuje naručeno. (pročitano)

## Parametri

| ID | Efekat | Kartica |
|---|---|---|
| 79 | smer kursa; konačni plan, ponuda i narudžbina ga ne čitaju | 106, 108 |
| 404 | odnos kurseva u ceni, samo vrste 58 i 59 | 108, [BR-PRD-009](../production/BR-PRD-009.md) |
| 219 | kurs partnera ispred opšteg | 108 |
| 491 | uloga carinske osnovice u nabavnoj vrednosti | BR-PRC-064 |
| 534, 535 | interni nalozi u naručenim količinama | R-09 |
| 728 | uvozni iznosi na računu troška, samo početni | 102 |

Vrednosti u firmi nisu poznate.

## Šta baza NE radi

- Ne raspoređuje trošak na redove i ne bira osnovu raspodele.
- Ne poredi zbir troška na redovima sa računom, ni podelu sa 100 %.
- Ne prenosi cenu, trošak ni količinu iz narudžbine u prijem i ne računa otvoreni ostatak.
- Ne vraća trošak pri povraćaju dobavljaču.
- Ne preračunava redove posle promene kursa ili datuma.
- Ne poredi carinu sa računa sa carinom na redovima.
- Ne pokreće sama preračun stanja posle upisa troška ([BR-INV-008](../stock-valuation/BR-INV-008.md)).

## Primeri za ponovni obračun

| Primer | Ulaz | Izlaz |
|---|---|---|
| E1, RSD | 10 × 100 i 5 × 600; prevoz 400 po vrednosti | trošak 100 / 300; nabavna 1.100 / 3.300; prosek 110 / 660; zbir 4.400 |
| E1, bez upisa na redove | isto | nabavna 1.000 / 3.000; prosek 100 / 600 |
| E8, valuta | 10 × 50 po 117,2; carina 10 %; prevoz 1.000 | 58.600 + 5.860 + 1.000 = 65.460; prosek 6.546 |
| E7, povraćaj | 10 × 100 sa troškom 100; povraćaj 4 × 100 | 6 komada, prosek 116,6667 |
| E4, račun troška | neto 400, ispravka na 500 | bruto 480; PDV −20 |

## Kako je provereno

- Firebird 3.0.11, prazna baza sa celom šemom, stvarni trigeri i procedure. Osamnaest primera, najveći broj na oba skupa; gde nije, piše u kartici.
- Uklonjeni su strani ključevi šifarnika (`MESTO`, `POSLOVNI_PARTNER`, `OBJEKAT`, `ARTIKAL`, `VRSTA_OBJEKTA`), da se ne pune nevezane tabele. Nijedan triger nije isključen za celu tabelu; u E12 je na jednom redu uključeno `ISKLJUCI_SVE_TRIGERE`, da bi vrednost ostala prazna.
- Vrste dokumenata u primerima imaju izmišljene ID-jeve od 9001, pa se grane za ugrađene ID-jeve ne aktiviraju. Izuzetak su vrste 17 i 233 u primeru E6.
- Tvrdnja da baza ne raspoređuje trošak proverena je i pretragom svih tela i pokretanjem u oba skupa.
- **Nezavisna provera 23.12.2026.** Recenzent je ponovo pročitao tela, a validator je sopstvenim skriptama preračunao primere i nasumične slučajeve: 1.500 izmena računa troška, 1.000 podela i 2.400 poređenja troška na redu. Primeri se slažu. Dopunjene su kartice 101 do 109 i dodate sumnje S-NB-24 do 27. Te dopune potiču iz provere, ne iz skripte E1 do E18.
- **Druga provera ispravki 23.12.2026.** Nov recenzent i validator su ponovo izvršili ispravljena pravila. Dopunjene su kartice 102, 106, 107 i 108.

## Ograničenja

- Raspodelu na redove u primerima upisuje skripta. Kako to radi klijent nije poznato.
- Od parametara je postavljen samo 79 (i 728 u E4); ostali ne postoje u praznoj bazi. Drugačija podešavanja mogu promeniti početne cene.
- Kurs partnera (219) je izvršen samo za izbor kursa, ne na celom prijemu.
- Nije ispitano: poljoprivrednik kao dobavljač troška, tipovi 47 i 78, uvoz zajedno sa parametrom 491 (vidi BR-PRC-064).
- Nije mereno na stvarnim podacima.

## Kartice

| Kartica | Sadržaj |
|---|---|
| [BR-DOC-100](BR-DOC-100.md) | Zavisni trošak dokumenta se u bazi ne raspoređuje na redove |
| [BR-DOC-101](BR-DOC-101.md) | Trošak upisan na red: put do nabavne cene i proseka |
| [BR-DOC-102](BR-DOC-102.md) | Račun zavisnog troška: osnovica i PDV |
| [BR-DOC-103](BR-DOC-103.md) | Podela računa troška po mestima troška |
| [BR-DOC-104](BR-DOC-104.md) | Kontrola troška: šta baza proverava |
| [BR-DOC-105](BR-DOC-105.md) | Narudžbina, prijem i otvorena količina |
| [BR-DOC-106](BR-DOC-106.md) | Ulazni red plana, ponude i narudžbine |
| [BR-DOC-107](BR-DOC-107.md) | Povraćaj dobavljaču i ranije raspoređeni trošak |
| [BR-DOC-108](BR-DOC-108.md) | Nabavka u stranoj valuti i kurs |
| [BR-DOC-109](BR-DOC-109.md) | Carinska stopa i uvozni podaci |
