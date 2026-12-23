# Zarade: sumnja na greške u starom sistemu

Nijedna nije ispravljena. Status svih: HYPOTHESIS. Ponašanje je dobijeno izvršavanjem na praznoj Firebird 3 bazi sa izmišljenim radnicima. Namera nije poznata, a klijent može da ispravi rezultat posle upisa. U zagradi je oznaka primera iz skripte.

Najvažnije su S-ZR-02, 03, 10, 11, 23, 24 i 25: mogu da promene isplatu bez poruke. S-ZR-34 prekida unos učinka.

Poznate razlike između skupova (R-17) i prazan broj rata (N22) nisu ponovljene: [rm-twins](../../database/rm-twins.md), [err-views](../../database/err-views.md).

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-ZR-01 | Uz satnicu ili obračun po danima ručno ispravljen iznos nestaje pri bilo kojoj izmeni reda | `RM_RADNIK_ZARADA_BIU0` 234–250, 435–440 | izvršeno (B3, C4) | Ispravka zarade izgubljena bez poruke | [BR-PAY-004](BR-PAY-004.md) |
| S-ZR-02 | Obrađen red (`URADJEN_OBRACUN` = 1) nije zaključan i preračunava se po novoj satnici | isti triger 195–196, 396–397, 419–423 | izvršeno (B6: 160.000 → 192.000) | Istorija se razlikuje od isplaćenog | [BR-PAY-004](BR-PAY-004.md) |
| S-ZR-03 | Promena sati ili dana na 0 ostavlja stari iznos | isti triger 134–138, 320–324 | izvršeno (A3, C5) | Isplata za neodrađen rad | [BR-PAY-004](BR-PAY-004.md) |
| S-ZR-04 | Uz mesečnu zaradu i satnicu rezultat zavisi od toga da li je red unet ili izmenjen | isti triger 351–356, 471–483 | izvršeno (B8–B10: 200.000 / 160.000; dovoljna je izmena napomene) | Isti podaci, dva iznosa | [BR-PAY-002](BR-PAY-002.md) |
| S-ZR-05 | `OSNOVNI_IZNOS` isključuje procenat i koeficijent; po danima koristi sate | isti triger 171–174, 240–243, 362–365, 474–477 | izvršeno (A7, C6) | 100 umesto 65 procenata; pun iznos za pola meseca. Moguće je da klijent upisuje već umanjen iznos | [BR-PAY-002](BR-PAY-002.md) |
| S-ZR-06 | Ugovoreni procenat radnog vremena se čita, a ne primenjuje | isti triger 70–71, 81–83, 127 | izvršeno (D5) | Puna zarada za nepuno vreme, ako ugovor sadrži iznos za 100 procenata | [BR-PAY-002](BR-PAY-002.md) |
| S-ZR-07 | Ugovor se bira bez vrste zarade, veze i redosleda | isti triger 67–83 | izvršeno (E1) | Zarada po pogrešnom ugovoru | [BR-PAY-003](BR-PAY-003.md) |
| S-ZR-08 | Više ugovora vrste 1: koeficijenti se sabiraju | isti triger 147–161 | izvršeno (D3: 243.450) | Približno dvostruka zarada | [BR-PAY-003](BR-PAY-003.md) |
| S-ZR-09 | Jedan prazan koeficijent poništava sve | isti triger 147–167 | izvršeno (D4) | Zarada bez koeficijenta | [BR-PAY-003](BR-PAY-003.md) |
| S-ZR-10 | Vrsta 26 bez odluke daje punu zaradu, a sa odlukom ne primenjuje procenat iz odluke. Vrsta 27 bez odluke uz satnicu daje punu zaradu | isti triger 84–111 | izvršeno (F1, F3) | Previsoka naknada | [BR-PAY-005](BR-PAY-005.md) |
| S-ZR-11 | Vrste 26 i 27 uz satnicu: svaka sledeća izmena reda, i napomene, prelazi na redovnu satnicu | isti triger 351–356, 419–440 | izvršeno za obe (F7: 80.000 umesto 50.000; 63.000 → 158.400) | Pogrešna naknada | [BR-PAY-005](BR-PAY-005.md) |
| S-ZR-12 | Dve odluke istog dana prekidaju upis | isti triger 87–94, 104–110 | izvršeno (F5, X6) | Nemoguć unos dok se odluke ne isprave | [BR-PAY-005](BR-PAY-005.md) |
| S-ZR-13 | Jednostruka preciznost i odsecanje odnosa na 8 decimala | isti triger 4–27, 354–371, 481 | izvršeno (H: 493 od 1.500 redova, do 0,02; uz koeficijent do 0,06) | Pare razlike po redu; 65 procenata od 300.000 daje 194.999,99 | [BR-PAY-002](BR-PAY-002.md) |
| S-ZR-14 | Razlika se ne osvežava kada se promeni iznos reda i ne računa pri unosu | isti triger 509–533 | izvršeno (G1, G3) | Stara razlika uz novi iznos | [BR-PAY-006](BR-PAY-006.md) |
| S-ZR-15 | Naziv vrste zarade koji počinje sa „NEPLA“ poništava iznos, osim iznosa iz radnih lista | isti triger 534–537 | izvršeno (A8) | Preimenovanje šifarnika menja obračun | [BR-PAY-002](BR-PAY-002.md) |
| S-ZR-16 | Promena radne jedinice preskače ceo obračun, iako su u istoj izmeni promenjeni sati | isti triger 31–35 | izvršeno (A12) | Stari iznos uz nove sate | [BR-PAY-002](BR-PAY-002.md) |
| S-ZR-17 | Konačno zaglavlje uvek uzima stopu za radni odnos 1 | `POREZ_UMANJENJE_BI0` 19 | izvršeno (I2) | Pogrešna stopa u konačnom zaglavlju za ostale odnose, ako je klijent ne prepiše | [BR-PAY-007](BR-PAY-007.md) |
| S-ZR-18 | Period obračuna koji prelazi promenu šifarnika daje nule u konačnom | isti triger 17–18, 29–30, 40–41 | izvršeno (I3) | Zaglavlje bez stope, umanjenja i osnovica | [BR-PAY-007](BR-PAY-007.md) |
| S-ZR-19 | Promena datuma isplate ne osvežava vrednosti u početnom | `RM_POREZ_UMANJENJE_BI0` 11, 25, 37 | izvršeno (I5) | Stopa i osnovice sa starog datuma | [BR-PAY-007](BR-PAY-007.md) |
| S-ZR-20 | Doprinosi po vrstama: zbir i radnik koriste različit datum | `P_IZRACUNAJ_ZARADE_UKUPNO` 221, 434; `P_IZRACUNAJ_ZARADE_PRIMANJA_UK` 121, 275; `P_IZRAC_ZARADE_PO_RADNIKU` 129, 300 | izvršeno (J2: 0, J4: 101) | Rekapitulacija bez doprinosa posle promene šifarnika | [BR-PAY-008](BR-PAY-008.md) |
| S-ZR-21 | Dve važeće vrste doprinosa iste šifre prekidaju zbir | `P_IZRACUNAJ_ZARADE_UKUPNO` 229–239, 441–454 | izvršeno (J10) | Rekapitulacija ne radi | [BR-PAY-008](BR-PAY-008.md) |
| S-ZR-22 | Zbir primanja prikazuje doprinose celog obračuna | `P_IZRACUNAJ_ZARADE_PRIMANJA_UK` 128–139, 282–295 | izvršeno (J7: 302 uz primanje 300) | Dvostruko prikazani doprinosi, ako se zbirovi sabiraju | [BR-PAY-008](BR-PAY-008.md) |
| S-ZR-23 | Kontrola obustava ne prijavljuje radnika bez reda zarade ni radnika sa praznim obustavama; vrednost prethodnog radnika može dati lažan nalaz (pročitano) | `P_PROVERI_OBUSTAVE` 40, 47–50 | izvršeno (K1, K3–K5) | Obustava bez umanjenja isplate ostaje neotkrivena | [BR-PAY-009](BR-PAY-009.md) |
| S-ZR-24 | Učinak grupe se ne deli: grana za podelu je nedostižna | `RM_RADNIK_OPERACIJA_DNEV_AIU0` 307 i 362 | izvršeno (L6) | Grupa od 4 dobija četvorostruki iznos, ako se svi članovi unose sa punom količinom | [BR-PAY-011](BR-PAY-011.md) |
| S-ZR-25 | Cena za vreme: od druge promene količine zarada pogrešna | `RM_RADNIK_OPERACIJA_DNEV_BIU0` 13–31; vreme reda se ne menja | izvršeno (L9: 1.500 umesto 3.000; L29: 200 umesto 2.000) | Radnik potplaćen ili preplaćen | [BR-PAY-011](BR-PAY-011.md) |
| S-ZR-26 | Promena radnika briše posebnu cenu artikla | `RM_RADNIK_OPERACIJA_DNEV_AIU0` 104–124 | izvršeno (L12: 80 → 50) | Pogrešna cena rada | [BR-PAY-010](BR-PAY-010.md) |
| S-ZR-27 | Period važenja cene operacije se ne proverava | isti triger 95–97, 113–115, 228–230 | izvršeno (L10) | Rad po isteklom cenovniku | [BR-PAY-010](BR-PAY-010.md) |
| S-ZR-28 | Promena operacije postavlja kategoriju na 0 kada je dozvoljena druga kategorija | isti triger 262–268 | izvršeno (L25) | Pogrešna cena uz 318 = 1 | [BR-PAY-010](BR-PAY-010.md) |
| S-ZR-29 | Naknadni procenat ili dodatak učinka nema dejstvo; povratak na osnovnu jedinicu ne vraća cenu | `..._BIU0` 8, 72; `..._AIU0` 550 | izvršeno (L3, L21) | Prikazan dodatak koji nije u zaradi | [BR-PAY-011](BR-PAY-011.md) |
| S-ZR-30 | Zarada po dokumentu se pri unosu ne računa, a nula ne briše staru; prednost je suprotna komentaru | `RM_ZAGLAVLJE_RADNIK_ZARADA_BIU0` 6–62 | izvršeno (M1, M5, M6) | Zarada 0 ili zastarela | [BR-PAY-012](BR-PAY-012.md) |
| S-ZR-31 | Ostatak odmora u ostalim redovima ostaje star; zbir preko svih godina | `RM_RADNIK_GODISNJI_ODMOR_BU0` 7–19 | izvršeno (N2) | Dva različita stanja odmora | [BR-PAY-013](BR-PAY-013.md) |
| S-ZR-32 | Obrađena pogodnost menja iznos kada se šifarnik promeni | `RADNIK_POGODNOST_BIU0` 6–12 | izvršeno (P3) | Istorija se razlikuje od isplaćenog | [BR-PAY-013](BR-PAY-013.md) |
| S-ZR-33 | Pogled poredi planirane sate sa svakim redom, a ne sa zbirom radnika | `VW_ZARADA_SATI_RADA` 29 | izvršeno (R1: 120 + 40 = 160, oba reda prijavljena) | Lažna upozorenja | [BR-PAY-001](BR-PAY-001.md) |
| S-ZR-34 | Učinak sa procentom dodatka: zarada reda preko oko 922 prekida unos i promenu količine greškom prekoračenja | `RM_RADNIK_OPERACIJA_DNEV_AIU0` 307–333, `RM_RADNIK_OPERACIJA_DNEV_BIU0` 33–52 | izvršeno (c = 50, 10 %: n = 16 prolazi, n = 17 ne) | Učinak sa dodatkom ne može da se unese za uobičajene iznose | [BR-PAY-011](BR-PAY-011.md) |
| S-ZR-35 | Uz mesečnu zaradu promena samo fonda sati ili `OSNOVNI_IZNOS` ne preračunava red | `RM_RADNIK_ZARADA_BIU0` 128–250, 300–540 | izvršeno (fond 160 → 200, iznos ostaje 160.000) | Iznos ne odgovara podacima u redu | [BR-PAY-004](BR-PAY-004.md) |
| S-ZR-36 | Šifra vrste doprinosa koja nije broj prekida zbir | `P_IZRACUNAJ_ZARADE_UKUPNO` | izvršeno | Rekapitulacija ne radi | [BR-PAY-008](BR-PAY-008.md) |
