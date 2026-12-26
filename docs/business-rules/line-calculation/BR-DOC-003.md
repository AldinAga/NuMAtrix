# BR-DOC-003: ZATVOREN kao jednokratna brava

- **Proces / tip dokumenta:** svi tipovi
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
`ZATVOREN` u ovim trigerima nije stanje dokumenta, nego oznaka „red je već obračunat u ovoj naredbi”.

1. `CENA_TARIFA` upisuje 1 kad popuni početne cene i kad se promeni `FISKALNO`.
2. `RACUN`, `RACUN_DVA`, `KALKULACIJA` i `POPIS` izlaze ako je `ZATVOREN` = 1. Upisuju 1 čim uoče promenu bilo koje kolone sa svoje liste, i kad ta kolona nema granu i ništa se ne izračuna.
3. `KALKULACIJA_DVA` ne proverava `ZATVOREN`, pa radi i posle `KALKULACIJA` u istoj naredbi.
4. `NIVELACIJA` proverava `ZATVOREN` pre tipa dokumenta: ako je 1, upisuje 0 i izlazi.

Posledica tačke 2: ako se u istoj naredbi promene `MARZA` i cena u valuti, `RACUN` samo upiše 1, a `RACUN_DVA` preskače red. Cena u valuti ostaje upisana, a ništa se ne obračuna.

Zato je u bazi posle svake naredbe 0. Ako klijent pošalje `ZATVOREN` = 1, taj UPDATE se upisuje bez obračuna, a sledeći se računa normalno.

## Zaokruživanje
Nema iznosa.

## Parametri
Nema parametara.

## Primer
Tip 2, prodajna cena 100 / 120, izlaz 10, `PROD_VRED_BEZ_P` = 1000.0000. UPDATE `ZATVOREN` = 1, `IZLAZ` = 2: `PROD_VRED_BEZ_P` ostaje 1000.0000, `ZATVOREN` u bazi je 0. Sledeći UPDATE `IZLAZ` = 3: `PROD_VRED_BEZ_P` = 300.0000.

Tip 2, 79 = 1, kurs 117.2, izlaz 10. UPDATE `MARZA` = 5 i `FAKT_CENA_EURO_BEZ_PDV` = 1: cena u valuti je 1.0000, a `PROD_CENA_BEZ_P` ostaje 100.0000 (sama izmena cene u valuti dala bi 117.2000).

## Dokazi
`RACUN` 110, 1247; `RACUN_DVA` 101, 751; `KALKULACIJA` 128, 1255; `KALKULACIJA_DVA` 120, 896; `POPIS` 91, 633; `NIVELACIJA` 82–90; `CENA_TARIFA` 134, 472, 535, 750, 971. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji prebrojati redove sa `ZATVOREN` <> 0. Očekivano: 0 redova, osim redova upisanih dok je `ISKLJUCI_SVE_TRIGERE` = 1.

## Sumnja na grešku u postojećem kodu
Zatvaranje dokumenta ne sme se izvoditi iz ove kolone.
