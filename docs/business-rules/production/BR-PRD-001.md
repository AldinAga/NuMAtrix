# BR-PRD-001: Cena gotovog proizvoda po normativu

- **Proces / tip dokumenta:** obračun cene; poziva ga predajnica (BR-PRD-009)
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. `P_IZRAC_CENU_GOTOVOG_PROIZVODA` računa cenu za **jednu** jedinicu proizvoda [izvršeno]:

   cena = zbir po redovima normativa ( prosečna cena materijala × količina iz normativa )

2. Prosečna cena je prosek materijala u objektu upisanom **na redu normativa**, na traženi datum. Računa se iz stavki dokumenata, ne iz zbirne tabele [pročitano]. Ako stanje ili njegova vrednost nije veća od 0, uzima se prosek svih ulaza [stanje 0: izvršeno; ostalo pročitano]. Materijal čiji je prosek 0 ili manji ne ulazi u zbir [pročitano].
3. Ulaze dokumenti sa datumom pre traženog i svi dokumenti istog dana, bez obzira na redosled unosa [ulaz istog dana: izvršeno; redosled: pročitano].
4. Vrsta cene određuje prosek: 1 = nabavna, 2 = fakturna, 3 = prodajna. Druga vrednost daje 0 [izvršeno].
5. Posebno se računaju cena bez poreza i sa porezom. Kod vrste 2 cena bez poreza je pogrešna: sabira se cena sa porezom ([zalihe, sumnja 8](../stock-valuation/README.md)) [izvršeno].
6. **Rad, energija, ostali troškovi i marža ne ulaze** [izvršeno]. Procedura ne čita operacije, a ni iznose upisane na redu normativa [pročitano].
7. Rezultat je **0, bez greške**, i kada [izvršeno]:
   - ulaz „po prosečnim cenama“ je 0;
   - ulaz „za trgovinu“ nije 0;
   - dokument je konačni i parametar 253 = 1;
   - materijal nema ulaz do tog datuma (tada samo taj red daje 0);
   - proizvod nema normativ.

## Zaokruživanje
Cena materijala i svaki međuzbir su na 4 decimale; prodajni prosek je na 2. Količina se pre množenja svodi sa 8 na 4 decimale (BR-PRD-002).

## Parametri
253 = 1: konačni dokument ne koristi `ARTIKAL_NORMATIV_PROIZVODNJA`. Ime promenljive kaže da bi trebalo da koristi konačne normative, ali ta grana je prazna. Početni dokument ne gleda parametar.

## Primer
Proizvod G: 2 × A i 3 × B. A ima ulaz 100 kom po 100, B 100 kom po 50. Porez u podacima je 20 %. G ima i operaciju od 40, pet puta.

| Vrsta cene | Bez poreza | Sa porezom |
|---|---:|---:|
| 1, nabavna | 2 × 100 + 3 × 50 = **350** | 420 |
| 2, fakturna (A 110, B 55) | **462**, umesto 385 | 462 |
| 3, prodajna (A 130, B 65) | 455 | 546 |

Operacija (5 × 40 = 200) nije u ceni. Dan pre ulaza rezultat je 0. Uz 253 = 1 konačni dokument dobija 0, a početni 350.

## Dokazi
`P_IZRAC_CENU_GOTOVOG_PROIZVODA` 28–35 (parametar), 40–49 (izbor redova), 53–65 (prosek), 66–110 (vrste cene; 92 greška), 115–123 (prazne grane). `P_IZRACUNAJ_PROSECNE_CENE` 71–79 (datum), 87–150 (prosek).

## Test na kopiji
Za deset proizvoda sa poslednjom predajnicom uporediti cenu iz procedure sa nabavnom cenom na stavci. Očitati parametre 253 i 264.
