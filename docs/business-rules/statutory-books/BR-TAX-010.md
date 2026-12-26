# BR-TAX-010: KPR: poljoprivrednik

- **Proces / tip dokumenta:** `POLJOPRIVREDNIK` = 1 i `U_PDVU` = 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** Zakon o PDV, čl. 34, pročitan 26.12.2026. kod izdavača [Paragraf](https://www.paragraf.rs/propisi/zakon-o-porezu-na-dodatu-vrednost.html); tumačenje nije traženo, jer firma ne kupuje od poljoprivrednika
- **Odluka:** nema. Prema vlasniku (26.12.2026) firma ne kupuje od poljoprivrednika, pa pravilo za nju nije u upotrebi

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. 246 = 0, bez napomene iz tačke 3a: opšti slučaj (BR-TAX-008); poljoprivredni PDV u `PDV_POLJ_STOPA`, osnovica u `OSNOVICA_POLJ_STOPA`. `PDV_ODBITI` i račun sa PDV uzimaju **ukupan plaćeni PDV sa stavke** (`PLACENI_PDV_ZBIRNO`). Kada se stavka unese kolona po kolona, triger u taj zbir upiše i poljoprivredni PDV, pa on ulazi i u odbitak i u račun, a pored toga stoji i u `PDV_POLJ_STOPA`. Ako račun ima i druge stavke, `OSNOVICA_POLJ_STOPA` obuhvata i njih.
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

## Obična stavka i odbitak
- U isprobanim unosima **na tipu 1** stavka ovog dobavljača nije dobila običan PDV: artikal sa stopom 20 % bez poljoprivredne stope daje PDV 0, a artikal sa obe stope daje samo poljoprivredni PDV. Na tipu 5 (ulaz iz magacina) oznaka poljoprivrednika se ne gleda i običan PDV se računa. Primeri sa običnim PDV 400 i 100 niže zato važe samo ako je PDV upisan direktno u stavku.
- Knjiženje ne proverava da li je nadoknada plaćena. Zakon odbitak vezuje za to da su **i nadoknada i vrednost dobara plaćene** (čl. 34 st. 5). Da li je način ACIS-a ispravan, ovde se ne tumači. Pitanje bi se otvorilo ponovo ako firma počne takav otkup (Q-23).
- Pravila važe samo za poljoprivrednika kome je u ACIS-u upisano `U_PDVU` = 1. Zakon razlikuje poljoprivrednika sa nadoknadom od onog koji se opredelio za PDV (čl. 34 st. 7). Šta oznaka znači u firmi, nije poznato.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
246.

## Primer
Otkup 1.000, stopa 0 na stavci, poljoprivredni PDV 80 (8 % na 1.000, stopa iz čl. 34 st. 3; iznosi su izmišljeni). Stavka je uneta kolona po kolona, oba skupa daju isto (slučajevi BOK-009, BOK-050 i BOK-051; za peti red nema snimljenog slučaja, izvršen je u posebnoj probi):

| Slučaj | Račun | `PDV_ODBITI` | Osnovica polj. | PDV polj. |
|---|---|---|---|---|
| 246 = 0 | 1.000 / **1.080** | **80** | 1.000 | 80 |
| 246 = 1, bez napomene | 1.000 / 1.000 | 0 | 1.000 | 0 |
| 246 = 1, `POLJOPRIVREDA-PDV` | 1.000 / **1.080** | **80** | 0 | 80 |
| 246 = 0, `KNJIZENJE PDV-A U KPR` | 1.000 / **1.080** | **80** | 0 | 80 |
| 246 = 1, `KNJIZENJE PDV-A U KPR` | 1.000 / 1.000 | 0 | 0 | 0 |

Ranija verzija kartice navodila je račun 1.000 / 1.000 bez odbitka u prvom i trećem redu. To se dobija samo kada je `PLACENI_PDV_ZBIRNO` = 0 upisan direktno, sa isključenim trigerima.

Isti otkup kada je u stavku **direktno** upisan i običan PDV: 2.000 po 20 %, poljoprivredni PDV 160. Upisano je `PLACENI_PDV1` = 400 i `PLACENI_PDV_ZBIRNO` = 400, dakle **bez** poljoprivrednog PDV. Triger takav zbir ne pravi; sa zbirom 560 račun bi u prva tri reda bio 2.000 / 2.560, a `PDV_ODBITI` 560:

| Napomena | 246 | Račun | `PDV_ODBITI` | Osnovica / PDV opšte | Osnovica polj. | PDV polj. |
|---|---|---|---|---|---|---|
| `KNJIZENJE PDV-A U KPR` | 0 | 2.000 / 2.400 | **400** | 0 / 0 | 0 | 160 |
| `POLJOPRIVREDA-PDV` | 0 | 2.000 / 2.400 | 400 | 2.000 / 400 | 2.000 | 160 |
| `POLJOPRIVREDA-PDV` | 1 | 2.000 / 2.400 | **400** | 0 / 0 | 0 | 160 |
| `KNJIZENJE PDV-A U KPR` | 1 | 2.000 / 2.000 | 0 | 0 / 0 | 0 | **0** |

Isti artikal unet kolona po kolona, 246 = 0: račun 2.000 / 2.160, `PDV_ODBITI` 160, osnovica opšte stope 2.000 uz PDV opšte stope **0**.

Mešoviti račun, PDV upisan direktno: 1.000 sa poljoprivrednim PDV 80 i 500 po opštoj stopi: `OSNOVICA_POLJ_STOPA` = **1.500**, `OSNOVICA_OPSTA_STOPA` = 500, `PDV_ODBITI` = 100, samo ako je i na poljoprivrednoj stavci direktno upisan `PLACENI_PDV_ZBIRNO` = 0. Ako je ta stavka uneta obično, račun je 1.500 / 1.680, a `PDV_ODBITI` 180. Isti račun unet kolona po kolona: račun 1.500 / 1.580, `PDV_ODBITI` = 80, osnovice iste, PDV opšte stope 0.

Drugi i treći dokument prve tabele zajedno daju osnovicu 1.000 i PDV 80, ali račun dva puta: 1.000 / 1.000 i 1.000 / 1.080.

## Dokazi
`P_UPIS_U_KPR` 290–340; poljoprivredna osnovica nije na spisku poništenih radnih promenljivih 307–314. Tačka 3: 316–341, gde plaćeni PDV i njegova kopija nisu na spisku; prodajna vrednost bez PDV je navedena dva puta (328–329), a sa PDV nijednom.

## Test na kopiji
Proveriti da takvih redova nema. Ako ih ipak ima, uporediti `PDV_ODBITI` i `PDV_POLJ_STOPA` na tim redovima sa datumima isplate, naći parove dokumenata i proveriti da li se račun duplira u izveštaju.
