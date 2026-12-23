# Potraživanja, obaveze i zatvaranje plaćanja

Zadatak: TASK-0006-002. Izvor: tela trigera, procedura i pogleda iz izvoza baze i izvršavanje na praznoj bazi. Status svih pravila: HYPOTHESIS. Ovo nije poresko ni računovodstveno mišljenje.

## Ukratko

1. **Zatvaranje stavki nije u bazi.** Polja postoje, ali ih nijedan triger ni procedura ne puni. Ko, kada i kojim redosledom vezuje uplatu sa računom ostaje nepoznato dok se ne snimi klijent.
2. **Preplata i dupla veza prolaze.** Baza prihvata 1.400 uplata na račun od 1.200, vezu na nepostojeći red i izmenu zatvorenog računa.
3. **Veza sa avansom čuva iznos sa PDV u celim dinarima.** Osnovica 1.000,50 dobija PDV 200,50 umesto 200,10.
4. **Preuređenje kursa može da obriše ispravan kurs** kada za datum nema kursa, a jedan jako pogrešan kurs prekida celu obradu. Iznosi u valuti se pri tome nigde ne preračunavaju.
5. Kompenzacija, cesija, likvidatura, virman i kamata su samo zapisi: baza ne proverava iznose i ne pravi knjiženje.
6. Zabrana partnera i kreditni limit se ne proveravaju. Za opomene, IOS i uvoz izvoda banke u bazi nema pravila.

- Sumnje: [SUMNJE](SUMNJE.md)
- Pitanja: [PITANJA](../PITANJA-BATCH-0006.md)

## Oznake

- `izvršeno`: ponašanje je dobijeno na privremenoj Firebird 3 bazi sa izmišljenim podacima.
- `pročitano`: vidi se u kodu ili definiciji tabele, nije pokretano.
- `zaključak`: izvedeno iz imena, komentara ili drugih nalaza.
- `nije u bazi`: može da pokaže samo klijent ili stvarni podaci.
- Konačni skup = tabele bez prefiksa; početni = `RM_`. „79 = 1“ znači da `PARAMETAR` sa `ID` 79 ima `VREDNOST` 1.
- Decimalni znak je zarez, a hiljade se odvajaju tačkom. Stope 20 % i 10 % i svi partneri su izmišljeni.

## Šta baza NE radi

| Posao | Šta postoji | Šta nedostaje u bazi |
|---|---|---|
| **Zatvaranje uplate i računa** | šest polja u redu naloga | izbor računa, redosled, delimično zatvaranje, preplata, poništavanje, preostali iznos, oznaka zatvoreno |
| Otvorene stavke i starost duga | dospeće na dokumentu i u nalogu | obračun; pogled koji ih daje |
| Dospeće u nalogu | polje `DATUM_PLACANJA` | prenos sa dokumenta |
| Kursna razlika | kurs i iznos u drugoj valuti u redu naloga | obračun oba |
| Kompenzacija i cesija | zapisi i pogledi | provera iznosa, knjiženje, zatvaranje |
| Kamata, kasa skonto | šifarnici i zapisi | ceo obračun |
| Likvidatura, virman | zapisi i dodela broja | iznos, dospeće, status plaćanja |
| Zabrana, kreditni limit | podaci | provera |
| Opomene | ništa | sve |
| IOS | `IOS_PARAMETAR`; oznake `IOS_ULAZ_NE_TREBA` i `IOS_IZLAZ_NE_TREBA` na partneru i kontaktu | obračun i izvod |
| Uvoz izvoda banke | broj izvoda, konta banke | uvoz i prepoznavanje uplate |

Za svaki red pretpostavka je da posao radi klijent ili korisnik ručno. To se može potvrditi samo snimanjem klijenta na kopiji (U-01, U-03).

## Mapa objekata

