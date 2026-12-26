# Spisak dokumenata i njihov izgled

Zadaci TASK-0003-023 i TASK-0003-025, 23.12.2026. Vlasnik je tražio da izgled računa i dnevnog izveštaja važi za sve dokumente, a zatim i da se obuhvate fiskalizacija, SEF, zarade, osnovna sredstva i zakonske knjige. Ukupno je 37 vrsta. Primeri su u prototipu, sa izmišljenim podacima. Ovo nije produkcijski kod.

## Zajednički izgled

- **Dokument koji izlazi iz firme** ima puno zaglavlje, naslov, istaknuta polja, učesnike, tabelu, zbir i potpise.
- **Interni dokument** ima mali logo levo, a naslov, broj i datum desno. Ostalo je isto.
- Svaki dokument je sastavljen od istih delova: [Documents.cs](../../prototypes/white-label/NexORIS.Desktop/Documents.cs). Nova vrsta je novi opis podataka u [SampleDocuments.cs](../../prototypes/white-label/NexORIS.Desktop/SampleDocuments.cs), a ne novi raspored. Izuzetak je dnevni pregled, jer svaki ugovor ima svoje stavke.
- Knjige i obračuni sa mnogo kolona idu na položen list.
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
| Fiskalni račun | da | `WEB_STAMPA_FISKALNO`, `EFISK_VRSTA_RACUNA` | `VERIFIED` |
| Elektronska faktura, prikaz | da | `SEF_DOKUMENT`, `RM_ZAGLAVLJE_EFAKTURA` | `VERIFIED` |
| Elektronska otpremnica, prikaz | da | nije nađen | `HYPOTHESIS` |
| Putni nalog | ne | `PUTNI_NALOG`; vlasnik kaže da se mnogo koristi | `REPORTED` |
| Obračun putnog naloga | ne | akontacija u `PUTNI_NALOG` | `HYPOTHESIS` |
| Putni nalog za vozilo | ne | kilometraža i pregled vozila u `PUTNI_NALOG`, `PUTNI_NALOG_DNEVNIK` | `HYPOTHESIS` |
| Obračun zarade (listić) | zaposlenom | `ZARADA_OBRACUN_ZAGLAVLJE` | `VERIFIED` |
| Rekapitulacija zarada | ne | `ZARADA_OBRACUN_ZAGLAVLJE` | `HYPOTHESIS` |
| Stavljanje u upotrebu | ne | `GRUPA_AMORTIZACIJE` je najbliži trag | `HYPOTHESIS` |
| Kartica osnovnog sredstva | ne | `GRUPA_AMORTIZACIJE` je najbliži trag | `HYPOTHESIS` |
| Obračun amortizacije | ne | `GRUPA_AMORTIZACIJE`, `ARTIKAL_GRUPA_AMORTIZACIJE` | `VERIFIED` |
| Rashodovanje sredstva | ne | nije nađen | `HYPOTHESIS` |
| Knjiga izdatih računa (KIR) | ne | `KIR` | `VERIFIED` |
| Knjiga primljenih računa (KPR) | ne | `KPR` | `VERIFIED` |
| Knjiga evidencije prometa (KEP) | ne | `KEPU` | `VERIFIED` |

**Možda se ne vode kroz ove tabele:** brojači su 0 za `DNEVNIK_PONUDA`, `RM_ZAGLAVLJE_UGOVOR`, `ZAGL_VEZA_KON_AVANS`, `RM_ZAGLAVLJE_OTPREMNICA`, `ZAGLAVLJE_SERVIS_PRIJEM`, `IOS_PARAMETAR`, `ZAGLAVLJE_CESIJA`, `PUTNI_NALOG`, `PUTNI_NALOG_DNEVNIK`, `WEB_STAMPA_FISKALNO`, `EFISK_VRSTA_RACUNA`, `SEF_DOKUMENT` i `RM_ZAGLAVLJE_EFAKTURA` ([tables.csv](../../data/catalog/tables.csv)). Brojač 0 znači da preko njega nije upisan nijedan red; isti posao može da ide kroz opšte tabele dokumenata.

**Putni nalozi su primer zašto brojač nije dokaz.** Brojač je 0, a vlasnik je 23.12.2026. potvrdio da se putni nalozi mnogo koriste. Vlasnik je 26.12.2026. odgovorio da se pišu „U Numatrix-u“, pa prototip ima [ekran za njih](../ux/PUTNI-NALOZI.md).

**Cesija:** vlasnik ne poznaje taj dokument, a brojač je 0, pa se verovatno ne koristi. To je ugovor kojim firma svoje potraživanje od dužnika prenosi na nekog drugog. Računovođa treba da potvrdi da li je potreban.

## Šta traže propisi

