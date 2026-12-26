# BATCH-0010: prijava i uloge, backup, rad radnje bez veze

**Datum:** 26.12.2026. · **Stanje:** predlog, čeka vlasnika · **Zadaci:** [TASK-0010-001 do 004](../../tasks/BATCH-0010/)

Ovo su predlozi za novi sistem i mali probni programi. Produkcijski server i podaci nisu korišćeni, a produkcijski kod nije pisan. Sadašnje stanje ACIS-a, kopija i mreže ovde se namerno ne opisuje, jer je repozitorijum javan.

## Predlog

| Tema | Predlog | Šta čeka |
|---|---|---|
| Radnja bez veze, [ADR-0020](../adr/0020-store-node-and-single-writer.md) | Mali lokalni računar u svakoj radnji vodi prodaju stalno, sa vezom i bez nje. Bez centrale se prodaje do 24 sata, duže samo kada vlasnik produži (odluka vlasnika, 26.12.2026). Uz to rezervna internet veza | Ko produžava rok kada vlasnik nije dostupan |
| Backup i oporavak, [ADR-0019](../adr/0019-backup-and-recovery.md) | Drugi server i mašina za kopije na drugoj lokaciji, dnevna kopija koju niko ne može da promeni, prebacivanje odlučuje čovek, nedeljna automatska proba vraćanja | Izbor lokacije i opreme, proba na njima |
| Prijava i ovlašćenja, [ADR-0017](../adr/0017-identity-and-access.md) | Lični nalozi u samom ERP-u; ovlašćenje je radnja, objekat i iznos; dve osobe za rizične korake; PIN samo na registrovanoj kasi | Stvarna radna mesta i granice |
| Trag o izmenama, [ADR-0018](../adr/0018-audit-trail.md) | Svaka izmena ostavlja trag u istom koraku. Otisci traga čuvaju se i van baze, kod druge osobe | Ko prima dnevni otisak, rokovi čuvanja |

Vlasnik je 26.12.2026. prihvatio predložene odgovore; odobrenje samih ADR-ova je odvojeno. Odgovori i ono što je ostalo otvoreno: [PITANJA-BATCH-0010.md](../architecture/PITANJA-BATCH-0010.md).

## Najvažniji nalazi

1. **Vraćena baza se pokreće normalno i kada nije ispravna.** To se desilo i kada je nedostajao jedan fajl dnevnika promena i kada je jedan bit u kopiji bio oštećen. Zato se kopija računa tek posle probe koja sve pročita i uporedi zbirove.
2. **Radnja ne sme da obriše svoje podatke čim ih centrala primi, ni čim uđu u najnoviju kopiju.** Kada se centrala vrati na stariju kopiju, te prodaje nestaju. Zato ih radnja čuva najmanje 90 dana.
3. **Rezervni računar sa starom kopijom može drugi put da iskoristi isti avans ili povraćaj**, i proba bez zaštite je to pokazala. Predložen je tačan redosled preuzimanja. Dok na fiskalnoj kartici ima račun koji rezervni računar ne poznaje, radnja ne izdaje nove račune.
4. **Dva servera koja čekaju jedan drugog** zaustavljaju rad kada otkaže bilo koji. Zato drugi server prati prvi, ali ga ne čeka.
5. **PIN od šest cifara** iz ukradene baze radnje pogađa se za oko pola sata na jačem računaru, prema izračunatom vremenu. Zato se vezuje za čip (TPM) u računaru; gde čipa nema, zaštita je slabija.
6. **Administrator baze može da prepravi trag, ako su i otisci samo u bazi.**

Zakon o računovodstvu (član 28) za isprave koje se čuvaju elektronski traži i rezervnu bazu na drugoj lokaciji. Tumačenje potvrđuje računovođa ili pravnik.

## Provere

| Provera | Rezultat |
|---|---|
| Model radnje i centrale | 27 testova prolazi. U 150 nasumičnih nizova po 100 koraka nema izgubljene ni duple prodaje, uz uslov da ljudi pronađu svaki račun koji nedostaje (438 u ovim probama). Još 2.600 nizova pokrenuto je jednom, sa istim ishodom |
| Testovi primećuju grešku | Uklonjeno je jedno po jedno od 27 pravila, i svaki put je bar jedan test pao |
| PostgreSQL 18.7: gubitak, oštećenje, prebacivanje, trag o izmenama | Izvršeno, izlaz je u [results](../../prototypes/resilience/results/) |
| Nezavisan pregled | Recenzent i po jedan stručni validator za bezbednost, oporavak i fiskalizaciju. Prva dva kruga tražila su ispravke, u trećem su prošli bezbednost i backup, a u četvrtom i rad radnje. Posle toga su unete samo sitne dopune iz tih pregleda. Pregled su radili Claude agenti, ne ljudi |

## Šta nije dokazano

- Ništa nije probano na računarima firme, sa stvarnom vezom, nestankom struje, L-PFR-om ili stvarnom količinom podataka.
- Dva istovremeno uključena računara iste radnje nisu probana, ni istovremeni gubitak dve radnje i centrale.
- Uloge su tipične, nisu preuzete iz firme. Rokovi od 5 minuta i 90 dana su predlozi.
- PostgreSQL i centralni server su preporuka iz BATCH-0004, još neodobrena.

## Predložene izmene zajedničkih dokumenata

Nisu unete, da se izbegnu sukobi sa otvorenim pull requestovima.

| Dokument | Izmena |
|---|---|
| `DECISIONS.md` | Redovi za ADR-0017 do ADR-0020, status Proposed, sa kolonom „Šta čeka" iz tabele predloga |
| `UNKNOWN-DATA.md` | Nova pitanja P2: Windows domen; TPM i šifrovan disk; UPS; stvarne uloge, granice i radnje sa jednom osobom; druga lokacija i drugi server. U-14: upisati odluku o 24 sata, spisak poslova ostaje otvoren. U-16: dodati predlog i vezu ka pitanjima |
| `RISK-REGISTER.md` | R-10: mera je ADR-0020. Novi rizici: vraćena baza deluje ispravno, a nije; ponovno slanje u SEF posle vraćanja; dva aktivna servera ili dva aktivna računara u radnji |
| `ARCHITECTURE.md` | Na crtežu dodati računar radnje; moduli Identity i Audit vode ka novim dokumentima |
| `SECURITY.md` | Zahtevi za novi sistem: veza ka IDENTITY-ACCESS-AUDIT.md. Predlog da se nalazi o sadašnjem sistemu ubuduće vode privatno |
| `ROADMAP.md`, Faza 2 | „Odluka o radu poslovnice bez veze": predlog postoji, odluka čeka vlasnika |
| `docs/HANDOVER.md`, `PROJECT-STATUS.md` | Stanje ovog paketa i sledeći korak |

## Sledeći korak

Odluka vlasnika o ADR-0017 do ADR-0020. Zatim proba na jednom računaru kakav se koristi u radnji: izvučen kabl, nestanak struje i preuzimanje rezervnog računara, uz probni L-PFR dobavljača.
