# Reklamacije, povraćaj kupca i servis

Zadatak: TASK-0006-004. Izvor: tabele, trigeri, procedure i pogledi iz izvoza strukture baze. Status svih kartica: HYPOTHESIS. Ovo nije pravno ni poresko mišljenje.

## Ukratko

1. **Evidencije reklamacija u bazi nema.** Najbliži su servisni prijem, nalog i izdatnica, napravljeni za računare i vozila. Nemaju zahtev kupca, odluku ni rok za odgovor.
2. Brojači svih pet servisnih tabela su 0. Modul se u ovoj bazi verovatno ne koristi.
3. **Povraćaj ne uzima cenu sa računa.** Uzima današnju cenu, bez rabata sa računa, i današnju prosečnu nabavnu cenu. U primeru se kupcu priznaje 156 umesto 120.
4. Veza sa računom je neobavezna. Baza ne proverava količinu, kupca ni artikal: prihvata povraćaj 50 komada od 3 prodata.
5. Povraćaj unet odmah sa pozitivnom količinom ili označen „iz prošle godine“ može da umanji zalihu umesto da je uveća.
6. Rokovi iz Zakona o zaštiti potrošača nisu potvrđeni zvaničnim izvorom. To čeka pravnika (Q-144).

- Šta nedostaje i rokovi: [NEDOSTACI](NEDOSTACI.md)
- Sumnje: [SUMNJE](SUMNJE.md)
- Pitanja: [PITANJA](../PITANJA-BATCH-0006.md)

## Oznake

| Oznaka | Značenje |
|---|---|
| izvršeno | dobijeno pokretanjem stvarnih trigera na praznoj bazi |
| pročitano | vidi se u kodu ili strukturi |
| zaključak | izvedeno; može biti pogrešno |
| nije u bazi | može da pokaže samo klijent ili stvarni podaci |

Konačni skup je `ZAGLAVLJE` / `DNEVNIK`, početni `RM_ZAGLAVLJE` / `RM_DNEVNIK`. U tekstu je decimalni znak zarez.

## Kartice

| Kartica | Naslov |
|---|---|
| [BR-DOC-200](BR-DOC-200.md) | Veza povraćaja sa prvobitnom prodajom |
| [BR-DOC-201](BR-DOC-201.md) | Količina povraćaja, znak i povraćaj iz prošle godine |
| [BR-DOC-202](BR-DOC-202.md) | Cena, rabat i nabavna cena na povraćaju |
| [BR-DOC-203](BR-DOC-203.md) | Ishodi: popravka, zamena, povraćaj novca, otpis |
| [BR-DOC-204](BR-DOC-204.md) | Servisna evidencija |
| [BR-DOC-205](BR-DOC-205.md) | Rokovi, statusi i garancija |
| [BR-DOC-206](BR-DOC-206.md) | Serijski broj |

## Mapa objekata

Traženo po nazivu, koloni i komentaru: SERVIS, GARAN, POVRAC, VRACEN, ZAMEN, KVAR, DEFEKT, OSTECEN, NEDOST, REKLAM, SERIJSK, ROK, ZALB. Brojač je gornja granica dodeljenih brojeva, ne broj redova.

### Obrađeno

