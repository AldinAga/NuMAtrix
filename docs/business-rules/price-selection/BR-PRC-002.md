# BR-PRC-002: Redosled nosilaca i vrsta akcije za izlaznu cenu

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-002 |
| Proces / tip dokumenta | Izlaz. „Interni“ su `TIP_DOKUMENTA` 5, 6, 27, 28, 35, 36, 37, 49, 51, 52, 53, 57, 58; ostali su ovde „eksterni“ |
| Parametri | 122, 159, 170 (podrazumevano 1), 520, 544 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

Nosilac akcije i vrsta akcije čine mrežu. Vrsta je u pozivu data brojem `PRIORITET`, a `VRSTA_AKCIJE` ga prevodi u ID.

| Nosilac | Kod | Vrsta | ID |
|---|---|---|---|
| Poslovni partner (PP) | 1 | artikal, proizvođač, kategorija, dobavljač | 1, 2, 3, 4 |
| Interni objekat (INT) | 2 | grupa artikla, nad-artikal | 5, 6 |
| Firma | 3 | distributer, brend, lista | 7, 8, 9 |
| Grupa partnera (PPG), samo ako je ID > 1 | 4 | svi artikli | 10 |
| Kontakt; grupa kontakta (ID > 1) | 5; 6 | | |

Nazivi vrsta su izvedeni iz oznaka u `P_IZRAC_NACIN_FORM_CENE` i kolona artikla.

| Dokument | Parametar 170 | Redosled |
|---|---|---|
| Eksterni | 1 | Kontakt(1), grupa kontakta(1), PP(1), PPG(1), firma(1); zatim PP 2–6, 10; PPG 2–6, 10; firma 2–6, 10 |
| Eksterni | 0 | PP 1–6, 10; PPG 1–6, 10; firma 1–6, 10. Kontakt se ne traži. |
| Interni | 1 | samo ako je 544 = 1 i postoji partner: PP(1), PPG(1); zatim INT(1), firma(1), INT 2–6, 10, firma 2–6, 10 |
| Interni | 0 | INT 1–6, 10; firma 1–6, 10. Parametar 544 se ne čita. |

Kada je 159 = 1, interni dokument ne koristi akcije firme.
Traženje staje kada nivo ima rabat 1 veći od nule ili neto cenu veću od nule.

## Zaokruživanje

Nema.

## Dokazi

- `P_NADJI_CENU_IZLAZ`: PP 170, PPG 202, INT 253, kontakt 267, grupa kontakta 283, PP 300, PPG 331, firma 387.
- INT 412–515; PP 538–641; PPG 682–820; firma 848–951. Poslednji poziv u svakom nizu ima broj 10, bez 7, 8 i 9.
- Uslov „nađeno“: linija 182 i isti uslov posle svakog nivoa.

## Primer

| Akcije | Parametri | Rabat |
|---|---|---|
| PP po kategoriji 10 %, firma po artiklu 7 % | 170 = 1 | 7,00 |
| Iste | 170 = 0 | 10,00 |
| Kontakt po artiklu 9 %, PP po artiklu 4 % | 170 = 1 | 9,00 |
| Iste | 170 = 0 | 4,00 |
| Interni dokument, PP po artiklu 5 % | 544 = 0 | 0,00 |
| Isti | 544 = 1 | 5,00 |
| Interni dokument, firma 5 % | 159 = 1 | 0,00 |
| PP po distributeru, brendu ili listi 9 % | 170 = 1 | 0,00 |

## Test koji potvrđuje pravilo na kopiji

Na kopiji pročitati vrednosti parametara i `VRSTA_AKCIJE.PRIORITET`, pa uneti dve akcije na različitim nivoima i ponoviti prva dva reda.

## Napomene i sumnje

- Vrste sa prioritetom 7, 8 i 9 nikada se ne traže, iako listovi umeju da ih obrade (sumnja D-09).
- Uslov „nađeno“ dva puta navodi neto cenu; bruto cena i rabati 2–5 se ne gledaju (D-10).
- Ako `VRSTA_AKCIJE` nema jedan red po prioritetu, ishod zavisi od redosleda čitanja.
