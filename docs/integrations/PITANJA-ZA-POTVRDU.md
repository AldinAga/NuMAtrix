# Pitanja za potvrdu: fiskalizacija, SEF i eOtpremnica

BATCH-0005, 24.12.2026. Ovde su pitanja za ljude. Čisto tehnička pitanja, koja rešava proba u demo okruženju ili upit nad kopijom baze, ostaju u samim dokumentima. Dokumenti na koje se pitanja oslanjaju su na engleskom; oznaka u zagradi vodi do tačnog pitanja u njima. Lozinke, PIN, PAC i API ključeve ne upisivati u odgovore.

Oznake: **R** = [RULES](fiscalization/RULES.md), **P** = [PFR-PROTOCOL](fiscalization/PFR-PROTOCOL.md), **K** = [SECURITY-ELEMENT](fiscalization/SECURITY-ELEMENT.md), **S** = [SEF API](sef/API.md), **V** = [VAT-RECORDS](sef/VAT-RECORDS.md), **U** = [UBL-MAPPING](sef/UBL-MAPPING.md), **E** = [eOtpremnica](eotpremnica/SPEC.md), **B** = [ACIS šema](../database/regulatory-schema.md).

## Prvo ovo

| # | Šta | Ko | Zašto je hitno |
|---|---|---|---|
| 1 | Otvoriti ePorezi > ESF > Administracija > Zahtev za obnovu, i zapisati kada ističe svaka kartica i sertifikat (K1) | Vlasnik ili ovlašćeno lice | Prema obaveštenju o obnovi važe 3 godine. Ako je tako, kartice izdate do 23.3.2024. ističu do 23.3.2027. Posle isteka kasa ne može da izda račun. **Dugme „Odbij“ ne pritiskati:** taj element se posle ne može obnoviti |
| 2 | Da li firma snabdeva javni sektor, ili prima ili prevozi akciznu robu (lož ulje, kafa, alkohol na veliko)? Da li su otpremnice slate i primane od 1.1.2026? Ako obaveza postoji: prijava, uloge i hologrami u sistemu eOtpremnica (E: Q1, Q2) | Vlasnik, računovođa | Za te slučajeve obaveza važi od 1.1.2026. Za ostale privatne firme i za sopstvene prenose između magacina i radnji važi od 1.10.2027. |
| 3 | Pitati Poresku upravu: radi li stara kartica posle obnove, i sme li se podneti nov zahtev dok obnova čeka odgovor (K5, K6) | Vlasnik ili računovođa | Od toga zavisi kako se kartica menja bez prekida rada |
| 4 | Pravila zbirne i pojedinačne evidencije PDV-a od januara 2027, pitanja u odeljku „Računovođa“ | Računovođa | Preliminarna prijava se pravi iz SEF-a i ne može se ručno menjati |
| 5 | Koji ESIR i L-PFR se koriste, i da li svaka radnja ima svoj ispravan L-PFR i rezervni uređaj (R10, K2) | Vlasnik, administrator | Radnja bez sopstvenog L-PFR-a rizikuje kaznu od 300.000 do 2.000.000 dinara |

## Vlasnik

| Pitanje | Izvor |
|---|---|
| Izdaje li firma sopstvene korporativne kartice kupcima, i prodaje li javnom sektoru u radnjama? Bankovna poslovna kartica nije korporativna kartica | R9 |
| Ko zna PIN-ove i gde se čuvaju? Vrednosti ne slati | K3 |
| Ko se za firmu prijavljuje na ePorezi, i važi li njegov sertifikat? | K4 |
| Ko pribavlja aktuelni protokol za vezu sa PFR-om? Uklonjen je iz javne pomoći, pa ide preko proizvođača ESIR-a ili portala za dobavljače | P1 |
| Kako zatvoriti prodaju čiji račun nije potpisan, a kupac je otišao? | P16 |
| Šalje li ACIS evidencije u SEF ili se kucaju ručno? Ko čuva API ključ i postoji li informacioni posrednik? | S, V |
| Otvaranje naloga za demo SEF, demo eOtpremnicu i probni fiskalni sistem. Ništa od toga nije zatraženo | S, E |

