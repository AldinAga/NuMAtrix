# BR-PRC-022: Cena iz cenovnika za zaduženje kontakta

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-022 |
| Proces / tip dokumenta | `KONTAKT_ZADUZENJE_OBRACUN` |
| Parametri | 171, 172, 186, 307 (u okidaču) |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

`P_NADJI_CENU_PO_CENOVNIKU` ponavlja pravilo cenovnika (BR-PRC-008 i 009), bez akcija i bez cene iz stanja. Koristi je samo okidač obračuna zaduženja kontakta, sa `RM_` cenovnicima i datumom `OD_DATUMA`.

Razlike u odnosu na BR-PRC-008:

- `PP_OBJEKAT_CENOVNIK` se ne čita;
- redosled je samo po datumu, bez broja cenovnika;
- kurs se nikada ne učita, pa cena u stranoj valuti ostaje nepreračunata;
- za zaduženje kontakta parametar 186 i `PP_OBJEKAT` **nemaju učinak**: objekat se čita dva puta u istu promenljivu, a promenljiva objekta kupca ostaje NULL. Grana bi radila samo pri pozivu preko zaglavlja, koji nijedna rutina baze ne koristi.

Okidač traži cenu samo kada se `ARTIKAL_ID` **menja sa jedne vrednosti na drugu**. Pri unosu novog reda stara vrednost je NULL, uslov nije ispunjen i cena se ne traži.

Ako cena nije nađena, rezultat je 0 ili NULL.

## Zaokruživanje

Procedura ne zaokružuje. Okidač zaokružuje konačno zaduženje na broj decimala iz parametra 307.

## Dokazi

`P_NADJI_CENU_PO_CENOVNIKU`, linije 57–64 (zaduženje), 164–706 (izbor), 710–723 (valuta); promenljiva kursa se pojavljuje samo u deklaraciji i u linijama 714–723. 75–86 (parametar 186). `KONTAKT_ZADUZENJE_OBRACUN_BIU0`, linija 9 (uslov) i 19 (poziv sa zaglavljem 0).

## Primer

| Cenovnik | Kurs | Rezultat | Po BR-PRC-010 |
|---|---|---|---|
| 100 u stranoj valuti | 117,2 | **100,0000** | 11.720,0000 |

## Test koji potvrđuje pravilo na kopiji

Proveriti da li se tabela koristi. Ako da, uneti obračun sa cenovnikom u stranoj valuti.

## Napomene i sumnje

Sumnje D-25, D-29 i D-30. Primer je izvršen pozivom preko zaglavlja, ne preko zaduženja.
