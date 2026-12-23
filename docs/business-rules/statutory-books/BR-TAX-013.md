# BR-TAX-013: KPR: tip 55

- **Proces / tip dokumenta:** `TIP_DOKUMENTA` = 55
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Poslovno značenje tipa 55 nije navedeno u bazi. Kod svim iznosima menja znak, ali radne kopije osnovica i PDV napravljene su **pre** promene znaka i one se upisuju.

| Kolona | Konačni | Početni |
|---|---|---|
| račun bez PDV i sa PDV | − | − |
| nabavna i prodajna vrednost | − | − |
| osnovica i PDV po stopama | **+** | **+** |
| `PDV_ODBITI` | **+** | − |

KPD za isti dokument menja znak svuda (BR-FIN-014).

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Nema.

## Primer
1.000 bez PDV, 20 %:

| Knjiga | Račun | `PDV_ODBITI` | Osnovica / PDV |
|---|---|---|---|
| KPR konačni | −1.000 / −1.200 | 200 | 1.000 / 200 |
| KPR početni | −1.000 / −1.200 | −200 | 1.000 / 200 |
| KPD | −1.000 / −1.200 | −200 | −1.000 / −200 |

Ako je namera umanjenje, razlika u odbitku konačnog KPR je 400 na svakih 200 PDV.

## Dokazi
`P_UPIS_U_KPR` 239–247 (kopije), 343–361 (promena znaka), 588 i 668 (upisuju se kopije); početni deo oko 861–879.

## Test na kopiji
Naći vrste dokumenata sa tipom 55 i njihove redove u KPR. Ako postoje, izračunati uticaj na odbitak po periodu.