Pročitano 23.12.2026, automatskim izvodom iz navedenih tekstova. Paragraf je sekundarni izvor. Za fiskalizaciju, SEF i e-otpremnicu detaljna pravila priprema BATCH-0005; dok taj nacrt ne bude pregledan, važi samo ova tabela. Ovo nije pravno mišljenje: pre upotrebe **računovođa i pravnik porede svaki dokument sa zvaničnim tekstom**.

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
| Nalog za knjiženje, blagajna | isti zakon, čl. 9 i 10 | osnov, sadržaj, potpisi onoga ko je sastavio i ko je proverio | konta na primeru |
| Fiskalni račun | [Zakon o fiskalizaciji](https://www.paragraf.rs/propisi/zakon-o-fiskalizaciji-republike-srbije.html), čl. 5; [Pravilnik o vrstama fiskalnih računa](https://www.paragraf.rs/propisi/pravilnik-o-vrstama-fiskalnih-racuna-tipovima-transakcija-nacinima-placanja-pozivanju-na-broj.html), čl. 2, 6, 10, 12 i 13; [uputstvo Poreske uprave](https://purs.gov.rs/upload/media/2025/2/4/414144/Tehnickouputstvo-ESIRiliL-PFR.pdf) | račun za obuku na A4 listu, u izgledu ostalih dokumenata: „OBUKA“ i „OVO NIJE FISKALNI RAČUN“ dvostruko većim slovima, firma i poslovni prostor, kasir, ESIR broj, stavke, plaćanje, porez po oznaci, PFR broj, vreme i brojač, mesto za QR kod od 42 mm | vidi „Izgled fiskalnog računa“ ispod |
| Elektronska faktura | [Zakon o elektronskom fakturisanju](https://www.paragraf.rs/propisi/zakon-o-elektronskom-fakturisanju.html), čl. 7 i 15 | izdavalac, primalac, računi, broj, datumi, stavke, osnovica, stopa, PDV, kategorija, ukupno, uputstvo za plaćanje | napomene o oslobođenju i sistemu naplate, avansi; koje oznake mora imati odštampan primerak |
| Elektronska otpremnica | [Zakon o elektronskim otpremnicama](https://www.paragraf.rs/propisi/zakon-o-elektronskim-otpremnicama.html), čl. 4, 6 i 7 | pošiljalac, primalac, prevoznik, broj i slanje, osnov, kretanje, mesta, roba, vozilo, mesto za QR kod; potpisi na odštampanom primerku | prema javnom sektoru i za akciznu robu obavezna od 1.1.2026, između privatnih firmi od 1.10.2027 (čl. 16); potpis prevoznika je propisan, a potpis izdavaoca je interni; planirani i stvarni početak su na primeru jedno polje |
| Putni nalog i obračun | [Uredba o naknadi troškova](https://www.paragraf.rs/propisi/uredba_o_naknadi_troskova_i_otpremnini_drzavnih_sluzbenika_i_namestenika.html), čl. 5, 6, 10 i 13; [Zakon o porezu na dohodak građana](https://www.paragraf.rs/propisi/zakon-o-porezu-na-dohodak-gradjana.html), čl. 18 | nalog pre polaska: ko, zašto, gde, kada, čime, smeštaj, ishrana, akontacija, ko snosi troškove, umanjenje dnevnice; 8 do 12 sati pola dnevnice, od 12 do 24 cela; obračun sa računima. Iznos 3.471 RSD je samo iz Zakona o porezu, kao neoporeziv | uredba važi za državne službenike, a za firmu je samo uzor; dnevnicu i umanjenje određuje akt firme; računanje za tačno 8, tačno 12 i preko 24 sata nije potvrđeno; [ostala pitanja](../ux/PUTNI-NALOZI.md#pitanja) |
| Putni nalog za vozilo | [Pravilnik o putnim nalozima](https://www.paragraf.rs/propisi_download/pravilnik_o_sadrzini_nacinu_izdavanja_i_vodjenju_putnih_naloga_i_nacinu_vodjenja_evidencije_o_izdatim_putnim_nalozima.pdf), čl. 3 do 5 | vozilo, vozač, mesto i datum izdavanja, relacija, kilometraža, zadržavanja, najviše 30 dana od izdavanja, potpis vozača da je vozilo primio bez vidljivih nedostataka | za putničko vozilo firme za sopstvene potrebe nije obavezan ([Zakon o prevozu putnika](https://www.paragraf.rs/propisi/zakon_o_prevozu_putnika_u_drumskom_saobracaju.html), čl. 5); za kombi i kamion obaveza nije nađena, pa je nalog [izbor firme](../ux/PUTNI-NALOZI.md#na-čemu-se-zasniva) |
| Obračun zarade | [Pravilnik o sadržaju obračuna zarade](https://www.paragraf.rs/propisi/pravilnik-o-sadrzaju-obracuna-zarada-naknade-zarada.html), čl. 2 i 3; [Zakon o doprinosima](https://www.paragraf.rs/propisi_download/zakon-o-doprinosima-za-obavezno-socijalno-osiguranje.pdf), čl. 44; [neoporezivi iznos od 2027](https://www.parlament.gov.rs/upload/archive/files/lat/pdf/zakoni/14_saziv/2551-26%20-%20Lat..pdf), čl. 1 i 6 | račun poslodavca i zaposlenog, sati i zarada po vrsti, doprinosi zaposlenog i poslodavca sa osnovicom i stopom, porez, obustave, isplata; stope za 2026. | od 1.1.2027. neoporezivi iznos je 37.369 RSD umesto 34.221; najniža i najviša osnovica, pravila obračuna u firmi |
| Osnovna sredstva | [Komentar Paragrafa o amortizaciji](https://www.paragraf.rs/edokumenti/poreski/obracun-racunovodstvene-amortizacije-za-2020-godinu.html) | nabavna vrednost, vek, stopa, početak od narednog meseca, sadašnja vrednost | preostala vrednost, koju primer ne oduzima od osnovice; vek, stopa i početak su stvar računovodstvene politike; poreska amortizacija je poseban obračun |
| KIR, KPR | [Pravilnik o evidenciji PDV](https://purs.gov.rs/upload/media/2025/2/4/369411/PravilnikooblikusadriniinainuvoenjaevidencijePDV.pdf), čl. 2 | datum, broj i datum izdavanja računa, partner, naknada, oslobođeno, osnovica i PDV po stopi, PDV koji se može i ne može odbiti | datum nastanka poreske obaveze nije na primeru; propis određuje sadržaj, ne obrazac; uvoz, poljoprivrednici i strani obveznici nisu na primeru; izmene od januara 2027. (`VAT-2027.md` u PR 4) |
| KEP | [Pravilnik o evidenciji prometa](https://www.paragraf.rs/propisi/pravilnik_o_evidenciji_prometa.html), čl. 3, 10 do 12 i 15 do 17 | redni broj, datum, opis, zaduženje, razduženje, donos i prenos | šta važi posle izmena Zakona o trgovini iz 2026. |
| Kompenzacija, cesija | Zakon o obligacionim odnosima, tekst nije proveren | učesnici, potraživanja, iznosi, izjava, potpisi | ceo tekst izjave |
| Ostalo | Poseban propis nije tražen | uobičajen sadržaj | potvrđuju korisnici |

### Izgled fiskalnog računa

Vlasnik je 23.12.2026. tražio da fiskalni račun nema izgled trake za termalni štampač, nego isti izgled kao ostali dokumenti, sa QR kodom i podacima o firmi i kasi.

- **Izgled je slobodan.** Prema uputstvu Poreske uprave (poglavlje 16), dati primeri su tipični, a ne obavezan raspored. Uslov je da je račun jasan i da ima **sve** elemente. A4 je naveden među formatima.
- **Sadržaj nije slobodan.** QR kod i podaci o firmi nisu dovoljni: zakon (čl. 5) traži i stavke, porez, plaćanje, vreme i brojeve računa. Podaci iz PFR-a ne smeju da se menjaju ni izostave.
- **Pravi račun** umesto upozorenja ima početni red „FISKALNI RAČUN“ i završni red „KRAJ FISKALNOG RAČUNA“. Prostor iznad početnog i ispod završnog reda je slobodan za logo i poruke kupcu, a dodat tekst ide drugim i manjim fontom (Pravilnik, čl. 12). Važi li to i za telefon i sajt u zaglavlju, treba da potvrdi pravnik.
- **QR kod** je kvadrat od 40 do 50 mm, bez logotipa. Vodi na adresu za proveru koju daje PFR. Primer ima prazno mesto, da ne liči na pravi račun.
- **Štampan račun** je pravilo; elektronski ide uz saglasnost kupca, a prodavac koji prodaje samo preko interneta izdaje ga elektronski (Pravilnik, čl. 13).
- **Pre stvarne upotrebe** A4 raspored treba da potvrdi i proizvođač odobrenog ESIR-a. U uputstvu (v1.17, 7.4.2, tačke 13 i 16) nije nađena obaveza da se tekst iz PFR-a štampa u obliku u kom je vraćen, ali to je naše čitanje, ne potvrda.
- Za termalni štampač ostaje potreban uzak raspored sa istim podacima. On nije deo ovog primera.
- Kopija, refundacija i konačni račun posle avansa imaju dodatne redove, koji nisu na primeru.

## Slike

![Prodaja](images/numanovic-documents-sales.png)

![Nabavka i zalihe](images/numanovic-documents-stock.png)

![Servis i proizvodnja](images/numanovic-documents-service.png)

![Finansije](images/numanovic-documents-finance.png)

![Fiskalizacija i SEF, službena putovanja](images/numanovic-documents-fiscal-travel.png)

![Zarade, osnovna sredstva i zakonske knjige](images/numanovic-documents-office.png)
