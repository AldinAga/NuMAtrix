# Zakonski i tehnički okvir Srbije

Provjereno **23.12.2026.** Ovo je tehnički pregled, ne pravni savjet. Prije implementacije svaku stavku potvrđuje računovođa ili pravnik na osnovu teksta propisa. "Zvanično" znači da je izvor državni organ; "sekundarno" da je izvor savjetnička kuća ili medij, pa je zvanični tekst još potrebno pročitati.

## Hitno: PDV od 1.1.2027.

**Dopuna 23.12.2026:** odredbe su pročitane u tekstovima propisa. Važi [VAT-2027.md](VAT-2027.md); tačke ispod su raniji kratak pregled.

- Od poreskog perioda januar 2027. (odnosno januar–mart 2027.) uvodi se **preliminarna poreska prijava PDV**, koja se sačinjava u SEF-u na osnovu podataka iz SEF-a. Mijenjaju se obrazac PP PDV i PDV evidencije (Sl. glasnik RS 71/2026). Sekundarno: [KPMG](https://kpmg.com/rs/sr/analize-i-istrazivanja/poreske-vesti/2026/09/usvojene-su-izmene-i-dopune-pravilnika-o-porezu-na-dodatu-vrednost.html).
- Prema medijima se obrazac POPDV ukida, a udruženje proizvođača softvera traži odlaganje od 12 mjeseci. Odluka o odlaganju nije pronađena. Sekundarno: [Biznis i Finansije, 17.12.2026.](https://bif.rs/2026/12/udruzenje-proizvodjaca-softvera-traze-odlaganje-novog-sistema-za-prijavu-pdv/)
- ACIS popunjava POPDV oznake na nivou dokumenta (`OBRAZAC_POPDV_RED_KIR`, `OBRAZAC_POPDV_RED_KPR`), pa ga promjena direktno pogađa.

**Radnja:** pisana potvrda Art Computera o podršci i datumu nadogradnje.

## SEF, elektronske fakture

| Stavka | Stanje | Izvor |
|---|---|---|
| Verzija u produkciji | 4.3.0 od 15.12.2026. | Zvanično: [efaktura.gov.rs](https://www.efaktura.gov.rs/) |
| Izmjene Pravilnika o elektronskom fakturisanju | Sl. glasnik RS 129/2026, objavljeno 21.12.2026. Sadržaj još nije analiziran. | Zvanično: ista stranica |
| Interno tehničko uputstvo | Verzija od 1.10.2026. | Zvanično: [ITU](https://efaktura.gov.rs/tekst/360/azurirano-interno-tehnicko-uputstvo-01102026.php) |
| API specifikacije | Opšta (31.7.2026.), evidentiranje PDV, prethodni porez (30.4.2026.) | Zvanično: [specifikacije](https://www.efaktura.gov.rs/tekst/368/specifikacija-aplikativnog-interfejsa-za-neposredan-pristup-sistemu-elektronskih-faktura.php) |

Iz uputstva, važno za dizajn: autentifikacija ide preko zaglavlja `ApiKey`; `requestId` zadaje pozivalac, a ponovljeni poziv sa istim ID-jem vraća prvobitni odgovor; moguća je pretplata na obavještenja o promjeni statusa.

Od perioda koji počinju nakon 31.3.2026. SEF obuhvata i maloprodaju imaocima korporativnih kartica, uz prethodno izdat fiskalni račun. Sekundarno: [Teron](https://www.teron.rs/izmene-zakona-o-elektronskom-fakturisanju-2026/). Provjeriti da li ACIS i prodavnice to već rade.

## Fiskalizacija

| Stavka | Stanje | Izvor |
|---|---|---|
| Tehnički vodič za ESIR i L-PFR, uputstva za testiranje i odobrenje | Važeća uputstva na jednoj stranici | Zvanično: [Tehnički vodič](https://www.purs.gov.rs/sr/eFiskalizacija/tehnicki-vodic.html) |
| Dokumentacija za programere i razvojno okruženje | Sandbox sa portalom za dobavljače | Zvanično: [SUF podrška](https://tap.sandbox.suf.purs.gov.rs/Help) |
| Izmjene Zakona o fiskalizaciji | Sl. glasnik RS 80/2026, na snazi od 8.9.2026.: strože mjere za račune sa neispravnim QR kodom | Sekundarno: [KPMG](https://kpmg.com/rs/sr/analize-i-istrazivanja/poreske-vesti/2026/09/usvojene-su-izmene-i-dopune-zakona-o-fiskalizaciji.html) |

ESIR i L-PFR prolaze postupak odobravanja Poreske uprave. **Strateška odluka:** razviti i odobriti vlastiti ESIR, ili povezati novi ERP sa već odobrenim. Preporuka je početi sa odobrenim proizvodom i vlastiti ESIR razmatrati tek uz jasnu korist. L-PFR ne razvijati.

## eOtpremnica

- Zvanično: Pravilnik se primjenjuje od 1.1.2026.; produkcija radi od 30.12.2025.; trenutna verzija je 1.8.0; tehničko uputstvo 1.6.0. Izmjene zakona: Sl. glasnik RS 109/2025 i 80/2026. [eotpremnica.efaktura.gov.rs](https://eotpremnica.efaktura.gov.rs/)
- Obaveza između privatnih firmi počinje **1.10.2027.** Prema javnom sektoru važi od 1.1.2026. Maloprodaja po propisima o fiskalizaciji je izuzeta. Sekundarno: [pregled izmjena](https://knjigovodstvene-usluge.rs/e-otpremnica-izmene-septembar-2026/).
- ACIS šema **već ima pripremu za eOtpremnicu**: tabelu `RM_ZAGLAVLJE_OTPREMNICA` (adrese otpreme i isporuke, GLN, vozači, opasne materije) i oznake u `NACIN_ISPORUKE`. Brojač te tabele je 0, pa se u ovoj bazi još nije koristila. Od Art Computera tražiti potvrdu da li je funkcija završena.

## Zaštita potrošača

Dodato u BATCH-0003, 23.12.2026. Novi Zakon o zaštiti potrošača objavljen je u Sl. glasniku RS 35/2026. Sekundarno: [Paragraf](https://www.paragraf.rs/propisi/zakon-o-zastiti-potrosaca-2026.html). Objavljen je 23.4.2026, a primenjuje se [od 2.8.2026.](https://www.paragraf.rs/dnevne-vesti/080626/080626-vest1.html), osim čl. 4 st. 1 i čl. 6, koji važe od stupanja na snagu. Zvanični tekst još treba pročitati u celini.

- Reklamacije (čl. 63): odgovor u roku od 8 dana, rešavanje do 15 dana, a **za nameštaj i tehničku robu do 30 dana**. Rok se produžava jednom, uz saglasnost potrošača. Evidencija se čuva najmanje dve godine.
- Zakon je [stupio na snagu 1.5.2026](https://biznis.kurir.rs/novcanik/9989699/novi-zakon-o-zastiti-potrosaca-akcije-trgovaca), tri meseca pre početka primene, pa se izvori ne protivreče. Šta traži od programa i ugovora: U-34.
- Prema istom članku menjaju se i pravila isticanja sniženja: najniža cena u prethodnih 30 dana.

## Ostalo za provjeru

| Tema | Šta utvrditi |
|---|---|
| Zakon o računovodstvu | Rokovi čuvanja, zahtjevi za softver i zaštitu od izmjena |
| Evidencija prometa u trgovini | Obavezan oblik KEPU i njegovo elektronsko vođenje |
| Zarade | Važeći format elektronske poreske prijave za poreze i doprinose |
| Zaštita podataka o ličnosti | Osnov obrade i obaveze za testne kopije |
| Autorsko pravo | Zakonit korisnik smije ispravljati greške, praviti rezervnu kopiju i dekompilirati samo koliko je nužno za interoperabilnost; tako dobijen podatak ne smije služiti za izradu konkurentskog programa (čl. 47, prema [dostupnom tekstu zakona](https://uns.org.rs/sw4i/download/files/article/Zakon%20o%20autorskom%20i%20srodnim%20pravima-1.pdf?id=118)). Provjeriti važeći tekst; u 2026. je objavljen [nacrt novog zakona](https://www.privreda.gov.rs/sites/default/files/documents/2026-03/NACRT%20ZAKONA%20O%20AUTORSKOM%20I%20SRODNIM%20PRAVIMA.pdf). |

## Održavanje

Pregled zvaničnih stranica jednom mjesečno i prije svake promjene adaptera. Zapisati datum i verziju; stari zapis se ne briše nego označava zamijenjenim.