## Računovođa

| Pitanje | Izvor |
|---|---|
| Koristi li firma sistem naplate za PDV? | V |
| PDV kategorija i oznaka datuma prometa za svaku vrstu prodaje: od njih zavisi polje prijave za 2027. | U |
| Plaćanje karticom na sajtu: da li je to avans za koji se račun izdaje odmah? | R5 |
| Firma plati avans u radnji, a roba kasnije ide iz magacina: koja dokumenta prate robu? Isto za robu premeštenu zbog porudžbine potrošača i za povrat neisporučene robe. (i Ministarstvo) | E: Q3 |
| Kako se stari avansi, iz ACIS-a i sa fiskalnih računa, povezuju sa konačnom e-fakturom? | U |
| Kada štampa računa ne uspe: sme li ponovo original, ili samo kopija? (i Poreska uprava) | P6 |
| Zašto neke prodaje imaju više računa, i kako se knjiži instant plaćanje? | B: Q2, Q10 |
| Stornirana pojedinačna evidencija prometa: unosi li se suprotan iznos u storno deo zbirne evidencije? | V |
| Stornirana evidencija povećanja ili smanjenja: original i storno u zbirnu, ili nijedno? | V |
| Konačna prodaja u radnji posle avansa: koja osnovica ide uz razliku PDV-a? | V |
| Kasna e-faktura za korporativnu karticu, posle zbirne evidencije | V |
| Povraćaj ili kopija konačnog računa koji je delom plaćen avansom: koja plaćanja se upisuju? Do odgovora sistem takav račun ne sme sam da pošalje (i Poreska uprava) | R16, P13 |
| Avansi primljeni pre naše evidencije: kako se unose i ko ih potvrđuje? | P17 |
| Avans i konačni račun kada se poreska stopa promeni između njih | R14, P8, P14 |
| Način plaćanja kada firma preuzme robu, a fakturu plati kasnije | R2 |
| Web porudžbina firme: da li je to maloprodaja? Avans po korporativnoj kartici? | R1, R13 |
| Koliko se čuvaju računi, dnevnici, potpisane kopije povraćaja i dokaz da je kupac obavešten o stornu? | R6 |
| Knjiženje storna, odbijene fakture i automatski odbijene otpremnice | S, E: Q10 |
| Kako se danas zatvaraju avansi u ACIS-u i kako se povezuje račun sa e-fakturom? | B: Q9, Q11 |

## Pravnik

| Pitanje | Izvor |
|---|---|
| Zabrana rada od godinu dana (izmena 80/2026, neispravan QR kod): jedna radnja ili cela firma? Tekst uporediti sa Službenim glasnikom | R8 |
| Sme li radnja da radi preko V-PFR-a dok joj je jedini L-PFR ili kartica u kvaru? | R12, K9 |
| Mora li uz web prodaju da ide odštampan račun? | R5 |
| Sme li roba da izađe dok se ne zna da li je račun potpisan? | P7 |
| Osnov i rok za čuvanje broja ličnog dokumenta kupca kod povraćaja | R6 |
| Rok od 3 dana ako se krađa ili gubitak kartice otkrije kasnije; oduzimanje kartice | K11 |
| eOtpremnica: papirna otpremnica kada ništa ne radi, zamena pogrešne otpremnice u toku vožnje, kuriri | E: Q7 do Q9 |
| Moramo li pre 1.10.2027. postupati po otpremnici javnog tela? | E: Q11 |
| Prestaje li obaveza čuvanja podataka u uređaju kada ESF napravi dokaz o prenosu? (i Poreska uprava) | K10 |

## Poreska uprava, Ministarstvo i podrška

