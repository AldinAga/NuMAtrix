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
   - ručno unet iznos rada ne ostaje ako red nema ni rad ni ostali trošak (postaje 0), ni ako su rad i ostali trošak jednaki (vraća se na iznos iz procenta: V = 100, rad 20 % i trošak 20 %, unos 300: ostaje 120). Ako se rad i ostali trošak razlikuju, uneti iznos ostaje i procenat se računa iz njega (V = 100, rad 20 %, unos 300: ostaje 300, procenat 200) [izvršeno];
   - iznos ostalog troška unet u izmeni ne ostaje: vraća se na iznos iz upisanog procenta troška, a bez procenta postaje 0, i kada je jednak starom iznosu rada. Ostaje samo ako se u istoj izmeni i procenat i iznos troška izjednače sa starim procentom i iznosom rada. Na redu bez rada se tada upisuje i procenat rada −100;
   - ako red ima ostali trošak bez rada, sledeća **bilo koja** izmena upisuje procenat rada −100;
   - ako red ima rad ili trošak, a oni nisu jednaki, uneti iznos energije se ne prihvata: vraća se na iznos iz procenta, a bez procenta na 0;
   - promena osnova na osnovicu 0 prekida upis kada red ima rad ili ostali trošak, a oni nisu jednaki.
4. Ako red nema ni rad ni trošak, ili su jednaki, količina i planska cena se preračunavaju. Energija po procentu tome ne smeta [izvršeno].
5. Pri **unosu** novog reda svi iznosi uneti bez procenta postaju 0 [izvršeno].
6. Iznos energije unet kasnije, ako nije veći od V, postaje 0 pri prvoj sledećoj izmeni bilo kog polja; procenat ostaje, a ukupno se smanjuje [izvršeno u svih pet tabela]. Iznos rada ostaje i posle sledećih izmena dok se razlikuje od iznosa ostalog troška (15 ostaje 15, procenat −85) [izvršeno].
7. Kada se istovremeno promene količina i još neko kasnije polje, vrednosti po količini se takođe ne preračunavaju [zaključak iz tačke 1].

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

Iznosi, V = 100 osim gde piše drugačije:

| Unos | Posledica |
|---|---|
| trošak 5 % bez rada, zatim promena `REDOSLED` | procenat rada −100 |
| iznos troška 15 na redu bez rada | trošak 0, procenat rada −100 |
| rad 20 % (iznos 120), uneti iznos troška 120, bez procenta | trošak 0 |
| trošak 5 %, uneti iznos troška 300 | trošak 105 |
| red sa radom 20 %, iznos energije 15 | energija 0 |
| V = 200, rad 20 %, energija 10 %, uneti iznos energije 300 | energija 220 |
| V = 220, iznos energije 15; zatim promena `REDOSLED` | ukupno 235; zatim **220** |

## Dokazi
`ARTIKAL_NORMATIV_PROIZV_BIU0` 76–101; sporne linije 98 i 100; 172–188 i srodne (iznos i procenat). Isto u `ARTIKAL_NORM_PROIZV_KON_BIU0`, `ARTIKAL_NORMATIV_PROVERA_BIU0`, `ARTIKAL_NORMATIV_TRGOVINA_BIU0` i `ARTIKAL_NORMATIV_TRGOV_KON_BIU0`.

## Test na kopiji
Naći redove sa radom ili troškom gde se `PLANSKA_VRED_BEZ_P` razlikuje od cena × količina.
