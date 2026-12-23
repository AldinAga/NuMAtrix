# BR-PRD-011: Utrošak materijala uz predajnicu

- **Proces / tip dokumenta:** predajnica i izdavanje materijala
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. **Baza ne razdužuje materijal kada se upiše predajnica.** Upis menja samo zaglavlje i stavku predajnice; nijedna od ostalih tabela nema nov red [izvršeno, prebrojane sve tabele]. Zbirna tabela zaliha se ažurira posebno ([BR-INV-008](../stock-valuation/BR-INV-008.md)).
2. Utrošak mora da bude poseban izlazni dokument. Pretpostavka: pravi ga klijent, jer podešavanja prenosa imaju oznake `PRENOS_PO_NORMATIVIMA`, `PRENOS_PO_NORMATIVIMA_ELEMENATA` i `NORMATIVI_SE_VEZU_ZA_INT_OBJ`. Nijedna rutina baze ih ne koristi za obračun [pročitano].
3. Oznake osnovni i pomoćni materijal i usluga po komentaru određuju šta se skida sa zaliha. Baza ih za to ne koristi [pročitano]; usluga utiče samo na cenu.
4. **Poređenje planiranog i stvarnog utroška ne postoji u bazi** [pročitano]. Ako je izdato više nego što je u normativu, razlika nestaje iz zalihe, ali ne ulazi u cenu proizvoda [izvršeno].
5. Predajnica i izdavanje mogu imati različitu cenu istog materijala: predajnica koristi prosek iz stavki na dan, a izdavanje cenu po [BR-INV-006](../stock-valuation/BR-INV-006.md) [zaključak].
6. Baza ne proverava da li materijala ima dovoljno (videti [BR-INV-003](../stock-valuation/BR-INV-003.md)).

## Zaokruživanje
Nema.

## Parametri
264 za cenu predajnice. Parametar koji određuje utrošak nije nađen u bazi.

## Primer
Početna zaliha: A 100 × 100 i B 100 × 50 = 15.000. Predajnica 10 kom G po 350 = 3.500.

| Izdato | Zaliha materijala | Proizvod | Zbir | Razlika |
|---|---:|---:|---:|---:|
| ništa | 15.000 | 3.500 | **18.500** | +3.500: isti materijal vredi dva puta |
| A 20, B 30 (po normativu) | 11.500 | 3.500 | 15.000 | 0 |
| A 25, B 30 | 11.000 | 3.500 | **14.500** | −500: 5 × A bez cene u proizvodu |

Zbir je izračunat iz stavki dokumenata, količina × nabavna cena.

## Dokazi
Trigeri `RM_DNEVNIK` i `RM_ZAGLAVLJE`; spisak rutina koje pominju normative je u [README](README.md#mapa-objekata). `PRENOS_VARIJANTA`: komentari kolona. `P_DODELI_NAZIVE_U_PRENOSU_DOK` samo dodeljuje nazive.

## Test na kopiji
Snimiti kroz klijenta jednu predajnicu i videti koji se dokumenti otvaraju. Uporediti ukupno izdat materijal i količinu po normativu za jedan mesec.
