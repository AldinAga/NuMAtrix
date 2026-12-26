# Izveštaj: BATCH-0006, finansije, nabavka, reklamacije, proizvodnja i zarade

**Datum:** 23.12.2026. · **Status:** isporučen, čeka pregled vlasnika · **Zavisi od:** BATCH-0002, deo A (PR 4)

## Zaključak

Šest oblasti koje BATCH-0002 nije obuhvatio sada je opisano u 68 kartica. Najvažniji nalaz je šta u bazi **ne postoji**: automatsko knjiženje, zatvaranje računa uplatama, raspodela zavisnih troškova na artikle, utrošak materijala i obračun bruto u neto. Te poslove radi stari klijentski program ili čovek, pa se iz izvoza baze ne mogu preneti u novi sistem.

Zapisano je i 149 sumnji na greške. **Nije poznato da li pogađaju stvarne podatke**: nemamo ni podatke, ni podešavanja, ni klijent.

## Rezultati

| Zadatak | Kartice | Sumnje | Status |
|---|---|---:|---|
| 001 Glavna knjiga | [12](../business-rules/general-ledger/README.md) | [22](../business-rules/general-ledger/SUMNJE.md) | prihvaćen |
| 002 Potraživanja, obaveze i plaćanja | [14](../business-rules/receivables-payables/README.md) | [30](../business-rules/receivables-payables/SUMNJE.md) | prihvaćen |
| 003 Nabavka i zavisni troškovi | [10](../business-rules/purchasing/README.md) | [27](../business-rules/purchasing/SUMNJE.md) | prihvaćen |
| 004 Reklamacije i povraćaj | [7](../business-rules/claims/README.md) | [11](../business-rules/claims/SUMNJE.md) | prihvaćen |
| 005 Proizvodnja | [12](../business-rules/production/README.md) | [23](../business-rules/production/SUMNJE.md) | prihvaćen |
| 006 Zarade | [13](../business-rules/payroll/README.md) | [36](../business-rules/payroll/SUMNJE.md) | prihvaćen |

Pitanja iz svih oblasti su u [jednom spisku](../business-rules/PITANJA-BATCH-0006.md), Q-43 do Q-144. Nastavlja se na [postojeći spisak](../business-rules/statutory-books/PITANJA-ZA-RACUNOVODJU.md) i ne ponavlja ga.

## Šta baza ne radi

| Oblast | Čega nema u bazi | Posledica za novi sistem |
|---|---|---|
| Glavna knjiga | Izbor konta i automatsko knjiženje, provera ravnoteže naloga, zaključavanje perioda | Šeme knjiženja traže sadržaj tabela `KNJIZENJE_*` i snimanje klijenta |
| Plaćanja | Zatvaranje računa, opomene, izvod otvorenih stavki, uvoz izvoda banke | Pravila treba da opiše računovodstvo |
| Nabavka | Raspodela prevoza, špedicije i carinskih troškova na artikle | Ključ raspodele je nepoznat (Q-100) |
| Reklamacije | Evidencija reklamacija i rokova | Radi se kao nov modul; vidi [NEDOSTACI](../business-rules/claims/NEDOSTACI.md) |
| Proizvodnja | Razduženje materijala pri predaji proizvoda | Nepoznato ko i kada ga radi (Q-104) |
| Zarade | Bruto u neto, porez, doprinosi, isplata | Predlog (`PROPOSED`): zakonski obračun kupiti, a učinak radnika zadržati u ERP-u. Odlučuje vlasnik |

## Najvažnije sumnje na greške u ACIS-u

| Sumnja | Primer sa izmišljenim podacima | Gde |
|---|---|---|
| Povraćaj kupca ide po današnjoj ceni, a ne po ceni sa računa | priznato 156 umesto 120 | S-RK-01 |
| Vraćena količina se ne poredi sa prodatom | vraćeno 50 od 3 prodata | S-RK-03 |
| Povraćaj dobavljaču unet jednim upisom povećava zalihu | 14 umesto 6 komada | S-NB-24 |
| Zavisni trošak vraćene robe ostaje na ostatku zalihe | prosek 116,67 umesto 110 | S-NB-04 |
| Uplata sme da bude veća od računa ili vezana za tuđi račun | 1.400 na račun od 1.200 | S-RP-01 |
| Iznos vezanog avansa sa PDV se čuva kao ceo broj | PDV 200,50 umesto 200,10 | S-RP-03 |
| Zaključan nalog može da se menja i briše | izmena i brisanje prolaze | S-GL-03 |
| Proizvod bez normativa ili ulazne cene materijala dobija cenu 0, bez poruke | cena 0 | S-PRD-01, S-PRD-07 |
| Obrađen obračun zarade se preračunava po novoj satnici | 160.000 postaje 192.000 | S-ZR-02 |

