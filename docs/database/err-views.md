# Kontrolni pogledi ERR_*

Katalog 93 pogleda `ERR_*`: šta znači vraćeni red, koje tabele čita, koliki je finansijski uticaj i koliko se rezultatu može verovati.

**Status:** `HYPOTHESIS` za poslovno značenje i težinu. Uslovi su pročitani iz tela pogleda; nijedan pogled nije pokrenut nad stvarnim podacima, pa broj grešaka nije poznat. Potvrda: pokretanje na izolovanoj kopiji ([U-01](../../UNKNOWN-DATA.md)).
**Izvor:** DDL izvoz, tela bez komentara. Linija N je linija u telu bez komentara. Zadatak: TASK-0002-007.

## Najvažnije

1. **Prazan rezultat nije dokaz da je sve ispravno.** Dva pogleda koja bi morala da nađu nepreneta dokumenta (`ERR_NE_FORMIRANI_KON_DOK`, `ERR_NE_FORMIRANI_KON_DOK_KNJ2`) ne mogu da ih nađu (N2). Najmanje još 11 pogleda utihne čim jedna vrednost u podupitu postane NULL (N1).
2. **Prodaja ispod nabavne cene zbog rabata se ne vidi.** Kontrola poredi cenu pre rabata (N6).
3. **PDV pogledi imaju lažne uzbune** za stavke po drugoj stopi i za tipove 55 i 57 sa rabatom (N7).
4. **Nema kontrole** da li se zalihe, glavna knjiga i PDV evidencije međusobno slažu. To su najvažnije provere za migraciju (odeljak "Kontrole koje ne postoje").
5. Na kopiji prvo pokrenuti brze poglede T1. Dvanaest teških pogleda ne pokretati u izvornom obliku (odeljak "Redosled pokretanja").

## Skala težine

| Oznaka | Finansijski uticaj vraćenog reda | Pogleda |
|---|---|---:|
| T1 kritično | Iznos u glavnoj knjizi, PDV ili vrednost zaliha je pogrešan, nedostaje ili može biti dvostruk | 24 |
| T2 visoko | Iznos može biti pogrešan ili u pogrešnom periodu, ili se ne može povezati sa dokumentom | 39 |
| T3 srednje | Posao nije završen ili je podatak sumnjiv; iznos sam po sebi nije pogrešan | 16 |
| T4 nisko | Matični podatak, bez direktnog uticaja na iznos | 10 |
| — | Pogled nije kontrola greške | 4 |

Težina opisuje ono što pogled **namerava** da nađe. Da li to stvarno nalazi, kaže kolona "Nedostatak" (N1 do N24, niže).

Skup: `RM_` = početna knjiženja (43), konačni = tabele bez prefiksa (28), oba = poredi početna i konačna (2), nijedan = matični podaci i zarade bez para (20). Ime ne otkriva uvek skup: `ERR_LOSE_NIVELACIJE_RM` čita konačna knjiženja, a `ERR_NEZATVORENI_NALOZI` početna. Skup u katalogu je određen po tabelama.

Tipovi dokumenata su iz komentara kolone `VRSTA_DOKUMENTA.TIP_DOKUMENTA`: 1 ulazni, 2 izlazni, 3 povraćaj ulaza, 4 povraćaj izlaza, 5 interni ulaz, 6 interni izlaz, 10 popis, 15 nivelacija. Tipovi 36, 37, 55, 56, 57 i 58 tamo nisu opisani. Značenje ID-jeva 234, 394, vrsta objekta, vrsta artikla i specijalnih konta zavisi od konfiguracije koju nemamo (U-02).

## Katalog

Glavna tabela je prva, šifarnici su na kraju spiska.

### Glavna knjiga i knjiženje

