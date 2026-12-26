# BR-TAX-010: KPR: poljoprivrednik

- **Proces / tip dokumenta:** `POLJOPRIVREDNIK` = 1 i `U_PDVU` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. 246 = 0, bez napomene iz tačke 3a: opšti slučaj (BR-TAX-008); poljoprivredni PDV u `PDV_POLJ_STOPA`, osnovica u `OSNOVICA_POLJ_STOPA`. `PDV_ODBITI` sadrži samo plaćeni PDV sa stavki, bez poljoprivrednog PDV koji stoji u posebnom polju. Ako račun ima i druge stavke, `OSNOVICA_POLJ_STOPA` obuhvata i njih.
2. 246 = 1 i napomena nije ni `POLJOPRIVREDA-PDV` ni `KNJIZENJE PDV-A U KPR`: sav PDV, `PDV_ODBITI` i osnovice opšte i posebne stope su 0. `OSNOVICA_POLJ_STOPA` se ipak upisuje. Uz `PDV_SE_NE_MOZE_ODBITI` = 1 i ona je 0; tada početni dokument upisuje `OSN_POLJ_STOPA_NE_ODBITI`, a konačni ne (S-17).
3. Posebne napomene. Osnovice, PDV po stopama, nabavna vrednost i prodajna vrednost bez PDV su 0; `PRODAJNA_VREDNOST_SA_P` se ne poništava. Račun bez PDV ostaje. Ostalo zavisi od kombinacije:

   | | Napomena | 246 | `PDV_ODBITI` | `PDV_POLJ_STOPA` | Račun sa PDV |
   |---|---|---|---|---|---|
   | a | `KNJIZENJE PDV-A U KPR` | 0 | **plaćeni PDV sa stavki** | poljoprivredni PDV | bez PDV + plaćeni PDV |
   | b | `POLJOPRIVREDA-PDV` | 1 | **plaćeni PDV sa stavki** | poljoprivredni PDV | bez PDV + plaćeni PDV |
   | c | `KNJIZENJE PDV-A U KPR` | 1 | 0 | **0** | bez PDV |

   U slučajevima a i b odbitak nema ni osnovicu ni PDV po stopi, ako stavke imaju plaćeni PDV (S-43). U slučaju c od dokumenta ostaje samo račun. `POLJOPRIVREDA-PDV` uz 246 = 0 nema efekta: važi tačka 1.
4. `PDV_SE_NE_MOZE_ODBITI` = 1 u slučajevima a i b prebacuje i poljoprivredni PDV i PDV po stopama u kolone `*_NE_ODBITI`, a plaćeni PDV u `PDV_NE_ODBITI`.

Poljoprivrednik sa `U_PDVU` = 0 ide kao dobavljač van PDV (BR-TAX-009). Tada se poljoprivredna osnovica i PDV ne upisuju, osim osnovice uz 244 = 1 i kolona `*_NE_ODBITI` uz `PDV_SE_NE_MOZE_ODBITI` = 1. Parametar 246 i dve napomene tada nemaju efekta. Strani dobavljač sa obe oznake prolazi kroz ova pravila, pa zatim kroz BR-TAX-011.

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

Isti otkup kada stavka ima i PDV: 2.000 po 20 % (plaćeni PDV 400), poljoprivredni PDV 160:

| Napomena | 246 | Račun | `PDV_ODBITI` | Osnovica / PDV opšte | Osnovica polj. | PDV polj. |
|---|---|---|---|---|---|---|
| `KNJIZENJE PDV-A U KPR` | 0 | 2.000 / 2.400 | **400** | 0 / 0 | 0 | 160 |
| `POLJOPRIVREDA-PDV` | 0 | 2.000 / 2.400 | 400 | 2.000 / 400 | 2.000 | 160 |
| `POLJOPRIVREDA-PDV` | 1 | 2.000 / 2.400 | **400** | 0 / 0 | 0 | 160 |
| `KNJIZENJE PDV-A U KPR` | 1 | 2.000 / 2.000 | 0 | 0 / 0 | 0 | **0** |

Mešoviti račun: 1.000 sa poljoprivrednim PDV 80 i 500 po opštoj stopi: `OSNOVICA_POLJ_STOPA` = **1.500**, `OSNOVICA_OPSTA_STOPA` = 500, `PDV_ODBITI` = 100.

Drugi i treći dokument prve tabele zajedno daju osnovicu 1.000 i PDV 80, ali račun dva puta po 1.000.

## Dokazi
`P_UPIS_U_KPR` 290–340; poljoprivredna osnovica nije na spisku poništenih radnih promenljivih 307–314. Tačka 3: 316–341, gde plaćeni PDV i njegova kopija nisu na spisku; prodajna vrednost bez PDV je navedena dva puta (328–329), a sa PDV nijednom.

## Test na kopiji
Pitati da li firma otkupljuje od poljoprivrednika. Ako da, naći parove dokumenata i proveriti da li se račun duplira u izveštaju.
