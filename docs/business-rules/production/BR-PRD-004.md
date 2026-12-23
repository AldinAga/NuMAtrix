# BR-PRD-004: Normativ u više nivoa i ciklusi

- **Proces / tip dokumenta:** obračun cene po normativu
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Obračun ide **samo jedan nivo**. Poluproizvod se tretira kao običan materijal: uzima se njegova prosečna cena na zalihi, a ne cena njegovog normativa [izvršeno].
2. Ako poluproizvod još nema ulaz, njegov deo cene je 0, bez poruke [izvršeno].
3. Zato poluproizvod mora imati predajnicu pre predajnice gotovog proizvoda, ili istog dana [zaključak].
4. Baza ne sprečava ciklus. Artikal može sadržati sebe, a dva artikla jedan drugog. Nema beskonačne petlje, jer nema silaska u dubinu [izvršeno].

## Zaokruživanje
Kao BR-PRD-001.

## Parametri
Nema.

## Primer
G = 2 × A + 3 × B = 350. V = 1 × G.

| Stanje | Cena V |
|---|---:|
| G nije na zalihi | **0** |
| G na zalihi po 340 | 340 |
| G na zalihi po 340, a G sadrži i V i samog sebe | 340 |

## Dokazi
`P_IZRAC_CENU_GOTOVOG_PROIZVODA` 45–65: nema poziva same sebe. U tabelama nema provere ciklusa.

## Test na kopiji
Naći materijale koji i sami imaju normativ, cikluse, i predajnice u kojima je poluproizvod imao cenu 0.