| Pogled | Šta znači vraćeni red | Tabele | T | Skup | Nedostatak |
|---|---|---|---|---|---|
| `ERR_NEZATVORENI_NALOZI` | Nalog u kojem zbir `DUGUJE` nije jednak zbiru `POTRAZUJE`; bez tolerancije | `RM_FIN_NALOG`, `RM_FIN_NALOG_DNEVNIK`, `FIN_NALOG_GRUPA` | T1 | RM_ | N14 |
| `ERR_NEZATVORENI_NALOZI_KON` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG`, `FIN_NALOG_DNEVNIK`, `FIN_NALOG_GRUPA` | T1 | konačni | N14 |
| `ERR_PROKNJ_N_RM_BEZREDOVA` | Dokument ima `PROKNJIZEN` = 1, a nijedan red naloga ne pokazuje na njega | `RM_FIN_NALOG_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | RM_ | N1, N12 |
| `ERR_PROKNJ_N_BEZREDOVA` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG_DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | konačni | N1, N12 |
| `ERR_PROKNJIZEN_NALOG_RM` | Dokument ima `PROKNJIZEN` = 0, a red naloga postoji (rizik dvostrukog knjiženja). Jedan red pogleda je jedan red naloga | `RM_FIN_NALOG_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | RM_ | N12 |
| `ERR_PROKNJIZEN_NALOG` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG_DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | konačni | N12 |
| `ERR_NE_PROKNJIZENI_DOKUMENTI` | Dokument vrste koja se knjiži (`KNJIZITI_U_FIN_NALOG` <> 0) ima `PROKNJIZEN` = 0 | `RM_ZAGLAVLJE`, `MESTO`, `NACIN_PLACANJA`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | RM_ | — |
| `ERR_NE_PROKNJIZENI_DOKUM_KON` | Isto kao prethodni red, u konačnim knjiženjima | `ZAGLAVLJE`, `MESTO`, `NACIN_PLACANJA`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | konačni | — |
| `ERR_NE_PROKNJ_RM_TROSAK_PODELA` | Zavisni trošak sa podelom ima `PROKNJIZEN` = 0 | `RM_ZAGLAVLJE`, `RM_ZAGLAVLJE_TROSAK`, `RM_ZAGLAVLJE_TROSAK_PODELA`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | RM_ | N12 |
| `ERR_NE_PROKNJ_TROSAK_PODELA` | Isto kao prethodni red, u konačnim knjiženjima | `ZAGLAVLJE`, `ZAGLAVLJE_TROSAK`, `ZAGLAVLJE_TROSAK_PODELA`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | konačni | N12 |
| `ERR_NE_FORMIRANI_KON_DOK` | Namera: početni dokument bez konačnog para. Kako je napisan, ne nalazi ga | `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA_POC_KON`, `ZAGLAVLJE` | T1 | oba | N2 |
| `ERR_NE_FORMIRANI_KON_DOK_KNJ2` | Ista namera, samo vrste koje se knjiže i `NACIN_PLACANJA_ID` <> 2. Ne nalazi ga | `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA_POC_KON`, `ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T1 | oba | N2 |
| `ERR_RM_NEPOZNAT_NALOG_U_ZAGL` | `NALOG_ID` dokumenta ne postoji među nalozima; obuhvata i `NALOG_ID` = 0 ako nalog 0 ne postoji | `RM_FIN_NALOG`, `RM_ZAGLAVLJE`, `OBJEKAT`, `VRSTA_DOKUMENTA` | T2 | RM_ | N13 |
| `ERR_NEPOZNAT_NALOG_U_ZAGL` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG`, `ZAGLAVLJE`, `OBJEKAT`, `VRSTA_DOKUMENTA` | T2 | konačni | N13 |
| `ERR_NALOG_PRAZAN_IMA_ZAG_RM` | Nalog bez redova na koji pokazuje bar jedan dokument | `RM_FIN_NALOG`, `RM_FIN_NALOG_DNEVNIK`, `RM_ZAGLAVLJE` | T2 | RM_ | N1 |
| `ERR_NALOG_PRAZAN_IMA_ZAG` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG`, `FIN_NALOG_DNEVNIK`, `ZAGLAVLJE` | T2 | konačni | N1 |
| `ERR_ZADUZENJA_PP_BEZ_ZAGL` | Red sa `DUGUJE` <> 0 na kontu partnera, bez dokumenta (specijalna konta 19, 20, 21) | `KONTO`, `KONTO_SPECIJALNO`, `RM_FIN_NALOG`, `RM_FIN_NALOG_DNEVNIK`, `FIN_NALOG_GRUPA`, `POSLOVNI_PARTNER` | T2 | RM_ | N9 |
| `ERR_ZADUZENJA_PP_BEZ_ZAGL_K` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG`, `FIN_NALOG_DNEVNIK`, `KONTO`, `KONTO_SPECIJALNO`, `FIN_NALOG_GRUPA`, `POSLOVNI_PARTNER` | T2 | konačni | N9 |
| `ERR_OBAVEZE_PP_BEZ_ZAGL_K` | Red sa `POTRAZUJE` <> 0 na kontu partnera, bez dokumenta (specijalna konta 22, 23, 234) | `FIN_NALOG`, `FIN_NALOG_DNEVNIK`, `KONTO`, `KONTO_SPECIJALNO`, `FIN_NALOG_GRUPA`, `POSLOVNI_PARTNER` | T2 | konačni | N9 |
| `ERR_RM_NE_FORMIRANI_FIN_DOK` | Od dokumenta čija vrsta traži finansijski dokument nije napravljen drugi dokument (nema reda veze) | `RM_ZAGLAVLJE`, `RM_ZAGLAVLJE_VEZA`, `VRSTA_DOKUMENTA_FIN_DOKUMENT`, `VRSTA_DOKUMENTA` | T2 | RM_ | N15 |
| `ERR_NE_FORMIRANI_FIN_DOK` | Isto kao prethodni red, u konačnim knjiženjima | `VRSTA_DOKUMENTA_FIN_DOKUMENT`, `ZAGLAVLJE`, `ZAGLAVLJE_VEZA`, `VRSTA_DOKUMENTA` | T2 | konačni | N15 |
| `ERR_KONTO` | Konto čija se `OZNAKA` ponavlja | `KONTO` | T2 | nijedan | N4 |
| `ERR_KONTO_NAD` | Nadređeni konto čija se `OZNAKA` ponavlja | `KONTO_NAD` | T2 | nijedan | N4 |
| `ERR_NALOG_PRAZAN_RM` | Nalog (`ID` <> 0) bez ijednog reda | `RM_FIN_NALOG`, `RM_FIN_NALOG_DNEVNIK` | T3 | RM_ | N1 |
| `ERR_NALOG_PRAZAN` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG`, `FIN_NALOG_DNEVNIK` | T3 | konačni | N1 |
| `ERR_NALOG_PRAZAN_NEMA_ZAG_RM` | Nalog bez redova na koji ne pokazuje nijedan dokument | `RM_FIN_NALOG`, `RM_FIN_NALOG_DNEVNIK`, `RM_ZAGLAVLJE` | T3 | RM_ | N1 |
| `ERR_NALOG_PRAZAN_NEMA_ZAG` | Isto kao prethodni red, u konačnim knjiženjima | `FIN_NALOG`, `FIN_NALOG_DNEVNIK`, `ZAGLAVLJE` | T3 | konačni | N1 |

### PDV i tarife

| Pogled | Šta znači vraćeni red | Tabele | T | Skup | Nedostatak |
|---|---|---|---|---|---|
| `ERR_PDV_IZLAZ_RM` | Tip 2, 4, 6, 56, 58: vrednost posle rabata bez PDV + PDV po stopi 1 odstupa od vrednosti sa PDV za više od 0,5 | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `TARIFA`, `OBJEKAT`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T1 | RM_ | N7 |
| `ERR_PDV_IZLAZ` | Isto kao prethodni red, u konačnim knjiženjima | `ARTIKAL`, `DNEVNIK`, `TARIFA`, `ZAGLAVLJE`, `OBJEKAT`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T1 | konačni | N7 |
| `ERR_PDV_ULAZ_RM` | Tip 1, 3, 5, 55, 57: prodajna vrednost bez PDV + PDV po stopi 1 odstupa od prodajne vrednosti sa PDV za više od 0,5 | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `TARIFA`, `OBJEKAT`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T1 | RM_ | N7 |
| `ERR_PDV_ULAZ` | Isto kao prethodni red, u konačnim knjiženjima | `ARTIKAL`, `DNEVNIK`, `TARIFA`, `ZAGLAVLJE`, `OBJEKAT`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T1 | konačni | N7 |
| `ERR_ARTIKAL_TARIFA` | Artikal bez poreske tarife koja važi danas | `ARTIKAL`, `ARTIKAL_TARIFA` | T2 | nijedan | N18 |
| `ERR_ARTIKAL_TARIFNI_BROJ` | Artikal bez tarifnog broja koji važi danas | `ARTIKAL`, `ARTIKAL_TARIFNI_BROJ` | T3 | nijedan | N18 |

### Zalihe, nabavna vrednost i razlika u ceni

