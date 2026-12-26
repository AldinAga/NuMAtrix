# Glavna knjiga i automatsko knjiženje

Zadatak: TASK-0006-001. Izvor: tela trigera, procedura i pogleda iz izvoza baze, i komentari tabela. Status svih pravila: HYPOTHESIS. Ovo nije poresko ni računovodstveno mišljenje.

## Ukratko

1. **Automatsko knjiženje nije u bazi.** Baza čuva opis šeme (`KNJIZENJE_*`) i konta po artiklu, ali nijedna rutina ne unosi stavke naloga. Bez podataka i snimka klijenta pravilo knjiženja se ne može rekonstruisati ([BR-FIN-107](BR-FIN-107.md)).
2. **Baza ne čuva ravnotežu.** Nalog u kojem duguje nije jednako potražuje prolazi. Postoji samo kontrolni pogled, a i on prećuti nalog čija je cela jedna strana NULL ([BR-FIN-102](BR-FIN-102.md)).
3. **Zaključavanje je samo oznaka.** Zaključan i proknjižen nalog može se menjati i brisati, a stavka može imati bilo koji datum ([BR-FIN-103](BR-FIN-103.md)).
4. **Broj naloga nije jedinstven.** Isti broj nastaje po objektu, pri istovremenom unosu i ručno; zavisi i od parametra 285 ([BR-FIN-100](BR-FIN-100.md)).
5. **Uz 145 = 1 početni nalog pravi samo zaglavlje konačnog**, pa se dva skupa razilaze posle promene broja ili brisanja ([BR-FIN-101](BR-FIN-101.md)).
6. **Tabele stanja konta se ne održavaju**; stanje se mora računati iz stavki ([BR-FIN-104](BR-FIN-104.md)).

- Sumnje: [SUMNJE](SUMNJE.md)
- Pitanja: [PITANJA](../PITANJA-BATCH-0006.md)

## Oznake

| Oznaka | Značenje |
|---|---|
| `izvršeno` | pokrenuto na praznoj Firebird 3 bazi sa izmišljenim redovima |
| `pročitano` | vidi se u kodu, definiciji ili komentaru, nije pokrenuto |
| `zaključak` | izvedeno iz pročitanog |
| `pretpostavka` | očekivano ponašanje klijenta, bez dokaza |
| `nije u bazi` | vidi se samo u klijentu ili stvarnim podacima |

Konačni skup: `FIN_NALOG`, `FIN_NALOG_DNEVNIK`. Početni skup: `RM_FIN_NALOG`, `RM_FIN_NALOG_DNEVNIK`. „145 = 1“ znači da `PARAMETAR` sa `ID` 145 ima `VREDNOST` 1. Brojevi linija važe za tela bez komentara i praznih redova. Decimalni znak je zarez, a hiljade se odvajaju tačkom.

## Kartice

| Kartica | Naslov |
|---|---|
| [BR-FIN-100](BR-FIN-100.md) | Broj finansijskog naloga |
| [BR-FIN-101](BR-FIN-101.md) | Početni nalog pravi konačni (parametar 145) |
| [BR-FIN-102](BR-FIN-102.md) | Stavka naloga, zbir i ravnoteža |
| [BR-FIN-103](BR-FIN-103.md) | Šta baza ne sprečava: zaključan nalog, datum, konto |
| [BR-FIN-104](BR-FIN-104.md) | Stanje konta se ne održava |
| [BR-FIN-105](BR-FIN-105.md) | Oznaka `PROKNJIZEN` i barkod naloga |
| [BR-FIN-106](BR-FIN-106.md) | Pregledi dnevnika naloga |
| [BR-FIN-107](BR-FIN-107.md) | Šema automatskog knjiženja (`KNJIZENJE_*`) |
| [BR-FIN-108](BR-FIN-108.md) | Izbor konta po artiklu, grupi, kategoriji, vrsti i objektu |
| [BR-FIN-109](BR-FIN-109.md) | Kontni plan i pomoćne procedure |
| [BR-FIN-110](BR-FIN-110.md) | Bilansi, zaključni list i obrasci |
| [BR-FIN-111](BR-FIN-111.md) | Veza dokumenta i finansijskog naloga |

## Mapa objekata

