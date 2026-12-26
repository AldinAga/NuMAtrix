# Dnevni izveštaji: šta sadrže i odakle dolazi svaka brojka

**Status:** predlog za proveru sa vlasnikom i računovođom. Oznake dokaza su iz `AGENTS.md`. Slanje opisuje [DELIVERY.md](DELIVERY.md), a primer programa je u [prototypes/daily-reports](../../../prototypes/daily-reports/README.md).

## Šta ACIS pravi i šalje

| Nalaz | Oznaka |
|---|---|
| ACIS je firmi slao dnevni PDF „Spisak ugovora sa stavkama" za jednu prodavnicu i jedan dan. Vlasnik je dostavio jedan primerak. On sadrži imena kupaca i zaposlenih, pa nije u ovom repozitorijumu | REPORTED (slanje), VERIFIED (sadržaj PDF-a) |
| Baza ima podešavanja za slanje izveštaja: komplet izveštaja (`IZVESTAJ_PRENOS_ZAGLAVLJE`), sadržaj po objektu (`IZVESTAJ_PRENOS_DETALJI`), primaoce (`IZVESTAJ_PRENOS_PRIMALAC`, `IZVESTAJ_PRIMALAC`) i raspored (`IZVESTAJ_PRENOS_TEMPO_PONAV`) | VERIFIED |
| Raspored ima period, vreme od i do, vreme slanja, ponavljanje u minutima (podrazumevano 60) i dane. Podrazumevano su uključeni ponedeljak do subota, a nedelja nije | VERIFIED |
| Po objektu se bira: finansijski podaci, ulaz robe, izlaz robe, stanje robe, pregled po artiklu, ugostiteljstvo, usluge, finansijski izveštaj, robni izveštaj po objektu, nadređenom objektu i vrsti objekta, i dnevni izveštaj kase | VERIFIED |
| Nijedna procedura ni triger ne koristi ove tabele, osim za dodelu ID-a. Pogled `VW_IZVESTAJ_PRENOS_PRIMALAC` prikazuje primaoce, ali ga ništa drugo u bazi ne koristi. Program koji šalje je van baze i nije dostavljen | VERIFIED (baza), UNKNOWN (program) |
| Tabele `IZVESTAJ_PRENOS_*` nemaju kolonu za ishod slanja | VERIFIED |
| Postoji opšta tabela poslate pošte, `POSLAT_MAIL`: primalac, naslov, datum, vreme, oznaka da je poslato, komentar i sam prilog. Nema kolone za grešku ni za broj pokušaja. Brojač je na 6443, što je gornja granica, a ne broj poruka | VERIFIED |
| Dnevni izveštaji su zabeleženi u `POSLAT_MAIL`. Ako jesu, kopija baze sadrži stvarne poslate PDF-ove, primaoce i vreme, a to je najbolji materijal za proveru | HYPOTHESIS: potvrđuje pregled tabele na kopiji (U-01) |
| Koji kompleti su stvarno podešeni i ko ih prima | UNKNOWN, U-40 |

Dostavljeni PDF ima tri dela: ugovore sa stavkama, učinak prodavaca i artikle po dobavljačima. Na tom primerku zbirovi sva tri dela su jednaki (provereno sabiranjem). Uočeni su i nedostaci:

| Nedostatak | Novi izveštaj |
|---|---|
| Slova č, ć i neka đ nedostaju u tekstu | Ispravljeno |
| Dugački nazivi, šifre i ime prodavnice su odsečeni | Ispravljeno, tekst prelazi u novi red |
| Rok u danima i datum isporuke mogu da se ne slažu | Upozorenje navodi te ugovore |
| Usluga prevoza se broji kao artikal sa svojim „dobavljačem" | Isto kao u ACIS-u, dok vlasnik ne odluči (U-42) |

## Zajednička pravila

