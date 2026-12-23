# BR-PRD-010: Predajnica: šta se menja naknadno

- **Proces / tip dokumenta:** ulaz gotovih proizvoda
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Cena se računa **kada se izabere artikal** na stavci **ili kada se `ARTIKAL_POD_ID` promeni** na vrednost veću od 0. Posle toga je baza ne menja kada se promeni [izvršeno]:
   - nabavna cena materijala;
   - normativ;
   - količina na predajnici (menja se vrednost; cena sa porezom se ponovo računa iz cene bez poreza, uz razliku na četvrtoj decimali ako su stope iste);
   - datum dokumenta.
2. Sledeća predajnica koristi nove podatke, pa dve predajnice istog proizvoda istog dana mogu imati različitu cenu [izvršeno].
3. Ponovni izbor artikla računa novu cenu: treba izabrati drugi artikal pa vratiti prvi, ili promeniti `ARTIKAL_POD_ID` [izvršeno]. Ako materijal i proizvod nemaju istu stopu, a međuartikal ima istu tarifu kao proizvod, ponovni izbor daje drugačiju nabavnu cenu nego nova stavka, do sledeće promene količine (BR-PRD-009, tačka 2) [izvršeno].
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

- `ARTIKAL_POD_ID`: cena 160 za 2 jedinice materijala, normativ promenjen na 3. Posle upisa `ARTIKAL_POD_ID` = 5 na staroj stavci cena je 240, vrednost 2.400.
- Različite stope (materijal 10 %, proizvod 30 %): nova stavka 375; posle ponovnog izbora preko artikla iste tarife 317,3077. Kasnija promena količine na stavci sa cenom 375 menja cenu sa porezom sa 412,50 na 487,50.

## Dokazi
`RM_DNEVNIK_BIU0_CENA_TARIFA` 112–114 (113: `ARTIKAL_POD_ID`) i 612–638; `DNEVNIK_BIU0_CENA_TARIFA`, isti uslovi. Nijedan triger tabela normativa ne menja stavke dokumenata.

## Test na kopiji
Za 20 predajnica uporediti cenu na stavci sa cenom iz procedure na isti datum. Razlika pokazuje kasne izmene.
