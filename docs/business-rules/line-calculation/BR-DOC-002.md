# BR-DOC-002: Poslednja promenjena kolona određuje obračun

- **Proces / tip dokumenta:** svi tipovi iz BR-DOC-001
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Triger redom poredi staru i novu vrednost svake kolone iz svoje liste (liste su u README, odeljak „Tabele odlučivanja”).
2. Svaka nađena razlika prepisuje oznaku izmene. Ostaje samo poslednja.
3. Izvršava se jedna grana, ona koja odgovara poslednjoj oznaci.
4. Ako su u istom UPDATE promenjene dve kolone, grana prve se ne izvršava. Njena uneta vrednost ostaje upisana, a zavisne kolone ostaju stare.
5. Ako poslednja oznaka nema granu (npr. `MARZA` u `RACUN`), ništa se ne računa.
6. Ako je stara ili nova vrednost NULL, razlika se ne vidi.

## Zaokruživanje
Poređenje je tačno, na skali kolone. Razlika od 0.0001 je promena.

## Parametri
Nema parametara.

## Primer
Tip 2, st = 20, prodajna cena 100 / 120, nabavna 60 / 72, izlaz 10. Jedan UPDATE: `IZLAZ` = 5 i `PROD_CENA_SA_P` = 90.

- Pobeđuje cena: `PROD_CENA_BEZ_P` = 75.0000, `PROD_VRED_BEZ_P` = 375.0000, `PROD_VRED_SA_P` = 450.0000.
- `NAB_VRED_BEZ_P` ostaje 600.0000 (za 10 komada, umesto 300.0000).
- `VRED_RAZLIKA_U_CENI` = 375 − 600 = -225.0000 (umesto 75.0000).

## Dokazi
`RACUN` 149–181; `RACUN_DVA` 140–155; `KALKULACIJA` 150–194; `KALKULACIJA_DVA` 131–171; `POPIS` 104–148; `NIVELACIJA` 112–159. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji promeniti količinu i cenu u jednoj naredbi, pa u dve. Uporediti nabavnu vrednost.

## Sumnja na grešku u postojećem kodu
Nabavna vrednost i razlika u ceni ostaju za staru količinu. Isto: `IZLAZ` = 11 i `MARZA` = 5 u jednoj naredbi menja samo te dve kolone; sve vrednosti ostaju za 10 komada. Da li klijent šalje više kolona odjednom: UNKNOWN.