| Pogled | Šta znači vraćeni red | Tabele | T | Skup | Nedostatak |
|---|---|---|---|---|---|
| `ERR_ROB_DOK_BEZ_NABC_RM` | Stavka sa `IZLAZ` <> 0 i nabavnom vrednošću 0 (vrsta 394 izuzeta): trošak robe nije priznat | `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | RM_ | N16 |
| `ERR_ROB_DOK_BEZ_NABC` | Isto kao prethodni red, u konačnim knjiženjima | `DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | konačni | N16 |
| `ERR_ROB_DOK_UL_BEZ_NABC_RM` | Stavka sa `ULAZ` <> 0 i nabavnom vrednošću 0: zaliha ušla bez vrednosti | `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | RM_ | N16 |
| `ERR_ROB_DOK_UL_BEZ_NABC` | Isto kao prethodni red, u konačnim knjiženjima | `DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `VRSTA_DOKUMENTA` | T1 | konačni | N16 |
| `ERR_TS_NEG_PROS_CENE_RM` | Bar jedna od šest prosečnih cena (prodajna, nabavna, fakturna; bez i sa PDV) manja je od 0 | `ARTIKAL`, `RM_TRENUTNO_STANJE`, `OBJEKAT` | T1 | RM_ | N19 |
| `ERR_TS_NEG_PROS_CENE` | Isto kao prethodni red, u konačnim knjiženjima | `ARTIKAL`, `TRENUTNO_STANJE`, `OBJEKAT` | T1 | konačni | N19 |
| `ERR_NE_FORMIRANI_ROB_INT_DOK` | Interni dokument (tip 5, 6, 36, 37, 57, 58) bez para: ne pokazuje ni na koga i niko ne pokazuje na njega. Prenos ima samo jednu stranu | `RM_ZAGLAVLJE`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T1 | RM_ | N17 |
| `ERR_LOSE_NIVELACIJE_RM` | Stavka nivelacije (tip 15): nova − stara vrednost sa PDV odstupa od upisane razlike za više od 0,01 | `ARTIKAL`, `DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T1 | konačni | N8 |
| `ERR_RM_NEGATVINA_RUC` | Nabavna cena veća od prodajne pre rabata, ili upisana razlika u ceni manja od 0 | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T2 | RM_ | N6 |
| `ERR_NEGATVINA_RUC` | Isto kao prethodni red, u konačnim knjiženjima | `ARTIKAL`, `DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T2 | konačni | N6 |
| `ERR_ARTIKAL_OS_MAGACIN` | Artikal čija vrsta nije 4 prometovan u objektu vrste 8 (po nazivu: osnovna sredstva u magacinu) | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `ARTIKAL_VRSTA`, `OBJEKAT`, `VRSTA_DOKUMENTA` | T2 | RM_ | — |
| `ERR_ARTIKAL_OS_UPOTREBA` | Artikal čija vrsta nije 4 u objektu vrste 9 (po nazivu: osnovna sredstva u upotrebi) | `ARTIKAL`, `RM_DNEVNIK_UPOTREBA`, `RM_ZAGLAVLJE`, `ARTIKAL_VRSTA`, `OBJEKAT`, `VRSTA_DOKUMENTA` | T2 | RM_ | — |
| `ERR_ARTIKAL_SI_MAGACIN` | Artikal čija vrsta nije 5 prometovan u objektu vrste 6 (po nazivu: sitan inventar u magacinu) | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `ARTIKAL_VRSTA`, `OBJEKAT`, `VRSTA_DOKUMENTA` | T2 | RM_ | — |
| `ERR_ARTIKAL_SI_UPOTREBA` | Namera po nazivu: sitan inventar u upotrebi. Telo je identično prethodnom | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `ARTIKAL_VRSTA`, `OBJEKAT`, `VRSTA_DOKUMENTA` | T2 | RM_ | N3 |
| `ERR_ARTIKAL_GRUPA_AMORTIZACIJE` | Artikal vrste 4 bez grupe amortizacije koja važi danas | `ARTIKAL`, `ARTIKAL_GRUPA_AMORTIZACIJE` | T2 | nijedan | N18 |
| `ERR_ARTIKAL_GRUPA_PORESKA` | Artikal vrste 4 bez poreske grupe koja važi danas | `ARTIKAL`, `ARTIKAL_GRUPA_PORESKA` | T2 | nijedan | N18 |
| `ERR_RM_ISTE_NIP_CENE` | Tip 1, 5, 10: nabavna cena bez PDV jednaka prodajnoj bez PDV (marža 0) | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T3 | RM_ | — |
| `ERR_ISTE_NIP_CENE` | Isto kao prethodni red, u konačnim knjiženjima | `ARTIKAL`, `DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | T3 | konačni | — |
| `ERR_RM_DOK_KONTROLA_RUC` | Nije greška: svaka stavka sa nabavnom cenom > 0 i procentom razlike u ceni | `ARTIKAL`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | — | RM_ | N6, N20 |
| `ERR_DOK_KONTROLA_RUC` | Isto kao prethodni red, u konačnim knjiženjima | `ARTIKAL`, `DNEVNIK`, `ZAGLAVLJE`, `OBJEKAT`, `POSLOVNI_PARTNER`, `TIP_DOKUMENTA`, `VRSTA_DOKUMENTA` | — | konačni | N6, N20 |

### Maloprodaja, storno i povrat

| Pogled | Šta znači vraćeni red | Tabele | T | Skup | Nedostatak |
|---|---|---|---|---|---|
| `ERR_RM_DNEVNIK_STORNO` | Stavka sa `IZLAZ` < 0 ili prodajnom vrednošću < 0 i `RELATIVNO` = 1 (po nazivu: storno) | `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | RM_ | N21 |
| `ERR_DNEVNIK_STORNO` | Isto kao prethodni red, u konačnim knjiženjima | `DNEVNIK`, `ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | konačni | N21 |
| `ERR_RM_DNEVNIK_VRACEN_IZL` | Isti uslov sa `RELATIVNO` = 0 (po nazivu: vraćen izlaz) | `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | RM_ | N21 |
| `ERR_DNEVNIK_VRACEN_IZL` | Isto kao prethodni red, u konačnim knjiženjima | `DNEVNIK`, `ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | konačni | N21 |
| `ERR_RM_POS_RACUN_STORNO` | Vrsta 234 (po nazivu: POS račun), stavka sa `IZLAZ` < 0 i `RELATIVNO` = 1 | `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | RM_ | N21 |
| `ERR_RM_POS_RAC_VRACEN_IZL` | Vrsta 234, stavka sa `IZLAZ` < 0 i `RELATIVNO` = 0 | `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | RM_ | N21 |
| `ERR_RM_POS_RACUN_STRONO` | Vrsta 234, svaka stavka sa `IZLAZ` < 0; zaglavlje se ponavlja za svaku stavku | `RM_DNEVNIK`, `RM_ZAGLAVLJE` | T2 | RM_ | N21 |
| `ERR_MP_POS_RACUN_STORNO` | Isti uslov, svako zaglavlje jednom | `RM_DNEVNIK`, `RM_ZAGLAVLJE` | T2 | RM_ | N21 |
| `ERR_RM_POS_RACUN_PRAZAN` | Vrsta 234, zaglavlje bez ijedne stavke | `RM_DNEVNIK`, `RM_ZAGLAVLJE` | T3 | RM_ | N1 |

### Zarade

| Pogled | Šta znači vraćeni red | Tabele | T | Skup | Nedostatak |
|---|---|---|---|---|---|
| `ERR_ZARADA_OBUSTAVE` | Preostali dug obustave odstupa od (preostale rate × iznos rate) za više od 0,5 | `RADNIK`, `ZARADA_OBUSTAVA`, `ZARADA_OBUSTAVA_OBRACUN` | T2 | nijedan | N22 |
| `ERR_ZARADA_NE_OBRADJENE_ZARADE` | Zarada radnika sa `URADJEN_OBRACUN` = 0 | `RADNIK`, `RM_RADNIK_ZARADA`, `ZARADA_VRSTA` | T2 | RM_ | — |
| `ERR_ZARADA_NE_OBRADJ_BOL30D` | Bolovanje preko 30 dana sa `URADJEN_OBRACUN` = 0 | `ODLUKA_O_BOLOV_30DANA`, `RADNIK`, `ZARADA_VRSTA` | T2 | nijedan | — |
| `ERR_ZARADA_NE_OBRADJ_POROD` | Porodiljsko odsustvo sa `URADJEN_OBRACUN` = 0 | `ODLUKA_O_PORODILJSKOM`, `RADNIK`, `ZARADA_VRSTA` | T2 | nijedan | — |

### Brojevi, datumi i status dokumenata

| Pogled | Šta znači vraćeni red | Tabele | T | Skup | Nedostatak |
|---|---|---|---|---|---|
| `ERR_RM_DUPLI_DOKUEMNTI` | Isti objekat, vrsta, broj i oznaka na više dokumenata | `RM_ZAGLAVLJE` | T2 | RM_ | N10 |
| `ERR_DUPLI_DOKUMENTI` | Isto kao prethodni red, u konačnim knjiženjima | `ZAGLAVLJE` | T2 | konačni | N10 |
| `ERR_RM_DUPLI_DOK_PO_NAC_PL` | Isto kao gore i isti način plaćanja; podskup prethodnog | `RM_ZAGLAVLJE` | T2 | RM_ | N10 |
| `ERR_DUPLI_DOK_PO_NAC_PL` | Isto kao prethodni red, u konačnim knjiženjima | `ZAGLAVLJE` | T2 | konačni | N10 |
| `ERR_DOK_VAN_TEKUCE_GODINE` | Datum dokumenta, prometa, knjiženja ili otpremnice izvan perioda rada iz `OSNOVNI_PODACI` | `OSNOVNI_PODACI`, `RM_ZAGLAVLJE`, `OBJEKAT`, `VRSTA_DOKUMENTA` | T2 | RM_ | N11 |
| `ERR_RM_DATUMI_VECI_OD_TRENUTNOG` | `DATUM_DOKUMENTA` je u budućnosti | `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | RM_ | N11 |
| `ERR_KO_DATUMI_VECI_OD_TRENUTNOG` | Isto kao prethodni red, u konačnim knjiženjima | `ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T2 | konačni | N11 |
| `ERR_NE_ZAKLJUCANI_DOKUMENTI` | Dokument sa `ZAKLJUCAN` = 0 | `RM_ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T3 | RM_ | — |
| `ERR_NE_ZAKLJUCANI_DOK_KON` | Isto kao prethodni red, u konačnim knjiženjima | `ZAGLAVLJE`, `VRSTA_DOKUMENTA` | T3 | konačni | — |
| `ERR_RM_SVI_DOKUMENTI` | Nije greška: svi dokumenti, bez uslova | `RM_ZAGLAVLJE` | — | RM_ | N20 |
| `ERR_SVI_DOKUMENTI` | Isto kao prethodni red, u konačnim knjiženjima | `ZAGLAVLJE` | — | konačni | N20 |