## Kako je provereno

- Primeri su izvršeni na praznoj Firebird 3.0.11 bazi sa izmišljenim redovima. Ništa nije pokrenuto na serveru firme.
- Svaku oblast su pregledali agent koji je nije pisao i poseban finansijski validator. Prvi krug je tražio ispravke u pet od šest oblasti, a drugi je našao još propusta.
- U poslednjim nasumičnim poređenjima nije bilo neobjašnjenih razlika: 3.200 poziva za kurs, 3.000 dokumenata za rok plaćanja, 2.404 poređenja za zbirove zarada.
- Posle završnih ispravki validator je ponovo izvršio svaku izmenjenu tvrdnju i oborio tri rečenice kao preširoke (BR-PRD-007, S-PRD-09, BR-FIN-201). Upisan je njegov tekst, zasnovan na brojevima koje je dobio. Posle tog upisa nije bilo novog kruga.
- Testovi: 22 za `tools/metadata`, 22 za `tools/governance`, `validate.py` bez grešaka.

## Šta nije provereno

- Ništa na stvarnim podacima. Sve kartice ostaju `HYPOTHESIS`.
- Šta radi klijentski program. „Nema u bazi“ znači da nijedna rutina u izvozu to ne radi.
- Osnovna sredstva i amortizacija nisu obuhvaćeni.
- Propisi nisu tumačeni. Rokove za reklamacije treba da potvrdi pravnik (Q-144).
- Pojedinačna ograničenja su u README datoteci svake oblasti.

## Potrebno od vlasnika

1. Računovođa i vođe procesa: [prvih deset pitanja](../business-rules/PITANJA-BATCH-0006.md#prvih-deset).
2. Administrator: izolovana kopija baze (U-01), sa sadržajem tabela `KNJIZENJE_*` (U-03).

## Potrebne izmene zajedničkih dokumenata

Ovaj batch ih nije menjao, jer ih menjaju i drugi otvoreni zahtevi. Posle spajanja:

| Dokument | Izmena |
|---|---|
| `PROJECT-STATUS.md`, `docs/HANDOVER.md` | Dodati BATCH-0006 i njegov ishod |
| `UNKNOWN-DATA.md` | U-03: potvrđeno da bez sadržaja `KNJIZENJE_*` i klijenta nema pravila knjiženja. U-04: vezati za Q-43 i Q-44. Nove stavke: način zatvaranja uplata (Q-54), ključ raspodele troška (Q-100), razduženje materijala (Q-104), upotreba modula zarada (Q-78) |
| `RISK-REGISTER.md` | R-02: pet navedenih poslova nije u bazi. R-15: JMBG je i u `CLAN_PORODICE`, `VIRMAN`, `VIRMAN_SVRHA` i `ZARADA_VIRMAN`, a pogled `VW_IZDVAJANJA_RADNIK` izlaže i veru, nacionalnost, invalidnost, sindikat i kolonu za lozinku |
| `docs/discovery/BUSINESS-LOGIC-METHODOLOGY.md` | Nema prefiksa za nabavku i reklamacije; korišćeni su opsezi `BR-DOC-100` i `BR-DOC-200` |
| `BR-DOC-006` | Dopuniti ponašanje kada su `STORNO` ili `IZ_PROSLE_GODINE` prazni |
| `claims/NEDOSTACI.md` | Povezati sa katalogom dokumenata iz PR 3 kada bude spojen |

## Sledeće

Snimanje SQL prometa klijenta na izolovanoj kopiji, prvo za knjiženje, uplatu, raspodelu troška i povraćaj. Bez toga se ne može završiti specifikacija ovih modula.
