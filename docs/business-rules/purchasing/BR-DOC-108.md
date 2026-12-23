# BR-DOC-108: Nabavka u stranoj valuti i kurs

- **Proces / tip dokumenta:** ulaz sa `KURS` u zaglavlju; `P_PRONADJI_KURS`, `P_PREUREDI_KURS`, `P_KURS_POSLEDNJE_NAB_CENE`
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Preračun reda je u [BR-PRC-060](../line-calculation/BR-PRC-060.md): cena u dinarima nastaje pri unosu cene u valuti, po kursu iz zaglavlja u tom trenutku.
2. **Kasnija promena kursa u zaglavlju ne menja redove.** Fakturna cena, carina, PDV, nabavna vrednost i prosek ostaju po starom kursu. Ponovni unos **iste** cene u valuti nema efekta, jer se računa samo pri promeni vrednosti. (izvršeno, oba skupa)
   Ako se posle promene kursa izmeni količina, menja se **cena u valuti**, a dinarska ostaje: sa fakture 50 EUR postaje 49,6610 EUR. (izvršeno, oba skupa)
3. Kurs za datum (`P_PRONADJI_KURS`): prvo kurs partnera za period, ako je parametar 219 = 1; zatim `KURS` za taj dan; ako ga nema, poslednji raniji. Vrsta: 1 kupovni, 2 prodajni, 3 srednji. Pre prvog zapisa rezultat je prazan. (izvršeno, osim kursa partnera koji je pročitan)
4. `KURS` nema kolonu valute. Druge valute su u `KURS_DNEVNIK`, koji ova procedura ne čita. (pročitano)
5. `P_PREUREDI_KURS` masovno upisuje kurs u zaglavlja, račune troška, podele i naloge. Bez praga menja samo prazan ili nulti kurs. Sa pragom menja kurs koji odstupa bar za taj procenat. Redovi robe se ne preračunavaju. (izvršeno za zaglavlja, ostalo pročitano) Uz to:
   - dokumentu u **trećoj valuti** upisuje kurs iz `KURS`, jer ne gleda `VALUTA_ID`;
   - dokumentu za koji kursa nema **briše** postojeći kurs, ako je kod prethodno obrađenog dokumenta prag bio dostignut. Razlika se pamti iz prethodnog reda, pa rezultat zavisi od redosleda.
6. `P_KURS_POSLEDNJE_NAB_CENE` vraća kurs poslednjeg ulaza, uvek iz početnog skupa. U bazi nema pozivaoca. (pročitano)
7. Račun troška ima svoj `KURS` i `IZNOS_RACUNA_U_DRUGOJ_VALUTI`. Triger ih ne koristi: iznos u dinarima upisuje klijent ili korisnik. (pročitano)
8. Kursna razlika između prijema i plaćanja ne ulazi u nabavnu vrednost nijednom rutinom obuhvaćenom ovim zadatkom. (pročitano)

## Zaokruživanje
Kurs 8 decimala, cena 4. Razlika kursa u `P_PREUREDI_KURS` se poredi kao ceo broj procenata.

## Parametri
79, 219. Vrednosti u firmi nisu poznate.

## Primer
Strani dobavljač, 10 komada × 50 EUR, kurs 117,2, carina 10 %, prevoz 1.000 (sve izmišljeno):

| Deo | Iznos |
|---|---:|
| roba 10 × 5.860 | 58.600 |
| carina | 5.860 |
| prevoz, upisan na red | 1.000 |
| **nabavna vrednost = zaliha** | **65.460** (prosek 6.546) |

Kurs zaglavlja zatim promenjen na 118: red i dalje 5.860 po komadu i 65.460. Ponovni unos 50 EUR: bez promene. Količina 11 pa ponovo 10: cena u valuti **49,6610**, dinarska 5.860, a prevoz 1.002,06 umesto 1.000. Unos 51 pa 50 EUR: 5.900 po komadu.

`P_PREUREDI_KURS`, srednji kurs 118 od 1. marta, prag 5 %:

| Dokument | Kurs pre | Kurs posle |
|---|---:|---:|
| mart, valuta 2 | 100 | 118 |
| februar, nema kursa | 117 | **prazno** |
| mart, valuta 3 (njen kurs je 102) | 102 | **118** |

## Dokazi
`P_PRONADJI_KURS` 18–40, 43–87; `P_PREUREDI_KURS` 21–57 (početni), od 369 (konačni), 151–170 i 191–212 (trošak i podela); `P_KURS_POSLEDNJE_NAB_CENE` 9–45. Primeri E8, E13, E16.

## Test na kopiji
Uporediti `FAK_CENA_BEZ_P` sa cena u valuti × kurs zaglavlja na uvoznim prijemima. Naći dokumente treće valute sa kursom evra.