| Objekti | Kartica |
|---|---|
| `FIN_NALOG_DNEVNIK`, `RM_FIN_NALOG_DNEVNIK`: polja zatvaranja; isti raspored u `_PLAN_DNEVNIK` i `_DNEV_PRIV` | 200 |
| `DATUM_PLACANJA`, `ROK_PLACANJA` u zaglavlju | 201 |
| `PLACANJE_RACUNA`, `PLACANJE_RACUNA_NOVCANICE`, `PLACANJE_BON`, `PLACANJE_INT_KARTICA`, `PLACANJE_TEKUCI_RACUN`, `OSTALA_PLACANJA`, `NOVCANICA`, `CEK`, `PLATNA_KARTICA`, `VW_PLATNA_KARTICA`, `DNEVNIK_PLACANJE`, `VW_PLACANJE_RACUNA`, `VW_DNEVNIK_PLACANJE` | 202 |
| `ZAGL_VEZA_KON_AVANS` | 203 |
| `ZAGLAVLJE_LIKVIDATURA`, `VIRMAN`, `VIRMAN_SVRHA` | 204 |
| `ZAGLAVLJE_KOMPENZACIJA`, `KOMPENZACIJA`, `KOMPENZACIJA_DNEVNIK` | 205 |
| `ZAGLAVLJE_CESIJA`, `VW_CESIJA`, `VW_CESIJA_DNEVNIK` | 206 |
| `KURS`, `KURS_DNEVNIK`, `POSLOVNI_PARTNER_KURS`, `P_PRONADJI_KURS` | 207 |
| `P_PREUREDI_KURS`, `PREUREDI_KURS_KOMPENZACIJE` | 208 |
| kurs na stavci i druga valuta u nalogu | 209 |
| `KAMATA_*`, `DNEVNIK_KAMATA`, `VW_KAMATA_STOPA`, `DNEVNIK_CASSASCONTO*`, `DNEVNIK_CASSA_UPLATA` | 210 |
| `PP_ZABRANA`, `KREDIT_LIMIT`, `IOS_PARAMETAR`, `USLOVI_PLACANJA`, `BANKA_RACUN`, `E_BANK_SISTEM`, `KASA_CITAC_KARTICA` | 211 |
| `KONTAKT_ZADUZENJE`, `KONTAKT_ZADUZENJE_OBRACUN`, `VW_KONTAKT_ZADUZENJE` | 212 |
| `ERR_ZADUZENJA_*`, `ERR_OBAVEZE_*`, `FIN_SPECIFIKACIJA*`, `VW_IZV_FIN_SPECIFIKACIJA` | 213 |

Važi i za `RM_` parnjake gde postoje. Van obuhvata:

| Objekat | Razlog |
|---|---|
| Nalog, šeme knjiženja, konta, stanje konta (`P_AZURIRAJ_TREN_STANJE_KON_SUMA`) | TASK-0006-001 |
| Uplata iz naloga u KEPU i trgovačku knjigu | [BR-FIN-003](../statutory-books/BR-FIN-003.md) |
| Storno PDV avansa u KIR | [BR-TAX-004](../statutory-books/BR-TAX-004.md) |
| Broj likvidature | [document-numbering](../../database/document-numbering.md) |
| `ZARADA_VIRMAN*`, `ZARADA_KREDITORI` | zarade, TASK-0006-006 |
| `P_KURS_POSLEDNJE_NAB_CENE` | nabavna cena, ne potraživanja |
| `CASSASCONTO*`, `ARTIKAL_PP_CASSA` (uslovi skonta) | prodajni uslovi; zapisi po dokumentu su u BR-FIN-210 |
| `FIN_NALOG_PLAN*` | plan; pominje se samo u BR-FIN-200 i 208 |

## Parametri

| ID | Učinak | Kartica |
|---|---|---|
| 79 | smer kursa na stavci | 209, BR-PRC-060 |
| 123 | rok iz akcije na zaglavlju | 201 |
| 219 | kurs partnera ispred opšteg | 207, 208 |
| 220 | čita se, bez učinka | 209 |
| 307 | decimale zaduženja kontakta | 212 |

Vrednosti u firmi nisu poznate (U-02).

## Konačni i početni skup

Zatvaranje, avans, preuređenje kursa, kompenzacija i kamata daju iste rezultate u oba skupa. Razlike:

| Mesto | Konačni | Početni |
|---|---|---|
| dospeće kupca, rok sa partnera | od datuma dokumenta partnera | od datuma dokumenta |
| dospeće dobavljaču | od datuma dokumenta partnera; od datuma dokumenta kada partner i njegov objekat imaju isti rok; ako je datum dokumenta partnera izričito prazan, ne računa se | zavisi od upisanog broja dokumenta partnera ili otpremnice; bez oba se ne računa |
| rok kupca za tip dokumenta 8 | ne upisuje se | upisuje se |
| rok i dospeće | prate jedno drugo | ne prate |
| vrsta za kompenzaciju / cesiju | 769 / 768 | 768 / 768 |
| `PREUREDI_KURS_KOMPENZACIJE` | ne radi ništa | radi |
| obaveze bez dokumenta | pogled postoji | nema ga |
| `PLACANJE_RACUNA` | strani ključ na **početno** zaglavlje | isto |

## Primeri za ponovni obračun

| Kartica | Ulaz | Izlaz |
|---|---|---|
| 200 | račun 1.200, vezana uplata 500 | `IZNOS_PREOSTALO` računa 0 |
| 202 | 3 × 1.000 | 3.000 |
| 203 | sa PDV 0 → 1.250, stopa 20 % | 1.041,66 / 208,34 |
| 203 | bez PDV → 1.000,50, stopa 20 % | 1.201 / 200,50 |
| 203 | sa PDV NULL → 1.200 | 0 / 0 |
| 201 | ulazni, dokument partnera 1. 5, rok 45, bez brojeva | konačni 15. 6; početni ne računa |
| 207 | 10. 5, srednji; kurs 8. 5. 117,2 i 12. 5. 117,5 | 117,2 |
| 208 | 114,2 na 117,2, prag 2,9 | 117,2 |
| 208 | 1.199 na 117,2, prag 5 | greška, ništa nije promenjeno |
| 209 | 1.000.000, kurs 0,00853242, 79 = 0 | 8.532,42 |
| 212 | 10.000, 80 %, 20 dana, opravdano 5 dana po 100 % | 6.000 |

