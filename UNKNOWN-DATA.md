# Registar nepoznatih podataka

**P1** blokira kraj Discovery faze, **P2** blokira arhitekturu, **P3** može kasnije. Lozinke, ključeve i certifikate ne slati u projekat.

## P1

| ID | Pitanje | Zašto je važno | Kako dobiti |
|---|---|---|---|
| U-01 | Izolovana kopija baza (backup vraćen na mašinu bez veze sa produkcijom) | Bez nje nema provjere, mjerenja ni testova | Administrator pokreće [paket za izolovanu kopiju](tools/verification/isolated-copy/); posle prijema i dva poređenja iz [uputstva](parity/README.md) |
| U-02 | Sadržaj tabela `PARAMETAR`, `PARAMETAR_OBJEKAT`, `VRSTA_DOKUMENTA`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA_POC_KON` | Kod koristi 94 parametra, 68 vrsta i 57 tipova dokumenata kao gole brojeve ([spisak i zahtev za izvoz](docs/database/hard-coded-ids.md)) | CSV izvoz iz kopije |
| U-03 | Sadržaj `KNJIZENJE_*`, `FIN_NALOG_GRUPA`, `KONTO` | To su pravila automatskog knjiženja. Bez ovih tabela i klijenta ona se ne mogu utvrditi ([BATCH-0006](docs/batches/BATCH-0006-REPORT.md)) | CSV izvoz iz kopije |
| U-04 | Šta tačno znače početna i konačna knjiženja u firmi, i koja dokumenta ne prelaze u konačna | Cijela baza je podijeljena na ta dva skupa | Razgovor sa računovođom, uz primjere; polazna su Q-43 i Q-44 u [pitanjima](docs/business-rules/PITANJA-BATCH-0006.md) |
| U-05 | Verzija ACIS-a, spisak programa i servisa (glavni klijent, kasa, AcisSEF, DataSnap server, API) | Dio logike se izvršava tu | Snimci ekrana "O programu", spisak servisa |
| U-06 | Gdje su SEF baza i baza otpremnica (SEO) | U MAIN bazi su svi SEF brojači 0, a treći SQL fajl je zapravo SUF baza | Spisak svih `.FDB` fajlova u ACIS direktoriju |
| U-07 | Da li svaka godina ima svoju bazu i gdje su ranije godine | Putanja u eksportu sadrži `G_2026` | Isti spisak fajlova |
| U-08 | Odgovoreno 26.12.2026: prema vlasniku, Art Computer je pisano potvrdio podršku za PDV režim od 1.1.2027 (`REPORTED`). Na pitanje o verziji vlasnik je odgovorio „latest“, što čitamo kao najnoviju verziju ACIS-a. Tekst potvrde nije viđen. Prema vlasniku, ta verzija je instalirana (26.12.2026, `REPORTED`). Nije poznato da li šalje zbirnu evidenciju i prethodni porez u SEF | Zakonski rok | Tekst potvrde ili odgovor Art Computera na [šest pitanja](docs/compliance/VAT-2027.md#pitanja-za-art-computer) |
| U-09 | Ugovor i licenca sa Art Computerom | Određuje šta je dozvoljeno analizirati | Kopija ugovora pravniku |

## P2

| ID | Pitanje | Kako dobiti |
|---|---|---|
| U-10 | Tačna verzija i build Firebirda (55 procedura sadrži nazive koje 3.0.11 odbija), arhitektura servera i `firebird.conf` | Administrator |
| U-11 | Raspored servera, operativni sistemi i virtuelizacija; CPU, RAM, diskovi, RAID. Odgovor slati privatno | Administrator |
| U-12 | Lokacije, broj radnih stanica, broj istovremenih korisnika, VPN propusnost i kašnjenje | Administrator, mjerenje |
| U-13 | Rade li poslovnice direktno na centralnoj bazi ili sa lokalnom kopijom; koristi li se sinhronizacija | Administrator, tabela `SINHRONIZACIJA_*` |
| U-14 | Rad poslovnice bez veze. Vlasnik je 26.12.2026. odlučio šta radnja sme i da nove prodaje traju do 24 sata, duže samo uz njegovo produženje; kada on nije dostupan, ne produžava niko ([pitanja](docs/architecture/PITANJA-BATCH-0010.md)). L-PFR mora da proveri vreme preko interneta najmanje jednom u 48 sati ([pravilo](docs/integrations/fiscalization/SECURITY-ELEMENT.md)). Otvoreno: potvrda probom na stvarnoj opremi | Administrator |
| U-15 | Backup: učestalost, lokacija, zadnji uspješno isproban restore | Administrator |
| U-16 | Prihvatljiv gubitak i prekid rada. Vlasnik je 26.12.2026. prihvatio najviše 5 minuta posla i nastavak unosa u roku od 1 sata u radno vreme, uz izuzetak kada je pukla veza između lokacija ([pitanja](docs/architecture/PITANJA-BATCH-0010.md)). Otvoreno: potvrda probom na stvarnoj opremi | Administrator |
| U-17 | Windows verzije na radnim stanicama | Administrator |
| U-18 | Odobreni ESIR i L-PFR u upotrebi, proizvođač i verzija, broj kasa i smart kartica, datum isteka svake kartice, rezervni uređaji po radnji | Vlasnik, registar Poreske uprave |
| U-19 | Jesu li tri SQL eksporta potpuna: nema sekcija za prava, uloge i izuzetke | RDB$ provjera |
| U-20 | Najsporije radnje po mišljenju korisnika, sa primjerima | Razgovor sa 3 do 5 korisnika |

## P3

| ID | Pitanje |
|---|---|
| U-21 | Izvještaji koji se stvarno koriste i njihovi predlošci |
| U-22 | Prima li firma robu ili radi promet van Srbije (baza ima polja za Crnu Goru i carinu) |
| U-23 | Kako se vodi proizvodnja: normativi, radni nalozi, nedovršena proizvodnja |
| U-24 | Vaga, POS štampači, PDA i ostali uređaji |
| U-25 | Tok narudžbi sa numanovic.com danas. Na pregledanim javnim stranama nema korpe, kupac zove ili šalje upit (26.12.2026); šta se dalje dešava nije poznato. [Pitanja](docs/integrations/web-shop/PITANJA.md) |
| U-26 | Rokovi čuvanja dokumentacije po vrsti; potvrđuje računovođa |

## Proizvod i izdanje Numatrix

Ne blokira Discovery. Dodato u BATCH-0003.

| ID | Pitanje | Dok ne stigne odgovor |
|---|---|---|
| U-27 | Ranije definisani zahtevi za kontrolnu tablu uprave: pominju se, ali nisu u projektu | Važi spisak iz zahteva od 23.12.2026. |
| U-28 | Licenca za Gotham Rounded, uključujući ugradnju u program i PDF | Nunito, otvoren zaobljen font |
| U-29 | Vektorska verzija zvaničnog logotipa NUMANOVIĆ (SVG, PDF ili CDR). Slike su stigle 23.12.2026. | PNG 1325 × 250 px, oštar u štampi do oko 11 cm širine |
| U-30 | Podaci firme: pun naziv, PIB, matični broj, adresa, status u PDV-u, lokacije. Ne slati u repozitorijum | Profil je `draft` |
| U-31 | Zvanična NexORIS ikona za tamnu podlogu | Ikona se slabo vidi na tamnoj Windows traci |
| U-32 | Poslovni model: naplata, podrška, ponašanje po isteku licence | Licenciranje se ne razvija |
| U-33 | Moduli potrebni firmi NUMANOVIĆ i njihov redosled | Prototip prikazuje sve |
| U-34 | Šta novi Zakon o zaštiti potrošača, koji se prema Paragrafu primenjuje od 2.8.2026, traži od programa i od teksta ugovora | Primer reklamacionog lista, bez dizajna modula |
| U-35 | Koje od [37 vrsta dokumenata](docs/branding/DOCUMENT-CATALOG.md) firma stvarno koristi i šta na njima nedostaje. Putni nalozi se koriste (vlasnik, 23.12.2026) | Spisak je izveden iz ACIS šeme |
| U-36 | Prodaja u radnji: da li je avans obavezan već pri prijemu narudžbine, vodi li se roba koju kupac odmah nosi kao narudžbina, stvarne šifre objekata i šta nedostaje na ekranima. Prodaja u minus, isporuka pre pune uplate, popusti i nabavna cena rešeni su odgovorima vlasnika od 26.12.2026. [Pitanja](docs/ux/SVAKODNEVNI-RAD.md#pitanja-za-vlasnika-i-zaposlene) | Avans nije obavezan pri prijemu, ali bez 30% roba ne kreće |
| U-40 | Koje dnevne izveštaje ACIS danas šalje i koje od njih neko stvarno čita. Ko ih u novom sistemu dobija i kada više nije otvoreno: vlasnik to unosi sam u podešavanjima (odgovor od 26.12.2026). Deo odgovora je možda u tabeli `POSLAT_MAIL` na kopiji baze | Prototip ima ugovore, pazar i zbirni pregled; robni izveštaj je samo opisan |
| U-41 | Kada je dan u prodavnici zaključen, i da li ispravka posle slanja traži novi izveštaj | Čeka se do 60 minuta, zatim ide privremeni izveštaj |
| U-42 | Računovođa i vlasnik: storno, povraćaj unet sa plusom, više prodavaca na ugovoru, usluga prevoza među artiklima, zaokruživanje, dozvoljeno odstupanje PDV-a, bonovi i avansi u pazaru ([opis](docs/integrations/daily-reports/REPORTS.md)) | Pravila su predlog i označena su kao takva |
| U-43 | Pošta: ko je pruža, da li ACIS šalje kroz Microsoft 365, i koliko se čuvaju PDF i dnevnik slanja | Samo lokalno test sanduče |

## Iz paketa 0005, 0006 i 0010

Dodato pri objedinjavanju otvorenih paketa. Puna pitanja su u navedenim dokumentima.

| ID | Pitanje | Dok ne stigne odgovor |
|---|---|---|
| U-44 | Fiskalizacija, SEF i eOtpremnica: odobrenje za ERP, pristup protokolu, povraćaj posle avansa, istek kartica, rezervni uređaji i gde je baza otpremnica (SEO). [Pitanja](docs/integrations/PITANJA-ZA-POTVRDU.md) | Specifikacije su `PROPOSED` |
| U-45 | Zatvaranje uplata (Q-54), raspodela zavisnog troška (Q-100), razduženje materijala (Q-104) i upotreba modula zarada danas (Q-78; za budući rad vlasnik je odlučio 26.12.2026, vidi [zarade](docs/business-rules/payroll/README.md#praviti-ili-kupiti)). [Pitanja](docs/business-rules/PITANJA-BATCH-0006.md) | Kartice pravila su `HYPOTHESIS` |
| U-46 | Windows domen, TPM i šifrovan disk na računarima, UPS, stvarne uloge, koji objekat je druga lokacija. [Pitanja](docs/architecture/PITANJA-BATCH-0010.md) | ADR-0017 do ADR-0020 su odobreni, ove pojedinosti nisu |
| U-70 | Zatvoreno 26.12.2026: firma **ne kupuje od poljoprivrednika** (odgovor vlasnika). Ranije pitanje za računovođu: otkupljuje li firma od poljoprivrednika, kada priznaje odbitak PDV nadoknade i šta znači `U_PDVU` = 1 kod poljoprivrednika ([Q-23](docs/business-rules/statutory-books/PITANJA-ZA-RACUNOVODJU.md)) | Pitanje više ne pogađa firmu; kartica BR-TAX-010 ostaje kao opis ACIS-a |
| U-71 | Ministarstvo finansija: ulaze li u preliminarnu prijavu zbirna evidencija i prethodni porez uneti posle 12. zbog prekida rada SEF-a ([V](docs/integrations/sef/VAT-RECORDS.md#open-questions)) | Interni cilj je unos do 10. |
| U-72 | Pravnik: važi li jednogodišnja zabrana rada zbog QR koda koji nije iz sistema eFiskalizacije, vodi na drugi račun ili je na naknadno menjanom dokumentu, za jednu radnju ili za celu firmu ([opis](docs/compliance/REGULATORY-BASELINE.md)) | Računa se sa težim ishodom |
| U-75 | Putni nalozi: za ljude, vozila ili oba, ko odobrava, dnevnica po aktu firme, brojanje za tačno 8, tačno 12 i preko 24 sata, inostranstvo, i da li firma želi nalog za vozilo. [Pitanja](docs/ux/PUTNI-NALOZI.md#pitanja) | Ekran za putne naloge je `PROPOSED` |

## Iz paketa 0013

[Puna pitanja](docs/integrations/web-shop/PITANJA.md)

| ID | Pitanje | Dok ne stigne odgovor |
|---|---|---|
| U-60 | Verzija WooCommerce-a, dodaci i probna kopija sajta; ko danas menja cene i kako. Rešeno 26.12.2026: posle povezivanja cene se menjaju samo u ERP-u | Samo lokalna proba |
| U-61 | Rešeno 26.12.2026: vlasnik je izabrao katalog sa upitom, bez kupovine na sajtu | ERP šalje samo cene i dostupnost |
| U-62 | Koji magacin, koje radnje i koja cena važe za sajt; izložbeni komadi | Prikaz „dostupno / proverite", bez broja komada |
| U-63 | Rešeno 26.12.2026: vlasnik kaže da je šifra na sajtu ista kao u ACIS-u | Povezivanje po šifri; pre prvog upisa ipak poređenje |
| U-64 | Pravnik: precrtana cena po članu 37 Zakona o trgovini, čuvanje podataka kupca sa sajta | ERP pamti istoriju ponuđenih cena |

## Iz paketa 0017

| ID | Pitanje | Dok ne stigne odgovor |
|---|---|---|
| U-80 | Popusti: računa li se prag količinskog popusta sa uslugama i koliko dugo važi odobren popust. Vlasnik je 26.12.2026. odgovorio da količinski popust važi samo u Beogradu i da se popusti ne sabiraju. [Pitanja 11 i 12](docs/ux/SVAKODNEVNI-RAD.md#pitanja-za-vlasnika-i-zaposlene) | Bez usluga, odobrenje nema rok |

## Iz paketa 0012

Puna pitanja sa predlozima: [PITANJA-BATCH-0012.md](docs/database/new-model/PITANJA-BATCH-0012.md).

| ID | Pitanje | Dok ne stigne odgovor |
|---|---|---|
| U-47 | Značenje šifara: vrste dokumenata, objekata i artikala, tarife, načini plaćanja, valuta 1 i valuta deviznih cenovnika | Prenos zadržava svaki red čija šifra nema značenje |
| U-48 | Koji je dan početka i šta čini početno stanje. Vlasnik je 26.12.2026. odlučio da se istorija ne prenosi; koji skup knjiženja važi dopuna je U-04 i U-07 | Dan je podešavanje programa ([OPENING-STATE](docs/database/new-model/OPENING-STATE.md)) |
| U-49 | Koje od 795 kolona bez odredišta u jezgru novog modela firma stvarno koristi ([spisak](prototypes/data-model/mapping/acis-to-nexoris.csv)) | Svaka proba ispisuje kolone u kojima ima podataka |
| U-50 | Prodaja na komad, broj komada u jedinici, rezervacije preko objekta, jedinica dimenzija | Preneto po pravilima ACIS-a |
| U-51 | Ko prihvata razlike između ACIS-a i nove baze i da li postoji dozvoljeno odstupanje | Bez odstupanja za količine, cene i iznose |
| U-52 | Koje vrste akcija se koriste (vlasnik je potvrdio da se akcije koriste) i postoje li cenovnici po načinu plaćanja ili adresi | Prenose se akcije za kupca, grupu i sve; ostale vrste se zadržavaju |
| U-53 | Konta potraživanja, obaveza i avansa, i da li se u ACIS-u uplate vežu za račune | Proba koristi 204, 435, 430 i 150 |
| U-54 | Kako se označava završena porudžbina i jesu li kupci u prodavnicama partneri ili kontakti | Uzima se polje „obrađen"; kontakt se ne prenosi |
| U-55 | Kako se u novom sistemu izdaje konačan račun za avans naplaćen u ACIS-u (PDV avansa i broj avansnog fiskalnog računa) | Ne prenosi se; predlog je završiti takve porudžbine u ACIS-u |
| U-56 | Kako ACIS program povezuje isporuku, rezervaciju i povraćaj sa porudžbinom | Računaju se prodaje i prijemi napravljeni iz porudžbine; ostalo se ispisuje |
