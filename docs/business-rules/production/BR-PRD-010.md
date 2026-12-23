# BR-PRD-010: Predajnica: šta se menja naknadno

- **Proces / tip dokumenta:** ulaz gotovih proizvoda
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Cena se računa **samo kada se izabere artikal** na stavci. Posle toga je baza ne menja kada se promeni [izvršeno]:
   - nabavna cena materijala;
   - normativ;
   - količina na predajnici (menja se samo vrednost);
   - datum dokumenta.
2. Sledeća predajnica koristi nove podatke, pa dve predajnice istog proizvoda istog dana mogu imati različitu cenu [izvršeno].
3. Ponovni izbor artikla računa novu cenu: treba izabrati drugi artikal pa vratiti prvi [izvršeno].
4. Normativ nema istoriju. Period na redu se ne proverava, a revizija je samo podatak na artiklu. Staru cenu nije moguće ponovo izračunati posle izmene normativa [zaključak].
5. Kasna faktura materijala: razlika ostaje na zalihi materijala po [BR-INV-007](../stock-valuation/BR-INV-007.md), a proizvod zadržava staru cenu [zaključak].

## Zaokruživanje
Kao BR-PRD-009.

## Parametri
264 = 1; bez njega cena uopšte ne zavisi od normativa.

## Primer
G = 2 × A (100) + 3 × B (50), predajnica 10 kom.

| Događaj | Stara predajnica | Nova predajnica |
|---|---:|---:|
| početak | 350 | – |
| cena ulaza A ispravljena na 140 | **350** | 430 |
| količina stare 20 | 350, vrednost 7.000 | – |
| normativ B sa 3 na 5 | **350** | 530 |
| artikal ponovo izabran na staroj | 530, vrednost 10.600 | – |

## Dokazi
`RM_DNEVNIK_BIU0_CENA_TARIFA` 112–114 i 612–638; `DNEVNIK_BIU0_CENA_TARIFA`, isti uslovi. Nijedan triger tabela normativa ne menja stavke dokumenata.

## Test na kopiji
Za 20 predajnica uporediti cenu na stavci sa cenom iz procedure na isti datum. Razlika pokazuje kasne izmene.
