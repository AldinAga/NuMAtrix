# BR-DOC-004: ISKLJUCI_SVE_TRIGERE gasi obračun reda

- **Proces / tip dokumenta:** svi tipovi
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Ako je `ISKLJUCI_SVE_TRIGERE` = 1 u novom redu, svih osam trigera izlazi pre obračuna. To važi i za `NIVELACIJA`, pa `ZATVOREN` ostaje kako je poslat.
2. Pri unosu se `ID` ipak dodeljuje; tarifa i carinska stopa se ne traže.
3. Vrednost je trajna kolona reda. Dok je 1, svaki UPDATE prolazi bez obračuna.
4. Vraćanje na 0 samo po sebi ne pokreće obračun. On se pokreće tek kad se promeni neka kolona iz lista u README.
5. Nijedna SQL rutina u izvozu ne upisuje ovu kolonu. Ko je upisuje: UNKNOWN (klijent ili ručni rad).

## Zaokruživanje
Nema iznosa.

## Parametri
Nema parametara.

## Primer
Tip 2, prodajna cena 100 / 120, izlaz 3, `PROD_VRED_BEZ_P` = 300.0000. UPDATE `ISKLJUCI_SVE_TRIGERE` = 1, `IZLAZ` = 9: menjaju se samo te dve kolone, `PROD_VRED_BEZ_P` ostaje 300.0000 (umesto 900.0000).

## Dokazi
`DNEVNIK_BI` 10; `CENA_TARIFA` 104; `RACUN` 109; `RACUN_DVA` 100; `KALKULACIJA` 127; `KALKULACIJA_DVA` 120; `POPIS` 88; `NIVELACIJA` 81. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji prebrojati redove sa vrednošću 1 po godini i vrsti dokumenta i proveriti q × cena = vrednost.
