# BR-DOC-206: Serijski broj kao dokaz porekla robe

- **Proces / tip dokumenta:** prodaja, povraćaj, servis
- **Status:** HYPOTHESIS (kod pročitan; primer izvršen na praznoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan; pitanja su u [PITANJA](../PITANJA-BATCH-0006.md)
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Serijski broj se vodi na tri mesta: šifarnik `ARTIKAL_SERIJSKI_BROJ` (50 znakova), stavke `DNEVNIK_S_BR` (tekst od 25 znakova) i `DNEVNIK_UPOTREBA.SERIJSKI_BROJ_ID`.
2. Broj duži od 25 znakova staje u šifarnik, ali ne i u `DNEVNIK_S_BR` (izvršeno).
3. Na stavci povraćaja baza prihvata broj koji nikada nije prodat i kog nema u šifarniku (izvršeno).
4. `VW_SERIJSKI_BROJ` sabira ulaz i izlaz po objektu, artiklu i broju, samo iz početnog skupa. Povraćaj sa `IZLAZ` = −1 podiže stanje broja za 1 (izvršeno).
5. Ako se isti broj za isti artikal unese dva puta, triger drugi red briše bez poruke (izvršeno).
6. `OBAVEZAN_SERIJSKI_BROJ` na vrsti dokumenta i `IMA_SERIJSKE_BROJEVE` na artiklu nisu uslov ni u jednom trigeru stavke prodaje (pročitano). Proveru možda radi klijent (nije u bazi).
7. Kupac i datum prodaje se mogu dobiti samo preko dokumenta na koji pokazuje red u `DNEVNIK_S_BR`.
8. **Upotreba.** Brojači: šifarnik 920, `DNEVNIK_S_BR` i `RM_DNEVNIK_S_BR` 0, `DNEVNIK_UPOTREBA` i `RM_DNEVNIK_UPOTREBA` 0. Brojevi su dodeljivani u šifarniku, a preko ovih brojača nisu upisivani na dokumente. Preko serijskog broja se zato verovatno ne može naći prodaja (zaključak).

## Zaokruživanje
Nema.

## Parametri
Nema parametara. Polja: `IMA_SERIJSKE_BROJEVE`, `OBAVEZAN_SERIJSKI_BROJ`.

## Primer
Povraćaj sa brojem `NEPOZNAT`, `ULAZ` 0, `IZLAZ` −1: prihvaćen. Pogled daje ulaz 0, izlaz −1, stanje **1**, iako broj nikada nije prodat. Dva unosa broja `SN-1` za artikal 1: ostaje 1 red.

## Dokazi
`ARTIKAL_SERIJSKI_BROJ_BRIS_DUPL` 6–11; `VW_SERIJSKI_BROJ` 9–14; tabele `DNEVNIK_S_BR` i `RM_DNEVNIK_S_BR`; `data/catalog/tables.csv`.

## Test na kopiji
Prebrojati redove sa serijskim brojem na prodajnim dokumentima. Izvesti nekoliko od 920 brojeva (bez kupaca) i videti kojoj vrsti artikla pripadaju.