| Objekat | Stvarna uloga | Brojač | Kartica |
|---|---|---:|---|
| `ZAGLAVLJE_SERVIS_PRIJEM`, `RM_ZAGLAVLJE_SERVIS_PRIJEM` | prijem u servis | 0 / 0 | 204 |
| `RM_ZAGLAVLJE_SERVIS_R_NALOG` | servisni nalog; bez konačnog parnjaka | 0 | 204, 205 |
| `ZAGLAVLJE_SERVIS_IZDATNICA`, `RM_ZAGLAVLJE_SERVIS_IZDATNICA` | izdavanje iz servisa | 0 / 0 | 204 |
| `ZAGLAVLJE.ZAGLAVLJE_ID`, `ZAGLAVLJE_VEZA`, `RM_ZAGLAVLJE_VEZA` | veza dokumenata; nije posebna za povraćaj | veze: 0 / 1 | 200 |
| `RM_ZAGLAVLJE_REF_DOK` | referentni dokument: ID izvora bez stranog ključa, broj i datum kao tekst | 0 | 200 |
| `RM_ZAGLAVLJE_VEZA_PU` | broj, vreme i brojači fiskalnog računa | 0 | 200 |
| `RM_ZAGLAVLJE_VEZA_SEF` | veza sa SEF-om; komentar navodi i tip 381 (odobrenje) | 0 | van zadatka |
| tipovi dokumenata 55 do 58 | povraćaj iz ranijih godina; smer je sporan | – | 201 |
| `ZAGLAVLJE.IZ_PROSLE_GODINE` | isključuje promenu znaka na povraćaju | – | 201 |
| `VRACENA_KOL` (deset tabela stavki) | vraćena količina; ne puni je nijedna rutina | – | 201 |
| `MAX_POVRACAJ_REMITENDA` (`ARTIKAL_USLOVI_PROMETA`, `DNEVNIK_USLOVI_PROMETA`, `RM_`) | po nazivu najveći procenat povraćaja; ne čita ga nijedna rutina | artikal: 0 | 201 |
| `ERR_DNEVNIK_VRACEN_IZL`, `ERR_RM_DNEVNIK_VRACEN_IZL`, `ERR_RM_POS_RAC_VRACEN_IZL` | pregled stavki sa negativnim izlazom, ne greške | – | 201 |
| `ARTIKAL_SERIJSKI_BROJ`, `DNEVNIK_S_BR`, `RM_DNEVNIK_S_BR` i pogledi `VW_SERIJSKI_BROJ`, `VW_ARTIKAL_SERIJSKI_BROJ`, `VW_ARTIKAL_SVI_SERIJSKI_BROJEVI` | serijski brojevi | 920 / 0 / 0 | 206 |
| `ARTIKAL.GARANTNI_ROK`, `TEMPNOVIARTIKAL.GARANTNI_ROK` | broj bez jedinice; samo prikaz | – | 205 |
| `STATUS_DOKUMENTA`, `DNEVNIK_STATUS`, `RM_DNEVNIK_STATUS` | opšti tok statusa dokumenta | 1 / 0 / 0 | 205 |
| `ZAGLAVLJE_STATUS.VRACEN`, `RM_ZAGLAVLJE_STATUS.VRACEN` | verovatno vraćen papir | 0 / 0 | 205 |
| `RADNI_ZADACI` | zadaci softverske podrške; ima kategoriju „žalba“ i vezu sa servisnim nalogom | 3 | 205 |

### Slično ime, druga namena

| Objekat | Šta je |
|---|---|
| `ZAGLAVLJE_REKLAMA`, `REKLAMNE_PORUKE` | **reklamne poruke** za štampu na dokumentu, po objektu i periodu. Potvrđeno komentarima kolona. Nisu reklamacije. Brojači 0 |
| `KORISNIK_WEB_SERVIS` | prijava za web servis (program). Brojač 0 |
| `VW_KONTAKT_SERVIS_DETALJI`, `VW_PP_SERVIS_DETALJI` | svi kontakt podaci kupaca i partnera, bez ikakvog uslova za servis. U bazi ih niko ne čita |
| `ARTIKAL_SER_BR_OSTALO`, `ARTIKAL_SER_BR_DOK` | kartica osnovnog sredstva i osiguranje; imaju polje „garancija“ za sopstvenu opremu |
| `VRACENA_NOVCANICA*` u plaćanjima i dnevnom izveštaju | kusur (zaključak iz naziva) |
| `PUTNI_NALOG_DNEVNIK.ZADRZAVANJE_VRSTA_KVARA` | kvar vozila na putu |
| `PRATITI_ROK`, `ROK_OPISNO`, `DATUM_ISTEKA`, `VW_SERIJA_I_DATUM_ISTEKA` | rok trajanja robe |
| `ROK_PLACANJA*`, `ROK_ISPORUKE*` | plaćanje i isporuka |
| `ZAHTEV`, `ZAHTEV_VRSTA` | zahtevi radnika |
| `EFISK_TIP_TRANSAKCIJE`, `EFISK_VRSTA_RACUNA` | šifarnici za fiskalizaciju; prazni po brojaču, a zaglavlje nema kolonu koja na njih pokazuje |

