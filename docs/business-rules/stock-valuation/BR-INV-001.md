# BR-INV-001: Količina na stanju

| Polje | Sadržaj |
|---|---|
| Proces | Zbirno stanje po paru objekat i artikal, posebno za `RM_` i posebno za konačni skup |
| Status | HYPOTHESIS (kod pročitan i izvršen na praznoj test bazi; nije mereno na kopiji) |
| Odluka | nije doneta |

## Pravilo

Potpuni preračun (`AZURIRAJ_SVE = 1`) čita sve stavke artikla čije zaglavlje ima zadati `OBJEKAT_ID`:

1. `N = 1`. Samo ako je `OBJEKAT.VRSTA_OBJEKTA_ID = 1` i parametar 22 uključen, `N = ARTIKAL_PAKOVANJA.U_JEDINICI_MERE`, zaokruženo na ceo broj, ako je veće od 1.
2. `UKUPAN_ULAZ = Σ ULAZ`
3. `UKUPAN_IZLAZ = Σ (IZLAZ / N)`
4. `KOLICINA = UKUPAN_ULAZ - UKUPAN_IZLAZ`
5. NULL zbir postaje 0.

Nema filtera po datumu, vrsti dokumenta, `STORNO`, `ZATVOREN`, `ZAKLJUCAN`, `PROKNJIZEN` ni `RELATIVNO`. Stavka utiče na stanje samo kroz svoje `ULAZ` i `IZLAZ`. Povrat kupca kao negativan `IZLAZ` smanjuje ukupan izlaz.

### Objekat za rezervacije

Ako je `OBJEKAT.OBJEKAT_ID_01_ZA_REZERVACIJE = R > 0`:

- iz zbira ispadaju stavke čije zaglavlje ima `INT_OBJEKAT_ID = R` (prenos u rezervacije ne smanjuje stanje);
- `REZERVISANO = Σ ULAZ - Σ (IZLAZ / N)` po dokumentima objekta `R` čiji je `INT_OBJEKAT_ID` posmatrani objekat;
- `RASPOLOZIVO = KOLICINA - REZERVISANO`.

Bez tog objekta `REZERVISANO = 0`. Polja `OBJEKAT_ID_02_…` i `OBJEKAT_ID_03_ZA_REZERVACIJE` procedura ne čita.

### Laki režim (`AZURIRAJ_SVE` različito od 1)

Postojećem redu se dodaje razlika: `ULAZ - stari + novi`, `IZLAZ - stari/N + novi/N`, i iz toga `KOLICINA`. Cene, marže, `REZERVISANO` i `RASPOLOZIVO` ostaju stari. Ako red ne postoji, ne dešava se ništa i nema greške.

## Zaokruživanje

`IZLAZ / N` se računa po stavci na 4 decimale i **odseca** (Firebird, `NUMERIC(17,4)` kroz ceo broj): 5/12 = 0,4166. Greška se sabira po stavkama.

## Parametri

| Izvor | Učinak |
|---|---|
| `PARAMETAR` 22 | Izlaz u objektima vrste 1 vodi se u komadima |
| `OBJEKAT.VRSTA_OBJEKTA_ID` | Vrednost 1 uključuje deljenje |
| `ARTIKAL_PAKOVANJA.U_JEDINICI_MERE` | Broj komada u jedinici mere |
| `OBJEKAT.OBJEKAT_ID_01_ZA_REZERVACIJE` | Uključuje obradu rezervacija |

## Dokazi

`P_AZURIRAJ_TRENUTNO_STANJE`, linije tela bez komentara:

| Deo | `RM_` | Konačni |
|---|---|---|
| Priprema `N` i rezervacija | 72–106 | isto |
| Zbirovi | 113–182 | 824–893 |
| Laki režim | 789–816 | 1490–1517 |

## Primeri

| Ulaz | Rezultat |
|---|---|
| Ulaz 10, izlaz 4, povrat kupca izlaz -1 | ulaz 10, izlaz 3, količina 7 |
| `N = 12`; ulaz 10 jedinica; izlaz 5 komada, pa 12 puta po 1 komad | izlaz 0,4166 + 12 × 0,0833 = 1,4162; količina 8,5838. Tačno bi bilo 8,5833 |
| Objekat sa rezervacijama; ulaz 10; prenos 3 u `R` | količina 10, rezervisano 3, raspoloživo 7 |

## Test na kopiji

Za svaki par objekat i artikal uporediti `KOLICINA` sa zbirom stavki po ovom pravilu. Posebno izdvojiti objekte vrste 1 i objekte sa rezervacijama. Prebrojati stavke sa `STORNO = 1` i količinom različitom od nule.
