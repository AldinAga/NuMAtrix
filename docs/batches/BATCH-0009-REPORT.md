# Izveštaj: BATCH-0009, ekrani za svakodnevni rad

**Datum:** 26.12.2026. · **Status:** isporučen, čeka ocenu vlasnika

## Zaključak

Prototip sada ima četiri ekrana na kojima može da se radi: prodaja, narudžbine kupaca, zalihe i kartica artikla. Povezani su, pa prodaja odmah menja stanje i karticu. Svi podaci su izmišljeni. Slike, uputstvo i pitanja: [SVAKODNEVNI-RAD.md](../ux/SVAKODNEVNI-RAD.md).

Ovo je prototip za razgovor, a ne početak produkcijske aplikacije (ADR-0001).

## Zavisnosti

Grana je napravljena od BATCH-0003 (PR 3), koji mora biti spojen pre ove. Pravila zaliha su pročitana iz BATCH-0002 (PR 4), a kod se na njih ne oslanja.

## Provere

Na Linuxu, kroz Wine. Na Windowsu ih GitHub pokreće pri svakoj izmeni PR-a.

| Provera | Rezultat |
|---|---|
| Računanje, zalihe i narudžbine, sa ranijim testovima biblioteka | 154 od 154 |
| Rad na ekranima: kucanje, tasteri, dugmad | 19 od 19 |
| Izgled: svaka stranica, oba brenda, obe teme, oba jezika, dve veličine prozora | 22 od 22 |
| Ponašanje ranijih ekrana | 63 od 63 |
| Nezavisan pregled koda i slika | Dva kruga. Prvi je tražio ispravke, a drugi je prihvatio prototip za pokazivanje vlasniku |

Provere su našle greške koje su ispravljene. Najvažnije:

- ista korpa je mogla da bude i prodata i naručena;
- otvorena narudžbina je mogla da se izgubi bez pitanja;
- roba čuvana za kupca mogla je da se proda, a da narudžbina to ne pokaže;
- na prozoru širine 1024 px tekst u tabelama je bio odsečen.

Poslednjih šest sitnijih nalaza ispravio je i proverio autor, bez trećeg kruga pregleda.

## Ograničenja

- Raspored na ekranu niko od zaposlenih još nije isprobao. To je svrha ovog batch-a.
- Na pravom Windows računaru program još niko nije pogledao, osim automatskih testova.
- Posao je uradila glavna sesija; specijalizovani agenti nisu pokretani, a pregled su radila dva zasebna subagenta.
- Šta prototip nema: [spisak](../ux/SVAKODNEVNI-RAD.md#čega-nema).

## Rizik

Ljudi mogu da protumače prototip kao gotov program. Zato na svakoj stranici piše da su podaci izmišljeni, a kod ostaje u `prototypes/`.

## Sledeći korak

Vlasnik i jedan prodavac prolaze četiri koraka iz uputstva i odgovaraju na osam pitanja. Sledeći predlog: prijem robe, prenos između objekata i povraćaj.
