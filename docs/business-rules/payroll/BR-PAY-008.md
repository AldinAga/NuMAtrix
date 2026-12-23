# BR-PAY-008: Zbirovi obračuna i po radniku

- **Proces / tip dokumenta:** `P_IZRACUNAJ_ZARADE_UKUPNO`, `P_IZRACUNAJ_ZARADE_PRIMANJA_UK`, `P_IZRAC_ZARADE_PO_RADNIKU`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Procedure sabiraju redove jednog obračuna i jedne vrste radnog odnosa. Rade samo za vrstu dokumenta čiji je tip 44; inače vraćaju nule. `izvršeno`
2. Ulaz 0 čita konačni, a 1 početni skup. Isti podaci daju isti rezultat. `izvršeno`
3. Uz `INP_I_DOPRINOSE_POSEBNO` = 1 doprinosi se razdvajaju po šifri vrste doprinosa:

   | Šifra | Kolona u rezultatu |
   |---|---|
   | 1 / 5 | PIO poslodavac / zaposleni |
   | 2 / 6 | zdravstvo poslodavac / zaposleni |
   | 3 / 7 | nezaposlenost poslodavac / zaposleni |
   | 4 / 8 | PIO vlasnik, poslodavac / zaposleni |

   `izvršeno` za svih osam šifara, oba skupa
4. **Važenje vrste doprinosa se proverava na različit datum.** Zbirne procedure koriste datum dokumenta, a procedura po radniku početak perioda obračuna. Kada šifarnik istekne između ta dva datuma, zbir pokazuje 0, a radnik iznos. `izvršeno`. Kada šifarnik počne posle početka perioda, a pre datuma dokumenta, zbir pokazuje iznos, a radnik 0. `izvršeno`
5. Šifra vrste doprinosa je tekst. Šifra koja nije broj prekida sve tri procedure greškom, i kada je istekla, ali samo ako obračun ima doprinos te vrste i traži se razdvajanje po šifri. `izvršeno`. Dve vrste doprinosa sa istom šifrom koje važe istog dana i obe imaju iznos u obračunu prekidaju proceduru greškom. Procedura po radniku pada samo ako isti radnik ima obe vrste. `izvršeno`
6. Kontrolni iznosi u `UKUPNO` su zbir **svih** kontrolnih obračuna istog meseca, godine, radne jedinice i radnog odnosa. Dva kontrolna obračuna se sabiraju. Kontrolni doprinosi po vrstama su uvek 0. `izvršeno`, nule `pročitano`
7. Procedura za primanja uzima doprinose celog obračuna, i one koji pripadaju zaradi. Dnevnik doprinosa nema oznaku izvora. Obustave, kontrolne i još neke kolone joj ne pune ništa, pa su 0. `izvršeno`
8. Kada nema redova, deo kolona je prazan (NULL), a ne 0. U `UKUPNO` i po radniku prazni su: umanjenje osnovice, topli obrok, regres, minuli rad, vrednost rada, prevoz, pogodnosti, prirez, rekreacija, ostali doprinosi i fond rada. U proceduri za primanja prazni su samo umanjenje osnovice, prirez, rekreacija, ostali doprinosi i fond rada; ostalo je 0. Bez kontrolnog obračuna u `UKUPNO` je prazno i 16 kontrolnih iznosa (`*_KONTROLNI`), a kontrolni doprinosi su 0. `izvršeno`
9. Ulaz `INP_TABELA_VRSTA_ID` se ne koristi. `pročitano`

## Zaokruživanje
Nema zaokruživanja; zbir vrednosti sa 4 decimale.

## Parametri
Tip dokumenta 44 i šifre 1–8 u kodu.

## Primer
Dva radnika, bruto 1.000 i 2.000, porez 100 i 200, obustave po 50. Doprinos šifre 1: 101 i 201. Vrste doprinosa važe do 30.6.

| Poziv | Bruto | PIO poslodavac |
|---|---:|---:|
| ukupno, dokument 30.6. | 3.000 | 302 |
| ukupno, dokument 10.7, period jun | 3.000 | **0** |
| radnik 1, dokument 10.7, period jun | 1.000 | 101 |
| primanja istog obračuna, jedno primanje 300 | 300 | **302** |

Dva kontrolna obračuna od po 3.000 u istom mesecu daju kontrolni bruto 6.000.

## Dokazi
`P_IZRACUNAJ_ZARADE_UKUPNO` 144–151, 168–178, 180–218, 221–239, 341–365, 434–440, 569–593, 596–626; `P_IZRACUNAJ_ZARADE_PRIMANJA_UK` 98–118, 121–139, 275–281, 412–428; `P_IZRAC_ZARADE_PO_RADNIKU` 87, 129–135, 300–306, 422–434. Primeri J1–J10.

## Test na kopiji
Za svaki obračun uporediti zbir procedure po radniku sa zbirnom procedurom. Naći šifre doprinosa sa preklopljenim periodima.