| Objekat | Kartica |
|---|---|
| `P_DODELI_BR_FIN_NALOGA`; `FIN_NALOG_BU0`, `RM_FIN_NALOG_BI0`, `FIN_NALOG_PLAN_BU0`, `RM_FIN_NALOG_PLAN_BI0` | 100 |
| `RM_FIN_NALOG_AIU0` | 101 |
| `P_IZRACUNAJ_UK_VREDNOSTI_NAL`; `ERR_NEZATVORENI_NALOZI`, `ERR_NEZATVORENI_NALOZI_KON` | 102 |
| `P_AZURIRAJ_TREN_STANJE_KON_SUMA`, `P_AZURIRAJ_TRENUTNO_STANJE_KONT`, `P_AZURIRAJ_SVA_KONTA`; `FIN_NALOG_DNEVNIK_AD0`, `RM_` par; završetak `*_DNEVNIK_AIU0`; `KONTO_TRENUTNO_STANJE`, `KONTO_RM_TRENUTNO_STANJE` | 104 |
| `FIN_NALOG_BU3`, `RM_FIN_NALOG_BU3` | 105 |
| `IZV_FIN_DNEVNIK`, `RM_IZV_FIN_DNEVNIK`, `VW_FIN_NALOG_DNEVNIK`, `VW_FIN_POS_NALOG_DNEVNIK`, `VW_IZV_FIN_SPECIFIKACIJA`, `VW_IZV_RM_FIN_SPECIFIKACIJA`, `VW_FIN_NALOG_GRUPA` (samo prikaz) | 106 |
| `KNJIZENJE_*` (10 tabela), `VW_KNJIZENJE_PROC_POLJE`, `P_POPUNI_TABELU_KNJIZNJE_DOKUME` | 107 |
| `ARTIKAL_*_KONTO*` (16 tabela), `VW_ARTIKAL_*KON*` (12), `TROSAK_VRSTA_KONTO`, `VW_TROSAK_VRSTA_KONTO`, `KONTO_SPECIJALNO` | 108 |
| `KONTO*`, `VW_KONTO`, `KONTO_PROMENA_*`, `P_AZURIRAJ_RODITELJA_KONTO_NAD`, `P_DODAJ_NOVO_KONTO_NAD`, `NEW_PROC_KUP_KAO_DOB`, `POSLOVNI_PARTNER_BU0` | 109 |
| `BILANS_*`, `ZAKLJUCNI_LIST`, `KONTO_NAD_BILANSI`, `P_DODAJ_NOVI_OBRAZAC`, `P_DODAJ_NOVI_OBRAZAC_DETALJ` | 110 |
| Grupe naloga, `ERR_PROKNJ*`, `ERR_NEPOZNAT_NALOG*`, `ZAGLAVLJE_BD0`, `RM_` par | 111 |
| Trigeri `*_BI` svih navedenih tabela | samo dodela `ID` iz generatora |
| Trigeri `KNJIZENJE_*_AIU0`, `KONTO*_AIU0`, `ARTIKAL_*KONTO*_AIU0` | samo beleška za sinhronizaciju |

### Obrađeno na drugom mestu ili izvan obima

| Objekat | Razlog |
|---|---|
| Upis u KEPU i trgovačku iz stavke: `FIN_NALOG_DNEVNIK_BIU0`, `_AIU0`, `_BD0_DEL_KN` i `RM_` parovi | [BR-FIN-003](../statutory-books/BR-FIN-003.md), S-34, S-39, S-40; razlike skupova u [rm-twins](../../database/rm-twins.md), R-11. `RM_FIN_NALOG_DNEVNIK_BIU0` ne radi ništa |
| Otvorene stavke, zatvaranje, uplate, kompenzacije, kamata, kurs (`P_PREUREDI_KURS`, `PREUREDI_KURS_KOMPENZACIJE`), `VW_PP_KONTO_POD`, `VW_KASA`, `ERR_ZADUZENJA_*`, `ERR_OBAVEZE_*` | TASK-0006-002 |
| Knjiga prihoda i rashoda | osim `ID`, bez logike u bazi |
| Konta zarada (`ZARADA_*`) | poseban zadatak za zarade |
| Osnovna sredstva i amortizacija | izvan obima zadatka |
| `ERR_KONTO*`, `ERR_NALOG_PRAZAN*` | [err-views](../../database/err-views.md), N1 i N4 |
| `FIN_NALOG_DNEV_PRIV`, `FIN_SPECIFIKACIJA*`, `FIN_NALOG_PLAN_DNEVNIK` | samo struktura i `ID`; sadržaj određuje klijent |

