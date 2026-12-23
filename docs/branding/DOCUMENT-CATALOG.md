# Spisak dokumenata i njihov izgled

Zadatak TASK-0003-023, 23.12.2026. Vlasnik je tražio da izgled računa i dnevnog izveštaja važi za sve dokumente. Primeri su u prototipu, sa izmišljenim podacima. Ovo nije produkcijski kod.

## Zajednički izgled

- **Dokument koji izlazi iz firme** ima puno zaglavlje, naslov, istaknuta polja, učesnike, tabelu, zbir i potpise.
- **Interni dokument** ima mali logo levo, a naslov, broj i datum desno. Ostalo je isto.
- Svaki dokument je sastavljen od istih delova: [Documents.cs](../../prototypes/white-label/NexORIS.Desktop/Documents.cs). Nova vrsta je novi opis podataka u [SampleDocuments.cs](../../prototypes/white-label/NexORIS.Desktop/SampleDocuments.cs), a ne novi raspored. Izuzetak je dnevni pregled, jer svaki ugovor ima svoje stavke.
- Logo, boje, podnožje i vrsta zaglavlja dolaze iz profila firme.

## Vrste

ACIS čuva vrste dokumenata samo kao brojeve; nazivi su u tabeli `VRSTA_DOKUMENTA`, koju nemamo ([U-02](../../UNKNOWN-DATA.md)). Zato je spisak **izveden**:

- `VERIFIED`: u šemi postoji tabela, okidač ili pogled za taj posao. To ne dokazuje da ga firma koristi.
- `HYPOTHESIS`: ACIS radi taj posao, a poseban dokument je pretpostavka. Potvrđuju ga izvoz tabele i korisnici.

| Dokument | Izlazi iz firme | Trag u ACIS-u | Oznaka |
|---|---|---|---|
| Ponuda | da | `DNEVNIK_PONUDA` | `VERIFIED` |
| Ugovor o prodaji | da | dnevni izveštaj koji je vlasnik poslao nabraja ugovore; `RM_ZAGLAVLJE_UGOVOR` | `REPORTED` |
| Račun | da | `DNEVNIK_BIU0_RACUN` | `VERIFIED` |
| Avansni račun | da | `ZAGL_VEZA_KON_AVANS` | `VERIFIED` |
| Otpremnica | da | `RM_ZAGLAVLJE_OTPREMNICA` | `VERIFIED` |
| Knjižno odobrenje | da | povraćaj kupca u knjigama PDV-a | `HYPOTHESIS` |
| Dnevni pregled ugovora | ne | izveštaj koji je vlasnik poslao | `REPORTED` |
| Porudžbenica dobavljaču | da | `P_AZURIRAJ_NARUCENE_KOLICINE` | `HYPOTHESIS` |
| Povratnica dobavljaču | da | povraćaj dobavljaču u knjigama PDV-a | `HYPOTHESIS` |
| Prijem i kalkulacija | ne | `DNEVNIK_BIU0_KALKULACIJA` | `VERIFIED` |
| Interni prenos | ne | cene i uslovi za interne objekte | `HYPOTHESIS` |
| Nivelacija | ne | `DNEVNIK_BIU0_NIVELACIJA` | `VERIFIED` |
| Popisna lista | ne | `DNEVNIK_BIU0_POPIS` | `VERIFIED` |
| Reklamacija | da | `ZAGLAVLJE_SERVIS_PRIJEM` je najbliži trag | `HYPOTHESIS` |
| Servisni nalog | ne | `RM_ZAGLAVLJE_SERVIS_R_NALOG` | `VERIFIED` |
| Radni nalog | ne | `VW_RADNI_NALOZI_ZA_NORMATIVE` | `VERIFIED` |
| Predajnica proizvoda | ne | cena gotovog proizvoda po normativu | `HYPOTHESIS` |
| Izvod otvorenih stavki (IOS) | da | `IOS_PARAMETAR` | `VERIFIED` |
| Kompenzacija | da | `KOMPENZACIJA` | `VERIFIED` |
| Ugovor o cesiji | da | `ZAGLAVLJE_CESIJA` | `VERIFIED` |
| Nalog za knjiženje | ne | `FIN_NALOG` | `VERIFIED` |
| Blagajnička isplata | ne | `BLAGAJNA_VRSTA` | `HYPOTHESIS` |
| Putni nalog | ne | `PUTNI_NALOG` | `VERIFIED` |

**Verovatno se ne koriste u ovoj bazi:** brojači su 0 za `DNEVNIK_PONUDA`, `RM_ZAGLAVLJE_UGOVOR`, `ZAGL_VEZA_KON_AVANS`, `RM_ZAGLAVLJE_OTPREMNICA`, `ZAGLAVLJE_SERVIS_PRIJEM`, `IOS_PARAMETAR`, `ZAGLAVLJE_CESIJA` i `PUTNI_NALOG` ([tables.csv](../../data/catalog/tables.csv)). Brojač 0 znači da preko njega nije upisan nijedan red; isti posao može da ide kroz opšte tabele dokumenata.

**Nije obuhvaćeno:** fiskalni račun, čiji izgled određuju propisi o fiskalizaciji; elektronska faktura i elektronska otpremnica, koje nastaju u državnim sistemima; obračun zarada; dokumenti osnovnih sredstava; zakonske knjige (KIR, KPR, KEP).