### Matični podaci

| Pogled | Šta znači vraćeni red | Tabele | T | Skup | Nedostatak |
|---|---|---|---|---|---|
| `ERR_DUPLE_SIFRE_ARTIKALA` | Artikal čija se `SIFRA` ponavlja | `ARTIKAL` | T3 | nijedan | — |
| `ERR_DUPLI_BARKOD` | Barkod dodeljen više puta | `ARTIKAL`, `ARTIKAL_BARKOD` | T3 | nijedan | N4 |
| `ERR_DUPLI_OSNOVNI_BARKOD` | Isti `OSNOVNI_BARKOD` na više artikala | `ARTIKAL` | T3 | nijedan | N4 |
| `ERR_SIFRA_I_BARKOD_ISTI` | Šifra artikla jednaka nekom barkodu, svom ili tuđem | `ARTIKAL`, `ARTIKAL_BARKOD` | T3 | nijedan | — |
| `ERR_ART_BARKOD_IMA_PROMENE_OBJ` | Artikal bez barkoda sa količinom <> 0 u objektu | `ARTIKAL`, `ARTIKAL_BARKOD`, `RM_TRENUTNO_STANJE`, `OBJEKAT` | T3 | RM_ | — |
| `ERR_ART_BARKOD_IMA_PROMENE` | Artikal bez barkoda koji ima promet | `ARTIKAL`, `ARTIKAL_BARKOD`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT` | T3 | RM_ | N1 |
| `ERR_ART_BARKOD_NEMA_PROMENE` | Namera: artikal bez barkoda i bez prometa. Uvek prazan | `ARTIKAL`, `ARTIKAL_BARKOD`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT` | T4 | RM_ | N5 |
| `ERR_ART_BARKOD_NEMA_PROMENE_OBJ` | Ista namera, po objektu. Uvek prazan | `ARTIKAL`, `ARTIKAL_BARKOD`, `RM_DNEVNIK`, `RM_ZAGLAVLJE`, `OBJEKAT` | T4 | RM_ | N5 |
| `ERR_ARTIKAL_BARKOD` | Artikal bez ijednog barkoda | `ARTIKAL`, `ARTIKAL_BARKOD` | T4 | nijedan | N1 |
| `ERR_ISTI_ARTIKLI_24` | Artikli kojima je prvih 24 znakova naziva isto | `ARTIKAL` | T4 | nijedan | N23 |
| `ERR_ISTI_ARTIKLI_30` | Isto, prvih 30 znakova | `ARTIKAL` | T4 | nijedan | N23 |
| `ERR_ISTI_ARTIKLI_32` | Isto, prvih 32 znaka | `ARTIKAL` | T4 | nijedan | N23 |
| `ERR_ARTIKAL_SKLADISTE` | Artikal bez lokacije u skladištu | `ARTIKAL`, `ARTIKAL_SKLADISTE` | T4 | nijedan | — |
| `ERR_ARTIKAL_SKLADISTE_OBJ` | Namera: artikal iz prometa bez lokacije. Spoj je pogrešan, pa prijavljuje pogrešan artikal | `ARTIKAL`, `ARTIKAL_SKLADISTE`, `RM_DNEVNIK`, `RM_ZAGLAVLJE` | T4 | RM_ | N3 |
| `ERR_PP_BEZ_TEKUCEG_RACUNA` | Partner bez detalja vrste 3 (po nazivu: tekući račun) | `POSLOVNI_PARTNER_DETALJI`, `MESTO`, `POSLOVNI_PARTNER` | T4 | nijedan | — |
| `ERR_KARAKTERISTIKA_DNEVNIK` | Karakteristika artikla čija vrednost ne postoji u šifarniku | `ARTIKAL`, `ARTIKAL_KARAKTERISTIKA`, `KARAKTERISTIKA_DNEVNIK` | T4 | nijedan | N4 |

