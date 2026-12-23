# BR-FIN-202: Plaćanje računa, novčanice i rate

- **Proces / objekti:** `PLACANJE_RACUNA`, `PLACANJE_RACUNA_NOVCANICE`, `PLACANJE_TEKUCI_RACUN`, `PLACANJE_BON`, `PLACANJE_INT_KARTICA`, `CEK`, `PLATNA_KARTICA`, `OSTALA_PLACANJA`, `DNEVNIK_PLACANJE`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Jedan red `PLACANJE_RACUNA` drži ukupan iznos i podelu na 14 iznosa po sredstvu plaćanja (gotovina, ček, kartica, virman, avans, bonovi i drugo), uplaćeno i kusur. Baza ih **ne sabira i ne proverava**. Kusur ne računa. [izvršeno]
2. Isti račun može da se plati više puta, i preko iznosa. Ne postoji veza na iznos dokumenta. [izvršeno]
3. `UPLACENI_AVANS` sa brojem dokumenta avansa se ne proverava: dokument ne mora da postoji. [izvršeno]
4. `PLACANJE_RACUNA` i `RM_PLACANJE_RACUNA` obe imaju strani ključ na **početno** zaglavlje. Plaćanje dokumenta koji postoji samo u konačnom skupu se odbija. [izvršeno za `PLACANJE_RACUNA`]
5. Novčanice, jedini obračun u ovoj grupi: `IZNOS = apoen × BROJ_NOVCANICA`, ako su i novčanica i broj veći od 0. Ručno upisan iznos se prepisuje. [izvršeno]
   - Broj 0 ili negativan: ostaje **stari iznos**. [izvršeno]
   - Novčanica ne postoji u šifarniku: iznos 0. [izvršeno]
   - `IZNOS_VRACENO` se ne računa. [izvršeno]
   - Valuta apoena se ne preračunava, a zbir se ne poredi sa plaćanjem. [pročitano]
6. `DNEVNIK_PLACANJE` čuva plan rata. Iznos rate i ostatak duga ne računa baza; dokument ne mora da postoji. [izvršeno]
7. Kartice, čekovi i ostala plaćanja imaju polja za nalog i dokument kojim su realizovani. Baza ih ne popunjava i ne proverava. [pročitano]
8. Plaćanje ne pravi red u nalogu i ne menja dokument. [pročitano]
9. **Zapis za sinhronizaciju:** brisanje reda iz `PLACANJE_RACUNA` i iz `PLACANJE_TEKUCI_RACUN` beleži se pod imenom `PLACANJE_BON`. Ako za taj broj već postoji zapis o bonu, brisanje se uopšte ne beleži. [izvršeno]

## Zaokruživanje
Apoen se čita na 2 decimale, proizvod se čuva na 4.

## Parametri
Nema.

## Primer
| Ulaz | Rezultat |
|---|---|
| iznos 1.000, gotovina 100, kartica 50 | prihvaćeno; uplaćeno 0, kusur 0, razlika 850 bez poruke |
| 3 × 1.000, ručni iznos 9, vraćeno 1 × 500 | iznos 3.000, vraćeno **0** |
| zatim apoen 500 | 1.500 |
| zatim broj 0 | **1.500** |
| 1.000 u 3 rate | iznos rate 0, ostatak 0 |
| brisanje plaćanja 2 i kartice 5 | dva zapisa: `PLACANJE_BON` 2 i `PLACANJE_BON` 5 |

## Dokazi
`PLACANJE_RACUNA_NOVCANICE_BIU1` 6–31; `PLACANJE_RACUNA_AIU0`, `_BD0` 5; `PLACANJE_TEKUCI_RACUN_BD0`; `P_UPISI_IZMENU_ZA_SINHR` (zapis se dodaje samo ako par tabela i ID ne postoji); strani ključevi `FK_PLACANJE_RACUNA_1` i `FK_RM_PLACANJE_RACUNA_2`. `RM_PLACANJE_RACUNA` nema triger za sinhronizaciju, a novčanice nemaju `RM_` par.

## Test na kopiji
Za svako plaćanje uporediti `IZNOS` sa zbirom sredstava i sa vrednošću dokumenta. Naći plaćanja bez dokumenta i dokumente plaćene više puta.
