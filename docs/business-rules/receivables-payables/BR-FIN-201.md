# BR-FIN-201: Dospeće potraživanja i obaveze

- **Proces / objekti:** zaglavlje dokumenta, `DATUM_PLACANJA`, `ROK_PLACANJA`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
Odakle dolazi rok u danima opisuje [BR-PRC-019](../price-selection/BR-PRC-019.md), a razlike dva skupa [rm-twins, R-06](../../database/rm-twins.md). Ovde je samo ono što važi za potraživanje.

1. Pri promeni partnera, ako rok nije stigao iz akcije (parametar 123), zaglavlje uzima rok sa partnera, a zatim sa objekta partnera, pa objekat ima prednost. [izvršeno; veza sa 123 pročitana]
   - Svaki od ta dva nivoa se primenjuje kada je na njemu **bar jedan** rok, kupca ili dobavljača, veći od 0. Tada se upisuje rok koji odgovara smeru dokumenta, **i kada je 0**. Objekat koji ima samo rok dobavljača zato briše rok kupca sa partnera. [izvršeno, oba skupa]
   - U konačnom skupu rok sa partnera tada može biti i negativan, jer se dospeće računa od datuma dokumenta partnera. [izvršeno]
2. Od kog datuma se računa dospeće: [izvršeno]

   | Dokument | Rok daje | Konačni | Početni |
   |---|---|---|---|
   | izlazni | partner | datum dokumenta partnera | datum dokumenta |
   | izlazni | objekat partnera | datum dokumenta | datum dokumenta |
   | ulazni | partner ili objekat partnera | datum dokumenta partnera | datum dokumenta partnera ako je upisan **njegov broj**; inače datum otpremnice ako je upisan **broj otpremnice**; bez oba broja rok i dospeće se ne upisuju |

   Konačni zatim preračunava rok kao razliku dospeća i datuma dokumenta. Kada se menja samo rok, konačni računa od datuma dokumenta.
   - **Izuzetak u konačnom skupu:** ako partner i objekat partnera imaju **isti** rok dobavljača, ulazni dokument dospeva od datuma dokumenta (dokument 10. 5, dokument partnera 1. 5, rokovi 45 i 45: 45 / 24. 6, a ne 36 / 15. 6). Početni i tada daje 45 / 15. 6. [izvršeno]
   - Ako `DATUM_DOK_PP` nije poslat, baza upiše datum unosa, pa konačni od njega računa dospeće tamo gde tabela navodi datum dokumenta partnera. Ako je primenjen rok partnera 0, bez roka objekta, dospeće je datum unosa, a rok ostaje 0. Ako je primenjen rok objekta 0, izlazni dospeva na datum dokumenta sa rokom 0, a ulazni na datum unosa; tada je rok 0 samo ako je i rok dobavljača na partneru 0, inače postaje razlika datuma unosa i datuma dokumenta (dokument 10. 5, unet 23. 12. 2026: 227). Ako je `DATUM_DOK_PP` izričito prazan, u konačnom izlazni dokument sa rokom većim od 0 dospeva od datuma dokumenta. Ako je primenjen rok partnera 0, bez roka objekta, rok je 0, a dospeće ostaje **prazno**. Ulazni ne dobija ni rok ni dospeće: ostaje datum unosa. [izvršeno]
3. Konačni ponovo računa rok kada se promeni dospeće i obrnuto. Početni pri samostalnoj promeni roka ili dospeća ne menja drugo polje. [izvršeno]
4. Promena datuma konačnog dokumenta postavlja rok na 0 i dospeće na novi datum. Izuzetak: ako je novi datum jednak starom dospeću, rok ostaje stari (dokument 10. 5, rok 20, datum pomeren na 30. 5: rok 20, dospeće 30. 5). [izvršeno]
5. Dospeće u redu naloga (`FIN_NALOG_DNEVNIK.DATUM_PLACANJA`) baza ne prepisuje sa dokumenta i ne menja kada se dokument promeni. [pročitano]
6. Kada roka nema, a dospeće nije poslato, ostaje **datum unosa u sistem**, ne datum dokumenta. Isto važi i kada je rok poslat pri unosu: rok 12 daje 12 / datum unosa. [izvršeno, oba skupa]
7. Tip dokumenta 8 dobija rok kupca samo u početnom skupu: uz rok 30 početni daje 30 / 9. 6, a konačni rok 0 i nepromenjeno dospeće (poslato, inače datum unosa). [izvršeno]

## Zaokruživanje
Celi dani, kalendarski. Baza ne pomera dospeće sa neradnog dana.

## Parametri
123 (uslovi akcije na nivou zaglavlja).

## Primer
Izlazni dokument 10. 5. 2026, datum dokumenta partnera 1. 5, rok kupca 30:

| Korak | Konačni: rok / dospeće | Početni: rok / dospeće |
|---|---|---|
| unos | 21 / 31. 5. | 30 / 9. 6. |
| rok na 15 | 15 / 25. 5. | 15 / **9. 6.** |
| dospeće na 1. 7. | 52 / 1. 7. | **15** / 1. 7. |
| datum dokumenta na 20. 5. | **0 / 20. 5.** | 15 / 1. 7. |

Rok objekta partnera 60, uz rok partnera 30: oba skupa daju 60 / 9. 7.
Rok kupca na partneru 30, a na objektu partnera rok kupca 0 i dobavljača 20: oba skupa daju **0 / 10. 5**. Partner sa rokom kupca 0 i dobavljača 45, bez roka objekta: početni 0 / 10. 5, konačni **−9 / 1. 5**.

Ulazni dokument 10. 5, dokument partnera 1. 5, otpremnica 3. 5, rok dobavljača 45 (izvršeno):

| Upisano | Konačni: rok / dospeće | Početni: rok / dospeće |
|---|---|---|
| broj dokumenta partnera | 36 / 15. 6. | 45 / 15. 6. |
| samo broj otpremnice | 36 / 15. 6. | 45 / **17. 6.** |
| nijedan broj | 36 / 15. 6. | **0**, dospeće nije računato |

Kašnjenje izlaznog računa iz prve tabele na dan 15. 6. zato je 26 dana u konačnom i 0 dana u početnom posle poslednjeg koraka.

## Dokazi
`ZAGLAVLJE_AIU0` 289–306, 374–408 (404: datum dokumenta partnera), 441–473 (471: datum dokumenta); ulazni: 390–399 i 457–466; `RM_ZAGLAVLJE_AIU0` 384–470, 548–607; ulazni: 565–595 i 663–692. U početnom delu 384–470 tip dokumenta nije učitan osim uz 123 = 1 ili kada se u istoj izmeni menja partner ili adresa (178–185), pa uslovi po tipu inače ne važe. Rok 15 i partner bez roka u istoj izmeni pomeraju dospeće na 25. 5. [izvršeno]

## Test na kopiji
Prebrojati konačne dokumente gde `DATUM_PLACANJA` nije `DATUM_DOKUMENTA` + `ROK_PLACANJA`, i redove naloga čije se dospeće razlikuje od dospeća dokumenta.
