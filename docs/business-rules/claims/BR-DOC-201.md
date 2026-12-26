# BR-DOC-201: Količina povraćaja, znak i povraćaj iz prošle godine

- **Proces / tip dokumenta:** povraćaj kupca, tip 4 (konačni i početni skup)
- **Status:** HYPOTHESIS (kod pročitan; primer izvršen na praznoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan; pitanja su u [PITANJA](../PITANJA-BATCH-0006.md)
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Vraćena količina se ne poredi sa prodatom. Može se vratiti više nego što je prodato i isti komad više puta (izvršeno).
2. `VRACENA_KOL` postoji na stavci u oba skupa. Nijedna rutina je ne puni i ne proverava; prikazuju je samo pogledi (pročitano). `MAX_POVRACAJ_REMITENDA` u uslovima prometa ne čita nijedna rutina (pročitano).
3. Znak pri **izmeni** količine daje [BR-DOC-006](../line-calculation/BR-DOC-006.md): `IZLAZ` = −|`IZLAZ`| ako su `IZ_PROSLE_GODINE` = 0 i `ZAGLAVLJE.STORNO` = 0. Vrednost 1 ili prazna (NULL) u bilo kom od ta dva polja isključuje promenu znaka (izvršeno).
4. Znak pri **unosu** reda se ne menja. Red unet odmah sa `IZLAZ` = 2 ostaje +2 i umanjuje zalihu kao prodaja, sve dok se ne promeni `IZLAZ`. PDV je 0 samo do prve izmene cene ili rabata; tada postaje **pozitivan**, kao kod prodaje. Izmena napomene ili nabavne cene ga ne pokreće. I red unet odmah sa ispravnim `IZLAZ` = −2 ima PDV 0, uz vrednost −200 (izvršeno, oba skupa).
5. `IZ_PROSLE_GODINE` = 1: znak se ne menja ni pri izmeni. Pozitivan `IZLAZ` se obračunava kao prodaja, sa pozitivnim PDV-om (izvršeno). Komentar kolone navodi pravilo: povraćaj iz tekuće godine stornira količine i vrednosti, a iz ranijih godina se knjiži redovno (pročitano). Isključena promena znaka zato izgleda namerno (zaključak). Da li je takvo knjiženje ispravno, pitanje je za računovođu.
6. Isti komentar kaže da podrazumevana vrednost treba da bude „da“, a stvarna podrazumevana vrednost je 0 (izvršeno). Oznaku baza ne izvodi iz datuma prodaje (pročitano).
7. Količina upisana u `ULAZ` na tipu 4 povećava zalihu, ali su prodajna vrednost, nabavna vrednost i PDV reda 0 (izvršeno). Kod za izlaz računa samo po `IZLAZ`.
8. Uticaj na zalihu i prosek: [BR-INV-001](../stock-valuation/BR-INV-001.md) i [BR-INV-002](../stock-valuation/BR-INV-002.md).
9. Pogledi `ERR_DNEVNIK_VRACEN_IZL` i `ERR_RM_DNEVNIK_VRACEN_IZL` prikazuju svaku stavku sa `IZLAZ` < 0 ili prodajnom vrednošću < 0 uz `RELATIVNO` = 0, za bilo koji tip dokumenta. Povraćaj sa pogrešnim, pozitivnim znakom se u njima ne vidi (izvršeno). Ostalo: [err-views](../../database/err-views.md), N21.
10. Tipovi 55 do 58 su u kodu posebno označeni kao povraćaj iz ranijih godina, a znak im se ne menja bez obzira na `IZ_PROSLE_GODINE` ([BR-DOC-006](../line-calculation/BR-DOC-006.md)) (izvršeno, oba skupa). Kod 55 i 57 PDV je posle izmene cene pozitivan (izvršeno, oba skupa).
    Komentari u bazi se ne slažu oko smera: u robnim trigerima cene 55 i 57 su povraćaj ulaza (dobavljaču), a 56 i 58 povraćaj izlaza (kupca); u nekim `*_DNEVNIK_FIN` trigerima je obrnuto. Rok plaćanja i knjige ih tretiraju po prvom značenju (pročitano). Koji tip firma koristi za povraćaj kupca nije poznato (nije u bazi).

## Zaokruživanje
Količina je na 4 decimale. Nema dodatnog zaokruživanja.

## Parametri
Nema. `IZ_PROSLE_GODINE` i `STORNO` su polja zaglavlja.

## Primer
Stanje 6 komada, cene 100 / 120, nabavna 60. Povraćaj tipa 4:

| Radnja | `IZLAZ` | Prodajna bez PDV | PDV | Stanje posle |
|---|---:|---:|---:|---:|
| unos sa `IZLAZ` = 2 | **2** | 200 | 0 | **4** |
| zatim izmena napomene | 2 | 200 | 0 | 4 |
| zatim izmena `IZLAZ` = 3 | −3 | −300 | −60 | 9 |
| prošla godina = 1, izmena `IZLAZ` = 2 | **2** | 200 | 40 | **4** |
| prošla godina = 1, izmena `IZLAZ` = −2 | −2 | −200 | −40 | 8 |
| izmena `ULAZ` = 2 | 0 | 0 | 0 | 8 |

Osim drugog i trećeg reda, svaki red počinje od stanja 6.

PDV na redu unetom sa `IZLAZ` = 2: cena promenjena na 90 daje vrednost 180 i PDV **+36**; rabat 10 % isto daje PDV **+36**.

Prodato 3, vraćeno 50: prihvaćeno. Stanje raste sa 18 na 68.

## Dokazi
`DNEVNIK_BIU0_RACUN` 118, 120–121 (oznaka tipova 55 i 57), 149–151, 229–238; `RM_DNEVNIK_BIU0_RACUN` 118, 222–230; `P_PRONADJI_ID_VRSTE_DOKUMENTA`; `ERR_DNEVNIK_VRACEN_IZL` 56–63. `VRACENA_KOL` se pojavljuje samo u pogledima. Smer tipova 55 do 58: komentari u `DNEVNIK_BIU0_CENA_TARIFA` i `RM_` parnjaku, suprotno u `RM_DNEVNIK_FIN_AIU0_CENA_TARIFA`; rok plaćanja `ZAGLAVLJE_AIU0`.

## Test na kopiji
Naći stavke tipa 4 i 55 do 58 sa `IZLAZ` > 0 ili `ULAZ` <> 0. Za svaki povezani povraćaj uporediti zbir vraćenog i prodatog po artiklu. Prebrojati povraćaje sa `IZ_PROSLE_GODINE` = 1 i njihove znakove.