### Van ovog zadatka

| Tema | Gde |
|---|---|
| Znak količine i pakovanja | [BR-DOC-006](../line-calculation/BR-DOC-006.md) |
| Zaliha i prosek posle povraćaja | [BR-INV-001, 002, 006](../stock-valuation/README.md) |
| Povraćaj u KIR, KPR i KEPU | [BR-TAX-007](../statutory-books/BR-TAX-007.md), [BR-FIN-008](../statutory-books/BR-FIN-008.md) |
| Povraćaj dobavljaču | [BR-TAX-014](../statutory-books/BR-TAX-014.md) |
| Glavna knjiga i isplata novca | oblasti glavne knjige i potraživanja |
| Storno pogledi | [err-views](../../database/err-views.md) |

## Parametri

Povraćaj nema svoj parametar za cenu ni za količinu. Knjige: 384 i 421. Otpis: 234 i 240. Izbor cene: parametri iz price-selection i BR-INV-006. Vrednosti u firmi nisu poznate.

## Šta baza NE radi

- Ne traži prvobitni račun i ne prepisuje njegovu cenu, rabat ni nabavnu cenu.
- Ne poredi vraćenu i prodatu količinu.
- Ne računa nijedan rok i ne upozorava.
- Ne razlikuje ispravnu od neispravne vraćene robe.
- Ne povezuje servis, povraćaj, zamenu i isplatu u jedan slučaj.
- Ne pokreće sama preračun zalihe; u primerima ga je pozvala skripta.

Klijent može da radi bilo šta od ovoga. To se vidi tek uz trace na kopiji.

## Primeri

| Ishod | Kartica | Rezultat |
|---|---|---|
| Popravka | 203, 204 | prijem, nalog i izdatnica upisani (izvršeno); zaliha i PDV se ne menjaju (pročitano) |
| Zamena | 203 | −100 i +150; kupac doplaćuje 50 + 10 PDV |
| Povraćaj novca | 202 | 156 iz trigera, 120 po računu |

## Kako je provereno

- Skripta `examples.py` je pokrenuta na privatnoj kopiji prazne Firebird 3.0.11 baze sa celom šemom i stvarnim trigerima. Skripta i baza nisu u repozitorijumu.
- Primeri povraćaja su izvršeni u oba skupa. Rezultati su jednaki.
- Vrste dokumenata su izmišljene (90001 do 90011), da se ne aktiviraju pravila vezana za određene brojeve.
- U kopiji su uklonjeni samo strani ključevi tabela `ARTIKAL`, `OBJEKAT` i `POSLOVNI_PARTNER` prema šifarnicima. Nijedan triger nije isključen.
- Procedura `P_AZURIRAJ_TRENUTNO_STANJE` pozvana je posle svake promene stavke koja se meri.
- **Nezavisna provera 23.12.2026.** Recenzent je ponovo pročitao tela, a validator je sopstvenim skriptama preračunao primere i 300 nasumičnih povraćaja, bez razlike prema formulama. Ispravljeni su PDV reda unetog jednim INSERT-om, namera oznake „iz prošle godine“ i opis referentnog dokumenta; dodati su tipovi 55 do 58.
- **Druga provera ispravki 23.12.2026.** Nov recenzent i validator su ponovo izvršili znak, PDV i oznake 0, 1 i prazno. Ispravljen je opis tipova 55 do 58, čiji smer komentari u bazi navode različito.

## Ograničenja

- Klijent, stvarni podaci, vrednosti parametara i nazivi vrsta dokumenata nisu dostupni.
- Nije izvršeno: vrsta 234 (POS), akcije, strana valuta, parametri 22, 116 i 325 na povraćaju, upis povraćaja u knjige (izvršeno ranije u BR-TAX-007) i tipovi 24 i 40.
- Brojač 0 ne dokazuje da je tabela prazna: red može da se unese sa gotovim ID-em.
- Propisi nisu provereni.
