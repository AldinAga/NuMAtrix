# BR-FIN-204: Likvidatura i nalog za prenos

- **Proces / objekti:** `ZAGLAVLJE_LIKVIDATURA`, `VIRMAN`, `VIRMAN_SVRHA`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Likvidatura je zasebno zaglavlje sa partnerom, dospećem, svrhom i `IZNOS_ZA_UPLATU`, i vezom na dokument preko `ZAGLAVLJE_ID`. Veza nema strani ključ. [izvršeno]
2. Jedino što baza radi je dodela broja kada je broj prazan, a objekat veći od 0. Broj traži u pogrešnoj tabeli: vidi [document-numbering, D-1 do D-3 i D-7](../../database/document-numbering.md).
3. Iznos za uplatu i dospeće se ne preuzimaju sa dokumenta ni sa partnera. [izvršeno]
4. Virman može da pokazuje na likvidaturu (`ZAGLAVLJE_LIKVIDATURA_ID`) i na dokument, bez provere. Više virmana za istu likvidaturu je dozvoljeno. [izvršeno]
5. Oznaka `OBRADJEN` na virmanu ne menja likvidaturu, dokument ni nalog. Likvidatura se može obrisati iako ima virmane. [izvršeno]
6. Odobravanje (ko je likvidirao, zaključavanje) nema proveru u bazi. [pročitano]

## Zaokruživanje
`VIRMAN.IZNOS` je na 2 decimale (100,005 → 100,01), `IZNOS_ZA_UPLATU` na 4. Zbir virmana zato može da odstupi od likvidature.

## Parametri
Samo za broj dokumenta (285, vidi document-numbering).

## Primer
Likvidatura sa partnerom čiji je rok 30, dokument 10. 5: iznos 0, dospeće 10. 5. ostaje. Dva virmana po 100,01 i jedan za likvidaturu 999, koja ne postoji: sva tri prihvaćena.

## Dokazi
`ZAGLAVLJE_LIKVIDATURA_AIU0` 14–47 i `RM_` parnjak (razlika: jedan argument manje u pozivu, linija 39). `VIRMAN` ima samo triger za ID. Jedina procedura koja menja likvidaturu je preuređenje kursa ([BR-FIN-208](BR-FIN-208.md)).

## Test na kopiji
Naći dokumente sa više virmana i virmane čiji zbir prelazi vrednost dokumenta.
