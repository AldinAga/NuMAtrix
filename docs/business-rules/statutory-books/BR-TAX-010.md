# BR-TAX-010: KPR: poljoprivrednik

- **Proces / tip dokumenta:** `POLJOPRIVREDNIK` = 1 i `U_PDVU` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. 246 = 0: opšti slučaj (BR-TAX-008); poljoprivredni PDV u `PDV_POLJ_STOPA`, osnovica u `OSNOVICA_POLJ_STOPA`. `PDV_ODBITI` sadrži samo plaćeni PDV sa stavki, bez poljoprivrednog PDV koji stoji u posebnom polju. Ako račun ima i druge stavke, `OSNOVICA_POLJ_STOPA` obuhvata i njih.
2. 246 = 1 i napomena nije `POLJOPRIVREDA-PDV`: sav PDV i osnovice opšte i posebne stope su 0. `OSNOVICA_POLJ_STOPA` se ipak upisuje.
3. 246 = 1 i napomena `POLJOPRIVREDA-PDV`, ili napomena `KNJIZENJE PDV-A U KPR` (za svaku vrednost 246): osnovice, nabavna i prodajna vrednost su 0; račun zadržava iznos bez PDV; ostaje samo `PDV_POLJ_STOPA`.

Poljoprivrednik sa `U_PDVU` = 0 ide kao dobavljač van PDV (BR-TAX-009). Tada se poljoprivredna osnovica i PDV ne upisuju, osim osnovice uz 244 = 1.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
246.

## Primer
Otkup 1.000, stopa 0 na stavci, poljoprivredni PDV 80 (izmišljeno: 8 % na 1.000):

| Slučaj | Račun | Osnovica polj. | PDV polj. |
|---|---|---|---|
| 246 = 0 | 1.000 / 1.000 | 1.000 | 80 |
| 246 = 1, bez napomene | 1.000 / 1.000 | 1.000 | 0 |
| 246 = 1, `POLJOPRIVREDA-PDV` | 1.000 / 1.000 | 0 | 80 |

Mešoviti račun: 1.000 sa poljoprivrednim PDV 80 i 500 po opštoj stopi: `OSNOVICA_POLJ_STOPA` = **1.500**, `OSNOVICA_OPSTA_STOPA` = 500, `PDV_ODBITI` = 100.

Drugi i treći dokument zajedno daju osnovicu 1.000 i PDV 80, ali račun dva puta po 1.000.

## Dokazi
`P_UPIS_U_KPR` 290–340; poljoprivredna osnovica nije na spisku poništenih radnih promenljivih 307–314.

## Test na kopiji
Pitati da li firma otkupljuje od poljoprivrednika. Ako da, naći parove dokumenata i proveriti da li se račun duplira u izveštaju.