## Šta traže propisi

Pročitano 23.12.2026, automatskim izvodom iz navedenih tekstova. Paragraf je sekundarni izvor. Ovo nije pravno mišljenje: pre upotrebe **računovođa i pravnik porede svaki dokument sa zvaničnim tekstom**.

| Dokument | Izvor | Šta je na primeru | Šta još treba proveriti |
|---|---|---|---|
| Račun, avansni račun | [Zakon o PDV](https://www.paragraf.rs/propisi_download/zakon-o-porezu-na-dodatu-vrednost.pdf), čl. 42 | izdavalac i primalac sa PIB-om, mesto, datum, broj, vrsta i količina, datum prometa, osnovica, stopa, PDV | napomene o oslobođenju i o sistemu naplate; odbitak avansa na konačnom računu, koji primer ne prikazuje; izmene od 2027. ([VAT u BATCH-0002](https://github.com/AldinAga/NuMAtrix/pull/4)) |
| Knjižno odobrenje | [Pravilnik o PDV](https://www.paragraf.rs/propisi/pravilnik-o-porezu-na-dodatu-vrednost-pdv.html), čl. 53; čl. 53, 55 i 182 izmenjeni od 1.9.2026. prema [Biznis.rs](https://biznis.rs/vesti/srbija/od-1-septembra-nova-pravila-za-promenu-pdv-osnovice/) | izdavalac, primalac, mesto, datum, broj, veza sa računom, datum izmene, smanjenje osnovice i PDV-a | tačan sadržaj iz čl. 182, koji nije pročitan; naziv dokumenta; uslov da je kupac ispravio svoj odbitak pre smanjenja PDV-a |
| Otpremnica | [Zakon o trgovini](https://www.paragraf.rs/propisi/zakon_o_trgovini.html), čl. 29 st. 2; [Zakon o elektronskim otpremnicama](https://www.paragraf.rs/propisi/zakon-o-elektronskim-otpremnicama.html), čl. 6 i 16 | broj, datum, primalac i prevoznik, mesta otpreme i prijema, vreme, vozilo, roba, količina, mesto za ime i potpis | elektronska je obavezna prema javnom sektoru i za akciznu robu od 1.1.2026, a između privatnih firmi od 1.10.2027; važi li isto za interni prenos |
| Prijem i kalkulacija | [Pravilnik o evidenciji prometa](https://www.paragraf.rs/propisi/pravilnik_o_evidenciji_prometa.html), čl. 15 | firma, objekat, redni broj, roba, količina, nabavna cena, marža, PDV, prodajna cena; vrednost po računu i prodajna vrednost bez PDV-a kao zbir | da li su zbirovi dovoljni ili se traže po stavci; šta važi posle izmena Zakona o trgovini iz 2026. |
| Nivelacija | isti pravilnik, čl. 15 | stara i nova cena, razlika po komadu i ukupno | propis dopušta popis ili knjige kao osnov, a sadržaj dokumenta ne nabraja |
| Popisna lista | [Zakon o računovodstvu](https://www.paragraf.rs/propisi/zakon-o-racunovodstvu-2020.html), čl. 20 i 21 | knjižno i popisano stanje, razlika, primedbe, potpisi komisije | pravilnik o popisu (Sl. glasnik RS 89/2020) nije pročitan. Prema [komentaru Paragrafa](https://www.paragraf.rs/edokumenti/poreski/zakonski-okvir-vrsenja-popisa-imovine-i-obaveza-kod-pravnih-lica-i-preduzetnika-za-2026-godinu.html) knjižno stanje se upisuje tek posle brojanja i potpisa, pa komisija treba da dobije listu bez njega |
| Reklamacija | [Zakon o zaštiti potrošača](https://www.paragraf.rs/propisi/zakon-o-zastiti-potrosaca-2026.html), čl. 63 | podnosilac, datum prijema, roba, opis, zahtev, odluka, izjašnjenje potrošača, rok, rešenje, potvrda o prijemu i njen datum; rokovi 8 i 30 dana | rok od 30 dana važi za nameštaj i tehničku robu, a 15 dana za ostalo; miruje dok se potrošač izjašnjava |
| Ugovor o prodaji | isti zakon, čl. 12, 27, 31 i 48 | mesto za tekst uslova | ceo tekst uslova i obaveštenja potrošaču |
| IOS | Zakon o računovodstvu, čl. 22 | spisak neplaćenih obaveza, saldo, potvrda i osporavanje | rokovi slanja i odgovora |
| Nalog za knjiženje, blagajna, putni nalog | isti zakon, čl. 9 i 10 | osnov, sadržaj, potpisi onoga ko je sastavio i ko je proverio | konta na primeru; dnevnice i putni troškovi |
| Kompenzacija, cesija | Zakon o obligacionim odnosima, tekst nije proveren | učesnici, potraživanja, iznosi, izjava, potpisi | ceo tekst izjave |
| Ostalo | Poseban propis nije tražen | uobičajen sadržaj | potvrđuju korisnici |

## Slike

![Prodaja](images/numanovic-documents-sales.png)

![Nabavka i zalihe](images/numanovic-documents-stock.png)

![Servis i proizvodnja](images/numanovic-documents-service.png)

![Finansije](images/numanovic-documents-finance.png)