## Kontrole koje su pogrešne ili nepotpune

"Test" znači da je ponašanje ponovljeno na praznoj bazi sa nekoliko izmišljenih redova (Firebird 3.0.11). Ostalo je zaključak iz tela pogleda.

| Br. | Pogledi | Problem | Dokaz | Posledica |
|---|---|---|---|---|
| N1 | `PROKNJ_N_BEZREDOVA`, `PROKNJ_N_RM_BEZREDOVA`, šest pogleda `NALOG_PRAZAN*`, `ARTIKAL_BARKOD`, `ART_BARKOD_IMA_PROMENE`, `RM_POS_RACUN_PRAZAN` | `NOT IN` nad kolonom koja sme biti NULL. Jedan NULL u podupitu daje prazan rezultat za sve redove | `ERR_PROKNJ_N_BEZREDOVA` linije 28-30; `ERR_NALOG_PRAZAN_NEMA_ZAG` 32-35. Test: 1 red pre, 0 posle upisa jednog NULL | Lažno "nema grešaka". Pogledi `ERR_ZADUZENJA_*` izričito traže `ZAGLAVLJE_ID` NULL ili 0, dakle autor je NULL očekivao |
| N2 | `NE_FORMIRANI_KON_DOK`, `NE_FORMIRANI_KON_DOK_KNJ2` | Spoj je samo po vrsti dokumenta, a uslov traži da konačni dokument ima `BROJ_DOKUMENTA` NULL. Prvi pored toga traži vezu označenu `NE_KORISTI_SE` <> 0; drugi koristi unutrašnji spoj | Linije 38-52, odnosno 40-57. Test: dokument bez konačnog para, 0 redova u oba; red se pojavi tek kad neki konačni dokument nema broj | Nepreneta dokumenta se ne otkrivaju |
| N3 | `ARTIKAL_SI_UPOTREBA`, `ARTIKAL_SKLADISTE_OBJ` | Prvi je doslovno isti kao `ARTIKAL_SI_MAGACIN`; par za osnovna sredstva čita `RM_DNEVNIK_UPOTREBA`. Drugi spaja `RM_DNEVNIK.ID` sa `ARTIKAL.ID` umesto `ARTIKAL_ID` | Skripta poređenja tela; linija 16. Test: za stavku 500 artikla 1 prijavljen je artikal 500 | Sitan inventar u upotrebi se ne proverava; prijavljen je pogrešan artikal |
| N4 | `DUPLI_BARKOD`, `DUPLI_OSNOVNI_BARKOD`, `KONTO`, `KONTO_NAD`, `KARAKTERISTIKA_DNEVNIK` | Bazno ograničenje već sprečava tu grešku: UNIQUE nad `BARKOD`, `OSNOVNI_BARKOD`, `KONTO_NAD.OZNAKA`, jedinstveni indeks nad `KONTO.OZNAKA`, strani ključ nad karakteristikom | DDL ograničenja. Test: drugi isti barkod je odbijen | Rezultat je prazan dok ograničenje važi. Red znači da ograničenje na kopiji ne važi ili da je indeks oštećen. Poslednji ima izuzetak: NULL veza uz prazan šifarnik (test) |
| N5 | `ART_BARKOD_NEMA_PROMENE`, `ART_BARKOD_NEMA_PROMENE_OBJ` | Traže artikal koji ima stavku u `RM_DNEVNIK` i istovremeno je nema | Linije 95 i 103-104, odnosno 99 i 107-108. Test: 0 redova za artikal bez barkoda i prometa | Uvek prazni, a skupi |
| N6 | `NEGATVINA_RUC`, `RM_NEGATVINA_RUC`, `DOK_KONTROLA_RUC`, `RM_DOK_KONTROLA_RUC` | Porede cenu **pre** rabata; i `VRED_RAZLIKA_U_CENI` triger računa pre rabata (`RM_DNEVNIK_BIU0_RACUN`, linija 491). Nema filtera tipa ni smera, pa sniženja, povrati i popisi daju redove. Stavke sa nabavnom cenom 0 izostaju iz `KONTROLA_RUC` | Linije 34-35, 32-33 i 43. Test: nabavna 100, prodajna 120, posle rabata 90: gubitak 10, a 0 redova u `NEGATVINA_RUC`, dok `KONTROLA_RUC` pokazuje +20 % | Gubitak zbog rabata je nevidljiv |
| N7 | `PDV_IZLAZ`, `PDV_IZLAZ_RM`, `PDV_ULAZ`, `PDV_ULAZ_RM` | a) Uzima samo `OBRACUNATI_PDV1`; trigeri upisuju i PDV2, PDV3 i poljoprivrednu naknadu. b) Tip 55 i 57 obračunava triger za izlaz, na osnovicu posle rabata, a `PDV_ULAZ` poredi vrednost pre rabata. c) Prag 0,5 je po stavci: 100 stavki po 0,4 sakriva 40. d) NULL u iznosu izbacuje stavku. e) Tipovi izvan liste se ne proveravaju. f) Tip 56 i 58 u konačnim knjiženjima ne obrađuje triger za izlaz, pa kolone posle rabata mogu ostati prazne | Linije 19 i 28-29; `DNEVNIK_BIU0_RACUN` 136, 485, 506. Test a: 1.000 + PDV2 100 = 1.100, odstupanje −100. Test b: rabat 10 %, odstupanje −20. Test d: 0 redova | Lažne uzbune i propušteni zbirovi. Pre upotrebe dodati sve vrste PDV i porediti zbir po dokumentu |
| N8 | `LOSE_NIVELACIJE_RM` | Ime kaže `RM`, a čita konačna. Poredi razliku sa PDV, a triger upisuje razliku bez PDV kad programski modul vrste dokumenta nije 1 | Linije 19-21 i 25-26; `RM_DNEVNIK_BIU0_NIVELACIJA` 98-109 i 223-246. Test: 10 kom., 120 na 132 sa PDV, upisano 100, odstupanje 20 | Početne nivelacije bez kontrole; moguće lažne uzbune |
| N9 | `OBAVEZE_PP_BEZ_ZAGL_K`, `ZADUZENJA_PP_BEZ_ZAGL`, `ZADUZENJA_PP_BEZ_ZAGL_K` | Sva tri spajaju partnera preko `KONTO_KUP`. Za obaveze bi se očekivao `KONTO_DOB`. Partneri sa istim kontom umnožavaju red | Linija 115. Test: konto dobavljača 0 redova; isti konto kod dva partnera 2 reda | Obaveze prema dobavljačima verovatno izostaju. Zbirovi iznosa iz pogleda nisu pouzdani |
| N10 | Četiri pogleda `DUPLI_DOK*` | Kolona `ID` je **zbir** ID-jeva grupe, ne ID dokumenta. Pogledi po načinu plaćanja su podskup prvih | Linija 9, odnosno 10. Test: dokumenti 3 i 4 daju ID 7 | Nikad ne otvarati dokument po tom ID-ju |
| N11 | `DOK_VAN_TEKUCE_GODINE`, dva pogleda `DATUMI_VECI_OD_TRENUTNOG` | Prvi dva puta proverava `DATUM_KNJIZENJA` (verovatno je drugi trebalo da bude drugi datum) i spaja sve redove `OSNOVNI_PODACI`. Druga dva prikazuju pet datuma, a proveravaju samo `DATUM_DOKUMENTA` | Linije 33-37 i 24; linija 22 | Budući datum prometa ili knjiženja ostaje neotkriven. Više redova u `OSNOVNI_PODACI` daje lažne uzbune |
| N12 | `PROKNJIZEN_NALOG*`, `PROKNJ_N_*`, dva pogleda `NE_PROKNJ_*TROSAK_PODELA` | Unutrašnji spoj sa partnerom izbacuje dokumente bez partnera (`POSLOVNI_PARTNER_ID` 0 ili NULL). `PROKNJIZEN_NALOG*` traži i da je red u istom nalogu na koji pokazuje dokument. Trošak bez podele se ne vidi | `ERR_PROKNJIZEN_NALOG` 27-31; `ERR_PROKNJ_N_BEZREDOVA` 23; `ERR_NE_PROKNJ_TROSAK_PODELA` 23-24. Test: 1 red sa partnerom, 0 bez njega, 0 za drugi nalog | Interni dokumenti i knjiženja u pogrešan nalog ostaju neotkriveni |
| N13 | `NEPOZNAT_NALOG_U_ZAGL`, `RM_NEPOZNAT_NALOG_U_ZAGL` | `NALOG_ID` ima podrazumevanu vrednost 0. Bez naloga sa ID 0 svaki neproknjižen dokument je u rezultatu; NULL nikad nije | Linija 33. Test: 0 daje red, NULL ne daje | Odvojiti `NALOG_ID` = 0 od ostalih: samo ostali su prava siročad |
| N14 | `NEZATVORENI_NALOZI`, `NEZATVORENI_NALOZI_KON` | Provera je tačna, ali samo za ceo nalog. Ne vidi dokument koji nije u ravnoteži unutar uravnoteženog naloga, ni redove bez naloga | Linije 18-22 | Dopuniti ravnotežom po dokumentu |
| N15 | `NE_FORMIRANI_FIN_DOK`, `RM_NE_FORMIRANI_FIN_DOK` | Svaka veza zadovoljava uslov, ne samo ona ka finansijskom dokumentu. Više pravila za istu vrstu umnožava red | Linije 36-43. Generatori tabela veze su 0 i 1 | Ako se tabela veze ne koristi, pogled vraća sve dokumente tih vrsta |
| N16 | Četiri pogleda `ROB_DOK*_BEZ_NABC*` | Nema ID stavke ni artikla, pa se dokument ponavlja. Nema filtera za usluge ni za tip. Vrsta 394 izuzeta je samo na izlazu. Negativna ili NULL nabavna vrednost se ne prijavljuje | Linije 34-38, odnosno 34-36 | Očekivati lažne uzbune za usluge |
| N17 | `NE_FORMIRANI_ROB_INT_DOK` | Proverava samo da veza postoji, ne i da druga strana postoji, da je suprotnog smera i da su količine i vrednosti iste. Nema konačnog para | Linije 38-43 | Razlika između izlaza i ulaza u prenosu ostaje skrivena |
| N18 | `ARTIKAL_TARIFA`, `ARTIKAL_TARIFNI_BROJ`, `ARTIKAL_GRUPA_AMORTIZACIJE`, `ARTIKAL_GRUPA_PORESKA` | Važenje samo na današnji dan. `DO_DATUMA` NULL znači "ne važi". Više tarifa u istom periodu se ne prijavljuje | Linija 10, odnosno 12. Osetljivi i na NULL kao u N1 | Lažne uzbune za neograničeno važenje; istorijski promet nije proveren |
| N19 | `TS_NEG_PROS_CENE`, `TS_NEG_PROS_CENE_RM` | Samo negativne prosečne cene. Negativna `KOLICINA`, količina bez vrednosti i vrednost bez količine se ne prijavljuju | Linije 131-141 | Te greške zaliha ostaju van kontrole |
| N20 | `SVI_DOKUMENTI`, `RM_SVI_DOKUMENTI`, `DOK_KONTROLA_RUC`, `RM_DOK_KONTROLA_RUC` | Nema uslova greške | Linija 138; linija 43 | Ne brojati kao greške |
| N21 | Četiri pogleda `DNEVNIK_*` i četiri POS pogleda sa `IZLAZ` < 0 | Povrat i storno su redovan posao; red nije greška sam po sebi. `RACUN_STRONO` je zbir `RACUN_STORNO`, `RAC_VRACEN_IZL` i stavki sa `RELATIVNO` NULL. POS pogledi postoje samo za `RM_` | Linije 60-62; 151-153. Test: 3 = 1 + 1 + 1 | Koristiti za pregled, ne sabirati |
| N22 | `ZARADA_OBUSTAVE` | `UKUPNO_RATA` i `UKUPNO_RATA_UPLACENO` nemaju podrazumevanu vrednost; NULL izbacuje obustavu | Linije 84-89. Test: dug 1.000, plaćeno 200, 8 rata po 90: razlika 80; sa NULL ratama 0 redova | Obustave bez plana rata nisu proverene |
| N23 | `ISTI_ARTIKLI_24`, `ISTI_ARTIKLI_30`, `ISTI_ARTIKLI_32` | Broje se samo nazivi **duži** od granice; dva ista kratka naziva se ne nalaze. Rezultati su ugnežđeni (32 u 30 u 24) | Linije 85-91. Test: dva ista naziva od 6 znakova, 0 redova | Pokrenuti samo 24 i dodati tačno isti naziv |
| N24 | Pogledi sa oznakama `PROKNJIZEN`, `ZAKLJUCAN`, `RELATIVNO`, `URADJEN_OBRACUN` | Porede sa 0 ili 1; kolone dozvoljavaju NULL i tada red izostaje | Definicije kolona | Prvo prebrojati NULL u tim kolonama |

