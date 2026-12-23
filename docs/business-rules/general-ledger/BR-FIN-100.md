# BR-FIN-100: Broj finansijskog naloga

- **Proces / tip dokumenta:** konačni i početni nalog, planski nalog
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Broj se dodeljuje samo kada je `BROJ` = 0, pri unosu ili pri izmeni. Izostavljena kolona daje 0. (`izvršeno`)

1. Ako je `OBJEKAT_ID` > 0: broj = najveći `BROJ` iste grupe **i istog objekta** + 1.
2. Inače: broj = najveći `BROJ` iste grupe, **preko svih objekata**, + 1.
3. Kada nema prethodnog naloga, broj je 1.
4. Kada je nalog prvi za grupu i objekat (tačka 1) i parametar 285 je uključen, a vrsta dokumenta 182 (konačni) odnosno 183 (početni) ima `BR_DOK_NE_FORMIRATI_PO_OBJEKTU` = 0 ili takva vrsta ne postoji (NULL deluje kao 1, pa je broj tada 1; `izvršeno`):
   - korak K = `OBJEKAT.POCETNI_BROJ_DOKUMENTA` ako je veći od 1, inače brojčana vrednost parametra;
   - ako je `BROJ_OBJEKTA` > 0: broj = `BROJ_OBJEKTA` × K + 1;
   - ako je `BROJ_OBJEKTA` = 0 ili NULL: broj je 10000 kada je brojčana vrednost parametra 0, inače 1.

Isto pravilo za dokumente je u [document-numbering](../../database/document-numbering.md).

| Pitanje | Odgovor | Dokaz |
|---|---|---|
| Godina | ne učestvuje; niz se nastavlja u novoj godini iste baze | `izvršeno` |
| Broj upisan ručno | prihvata se bez provere, i dupli | `izvršeno` |
| `BROJ` izričito NULL | ostaje NULL | `izvršeno` |
| Brisanje poslednjeg naloga | broj se ponovo dodeljuje | `izvršeno` |
| Brisanje u sredini | rupa ostaje | `izvršeno` |
| Promena grupe | broj se ne menja | `izvršeno` |
| Dva istovremena unosa | oba dobijaju isti broj; nema jedinstvenog ključa | `izvršeno` |
| `OZNAKA`, `PREFIKS`, `SUFIKS` grupe | ne ulaze u broj; prikaz u pogledu je oznaka grupe, crtica, broj | `pročitano` |

**Planski nalozi** (`FIN_NALOG_PLAN`, `RM_FIN_NALOG_PLAN`) koriste istu proceduru. Ona čita najveći broj iz **običnih** naloga, pa više planskih naloga dobija isti broj. (`izvršeno`)

## Zaokruživanje
Nema iznosa. Broj je 32-bitni ceo broj.

## Parametri
285 (logička i brojčana vrednost). Parametar 145 prenosi broj u konačni nalog: [BR-FIN-101](BR-FIN-101.md).

## Primer
Grupa 1, bez parametra 285 (`izvršeno`, isto u oba skupa):

| Korak | Ulaz | Broj |
|---:|---|---:|
| 1 | bez objekta | 1 |
| 2 | bez objekta | 2 |
| 3 | objekat 7 | **1**, isti kao u koraku 1 |
| 4 | bez objekta | 3 |
| 5 | obrisan 3, novi bez objekta | 3 |
| 6 | datum 2.1.2027. posle ručno unetog broja 4 | 5 |

Parametar 285, prvi nalog (`izvršeno`):

| Brojčana vrednost | `BROJ_OBJEKTA` | Početni broj objekta | Broj |
|---:|---:|---:|---:|
| 1.000 | 3 | 1 | 3001, zatim 3002 |
| 1.000 | 4 | 500 | 2001 |
| 0 | 0 | 1 | 10000 |
| 0 | 3 | 1 | 1 |
| 1.000 | 0 | 1 | 1 |
| NULL | 3 | 1 | **NULL** |

`BROJ_OBJEKTA` dodeljuje triger po vrsti objekta, pa dva objekta različite vrste mogu imati isti broj i isti niz naloga. (`pročitano`)

## Dokazi
`P_DODELI_BR_FIN_NALOGA` 14–29, 44–87, 90–119; `FIN_NALOG_BU0`, `RM_FIN_NALOG_BI0`, `FIN_NALOG_PLAN_BU0`, `RM_FIN_NALOG_PLAN_BI0` linija 6–10; `OBJEKAT_AIU0`.

## Test na kopiji
Prebrojati grupe (`FIN_GRUPA_NALOGA_ID`, `OBJEKAT_ID`, `BROJ`) i (`FIN_GRUPA_NALOGA_ID`, `BROJ`) sa više od jednog naloga, i naloge sa `BROJ` NULL. Pročitati 285 i oznaku na vrstama 182 i 183.
