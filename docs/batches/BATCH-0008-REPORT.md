# Izveštaj: BATCH-0008, testovi za poređenje sa ACIS-om

**Datum:** 26.12.2026. · **Status:** isporučen, čeka pregled vlasnika · **Zavisi od:** BATCH-0002, deo A (PR 4) i BATCH-0006 (PR 5)

## Zaključak

Postoji ponovljiv način da se zabeleži šta ACIS radi sa dokumentom i da se to uporedi sa novim sistemom, do poslednje pare. Alat unosi 211 izmišljenih slučajeva u praznu bazu sa ACIS strukturom i posle svakog koraka snima sve što je baza sama promenila. Dva snimanja različitim redosledom daju isto za svih 211.

**Ovo ne dokazuje da je ACIS ispravan, ni da firma radi baš ovako.** Podaci i podešavanja su izmišljeni, a klijentski program nije učestvovao.

## Rezultati

| Deo | Rezultat |
|---|---|
| [Alat](../../parity/README.md) | Pravi praznu bazu, snima, ponavlja, poredi i vodi spisak odobrenih razlika |
| [Pokrivenost](../../parity/COVERAGE.md) | Svih 57 tipova dokumenata; 111 od 162 kartice pravila; 666 proverenih vrednosti |
| [Namerne razlike](../../parity/differences.json) | Prazno. Upisuje se samo uz odobrenje vlasnika, a za finansijske tabele i računovođe |

56 slučajeva nema vrednost iz kartice. Oni samo snimaju ponašanje ili proveravaju da ACIS odbija unos.

## Gde se kartica i ACIS ne slažu

Kartice nisu menjane u ovom batch-u. Potreban je poseban zadatak za ispravku.

| Kartica | Nalaz |
|---|---|
| BR-TAX-010, otkup od poljoprivrednika | Kada se stavka unese kolona po kolona, ACIS upisuje PDV poljoprivrednika i u `PDV_ODBITI`, i u iznos računa: 1.080 i 80, a kartica daje 1.000 i 0. Primeri kartice važe samo za stavku kojoj je ukupan PDV upisan direktno. Tiče se odbitka PDV, pa spada uz pitanje Q-23 za računovođu |
| BR-PRC-013, akcija po iznosu | U konačnom dokumentu rabata nema (sumnja D-05), a u početnom se rabat upiše, ali iznosi i PDV ostaju bez njega. Kartica ne pominje D-05 |
| BR-TAX-013 i BR-FIN-014, tip 55 | Osnovica iz primera ne nastaje običnim unosom stavke |
| BR-PRC-064, carina | PDV se dobija samo ako je strani dobavljač označen i kao obveznik PDV |

## Kako je provereno

- Baza je napravljena iz izvoza `MAIN`, u privremenom okruženju. Serveru firme niko nije pristupao.
- Pregledač koji nije učestvovao u izradi tražio je ispravke u tri kruga, a u četvrtom prihvatio alat. Najvažniji nalaz: izmenjena skripta je mogla da utiče na drugu bazu. Alat sada pokreće samo poznati izvoz.
- Finansijski validator je sam preračunao 390 proverenih vrednosti i 112 vrednosti iz kartica koje slučajevi ne proveravaju. Sve se slažu, osim razlika navedenih gore. U poslednje tri izmene našao je dve neprecizne napomene. Upisan je njegov tekst, bez novog kruga.
- Snimci iz baze napravljene od izmišljene kopije, bez ijednog reda podataka, isti su kao snimci iz izvoza.
- Testovi: 35 za alat, 22 za `tools/metadata`, 22 za `tools/governance`, `validate.py` bez grešaka.

## Šta nije provereno

- Prava kopija baze. Nije stigla (U-01).
- Šta klijent upisuje i kojim redom poziva procedure. Knjiženje, zatvaranje uplata i raspodela troška nisu u bazi, pa ih nema ni u testovima.
- Istovremeni rad više korisnika.
- Propisi. Snimak govori šta ACIS radi, a ne šta zakon traži.
- 51 kartica nema slučaj; spisak je u [pokrivenosti](../../parity/COVERAGE.md).
- GitHub proverava samo alat. Ponovno snimanje traži izvoz baze, koji nije u javnom repozitorijumu, pa se pokreće ručno.

Poznata ograničenja alata su u zadacima `TASK-0008-001` i `TASK-0008-002`.

## Potrebne izmene zajedničkih dokumenata

Ovaj batch ih nije menjao, jer ih menjaju i drugi otvoreni zahtevi. Posle spajanja:

| Dokument | Izmena |
|---|---|
| `PROJECT-STATUS.md`, `docs/HANDOVER.md` | Dodati BATCH-0008; referentni skup postoji, čeka pravu kopiju |
| `UNKNOWN-DATA.md` | U-01: posle prijema kopije pokrenuti oba poređenja iz uputstva |
| `RISK-REGISTER.md` | Dodati: zeleni testovi na praznoj bazi mogu se pogrešno shvatiti kao dokaz za rad firme |
| `docs/business-rules` | Ispraviti pet kartica iz tabele iznad |
| `.gitignore` | Dodati `MAIN*.sql` |

## Sledeće

1. Ispravka navedenih kartica i dopuna pitanja Q-23.
2. Kada stigne kopija: uporediti kod u firmi sa izvozom, zatim snimiti slučajeve sa podešavanjima firme.
3. Snimiti rad klijenta na izolovanoj kopiji (`TASK-0002-014`), da bi se dodali poslovi koje baza ne radi.