| Pravilo | Oznaka |
|---|---|
| Dan je poslovni datum dokumenta (`DATUM_DOKUMENTA`), ne trenutak unosa | PROPOSED |
| Iznosi su u RSD, sa PDV-om, posle rabata | HYPOTHESIS za ugovore: potvrđuje poređenje jednog PDF-a sa redovima na kopiji baze (U-01) |
| Vrednost stavke se čita kakva je sačuvana. Ne računa se ponovo kao količina puta cena: uz neka podešavanja (parametri 565, 566 i 569) ACIS ih zaokružuje odvojeno (`P_IZRAC_PROD_VR_BEZ_RABAT`, BR-PRC-054 u PR 4). Vrednosti parametara u firmi nisu poznate | VERIFIED za proceduru, PROPOSED za novi izveštaj |
| Iznosi stavke i kase prikazuju se na dve decimale, sa polovinom od nule. Svaki zbir je zbir prikazanih iznosa, pa ga čitalac može proveriti. Ako ukupan iznos ugovora ili kasa pre zaokruživanja odstupa bar pola pare, izveštaj to kaže | PROPOSED, U-42 |
| Cena se prikazuje sa najviše četiri decimale, koliko čuva ACIS | PROPOSED |
| Iznosi na vrhu su bez para, a tačan iznos je u tabeli. Udeli su zaokruženi, pa njihov zbir može malo odstupati od 100% | PROPOSED |
| Stornirani ugovor se prikazuje sa oznakom STORNO, ali ne ulazi ni u jedan zbir | PROPOSED, U-42 |
| Povraćaj sa negativnom količinom umanjuje zbir. Čim je jedan deo negativan, tabela ne prikazuje udele | PROPOSED |
| Povraćaj u ACIS-u nije uvek negativan: unet direktno sa plusom ostaje pozitivan, kao i neki povraćaji iz prošle godine (BR-DOC-201 u PR 5). Takav red bi **povećao** zbir. Čitanje iz ACIS-a mora da odredi znak po tipu dokumenta | HYPOTHESIS, U-42 |
| Dan je **zaključen** kada prodavnica potvrdi da više nema unosa. Do tada je izveštaj privremen. Kako se to vidi u ACIS-u nije poznato | UNKNOWN, U-41 |

## 1. Dnevni pregled ugovora

Zamenjuje ACIS „Spisak ugovora sa stavkama". Jedan PDF po prodavnici i danu.

![Primer na izmišljenim podacima](images/ugovori.png)

Veza sa ACIS tabelama je **HYPOTHESIS**: izvedena je iz naziva kolona, dostavljenog PDF-a i komentara sa spiskom vrsta dokumenata. Potvrđuje je poređenje jednog starog PDF-a sa kopijom baze.

| Polje | Značenje | Verovatan izvor u ACIS-u |
|---|---|---|
| Ugovor | Broj i eventualni sufiks | `RM_ZAGLAVLJE.BROJ_DOKUMENTA`, `SUFIKS`; dokument čija vrsta ima `VRSTA_DOKUMENTA.TIP_DOKUMENTA` 8, narudžbenica kupca. Tip 20 je „ugovor", pa treba potvrditi koji se koristi |
| Storno | Ugovor je poništen | `RM_ZAGLAVLJE.STORNO`. Postoji i `RM_DNEVNIK.STORNO` za pojedinačan red, a to prototip ne podržava |
| Kupac | Naziv partnera ili kontakta | `POSLOVNI_PARTNER_ID`, `KONTAKT_ID` |
| Prodavac | Osoba uz aktivnost „Prodavac" | `RM_ZAGLAVLJE_RADNIK`, `ZAGLAVLJE_AKCIJA` |
| Rok, isporuka | Dani i datum, kako su uneti | `ROK_ISPORUKE`, `DATUM_ISPORUKE` |
| Šifra, naziv | Artikal stavke | `RM_DNEVNIK`, `ARTIKAL` |
| Napomena | Dezen, napomena, primedba | `RM_DNEVNIK_ELEMENT` |
| Količina, cena | Kako su sačuvane | `RM_DNEVNIK.IZLAZ` (manje verovatno `KOLICINA`); `PROD_C_BEZRAB_SAP` |
| Iznos stavke | Sačuvana vrednost, zaokružena na dve decimale | `RM_DNEVNIK.PROD_V_BEZRAB_SAP` |
| Iznos ugovora | Zbir prikazanih stavki | računa izveštaj |
| Ukupno | Zbir ugovora bez storniranih | računa izveštaj |
| Ugovora, Stavki | Broj ugovora i njihovih redova, bez storniranih | računa izveštaj |
| Prosečan ugovor | Ukupno podeljeno brojem ugovora; crta ako ih nema | računa izveštaj |
| Po prodavcu | Broj, iznos i udeo; ugovor bez prodavca je u redu „Bez prodavca" | računa izveštaj |
| Po dobavljaču | Količina, iznos i udeo, pa artikli; bez dobavljača je „Bez dobavljača" | `ARTIKAL.DOBAVLJAC_ID` |

**Provera:** ugovori, prodavci i dobavljači moraju dati isto Ukupno.

**Otvoreno:** jedan ACIS dokument može imati više osoba i aktivnosti. Stari izveštaj bi ga tada verovatno brojao više puta. Prototip dozvoljava samo jednog prodavca po ugovoru dok se ne odluči kako se učinak deli (U-42).

## 2. Dnevni pazar

Jedan PDF po prodavnici i danu.

![Primer na izmišljenim podacima](images/pazar.png)

