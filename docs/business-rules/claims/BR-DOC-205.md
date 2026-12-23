# BR-DOC-205: Rokovi, statusi i garancija

- **Proces / tip dokumenta:** reklamacija i servis
- **Status:** HYPOTHESIS (kod pročitan; primer izvršen na praznoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan; pitanja su u [PITANJA](../PITANJA-BATCH-0006.md)
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Datumi koje baza može da čuva:

   | Podatak | Kolona | Podrazumevano |
   |---|---|---|
   | prijem robe u servis | datum dokumenta; `DATUM_RADA` | dan unosa |
   | početak, planirani i stvarni završetak | `RM_ZAGLAVLJE_SERVIS_R_NALOG` | sva tri: **dan unosa** |
   | izdavanje | `DATUM_IZDAVANJA` na nalogu i početnoj izdatnici | dan unosa |
   | završna kontrola | `ZAVRSNA_KONTROLA_DATUM` na početnom prijemu i nalogu | dan unosa |
   | istek garancije | `DATUM_ISTEKA_GARANCIJE`, samo početni prijem | 31.12.2009 |

2. Posledica: tek otvoren nalog izgleda kao da je završen, izdat i prekontrolisan istog dana (izvršeno). Posebne oznake „završen“ na nalogu nema (pročitano).
3. Nema polja za rok odgovora kupcu, datum odgovora, prekid roka, saglasnost kupca, produženje ni datum rešenja (pročitano).
4. Nijedna rutina ne računa rok i ne šalje upozorenje (pročitano). Klijent bi to mogao da radi (nije u bazi).
5. **Status.** `STATUS_DOKUMENTA` je šifarnik, a `DNEVNIK_STATUS` istorija po dokumentu, sa napomenom i korisnikom. Mogli bi da nose tok reklamacije. Komentari kažu da status može da zatvori dokument ili da bude uslov za knjiženje, ali ta dva polja ne čita nijedna rutina. Poslednji status se iz istorije ne prenosi u zaglavlje u bazi (pročitano).
6. `ZAGLAVLJE_STATUS.VRACEN` stoji uz „poslato poštom“ i „potpisan“. Verovatno označava vraćen papir, a ne vraćenu robu (zaključak).
7. **Garancija.** `ARTIKAL.GARANTNI_ROK` je ceo broj bez jedinice. Nijedna rutina ga ne koristi i ne upisuje na račun; prikazuju ga pogledi (pročitano). Datum isteka se ne računa iz datuma prodaje.
8. `PRATITI_ROK`, `ROK_OPISNO` i `DATUM_ISTEKA` na stavkama odnose se na rok trajanja robe, a ne na garanciju ni na reklamaciju (komentar kolone).
9. `RADNI_ZADACI` ima kategoriju „žalba“, prioritet, hitnost, kupca i datum završetka. Ostale kategorije su problemi korisnika, nova verzija, greška u aplikaciji, izveštaji, štampa i razno, pa je to evidencija podrške za softver (zaključak). Ima vezu sa servisnim nalogom u oba smera (`ZAGLAVLJE_SERVIS_R_NALOG_ID` i `RADNI_ZADATAK_ID`), a sa prodajnim dokumentom nema direktnu vezu (pročitano). Brojač je 3.

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Nalog otvoren bez datuma: početak, planirani završetak, završetak, izdavanje i završna kontrola imaju isti dan kao unos (razlika 0 dana za svih pet). Prijem sa `GARANCIJA_IMA` = 1 i istekom 1.1.2001. je prihvaćen.

## Dokazi
Tabele iz tačke 1; `STATUS_DOKUMENTA`, `DNEVNIK_STATUS`, `ZAGLAVLJE_STATUS`, `ARTIKAL`, `RADNI_ZADACI`. `STATUS_DOKUMENTA_ID` u procedurama čita samo `P_AZURIRAJ_REZERVISANE_KOLICINE` 21 i 52. Brojači: `DNEVNIK_STATUS` 0, `RM_DNEVNIK_STATUS` 0, `STATUS_DOKUMENTA` 1.

## Test na kopiji
Izvesti `STATUS_DOKUMENTA` i vrednosti `GARANTNI_ROK`. Proveriti da li je ijedan dokument dobio status i da li klijent štampa garantni list.