## Kako je provereno

- Tela trigera i procedura iz mape pročitana su bez komentara; pogledi su čitani po uslovima i spojevima. Za svako polje i tabelu urađena je pretraga svih rutina.
- Primeri su izvršeni na privatnoj kopiji **cele** prazne šeme na Firebird 3.0.11, sa svim trigerima i stranim ključevima uključenim. Nijedan triger ni ključ nije isključen.
- Kolone sa stranim ključem i celobrojne kolone čija je podrazumevana vrednost prazan tekst dobile su NULL, da bi unos izmišljenih šifarnika prošao.
- Decimalni iznosi su poslati kao tekst SQL naredbe, pa zaokružuje baza, a ne program.
- Skripta nije u repozitorijumu; predata je proveravaocu. Baza je posle rada obrisana.
- Druga dva agenta su nezavisno ponovo pročitala kod i napisala svoje skripte. Model po karticama upoređen je sa bazom na nasumičnim ulazima; u njihovim kopijama strani ključevi su uklonjeni, a trigeri ostali aktivni.

| Kartica | Slučajeva | Razlike |
|---|---:|---|
| 201, izlazni dokumenti | 900 | 0 posle dopune tačaka 4 i 6 |
| 202, novčanice | 600 | 0 |
| 203 | 960 i još 200 | 0; grane NULL i bez više tarife proverene posebno |
| 207 | 1.200 | 9: uz 219 = 1 i vrstu 3 nenađen kurs je 0, a ne NULL; posle dopune tačke 4 bez razlike (nova provera, 4.500 poziva) |
| 208, šest tabela | 1.152 | 0; prekid proveren posebno |
| 212 | 1.440 | 0 posle dopune zaokruživanja |
| 213, specifikacija | 199 po skupu | 0; red sa NULL proveren posebno |

- Posle te provere ispravljene su kartice 201, 203, 207, 208 i 210 do 213 i dodate sumnje S-RP-24 do S-RP-30.
- U drugom krugu su dva nova agenta proverila ispravke i dopunila kartice 201, 203, 207, 208 i 210. Model roka iz kartice 201, sa tim dopunama, nema razlika na 3.000 nasumičnih dokumenata.

## Ograničenja

- Klijent nije ispitan. Sve što je u tabeli „Šta baza NE radi“ može u njemu da postoji i da bude ispravno.
- Ako klijent šalje sve iznose sam ili isključuje trigere, deo sumnji nema posledicu.
- Sadržaj šifarnika i upotreba pojedinih modula nisu poznati.
- Nije izvršeno: rok iz akcije (123 = 1), promena artikla u zaduženju kontakta, planski nalog, trošak i podela troška pri preuređenju kursa, kasa skonto.
- Pristup iz više sesija istovremeno nije ispitan.
- Oznaka `VERIFIED` traži merenje na kopiji.

## Kartice

| Kartica | Naslov |
|---|---|
| [BR-FIN-200](BR-FIN-200.md) | Otvorena stavka i zatvaranje u finansijskom nalogu |
| [BR-FIN-201](BR-FIN-201.md) | Dospeće potraživanja i obaveze |
| [BR-FIN-202](BR-FIN-202.md) | Plaćanje računa, novčanice i rate |
| [BR-FIN-203](BR-FIN-203.md) | Veza konačnog računa i avansa |
| [BR-FIN-204](BR-FIN-204.md) | Likvidatura i nalog za prenos |
| [BR-FIN-205](BR-FIN-205.md) | Kompenzacija |
| [BR-FIN-206](BR-FIN-206.md) | Cesija |
| [BR-FIN-207](BR-FIN-207.md) | Izbor kursa |
| [BR-FIN-208](BR-FIN-208.md) | Naknadno preuređenje kursa |
| [BR-FIN-209](BR-FIN-209.md) | Preračun u drugu valutu na dokumentu i u nalogu |
| [BR-FIN-210](BR-FIN-210.md) | Kamata i kasa skonto |
| [BR-FIN-211](BR-FIN-211.md) | Zabrana, kreditni limit, opomene, IOS i izvod banke |
| [BR-FIN-212](BR-FIN-212.md) | Obračun zaduženja kontakta |
| [BR-FIN-213](BR-FIN-213.md) | Kontrolni pogledi i finansijska specifikacija |