### Kontrole bez para

26 parova `RM_`/konačni ima istu logiku: 24 su tekstualno ista kada se ukloni prefiks, a `NE_FORMIRANI_FIN_DOK` i `SVI_DOKUMENTI` razlikuju se samo po skraćenicama i redosledu kolona.

- **Samo konačni, nema `RM_`:** `ERR_OBAVEZE_PP_BEZ_ZAGL_K`, `ERR_LOSE_NIVELACIJE_RM`.
- **Samo `RM_`, nema konačnog:** interni prenosi, svih pet POS pogleda, dokumenti van tekuće godine, četiri pogleda osnovnih sredstava i sitnog inventara, `ERR_ARTIKAL_SKLADISTE_OBJ`, četiri pogleda barkoda i neobrađene zarade.

## Redosled pokretanja na izolovanoj kopiji

Vremena su izmerena na **izmišljenoj** bazi: broj redova je jednak gornjim granicama generatora (13.063 artikla, 128.828 i 37.639 zaglavlja, 252.901 i 193.710 stavki, 251.220 i 194.194 reda naloga), osim `TRENUTNO_STANJE` sa 300.000. Tabele zarada, troškova i specijalnih konta bile su prazne, pa njihova vremena nisu merena. Koristiti ih samo za poređenje pogleda, ne kao prognozu.