| Polje | Značenje | Izvor u ACIS-u (`DNEVNI_IZVESTAJ`, `RM_DNEVNI_IZVESTAJ`) |
|---|---|---|
| Pazar | Zbir iznosa svih kasa | `IZNOS` |
| Gotovina | Zbir gotovinskih načina plaćanja | `GOTOVINA`, `OSTALO_GOTOVINA` |
| Bezgotovinski | Svi ostali načini plaćanja | `CEK`, `KARTICA`, `VIRMAN`, `VAUCER`, `INSTANT_PLACANJE`, `OSTALO_NEGOTOVINA`; `INTERNA_KARTICA` i `BONOVI` čekaju potvrdu, jer ih ni ACIS triger ne uračunava u zbir plaćanja |
| Po načinu plaćanja | Iznos i udeo svakog načina | iste kolone |
| Po stopi PDV-a | Promet, PDV i osnovica kao razlika | `PROMET_*`, `PDV_*` |

Kolone su VERIFIED, a njihovo značenje u radu HYPOTHESIS dok ga računovođa ne potvrdi. Uplaćeni avans (`UPLACENI_AVANS`) nije prikazan dok se ne zna da li je već u pazaru.

Ako nema nijedne kase, umesto iznosa stoji crta, a ne nula. Zaključen dan sa ugovorima bez pazara dobija upozorenje.

**Provera** za svaku kasu, na prikazanim iznosima i bez ikakvog ispravljanja. Razlika koja potiče samo od zaokruživanja tako je i označena:

- iznos je jednak zbiru po načinu plaćanja;
- iznos je jednak zbiru po stopama PDV-a;
- PDV odgovara svojoj stopi, uz dozvoljenih 1,00 RSD zbog zaokruživanja po računima. Granica je predlog (U-42).

**Šta ova provera ne može da nađe.** ACIS triger `DNEVNI_IZVESTAJ_BIU2` (i njegov par `RM_`) pri izmeni reda sam menja ostala polja, osim kada je to isključeno. Pročitano je u DDL-u, nije izvršeno:

| Izmena | Šta triger uradi | Da li izveštaj upozorava |
|---|---|---|
| Iznos | Ceo promet stavlja u višu stopu, a nižu i oslobođeno briše. Zbir ostaje jednak | **Ne**, osim ako je postojao promet u trećoj stopi |
| Iznos, kada plaćanja odstupaju više od 0,05 | Gotovina postaje iznos bez čeka i kartice | Samo ako je bilo iznosa osim gotovine, čeka i kartice |
| Gotovina, kada se zbir više ne slaže | Razliku stavlja u ček i briše karticu | Samo ako je bilo iznosa osim gotovine, čeka i kartice |
| Drugi način plaćanja, kada se zbir više ne slaže | Razliku prebacuje na sledeći način plaćanja u nizu | Samo ako posle njega postoje još neki iznosi |

Tabela navodi primere, a ne sva ponašanja trigera. Pogrešna stopa ili pogrešan način plaćanja može zato da prođe bez upozorenja. Pouzdana kontrola je poređenje sa dnevnim izveštajem fiskalnog uređaja, i nju treba dodati kada izvor bude poznat.

Izveštaj **ne zamenjuje** fiskalni dnevni izveštaj ni knjigu KEPU, i to na njemu piše.

## 3. Zbirni dnevni pregled

Jedna strana za upravu, za sve prodavnice.

![Primer na izmišljenim podacima](images/zbirni.png)

| Polje | Značenje |
|---|---|
| Ugovora, Ugovoreno | Isto što i u izveštaju 1 za tu prodavnicu |
| Pazar, Od toga gotovina | Isto što i u izveštaju 2 za tu prodavnicu; crta ako pazar nije evidentiran, i takva prodavnica nije u zbiru |
| Dan zaključen | Da li je prodavnica potvrdila kraj dana |
| Upozorenja | Sva upozorenja iz izveštaja prodavnica, sa njihovim imenom |

**Ugovoreno i pazar se ne sabiraju.** Ugovoreno je vrednost novih ugovora tog dana. Pazar je naplaćen novac, i po ranijim ugovorima.

## 4. Robni izveštaj (opisan, nije u prototipu)

ACIS podešavanja predviđaju ulaz, izlaz i stanje robe. Predlog po prodavnici i magacinu: početno stanje, ulaz, izlaz, krajnje stanje i vrednost, uz proveru početno + ulaz − izlaz = krajnje. Čeka odluku o vrednovanju zaliha i pravila iz BATCH-0002, jer bi brojka bez toga bila nagađanje. Pre razvoja treba saznati da li ga iko danas prima (U-40).

## Pitanja za potvrdu

U-40 do U-43 su u [registru nepoznatih podataka](../../../UNKNOWN-DATA.md).
