# Poređenje sa ACIS-om

Karakterizacioni testovi iz [ADR-0008](../docs/adr/0008-characterization-tests-define-parity.md). Alat unosi iste izmišljene dokumente u bazu sa ACIS strukturom, posle svakog koraka snima sve što je baza sama promenila i te snimke poredi. Snimak govori **šta ACIS radi**, a ne šta je ispravno.

| Deo | Sadržaj |
|---|---|
| `cases/` | Referentni skup: ulazni dokumenti, podešavanja i vrednosti iz kartica pravila |
| `recorded/` | Šta je ACIS uradio, jedan fajl po slučaju |
| `scope.json` | Tabele koje novi sistem mora da ponovi i tehničke kolone koje se preskaču |
| `differences.json` | Namerne razlike. Prazno je dok vlasnik ne odobri prvu |
| `COVERAGE.md` | Koji tipovi dokumenata i koja pravila imaju slučaj |
| `harness/`, `parity.py`, `tests/` | Alat i njegovi testovi |

## Šta je potrebno

Python 3.11 ili noviji, `pip install fdb==2.0.4` i Firebird 3 (Debian/Ubuntu: `firebird3.0-server firebird3.0-utils`). Alat pokreće samo izvoz čiji otisak poznaje; drugu skriptu treba prvo pročitati, pa navesti njen otisak sa `--sha256`. Server ne treba da radi: alat otvara fajl direktno. Slučajevi rade na privremenim kopijama; `record` iz same baze čita samo njeno poreklo. Izvoz `MAIN` nije u repozitorijumu, jer je repozitorijum javan.

## Rad

```bash
# prazna baza iz izvoza, oko 20 sekundi; izvoz držati van repozitorijuma
python parity/parity.py build --ddl ../MAIN.sql --bench bench.fdb
# dva snimanja različitim redosledom; oba moraju biti ista kao u repozitorijumu
python parity/parity.py verify --bench bench.fdb
# posle namerne izmene slučajeva
python parity/parity.py record --bench bench.fdb
python parity/parity.py coverage
python -m unittest discover -s parity/tests
```

## Kada stigne kopija prave baze

Kopija mora biti vraćena alatom za izolovanu kopiju (BATCH-0007): samo za čitanje i sa njegovom oznakom. Drugu bazu, i svaku adresu servera, alat odbija.

```bash
# struktura kopije bez ijednog reda podataka
python parity/parity.py build --copy KOPIJA.fdb --bench iz-kopije.fdb
python parity/parity.py record --bench iz-kopije.fdb --out ../snimak-kopije
python parity/parity.py compare parity/recorded ../snimak-kopije --everything
# ista baza sa numeričkim parametrima firme; fajl ostaje van repozitorijuma
python parity/parity.py settings --copy KOPIJA.fdb --out ../parametri.json
python parity/parity.py record --bench iz-kopije.fdb --settings ../parametri.json --out ../snimak-firme
python parity/parity.py compare parity/recorded ../snimak-firme
```

Prvo poređenje pokazuje da li se kod u firmi razlikuje od izvoza. Drugo pokazuje šta menjaju podešavanja firme. Sa parametrima firme neki slučajevi mogu stati na proveri vrednosti, jer kartica važi za drugo podešavanje; tada `record` ispiše koji i ne piše snimak. Iz kopije se čitaju samo `PARAMETAR.ID`, `VREDNOST` i `NUM_VREDNOST`. Vrste dokumenata firme se ne prenose. Snimak sa podešavanjima firme alat ne upisuje u repozitorijum.

## Poređenje sa novim sistemom

Novi sistem izvrši iste slučajeve i upiše fajlove istog oblika. Umesto izmena (`changes`) sme da da celo stanje posle koraka: `"state": [{"table": "~KIR", "row": "~KIR#1", "set": {…}}]`. Poređenje traži ista stanja posle svakog koraka. Brojevi se porede kao brojevi, prazno i nula su isto, a razlika od jedne pare je razlika. U tekstualnim kolonama, navedenim u `defaults.json` pod `text`, oznake 3.1 i 3.10 su različite, a prazno i „0“ nisu isto. U rezultatima procedura (`result`) vrsta kolone nije zapisana, pa se tamo porede kao brojevi.

Folder novog sistema mora imati i `MANIFEST.json` sa otiscima slučajeva (`fingerprints`) koje je izvršio, prepisanim iz `recorded/MANIFEST.json`. Bez otiska, ili sa otiskom druge verzije slučaja, poređenje se odbija.

Razlika je prihvaćena samo ako stoji u `differences.json`:

| Polje | Značenje |
|---|---|
| `id`, `reason` | Oznaka i pisani razlog |
| `cases`, `table`, `row`, `column` | Tačno gde, bez džokera. Prazna `column` znači ceo red koji postoji samo na jednoj strani |
| `set` | Nije obavezno: `final` ili `initial`, ako razlika važi samo za jedan skup |
| `values` | Parovi [ACIS, novi sistem]. Druga vrednost u istoj koloni je nova razlika |
| `approved_by`, `approved_on` | Vlasnik i datum (GGGG-MM-DD) |
| `accountant` | Obavezno za tabele iz `scope.json` pod `financial` |

Unos sme da napravi samo vlasnikovo odobrenje.

## Oblik slučaja

Svaki slučaj radi u jednoj transakciji koja se na kraju poništava, posebno u konačnom i u početnom (`RM_`) skupu tabela.

- `~DNEVNIK` je `DNEVNIK` u konačnom, a `RM_DNEVNIK` u početnom skupu. `other~` u snimku znači da je ACIS pisao u drugi skup.
- Korak 0 je početno stanje koje slučaj sam unosi (cene, zalihe, dodatni partneri).
- Imena (`d`, `l1`) zamenjuju ključeve, `~KIR#1` je prvi red koji je baza sama dodala, a `<today>` i `<now>` su datum i vreme rada.
- Koraci: `doc`, `line` (prvo artikal, pa kolona po kolona, kao pri kucanju), `insert`, `update`, `delete`, `call`, `read`, `price`, `stock`. `fails` očekuje odbijanje, `only` važi za jedan skup, a `check` navodi vrednost iz kartice.
- Snimak navodi samo kolone koje nemaju podrazumevanu vrednost. Podrazumevane su u `recorded/defaults.json`.

## Ograničenja

- GitHub pokreće samo testove alata. `verify` traži izvoz `MAIN`, pa se pokreće ručno; bez njega niko ne primećuje da se snimak i ACIS razlikuju.
- Baza je prazna i podaci su izmišljeni. Vrste dokumenata su napravljene po tipu, sa neutralnim podešavanjem.
- Snima se samo ono što radi baza. Redosled poziva procedura je naš, a ne snimljen iz klijenta. Knjiženje u glavnu knjigu, zatvaranje uplata i raspodela troška nisu u bazi (BATCH-0006), pa ih nema ni ovde.
- Slučaj proverava red po red u jednoj transakciji. Istovremeni rad dva korisnika nije obuhvaćen.
- Deo slučajeva samo snima ponašanje, bez vrednosti iz kartice. Broj je u [COVERAGE.md](COVERAGE.md).
- Pravila bez slučaja su popisana u [COVERAGE.md](COVERAGE.md).