Uzrok troška: osim primarnih i stranih ključeva, skoro da nema indeksa. Bez indeksa su, na primer, `FIN_NALOG_DNEVNIK.ZAGLAVLJE_ID`, `ZAGLAVLJE.NALOG_ID`, `RM_ZAGLAVLJE.ZAGLAVLJE_ID`, `ARTIKAL_BARKOD.ARTIKAL_ID` i `ARTIKAL.SIFRA`. Podupit se zato čita iz početka za svaki spoljni red.

| Korak | Šta pokrenuti | Očekivani trošak |
|---|---|---|
| 0 | Priprema: kopija bez veze sa mrežom, transakcija samo za čitanje, statistika indeksa ažurirana pri vraćanju kopije. Zatim prebrojati NULL i 0 (upit niže) | Jedno čitanje po tabeli |
| 1 | T1 knjiženja: `NEZATVORENI_NALOZI*`, `PROKNJIZEN_NALOG*`, `NE_PROKNJIZENI_*`, `NE_PROKNJ_*TROSAK_PODELA` | Puno čitanje zaglavlja ili naloga; do 1,2 s |
| 2 | T1 iznosi: četiri `PDV_*`, četiri `ROB_DOK*_BEZ_NABC*`, dva `TS_NEG_PROS_CENE*`, `LOSE_NIVELACIJE_RM` | Puno čitanje stavki i spojevi po ključu; do 1,9 s |
| 3 | Zamene za `PROKNJ_N_*`, `NE_FORMIRANI_KON_DOK*` i `NE_FORMIRANI_ROB_INT_DOK` | Originali: prekinuti posle 40 s, osim `KON_DOK_KNJ2` (0,6 s, ali ne radi). Isprobane zamene za sva tri pitanja: ispod 1 s svaka |
| 4 | T2 veze i dokumenti: `NEPOZNAT_NALOG*`, `NE_FORMIRANI_FIN_DOK*`, `ZADUZENJA_*`, `OBAVEZE_*`, `DUPLI_DOK*`, datumi, `NEGATVINA_RUC*`, storno i POS | Puno čitanje i sortiranje; do 1,1 s |
| 5 | `NALOG_PRAZAN*`. Dovoljna su dva osnovna; `IMA_ZAG` i `NEMA_ZAG` su njihova podela | Osnovni 0,2 s; `IMA_ZAG` i `NEMA_ZAG` 2 s (konačni) i 15 s (`RM_`) |
| 6 | Osnovna sredstva i sitan inventar, tarife, `ISTE_NIP_CENE*`, `NE_ZAKLJUCANI_*`, obustave, zarade | Do 2 s; zarade i obustave nisu merene |
| 7 | Matični podaci: brzi u izvornom obliku (`SIFRA_I_BARKOD_ISTI`, `ARTIKAL_SKLADISTE`, `PP_BEZ_TEKUCEG_RACUNA`), ostali preko zamena | Brzi ispod 0,1 s. `ARTIKAL_BARKOD` 32 s. `DUPLE_SIFRE_ARTIKALA`, tri `ISTI_ARTIKLI_*` i `ART_BARKOD_IMA_PROMENE*` prekinuti posle 60 s; zamene ispod 1 s |
| — | Ne pokretati: `ART_BARKOD_NEMA_PROMENE*` (uvek prazni, prekinuti posle 60 s), `SVI_DOKUMENTI*`, `DOK_KONTROLA_RUC*` (do 2,2 s, vraća svaku stavku), `ARTIKAL_SI_UPOTREBA`, `ARTIKAL_SKLADISTE_OBJ`. Pogledi iz N4 samo kao provera ograničenja | |

Pravila za pokretanje:

- Prvo `COUNT(*)`, pa najviše 20 primera, i to samo sa ID kolonama. Pogledi zarada vraćaju ime i JMBG, a `ROB_DOK*` PIB partnera: te kolone ne izvoziti.
- Vremensko ograničenje po upitu, na primer 5 minuta. Prekinut upit zapisati kao "nije izmereno", nikad kao 0.
- Uz svaki broj zapisati broj NULL vrednosti iz koraka 0. Bez toga rezultat pogleda iz N1 nije upotrebljiv.
- Ne sabirati poglede koji su podskup drugih (N10, N21, N23, `NALOG_PRAZAN*`).

Korak 0, prebrojavanje NULL i 0 (isto ponoviti za `RM_` tabelu i za ostale kolone iz N1 i N24):

