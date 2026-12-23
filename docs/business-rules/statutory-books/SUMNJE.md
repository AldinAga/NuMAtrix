# Sumnja na greške u starom sistemu

Nijedna nije ispravljena. Status svih: HYPOTHESIS.

- „Izvršeno“ znači da je ponašanje dobijeno izvršavanjem procedure na izolovanoj Firebird 3 bazi sa izmišljenim podacima.
- „Čitanje“ znači da kod nije izvršen.
- Reč „sumnja“ je namerna: ponašanje je utvrđeno, ali namera nije. Da li pogađa firmu zavisi od parametara, vrsta dokumenata i podataka koje nemamo.

Redovi S-01 do S-09, S-13 i S-36 do S-38 direktno menjaju iznose na kojima se zasniva PDV.

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-01 | Povraćaj kupca uz 421 = 1 ili `NOVI PROMET`: u `PDV_ODBITI` se PDV opšte stope računa dva puta. Ne važi za kupca van PDV uz 343 = 1: tada je `PDV_ODBITI` 0 | `P_UPIS_U_KIR` 1104 | izvršeno | Odbitni PDV veći za iznos PDV opšte stope | [BR-TAX-007](BR-TAX-007.md) |
| S-02 | Ponovno knjiženje robnog dokumenta prepisuje i redove zavisnih troškova u KPR | `P_UPIS_REDA_U_KPR` 57, 64–107 | izvršeno | PDV dokumenta više puta u odbitku; PDV troška izgubljen | [BR-TAX-015](BR-TAX-015.md) |
| S-03 | Tip 55 u KPR, **domaći dobavljač u PDV bez `PDV_SE_NE_MOZE_ODBITI`**: račun u minusu, osnovica i PDV u plusu; `PDV_ODBITI` u konačnom plus, u početnom minus. Srodno: strani dobavljač pri prvom upisu ima račun u plusu uz negativan PDV; dobavljač van PDV u konačnom ima `PDV_NE_ODBITI` u plusu | `P_UPIS_U_KPR` 239–247, 343–361, 588, 603, 716; početni 870–890 | izvršeno | Odbitak sa pogrešnim znakom, ako je namera umanjenje | [BR-TAX-013](BR-TAX-013.md) |
| S-04 | Ponovno knjiženje KIR prepisuje sve redove robe istog dokumenta, i storno redove avansa. Prepisuje i storno red koji je nastao pre prvog upisa dokumenta; tada red dokumenta ne nastaje | `P_UPIS_U_KIR` 217, 420–520 | izvršeno, i sa stvarnim stornom | Storno nestaje; uz oba reda PDV se udvostručuje | [BR-FIN-003](BR-FIN-003.md), [BR-TAX-004](BR-TAX-004.md) |
| S-05 | Povraćaj dobavljaču uz 420 = 1 ide u KIR bez promene znaka, sa naknadom 0 | `P_UPIS_U_KPR` 253–288, 1238–1246 | izvršeno | Umanjuje obračunati PDV umesto odbitnog: suprotan smer | [BR-TAX-014](BR-TAX-014.md) |
| S-06 | Oporezivanje razlike: PDV posebne stope ostaje u redu iako mu je osnovica 0 | `P_UPIS_U_KIR` 326–335 | izvršeno | PDV na punu cenu uz PDV na razliku | [BR-TAX-006](BR-TAX-006.md) |
| S-07 | Strani dobavljač, PDV se plaća i ne može se odbiti: isti PDV u kolonama za odbitak i u `*_NE_ODBITI`. `PDV_NE_ODBITI` je 0 samo u konačnom | `P_UPIS_U_KPR` 459–479 i 539–551 | izvršeno | PDV koji ne sme da se odbije ulazi u odbitak | [BR-TAX-011](BR-TAX-011.md) |
| S-08 | Strani dobavljač, 357 ≠ 1: prvi upis daje carinsku osnovicu, ponovno knjiženje fakturnu vrednost | `P_UPIS_U_KPR` 635 i 716 | izvršeno | Vrednost računa zavisi od broja knjiženja | [BR-TAX-011](BR-TAX-011.md) |
| S-09 | Usluge stranom ili oslobođenom kupcu, konačni dokument: ponovno knjiženje menja naknadu iz „bez PDV“ u „sa PDV“. U KIR samo uz `PDV_SE_PLACA` = 0; u KID uvek | `P_UPIS_U_KIR_USLUGA` 340–342, 362–383 i 484–505; `P_UPIS_U_KID_USLUGA` 109 i 165 | izvršeno | Naknada veća za PDV koji nije naplaćen | [BR-TAX-003](BR-TAX-003.md), [BR-FIN-013](BR-FIN-013.md) |
| S-10 | KEPU i trgovačka, usluge: 223 = 1 ne umanjuje razduženje za rabat | `P_UPIS_U_KEPU_USLUGE` i `P_UPIS_U_TR_KNJIGU_USLUGE` 425–460 | izvršeno | Razduženje veće od naplaćenog | [BR-FIN-009](BR-FIN-009.md) |
| S-11 | KEPU i trgovačka, povraćaj uz 384 = 1: roba i usluge imaju suprotan znak | `P_UPIS_U_KEPU` 296–305; `_USLUGE` 296–315 | izvršeno | Stanje knjige pogrešno za dvostruki iznos usluge | [BR-FIN-009](BR-FIN-009.md) |
| S-12 | Objekat sa drugim redom: tipovi 6, 11, 28, 37, 48, 57 i 58 daju red sa nulama. Izuzeci: 251 = 1 za 6, 28, 37, 48 i 57; 234 = 1 za 11 | `P_UPIS_U_KEPU` 307–329, 342–352 | izvršeno za 6, 11, 37, 57, 58; izuzeci za 6 i 11 | Interni izlaz i otpis ne razdužuju objekat | [BR-FIN-007](BR-FIN-007.md) |
| S-13 | Storno avansa za robu broji i originalni red, a menja samo redove sa naknadom 0. Kada je original u KIR, prvi storno se **nikada ne unosi**. Izuzetak je region 3 uz 134 = 1. Usluge broje samo redove sa naknadom 0 | `P_STORNIRAJ_PDV_U_KIR` 335–378; `_USLUGA` 412–416 | izvršeno | PDV avansa ostaje u KIR uz PDV konačnog računa | [BR-TAX-004](BR-TAX-004.md) |
| S-14 | `TABELA_VRSTA_ID` = 4: ukupni iznosi se pune, a osnovica i PDV po stopama ostaju 0 (KIR roba uvek za opštu stopu; KPR u konačnom) | zbirovi po stopi, linija 37 (izlaz), 33–35 (ulaz) | izvršeno za opštu stopu | Red bez osnovice i PDV; KPR ima `PDV_ODBITI` bez PDV po stopi | [BR-FIN-004](BR-FIN-004.md) |
| S-15 | Maloprodaja uz 227 i 225: interni izlaz, otpis i tip 58 idu u `UPLATA_NA_RACUN` | `P_UPIS_U_KEPU` 370–389 | izvršeno | Kolona uplata sadrži promet koji nije uplata; tip 58 bi inače bio zaduženje | [BR-FIN-006](BR-FIN-006.md) |
| S-16 | Poljoprivredna osnovica obuhvata i stavke bez poljoprivrednog PDV | `P_IZRAC_VRED_POLJ_STOPA_DOK` 18, 25 | izvršeno | Osnovica veća na mešovitom računu | [BR-TAX-010](BR-TAX-010.md) |
| S-17 | Uz 246 = 1 poništava se sve osim `OSNOVICA_POLJ_STOPA` | `P_UPIS_U_KPR` 297–314 | izvršeno | Osnovica bez PDV | [BR-TAX-010](BR-TAX-010.md) |
| S-18 | `ELEKTRONSKA DOPUNA` se u KPR obrađuje samo u konačnom dokumentu | `P_UPIS_U_KPR` 389–407 | izvršeno | Početni i konačni KPR se razlikuju za ceo PDV | [BR-TAX-012](BR-TAX-012.md) |
| S-19 | Naknadno `NE_TREBA_KNJIGA` = 1 ne briše i ne menja postojeći red | `P_UPIS_U_KIR` 175; `P_UPIS_U_KPR` 210 | izvršeno za KIR, čitanje za KPR | Dokument ostaje u knjizi | [BR-FIN-003](BR-FIN-003.md) |
| S-20 | Promena kupca iz stranog u domaćeg ne vraća `INO_POSEDUJE_PRAVO` na 0 | `P_UPIS_U_KIR` 520, 987 | izvršeno | Isti promet i kao domaći i kao ino | [BR-FIN-003](BR-FIN-003.md) |
| S-21 | KID: oslobođeni domaći kupac dobija naknadu sa PDV 0 i popunjenu ino kolonu | `P_UPIS_U_KID` 127–137, 188–198 | izvršeno | Neslaganje kolona | [BR-FIN-012](BR-FIN-012.md) |
| S-22 | `PDV_SE_MOZE_ODBITI` = 1 upisuje PDV kao 0, suprotno imenu i opisu polja; važi i u KIR | `P_UPIS_U_KPR` 576, 656; `P_UPIS_U_KIR` 513, 606 | izvršeno | PDV nestaje iz knjige ako je polje pogrešno označeno | [BR-TAX-001](BR-TAX-001.md), [BR-TAX-008](BR-TAX-008.md) |
| S-23 | Dobavljač van PDV, 244 = 1: stope se postavljaju na 0 pre preračuna osnovice | `P_UPIS_U_KPR` 508–509 | izvršeno | Preračun nema efekta. Možda je namerno isključen | [BR-TAX-009](BR-TAX-009.md) |
| S-24 | Povraćaj usluge uz 421 = 1 ostaje u KIR, a u KPR nastaje red sa nulama | `P_UPIS_U_KIR` 1099–1104 | izvršeno | Roba i usluga istog povraćaja u različitim knjigama | [BR-TAX-007](BR-TAX-007.md) |
| S-25 | Povraćaj kupca u KPR: račun je nabavna vrednost, a osnovice prodajna | `P_UPIS_U_KIR` 385–386, 1104 | izvršeno | Račun i osnovica se ne slažu u istom redu | [BR-TAX-007](BR-TAX-007.md) |
| S-26 | Tip 40 sa `STORNIRANJE PDV-A`: KEPU za robu nema pravilo koje imaju trgovačka knjiga i usluge | `P_UPIS_U_TRGOVACKU_KNJIGU` 283–287 | izvršeno | Zaduženje +1.200 umesto −200 u istom primeru | [BR-FIN-010](BR-FIN-010.md) |
| S-27 | KEPU usluge: bez efekta su 234, 240, 251 i `SOPSTVENE_POTREBE`; nabavne cene menjaju samo zaduženje; tip 58 ima drugu stranu u početnom i konačnom | `P_UPIS_U_KEPU_USLUGE` 265–272, 405–412, 735–770 | izvršeno, osim 234 i 240 | Roba i usluga istog računa na različitoj strani | [BR-FIN-009](BR-FIN-009.md) |
| S-28 | KEPU broj nastaje pri otvaranju dokumenta; prazan red troši broj; istovremeni unosi mogu dobiti isti broj | `ZAGLAVLJE_AIU0` 189–232; `KEPU_AI0` | delom izvršeno; istovremenost samo čitanje | Redosled i jedinstvenost brojeva | [BR-FIN-002](BR-FIN-002.md) |
| S-29 | `IZV_KPR` spaja sve troškove dokumenta, pa se red KPR ponavlja za svaki trošak | pogledi `IZV_KPR`, `RM_IZV_KPR` | čitanje | Dvostruko sabiranje ako klijent sabira pogled | [BR-TAX-015](BR-TAX-015.md) |
| S-30 | Nulta stopa u početnom dokumentu: osnovica odbija samo rabate 1–3, u konačnom sve | `P_IZRAC_VRED_NULTA_S_NAPLACEN_D` 26 | čitanje | Razlika početni/konačni uz rabat 4 ili 5 | [BR-FIN-004](BR-FIN-004.md) |
| S-31 | Oporezivanje razlike prijavljuje prekoračenje broja za vrlo velike iznose | `P_UPIS_U_KIR` 323 | izvršeno: prodaja od 1 milijarde bez PDV prolazi, od 10 milijardi ne | Bez praktičnog značaja | [BR-TAX-006](BR-TAX-006.md) |
| S-32 | Konačni KEPU i trgovačka za robu brišu tekst „Rabat=…“ pre upisa; početni ga čuva | `P_UPIS_U_KEPU` 548 | izvršeno | Gubi se objašnjenje reda | [BR-FIN-009](BR-FIN-009.md) |
| S-33 | Početni KIR pri izmeni meša kolone treće i posebne stope | `P_UPIS_U_KIR` 937–975 | čitanje | Trenutno bez efekta, jer je treća stopa uvek 0 | [BR-TAX-001](BR-TAX-001.md) |
| S-34 | Ponovno knjiženje u KEPU i trgovačku prepisuje red uplate iz finansijskog naloga (isto zaglavlje i `RED_USLUGA`). Ako postoji samo red uplate, red dokumenta ne nastaje | `P_UPIS_U_KEPU` 549–579; `P_UPIS_U_TRGOVACKU_KNJIGU` 556–586; `FIN_NALOG_DNEVNIK_BIU0` 97–128; `_AIU0` 58–72 | izvršeno sa stvarnim trigerima | Uplata nestaje, razduženje ili zaduženje se udvostručuje | [BR-FIN-003](BR-FIN-003.md) |
| S-35 | KID roba: brojanje bez `RED_USLUGA`, izmena sa njim. Ako postoji samo red usluga, red robe se ne unosi i ne menja | `P_UPIS_U_KID` 111–114, 153–173, 272–275 | izvršeno | Roba nedostaje u KID | [BR-FIN-012](BR-FIN-012.md) |
| S-36 | Storno avansa za usluge: svaki novi poziv dodaje još jedan storno red, jer upisani red nema naknadu 0 | `P_STORNIRAJ_PDV_U_KIR_USLUGA` 240–290, 412–460 | izvršeno; region 3 samo čitanje | PDV avansa umanjen više puta | [BR-TAX-004](BR-TAX-004.md) |
| S-37 | Storno pozvan za konačni račun (`INP_BRISI_RED` = 3): avans je samo uslov, a iznosi su iz stavki konačnog računa | `P_STORNIRAJ_PDV_U_KIR` 239–248, 290–301 | izvršeno | Storno −400 umesto −200 u primeru, ako je namera storno avansa | [BR-TAX-004](BR-TAX-004.md) |
| S-38 | Brisanje storna (`INP_BRISI_RED` različit od 0 i 3) za robu van regiona 3 briše svaki red dokumenta sa negativnom osnovicom ili PDV, i redovan povraćaj | `P_STORNIRAJ_PDV_U_KIR` 357–364 i parnjaci | izvršeno | Povraćaj nestaje iz KIR | [BR-TAX-004](BR-TAX-004.md) |
| S-39 | Uplata iz naloga koja je već pri unosu označena za KEPU ili trgovačku ne dobija red u knjizi. Red nastaje tek pri izmeni stavke, jer se poredi sa starim vrednostima kojih pri unosu nema | `FIN_NALOG_DNEVNIK_BIU0` 26–33; `_AIU0` 18–23; `RM_` 18–25, 143–149 | izvršeno | Uplata nije u knjizi, ako klijent oznaku postavlja odmah | [BR-FIN-003](BR-FIN-003.md) |
| S-40 | Skidanje oznake za trgovačku knjigu na uplati, konačni nalog: triger proverava staru oznaku za KEPU, pa red ostaje. Početni nalog proverava pravu oznaku. Srodno, KEPU: vrsta dokumenta uplate traži se po `ID` stavke naloga umesto po `ZAGLAVLJE_ID` (`_BIU0` 77–81), pa odluka o `RED_USLUGA` za modul 9 zavisi od drugog dokumenta | `FIN_NALOG_DNEVNIK_AIU0` 76; `RM_` 204 | izvršeno; ključ za KEPU samo čitanje | Uplata ostaje u trgovačkoj knjizi | [BR-FIN-003](BR-FIN-003.md) |
| S-41 | Storno avansa za robu uz 386 ili 543 = 1: naknada je negativna pri unosu, a pozitivna pri izmeni | `P_STORNIRAJ_PDV_U_KIR` 346–347 i 375 | izvršeno | Naknada sa pogrešnim znakom uz negativnu osnovicu | [BR-TAX-004](BR-TAX-004.md) |

## Prvo proveriti na kopiji

1. Vrednosti parametara 246, 357, 384, 420, 421 i 501, zatim 223, 225 i 227.
2. Broj zaglavlja sa više od jednog reda u KPR ili KIR (S-02, S-04, S-36) i avansa bez storno reda (S-13). Redovi uplata u KEPU i trgovačkoj sa razduženjem ili zaduženjem (S-34).
3. Vrste dokumenata sa tipom 55 ili sa `TABELA_VRSTA_ID` = 4 (S-03, S-14).
4. Raspodela `PDV_SE_MOZE_ODBITI` i `PDV_SE_NE_MOZE_ODBITI` na ulaznim i izlaznim dokumentima (S-22).

Ako odgovarajući parametar ili tip nije u upotrebi, sumnja nema posledicu za firmu.
