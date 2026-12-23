# BR-PRD-007: Red normativa: rad ili trošak zaustavlja preračun

- **Proces / tip dokumenta:** izmena normativa
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Triger pamti samo **poslednju** otkrivenu promenu. Red provere: planska cena, količina, osnov, marže, energija, trošak, rad. Kasnija pobeđuje raniju [pročitano; isti obrazac kao [BR-DOC-002](../line-calculation/BR-DOC-002.md)].
2. Provera za **rad** poredi stari procenat rada sa novim procentom **ostalog troška**, a stari iznos rada sa novim iznosom ostalog troška. Trebalo bi da poredi rad sa radom [pročitano; ime polja to pokazuje].
3. Posledice [sve izvršeno]:
   - ako red ima rad ili ostali trošak, a oni nisu jednaki, **promena količine i planske cene se ne preračunava**. Vrednosti ostaju stare;
   - ručno unet iznos rada odmah postaje 0, ako red nema ostali trošak;
   - iznos ostalog troška unet posle rada odmah postaje 0.
4. Ako red nema ni rad ni trošak, ili su jednaki, sve radi. Energija ne smeta [izvršeno].
5. Kada se istovremeno promene količina i još neko kasnije polje, vrednosti po količini se takođe ne preračunavaju [zaključak iz tačke 1].

## Zaokruživanje
Kao BR-PRD-006.

## Parametri
Nema.

## Primer
Red: planska cena 100, količina 1. Zatim količina 2, pa cena 150.

| Na redu | Vrednost posle količine 2 | Vrednost posle cene 150 |
|---|---:|---:|
| bez rada i troška | 200 | 300 |
| energija 10 % | 200 | 300 |
| rad 20 % | **100** | **100** |
| trošak 5 % | **100** | **100** |
| rad 20 % i trošak 20 % | 200 | 300 |

## Dokazi
`ARTIKAL_NORMATIV_PROIZV_BIU0` 76–101; sporne linije 98 i 100. Isto u `ARTIKAL_NORM_PROIZV_KON_BIU0`, `ARTIKAL_NORMATIV_PROVERA_BIU0`, `ARTIKAL_NORMATIV_TRGOVINA_BIU0` i `ARTIKAL_NORMATIV_TRGOV_KON_BIU0`.

## Test na kopiji
Naći redove sa radom ili troškom gde se `PLANSKA_VRED_BEZ_P` razlikuje od cena × količina.