```sql
SELECT COUNT(*) AS REDOVA,
       SUM(IIF(ZAGLAVLJE_ID IS NULL, 1, 0)) AS DOK_NULL,
       SUM(IIF(ZAGLAVLJE_ID = 0, 1, 0))     AS DOK_NULA,
       SUM(IIF(FIN_NALOG_ID IS NULL, 1, 0)) AS NALOG_NULL
FROM FIN_NALOG_DNEVNIK;
```

Zamena za `NOT IN`, bez problema sa NULL i sa jednim čitanjem svake tabele. Primer: proknjižen dokument bez redova.

```sql
SELECT ID
FROM (SELECT Z.ID, 1 AS A, 0 AS B FROM ZAGLAVLJE Z WHERE Z.PROKNJIZEN = 1
      UNION ALL
      SELECT F.ZAGLAVLJE_ID, 0, 1 FROM FIN_NALOG_DNEVNIK F WHERE F.ZAGLAVLJE_ID <> 0) X
GROUP BY ID
HAVING SUM(A) > 0 AND SUM(B) = 0;
```

Isti obrazac važi za artikle bez barkoda, interne prenose bez para i nepreneta dokumenta. Za interne prenose dao je isti broj kao originalni pogled na malom primeru, a za nepreneta dokumenta je našao onaj koji oba stara pogleda propuštaju. Za nepreneta dokumenta ključ je vrsta iz `VRSTA_DOKUMENTA_POC_KON` (`NE_KORISTI_SE` = 0) i broj. Taj ključ je `HYPOTHESIS`: treba proveriti da li mu pripadaju i objekat, oznaka i datum, jer prenos u konačna knjiženja nije nađen u procedurama i trigerima baze.

## Kontrole koje ne postoje

Status: `PROPOSED`. Nijedan `ERR_*` pogled ne radi sledeće. Redosled je po finansijskom uticaju.

| Br. | Kontrola | Zašto je važna | T |
|---|---|---|---|
| M1 | `TRENUTNO_STANJE` i `RM_TRENUTNO_STANJE` prema ponovo sabranim stavkama, po artiklu i objektu | Stanje je izvedeno. Početno stanje novog sistema zavisi od njega | T1 |
| M2 | Vrednost zaliha iz robnog prema saldu konta zaliha u glavnoj knjizi | Osnovna provera pre prenosa salda | T1 |
| M3 | Početna prema konačnim knjiženjima: isti dokument, iste količine, vrednosti i PDV | Pogledi za to su neispravni (N2), a iznose ne porede. Prvo utvrditi koja dokumenta namerno ne prelaze u konačna (U-04) | T1 |
| M4 | `KIR`, `KPR` i njihovi `RM_` parovi prema PDV-u iz dokumenata i kontima PDV-a, po poreskom periodu | Zakonska evidencija; nijedan `ERR_*` pogled je ne čita | T1 |
| M5 | `KEPU` prema prometu i nivelacijama objekta | Zakonska evidencija maloprodaje | T1 |
| M6 | Ravnoteža duguje/potražuje po dokumentu i zbir dokumenta prema njegovim redovima u nalogu | Dopuna za N14 | T1 |
| M7 | Red naloga bez postojećeg konta ili dokumenta. `FIN_NALOG_DNEVNIK.KONTO_ID` i oba `ZAGLAVLJE_ID` nemaju strani ključ (`RM_FIN_NALOG_DNEVNIK.KONTO_ID` ga ima) | Siročad koju pogledi sa unutrašnjim spojem prećutno izbacuju | T1 |
| M8 | Negativna količina; količina 0 uz vrednost različitu od 0; dva reda stanja za isti artikal i objekat (nema UNIQUE ograničenja) | Dvostruko ili izgubljeno stanje | T1 |
| M9 | Stavka: vrednost = količina × cena, uz dogovorenu toleranciju iz ADR-0010; PDV = osnovica × stopa tarife na datum prometa | Sadašnji PDV pogledi proveravaju sabiranje, ne i stopu | T1 |
| M10 | Prodaja ispod nabavne vrednosti **posle** rabata | Ispravka za N6 | T2 |
| M11 | Zatvaranje stavki partnera: zatvoreno + preostalo = iznos, nema zatvaranja preko iznosa | Otvorene stavke se prenose u novi sistem | T1 |
| M12 | Fiskalni račun i SEF faktura prema dokumentu: postoji, jedan je i iznos je isti | Usklađenost; nijedan `ERR_*` pogled ne čita te podatke | T1 |
| M13 | Interni prenos: izlaz i ulaz imaju istu količinu i vrednost | Dopuna za N17 | T1 |
| M14 | Izmena zaključanog dokumenta ili zatvorenog perioda. Red u zatvorenom periodu predati vlasniku na odluku | Promena predatih izveštaja | T1 |
| M15 | Zaglavlje bez postojećeg objekta, partnera ili vrste. `ZAGLAVLJE` nema nijedan izlazni strani ključ, a `RM_ZAGLAVLJE` samo vrstu dokumenta | Bez toga prenos tiho gubi dokumente | T2 |
| M16 | Praznine u nizu brojeva dokumenata po objektu i vrsti | Dupli brojevi se traže, a brojevi koji nedostaju ne | T2 |
| M17 | Tarife koje se preklapaju u istom periodu za isti artikal | Dve moguće stope | T2 |
| M18 | Zarade: zbir obustava prema obračunu za ceo period. `P_PROVERI_OBUSTAVE` to radi za jedan obračun, ali upisuje u pomoćnu tabelu, pa nije upit samo za čitanje | Isplata radnicima | T2 |

## Šta nije provereno

- Broj redova i stvarno vreme: nema kopije baze.
- Koje poglede klijent koristi i da li uz njih dodaje svoje filtere. Nijedna procedura, triger ili drugi pogled u bazi ne poziva `ERR_*`.
- Značenje ID-jeva iz konfiguracije i tipova 36, 37 i 55 do 58.
- Usputni nalaz: `VRSTA_DOKUMENTA.ZA_KOND_GRUPISI_ART_PO_NABCENI` je celobrojna kolona sa praznim tekstom kao podrazumevanom vrednošću. U testu je unos bez te kolone odbijen greškom konverzije.

## Kako je provereno

1. Sva 93 tela pročitana su u celini. Spisak tabela i skup potvrđeni su prema `data/catalog/dependencies.csv`.
2. Svih 93 pogleda kompajlirano je u posebnoj, praznoj bazi (Firebird 3.0) sa 49 tabela, bez starih procedura i trigera. Nijedan stari izvoz nije izvršen u celini.
3. Primeri označeni sa "Test" pokrenuti su nad izmišljenim redovima.
4. Skripta je potvrdila da se svako od 93 imena javlja tačno jednom u prvoj koloni kataloga.