| Pitanje | Kome | Izvor |
|---|---|---|
| Treba li odobrenje programu koji samo šalje podatke odobrenom ESIR-u? **Tražiti pisani odgovor** | Poreska uprava | R7, P3 |
| Šta PFR radi kada isti zahtev stigne dva puta, i koliko dugo se može proveriti ishod? | Poreska uprava | P2 |
| Sme li rezervni L-PFR da radi sa svojom karticom? Vraća li tačan PIN brojač grešaka na nulu? | Poreska uprava | K7, K9 |
| Na koji račun se pozivaju avansi i povraćaji kod delimične isporuke? Zvanična uputstva se razlikuju | Poreska uprava | R4 |
| Povraćaj ili kopija konačnog računa posle avansa: koja plaćanja se šalju? | Poreska uprava | R16, P13 |
| Gotovina koju naplati kurir: ko i kada izdaje račun? | Poreska uprava | R5 |
| Limit kartice: šta ulazi u njega i može li se povećati za skupu robu? | Poreska uprava | K8 |
| Postoji li veza za preuzimanje podataka iz ESF-a? | Poreska uprava | P9 |
| Kupac sam preuzima robu; prevoz unutar istog kompleksa; roba kod podizvođača | Ministarstvo finansija | E: Q4, Q5 |
| Ulaze li u preliminarnu prijavu zbirna evidencija i prethodni porez uneti posle 12. zbog prekida rada SEF-a? Pravilnik u čl. 30 dozvoljava kasniji unos, a čl. 28d i 29a prekid ne pominju | Ministarstvo finansija | V |
| Predaje li se prijava samo kroz ekran SEF-a? | Podrška SEF | V |
| Kada pod istim PIB-om radi više korisnika SEF-a: da li je zbirna evidencija jedna po PIB-u ili jedna po korisniku? | Podrška SEF | [VAT-2027](../compliance/VAT-2027.md) |
| Koliko dugo SEF pamti `requestId`, i gasi li novi API ključ stari? | Podrška SEF | S |
| Ponovljeni zahtev, spoljni prikaz bez potpisa i hologram uništene papirne otpremnice | Podrška eOtpremnice | E: Q6 |

## Art Computer i dobavljač ESIR/L-PFR

| Pitanje | Kome | Izvor |
|---|---|---|
| Da li ACIS sam radi kao ESIR ili šalje drugom? Šta radi kada se odgovor izgubi? | Art Computer | R11, P10 |
| Zatvara li avanse po propisanom redu, i može li da odštampa račun ponovo bez oznake kopije? | Art Computer | R11 |
| Koristi li neki nalog podrazumevanu lozinku, i da li su pristupni podaci u bazi šifrovani? Vrednosti ne slati | Administrator, Art Computer | B: Q12 |
| Koja od dve SEF tabele sa odgovorima je u upotrebi, i koristi li se isti ID kod ponovnog slanja? | Art Computer | B: Q7, Q8 |
| Čuva li ACIS PIN ili lozinku fiskalnog uređaja, i koristi li se? | Art Computer | K13 |
| Gde su SEF baza i baza otpremnica (SEO), i koji program šalje? | Administrator, Art Computer | B: Q6 |
| Podrška za eOtpremnicu pre 1.10.2027. | Art Computer | E: Q12 |
| Red plaćanja kada je račun ceo pokriven avansom; kopija povraćaja samo kod gotovine | Dobavljač ESIR-a | P12, R15 |
| Gde na fiskalnom računu ide broj uporedne fakture? | Dobavljač ESIR-a | R3 |
| Adresa i zaglavlja za V-PFR u produkciji | Dobavljač ESIR-a | P11 |
| Ograničenje pristupa L-PFR-u, rad bez interneta do 48 sati, prikaz isteka i preostalih pokušaja PIN-a | Dobavljač L-PFR-a | P5, P15, K12 |
