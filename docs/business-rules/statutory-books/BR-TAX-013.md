# BR-TAX-013: KPR: tip 55

- **Proces / tip dokumenta:** `TIP_DOKUMENTA` = 55
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Poslovno značenje tipa 55 nije navedeno u bazi. Kod svim iznosima menja znak, ali radne kopije osnovica i PDV napravljene su **pre** promene znaka. Da li se upisuju stare kopije zavisi od dobavljača i oznaka na dokumentu.

**Domaći dobavljač u PDV, bez `PDV_SE_NE_MOZE_ODBITI`** (upisuju se stare kopije):

| Kolona | Konačni | Početni |
|---|---|---|
| račun bez PDV i sa PDV | − | − |
| nabavna i prodajna vrednost | − | − |
| osnovica i PDV po stopama | **+** | **+** |
| `PDV_ODBITI` | **+** | − |

Uz `PDV_SE_MOZE_ODBITI` = 1 osnovica ostaje **+**, a PDV i `PDV_ODBITI` su 0.

**Ostali slučajevi:**

| Slučaj | Upis |
|---|---|
| domaći u PDV, `PDV_SE_NE_MOZE_ODBITI` = 1 | sve je negativno, u kolonama `*_NE_ODBITI`; kolone za odbitak su 0 |
| strani, `PDV_SE_PLACA` = 1 | osnovica, PDV i `PDV_ODBITI` negativni. Račun je pri prvom upisu **pozitivna** carinska osnovica, pri ponovnom negativna fakturna vrednost (uz 357 = 1 ostaje carinska) |
| strani, `PDV_SE_PLACA` = 0 | isti račun; osnovica i PDV su 0 |
| dobavljač van PDV | račun negativan; `PDV_NE_ODBITI` **pozitivan** u konačnom, negativan u početnom |

Dobavljač sa `U_PDVU` = 0 uz 343 = 1 dobija i negativne `OSLOBODJENE_NABAVKE`. Uz napomenu `STORNIRANJE PDV-A` znak se menja dva puta (BR-TAX-012).

KPD za isti dokument menja znak svuda (BR-FIN-014).

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
343 (BR-TAX-009, 011); 357 (strani dobavljač, ponovno knjiženje; BR-TAX-011).

## Primer
Fakturni iznosi i PDV su **upisani direktno**, sa isključenim trigerima (slučaj BOK-018). 1.000 bez PDV, 20 %:

| Knjiga | Račun | `PDV_ODBITI` | Osnovica / PDV |
|---|---|---|---|
| KPR konačni | −1.000 / −1.200 | 200 | 1.000 / 200 |
| KPR početni | −1.000 / −1.200 | −200 | 1.000 / 200 |
| KPD | −1.000 / −1.200 | −200 | −1.000 / −200 |

Ako je namera umanjenje, razlika u odbitku konačnog KPR je 400 na svakih 200 PDV.

**Običan unos stavke daje drugačiji red.** Artikal sa prosečnom nabavnom i prosečnom fakturnom cenom 600, `IZLAZ` = 1, fakturna cena 1.000, 20 %:

| Knjiga | Račun | `PDV_ODBITI` | Osnovica / PDV |
|---|---|---|---|
| KPR konačni | −1.000 / −1.120 | 120 | **0** / 120 |
| KPR početni | −1.000 / −1.120 | −120 | **0** / 120 |
| KPD | −1.000 / −1.120 | −120 | **0** / −120 |

PDV je izračunat iz nabavne vrednosti reda (`NAB_VRED_BEZ_P`), a ne iz fakturne. ACIS nabavnu cenu sam popuni prosečnom; ako se unese druga, PDV prati nju (nabavna 900 daje PDV 180). Osnovica je 0 jer triger ne upiše `FAK_V_BEZRAB_BEZP`. Bez unete fakturne cene uzima se prosečna **fakturna** cena, pa je ovde račun −600 / −720. Šta klijent stvarno upisuje nije poznato, pa ne znamo koji od dva primera odgovara firmi (Q-16).

Isti dokument sa direktno upisanim iznosima u KPR, ostali slučajevi (carinska osnovica 1.100):

| Slučaj | Račun bez / sa | `PDV_ODBITI` | `PDV_NE_ODBITI` | Osnovica / PDV | Osnovica / PDV `*_NE_ODBITI` |
|---|---|---|---|---|---|
| `PDV_SE_NE_MOZE_ODBITI` = 1 | −1.000 / −1.200 | 0 | −200 | 0 / 0 | −1.000 / −200 |
| `PDV_SE_MOZE_ODBITI` = 1 | −1.000 / −1.200 | 0 | 0 | 1.000 / 0 | 0 / 0 |
| strani, plaća se, prvi upis | **1.100 / 1.100** | −200 | 0 | −1.000 / −200 | 0 / 0 |
| strani, plaća se, ponovo | −1.000 / −1.000 | −200 | 0 | −1.000 / −200 | 0 / 0 |
| van PDV, konačni | −1.000 / −1.200 | 0 | **200** | 0 / 0 | 0 / 0 |
| van PDV, početni | −1.000 / −1.200 | 0 | −200 | 0 / 0 | 0 / 0 |

Dobavljač van PDV, 2.000 bez PDV, 343 = 1: račun −2.000 / −2.400, `OSLOBODJENE_NABAVKE` −2.400.

## Dokazi
`P_UPIS_U_KPR` 239–247 (kopije), 343–361 (promena znaka), 363–369 (343, posle promene znaka), 588 i 668 (upisuju se kopije), 459–479 (ne može se odbiti), 539–551 (strani, novo kopiranje), 603 i 683 (van PDV), 635 i 716 (račun stranog); početni deo 870–890, gde 879 menja i `PDV_ODBITI`.

## Test na kopiji
Naći vrste dokumenata sa tipom 55 i njihove redove u KPR, razdvojeno po vrsti dobavljača i oznakama za odbitak. Ako postoje, izračunati uticaj na odbitak po periodu.