## Parametri

| ID | Efekat | Kartica |
|---:|---|---|
| 145 | početni nalog pravi ili datumski menja konačni | 101 |
| 285 | početni broj po objektu | 100 |
| 121, 220 | čitaju se u trigerima stavke, bez efekta | – |

Vrednosti parametara firme nisu poznate.

## Šta baza ne radi

1. Ne pravi stavke naloga iz dokumenta i ne bira varijantu, konto ni grupu naloga (spisak od osam delova je u [BR-FIN-107](BR-FIN-107.md)).
2. Ne zahteva ravnotežu, ni po nalogu ni po dokumentu.
3. Ne sprečava izmenu zaključanog naloga ni datum van perioda.
4. Ne poštuje dozvoljenu stranu konta ni obavezne analitike.
5. Ne garantuje jedinstven ni neprekidan broj naloga.
6. Ne prenosi stavke iz početnih u konačna knjiženja.
7. Ne održava stanje konta, ne računa bilanse i zaključni list, ne zatvara godinu.
8. Ne beleži ko je i kada izmenio stavku: vreme se podrazumeva samo pri unosu, a korisnika upisuje klijent (`pročitano`).

## Razlike između konačnog i početnog skupa

| Mesto | Konačni | Početni |
|---|---|---|
| Strani ključ na konto i grupu | nema | ima |
| `FIN_NALOG_ID` stavke kada je izostavljen | NULL | 0 |
| Barkod | oznaka skupa 1, vrsta 183 | isto, pa se ne razlikuju |
| Prvi broj, parametar 285 | oznaka na vrsti 182 | oznaka na vrsti 183 |
| Triger posle izmene zaglavlja | nema | 101 |
| Druga valuta u specifikaciji | ima | nema |

## Primeri

Osnovni primer za ponovni obračun: osnovica 1.000, stopa 20 %, PDV 200. Duguje 1.200; potražuje 1.000 + 200; saldo 0 ([BR-FIN-102](BR-FIN-102.md)). Svaka kartica ima svoj primer sa ulazom i izlazom.

## Kako je provereno

- Pročitana su tela objekata iz mape, bez komentara; komentari su korišćeni samo za značenje polja.
- Skripta sa 169 provera izvršena je na praznoj Firebird 3.0.11 bazi sa svim trigerima ACIS-a i izmišljenim redovima. Neuspelih nema. Skripta i baza nisu u repozitorijumu.
- Radi kraćih primera uklonjeni su strani ključevi na šifarnike u `ZAKUP_MESTO`, `OBJEKAT`, `POSLOVNI_PARTNER` i `MESTO`. Trigeri nisu isključivani, a ključevi naloga, stavki, konta i šeme ostali su aktivni.
- Gde je postojalo drugo objašnjenje, provereno je i ono. Tako je utvrđeno da `IZV_FIN_DNEVNIK` prikazuje i stavke bez dokumenta, objekta i korisnika kada postoje redovi sa `ID` 0, sa važećom vrstom dokumenta i vrstom objekta. Stavke bez naloga ili konta ne prikazuje ni tada.
- Druga dva agenta su nezavisno ponovo pročitala kod i napisala svoje skripte, sa drugim brojevima. Bez neobjašnjene razlike: 1.560 dodela broja, 250 koraka uz parametar 145, 80 naloga sa zbirovima i kontrolom, 200 barkodova i 15 nasumičnih kontnih planova. U njihovim kopijama strani ključevi su uklonjeni, a trigeri ostali aktivni.
- Posle te provere dopunjene su kartice 100, 102, 103, 105, 106 i 109.
- U drugom krugu su dva nova agenta proverila ispravke; dopunjene su kartice 103, 105 i 106.

## Ograničenja

- Klijent, sadržaj `KNJIZENJE_*`, kontni plan i podaci nisu dostupni ([U-03 i U-04](../../../UNKNOWN-DATA.md)).
- Vrednosti generatora su gornje granice, ne brojevi redova.
- Istovremeni unos je proveren sa dve transakcije u istom procesu.
- Firma možda koristi samo deo opisanog; to pokazuju tek podaci.
- Nezavisno su samo pročitani, a nisu ponovo izvršeni: istovremeni unos, šema knjiženja (107), obrasci (110) i brisanje dokumenta (111).
