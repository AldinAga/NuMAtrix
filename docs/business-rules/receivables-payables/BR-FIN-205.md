# BR-FIN-205: Kompenzacija

- **Proces / objekti:** `ZAGLAVLJE_KOMPENZACIJA`, pogledi `KOMPENZACIJA`, `KOMPENZACIJA_DNEVNIK` i `RM_` parnjaci
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Kompenzacija je dokument sa zaglavljem; svaki red ima stranu poverioca i stranu dužnika: opis dokumenta, datum, dospeće, iznos i ID dokumenta koji se kompenzuje. [pročitano]
2. Prepoznaje se po vrsti dokumenta upisanoj u pogled: **769** u konačnom skupu, **768** u početnom. [izvršeno]
3. Baza ne proverava [izvršeno]:
   - da je zbir poverioca jednak zbiru dužnika;
   - da iznos ne prelazi otvoreni dug;
   - da dokument sa ID-jem postoji;
   - da isti dokument nije već kompenzovan.
4. Kompenzacija ne pravi redove naloga i ne zatvara stavke. [izvršeno] To radi klijent ili korisnik. [nije u bazi]
5. Dokument kompenzacije se ne može obrisati dok ima redove. [izvršeno]
6. Kurs je polje reda; preuređenje kursa ga traži po datumu **unosa** reda, ne po datumu dokumenta ([BR-FIN-208](BR-FIN-208.md)). [izvršeno]
7. `KOMPENZACIJA_DNEVNIK` prikazuje sve redove, bez filtera po vrsti i bez ID-jeva kompenzovanih dokumenata. [pročitano]

## Zaokruživanje
4 decimale, bez obračuna.

## Parametri
Nema.

## Primer
Izvršeno: red sa poveriocem 1.000 i dužnikom 700 je prihvaćen, kao i drugi red za isti dokument sa iznosom 999.999. U nalogu nema nijednog reda.

Očekivano knjiženje jedne ispravne kompenzacije od 700 (zaključak, nije u bazi, konta izmišljena): potraživanje od kupca 1.000 i obaveza prema dobavljaču 700.

| Konto | Duguje | Potražuje | Stanje posle |
|---|---|---|---|
| dobavljač | 700 | – | 0 |
| kupac | – | 700 | 300 |
| **Zbir** | **700** | **700** | |

## Dokazi
Pogled `KOMPENZACIJA` 84, `RM_KOMPENZACIJA` 84, `KOMPENZACIJA_DNEVNIK` 29–56. Tabela ima samo triger za ID i strani ključ na zaglavlje. Razlika tabela: podrazumevani datum dokumenta poverioca postoji samo u početnoj.

## Test na kopiji
Po dokumentu kompenzacije uporediti zbirove dve strane međusobno i sa redovima naloga koji imaju taj `ZAGLAVLJE_ID`.
