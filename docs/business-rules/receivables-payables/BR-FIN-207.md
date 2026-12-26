# BR-FIN-207: Izbor kursa

- **Proces / objekti:** `P_PRONADJI_KURS`, `KURS`, `KURS_DNEVNIK`, `POSLOVNI_PARTNER_KURS`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
Ulaz: datum, vrsta kursa (1 kupovni, 2 prodajni, 3 srednji), partner. Redosled:

1. **Kurs partnera**, ako je partner > 0, parametar 219 = 1 i kurs važi na datum (granice su uključene) i veći je od 0. Tada se vrsta kursa zanemaruje. [izvršeno]
2. Kurs iz `KURS` **na taj datum**, tražena vrsta. Vraća se i kada je 0. [izvršeno]
3. Poslednji raniji kurs, bez granice starosti. [izvršeno: 12. 5. važi i za 31. 12.]
4. Ako ranijeg nema, ili vrsta nije 1–3: NULL. Izuzetak: uz 219 = 1, partner > 0 i vrstu 3, kada partner na taj datum nema svoj kurs veći od 0 (nema reda, period ne važi ili je kurs 0), a opšteg kursa nema, rezultat je **0** umesto NULL. Za vrste 1 i 2 ostaje NULL. [izvršeno]

Važne osobine:
- `KURS` nema valutu. Procedura zato poznaje samo jednu drugu valutu. Kursevi po valuti su u `KURS_DNEVNIK`, koji ona ne čita. [pročitano; posledica izvršena]
- Dva kursa za isti datum nisu zabranjena. Koji će biti uzet nije određeno. [izvršeno za unos; izbor je pročitan]
- Više kurseva partnera u istom periodu: isto. [pročitano]
- Proceduru u bazi zove samo `P_PREUREDI_KURS` i `PREUREDI_KURS_KOMPENZACIJE`. Kurs novog dokumenta verovatno upisuje klijent (pretpostavka).

## Zaokruživanje
Nema. Kurs ima 8 decimala.

## Parametri
219 = 1: koristi se kurs partnera.

## Primer
Kursevi: 8. 5. 116,8 / 117,6 / 117,2; 12. 5. 117 / 118 / 117,5. Partner ima 120 za maj.

| Datum | Vrsta | Partner, 219 | Rezultat |
|---|---|---|---|
| 10. 5. | 1 / 2 / 3 | – | 116,8 / 117,6 / 117,2 |
| 10. 5. | 4 | – | NULL |
| 1. 5. | 3 | – | NULL |
| 1. 5, partner bez svog kursa | 1 / 2 / 3 | da, 1 | NULL / NULL / **0** |
| 31. 12. | 3 | – | 117,5 |
| 10. 5. | 1 / 2 / 3 | da, 1 | 120 / 120 / 120 |
| 10. 6. | 3 | da, 1 | 117,5 |
| 10. 5. | 3 | da, 0 | 117,2 |

## Dokazi
`P_PRONADJI_KURS` 18–40 (partner), 43–66 (tačan datum), 67–87 (raniji). `P_KURS_POSLEDNJE_NAB_CENE` vraća kurs sa ulaznog dokumenta i pripada obračunu cene, ne ovoj oblasti.

## Test na kopiji
Prebrojati datume sa više redova u `KURS`, kurseve 0 i dokumente čiji je kurs različit od rezultata procedure. Pročitati 219.
