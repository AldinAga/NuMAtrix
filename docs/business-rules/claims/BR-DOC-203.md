# BR-DOC-203: Ishodi reklamacije: popravka, zamena, povraćaj novca, otpis

- **Proces / tip dokumenta:** povraćaj (tip 4), prodaja (tip 2), otpis (tip 11), servis
- **Status:** HYPOTHESIS (kod pročitan; primer izvršen na praznoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan; pitanja su u [PITANJA](../PITANJA-BATCH-0006.md)
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Baza nema dokument ni polje „odluka po reklamaciji“ (pročitano). Ishod se može videti samo iz dokumenata koji nastanu:

   | Ishod | Dokumenti | Zaliha | PDV i knjige | Rok |
   |---|---|---|---|---|
   | Popravka | servisni prijem, nalog, izdatnica ([BR-DOC-204](BR-DOC-204.md)) | servisne tabele je ne menjaju; za utrošene delove treba poseban robni dokument (zaključak) | nema iz servisnih tabela | samo planirani završetak na nalogu |
   | Zamena | povraćaj + nova prodaja, ili jedan račun sa minusom i plusom | stari artikal +1, novi −1 | dva efekta: umanjenje i nov promet | nema polja |
   | Povraćaj novca | povraćaj, zatim isplata | +1 | [BR-TAX-007](../statutory-books/BR-TAX-007.md), [BR-FIN-008](../statutory-books/BR-FIN-008.md) | nema polja |
   | Umanjenje cene | tip nije utvrđen; u komentarima se kao odobrenje pominju tip 24 i 40 | nema, ako je dokument samo finansijski | zavisi od tipa | nema polja |
   | Otpis vraćene robe | posle povraćaja dokument tipa 11 | −1 | BR-FIN-008 | nema polja |

   Šta firma zaista koristi nije poznato (nije u bazi). Kolona „Rok“ opisuje bazu, a ne propis; za propis videti [NEDOSTACI](NEDOSTACI.md).
2. Zamena nema svoj tip dokumenta ni vezu između povraćaja i nove prodaje. Mogu se ručno povezati kroz BR-DOC-200.
3. Račun tipa 2 prihvata red sa negativnim `IZLAZ` (izvršeno). Takva zamena nije povraćaj po tipu, pa pravila za tip 4 u knjigama ne važe za nju (zaključak).
4. Vraćena roba odmah ulazi u raspoloživu zalihu istog objekta (izvršeno). Na stavci nema oznake „neispravno“ ni „čeka odluku“ (pročitano). Odvajanje je moguće samo preko posebnog objekta.
5. Isplata novca kupcu se ne pokreće iz povraćaja u trigerima stavke (pročitano). Kolone „vraćena novčanica“ u plaćanjima po nazivu znače kusur, a ne povraćaj (zaključak).
6. Glavna knjiga je van ovog zadatka.

## Zaokruživanje
Kao u [BR-DOC-202](BR-DOC-202.md).

## Parametri
384 (povraćaj na strani zaduženja), 421 (KIR ili KPR), 234 i 240 (otpis). Opis je u BR-FIN-008 i BR-TAX-007. Vrednosti u firmi nisu poznate.

## Primer
**Zamena.** Artikal 4 (100 / 120, nabavna 60) menja se za artikal 5 (150 / 180, nabavna 80):

| Dokument | Prodajna bez PDV | PDV | Nabavna | Stanje posle |
|---|---:|---:|---:|---:|
| povraćaj artikla 4 | −100 | −20 | −60 | 5 |
| prodaja artikla 5 | 150 | 30 | 80 | 4 |
| **kupac doplaćuje** | **50** | **10** | | |

**Povraćaj novca.** Prvi red iste tabele: kupcu se priznaje 120.

**Otpis.** Na računu tipa 2 red `IZLAZ` = −1 daje −100 i PDV −20. Zatim otpis 1 komada tipa 11 daje `IZLAZ` 1 i nabavnu 60, pa se stanje vraća na 5. Red otpisa nosi i prodajnu vrednost 100 i PDV 20.

**Popravka.** Prijem, nalog i izdatnica su upisani, a stavki i promene stanja nema: servisne tabele imaju samo trigere za ID.

## Dokazi
Trigeri `DNEVNIK_BIU0_RACUN` i `DNEVNIK_BIU0_CENA_TARIFA` za tipove 2, 4 i 11; komentar kolone `VRSTA_DOKUMENTA.TIP_DOKUMENTA`; tabela tipova u [statutory-books](../statutory-books/README.md).

## Test na kopiji
Tražiti parove povraćaj i prodaja istog kupca istog dana. Tražiti račune tipa 2 koji imaju i pozitivne i negativne redove. Pitati prodavnicu kako radi zamenu.
