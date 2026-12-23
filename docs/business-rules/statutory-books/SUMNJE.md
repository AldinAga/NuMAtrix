# Sumnja na greške u starom sistemu

Nijedna nije ispravljena. Status svih: HYPOTHESIS.

- „Izvršeno“ znači da je ponašanje dobijeno izvršavanjem procedure na izolovanoj Firebird 3 bazi sa izmišljenim podacima.
- „Čitanje“ znači da kod nije izvršen.
- Reč „sumnja“ je namerna: ponašanje je utvrđeno, ali namera nije. Da li pogađa firmu zavisi od parametara, vrsta dokumenata i podataka koje nemamo.

Red S-01 do S-09 direktno menja iznose na kojima se zasniva PDV.

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-01 | Povraćaj kupca uz 421 = 1 ili `NOVI PROMET`: u `PDV_ODBITI` se PDV opšte stope računa dva puta | `P_UPIS_U_KIR` 1104 | izvršeno | Odbitni PDV veći za iznos PDV opšte stope | [BR-TAX-007](BR-TAX-007.md) |
| S-02 | Ponovno knjiženje robnog dokumenta prepisuje i redove zavisnih troškova u KPR | `P_UPIS_REDA_U_KPR` 57, 64–107 | izvršeno | PDV dokumenta više puta u odbitku; PDV troška izgubljen | [BR-TAX-015](BR-TAX-015.md) |
| S-03 | Tip 55 u KPR: račun u minusu, osnovica i PDV u plusu; `PDV_ODBITI` u konačnom plus, u početnom minus | `P_UPIS_U_KPR` 239–247 i 343–361 | izvršeno | Odbitak sa pogrešnim znakom, ako je namera umanjenje | [BR-TAX-013](BR-TAX-013.md) |
| S-04 | Ponovno knjiženje KIR prepisuje sve redove robe istog dokumenta, i storno redove avansa | `P_UPIS_U_KIR` 217, 420–520 | izvršeno sa ručno dodatim redom | Storno nestaje, PDV se udvostručuje | [BR-FIN-003](BR-FIN-003.md) |
| S-05 | Povraćaj dobavljaču uz 420 = 1 ide u KIR bez promene znaka, sa naknadom 0 | `P_UPIS_U_KPR` 253–288, 1238–1246 | izvršeno | Umanjuje obračunati PDV umesto odbitnog: suprotan smer | [BR-TAX-014](BR-TAX-014.md) |
| S-06 | Oporezivanje razlike: PDV posebne stope ostaje u redu iako mu je osnovica 0 | `P_UPIS_U_KIR` 326–335 | izvršeno | PDV na punu cenu uz PDV na razliku | [BR-TAX-006](BR-TAX-006.md) |
| S-07 | Strani dobavljač, PDV se plaća i ne može se odbiti: isti PDV u kolonama za odbitak i u `*_NE_ODBITI` | `P_UPIS_U_KPR` 459–479 i 539–551 | izvršeno | PDV koji ne sme da se odbije ulazi u odbitak | [BR-TAX-011](BR-TAX-011.md) |
| S-08 | Strani dobavljač: prvi upis daje carinsku osnovicu, ponovno knjiženje fakturnu vrednost | `P_UPIS_U_KPR` 635 i 716 | izvršeno | Vrednost računa zavisi od broja knjiženja | [BR-TAX-011](BR-TAX-011.md) |
| S-09 | Usluge stranom ili oslobođenom kupcu: ponovno knjiženje menja naknadu iz „bez PDV“ u „sa PDV“ | `P_UPIS_U_KIR_USLUGA` 362–383 i 484–505; `P_UPIS_U_KID_USLUGA` 109 i 165 | izvršeno | Naknada veća za PDV koji nije naplaćen | [BR-TAX-003](BR-TAX-003.md), [BR-FIN-013](BR-FIN-013.md) |
| S-10 | KEPU i trgovačka, usluge: 223 = 1 ne umanjuje razduženje za rabat | `P_UPIS_U_KEPU_USLUGE` i `P_UPIS_U_TR_KNJIGU_USLUGE` 425–460 | izvršeno | Razduženje veće od naplaćenog | [BR-FIN-009](BR-FIN-009.md) |
| S-11 | KEPU i trgovačka, povraćaj uz 384 = 1: roba i usluge imaju suprotan znak | `P_UPIS_U_KEPU` 296–305; `_USLUGE` 296–315 | izvršeno | Stanje knjige pogrešno za dvostruki iznos usluge | [BR-FIN-009](BR-FIN-009.md) |
| S-12 | Objekat sa drugim redom: tipovi 6, 11, 28, 37, 48, 57 i 58 daju red sa nulama | `P_UPIS_U_KEPU` 342–352 | izvršeno za 6, 11, 37, 57, 58 | Interni izlaz i otpis ne razdužuju objekat | [BR-FIN-007](BR-FIN-007.md) |
| S-13 | Storno avansa broji i originalni red, a zatim menja samo redove sa naknadom 0 | `P_STORNIRAJ_PDV_U_KIR` 335–357 | čitanje | Storno red može da izostane | [BR-TAX-004](BR-TAX-004.md) |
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

## Prvo proveriti na kopiji

1. Vrednosti parametara 246, 357, 384, 420, 421 i 501, zatim 223, 225 i 227.
2. Broj zaglavlja sa više od jednog reda u KPR ili KIR (S-02, S-04).
3. Vrste dokumenata sa tipom 55 ili sa `TABELA_VRSTA_ID` = 4 (S-03, S-14).
4. Raspodela `PDV_SE_MOZE_ODBITI` i `PDV_SE_NE_MOZE_ODBITI` na ulaznim i izlaznim dokumentima (S-22).

Ako odgovarajući parametar ili tip nije u upotrebi, sumnja nema posledicu za firmu.
