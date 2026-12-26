# BR-FIN-009: KEPU, usluge

- **Proces / tip dokumenta:** `P_UPIS_U_KEPU_USLUGE`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Procedura za robu je poziva na kraju. Red ima `RED_USLUGA` = 1. Pravila su kao za robu, uz ove razlike:

| Tema | Roba | Usluge |
|---|---|---|
| Parametar 223 = 1 van slučajeva maloprodaje | razduženje posle rabata | razduženje **pre** rabata, i za 0 i za 1 |
| 384 = 1, tip 4 | zaduženje −B | zaduženje **+B** |
| 384 = 1, tip 37 | zaduženje −B | nije obuhvaćen |
| 234, 240, 251 | menjaju stranu | nemaju efekta |
| `SOPSTVENE_POTREBE` = 1 | uplata na račun = N | nikada uplata zbog ove oznake. Slučajevi 1 i 2 iz BR-FIN-006 važe kao i inače. Za partnera iz 226 oznaka isključuje slučaj 3, pa važi opšte pravilo: razduženje **pre** rabata, bez storna rabata |
| objekat po nabavnim cenama | B i N nabavni | samo zaduženje nabavno, razduženje prodajno |
| drugi red | da | ne |
| tip 40 i napomena `STORNIRANJE PDV-A` | nema pravila | zaduženje = −obračunati PDV |
| tip 58, početni dokument | zaduženje | **razduženje** (konačni: zaduženje) |

Red se unosi samo ako postoji rabat, PDV ili prodajna vrednost. Napomena „Rabat=…“ se čuva, a kod robe u konačnom dokumentu se gubi.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
223, 225, 226, 227, 384 i oznake objekta.

## Primer
Usluga 1.000 bez PDV, rabat 100, 20 %, bez pravila maloprodaje: razduženje **1.200** i za 223 = 0 i za 223 = 1. Ista roba uz 223 = 1 daje 1.080.

Usluga 2.000 bez PDV, rabat 200, 20 %, maloprodaja, partner iz 226, 225 = 227 = 223 = 1:

| `SOPSTVENE_POTREBE` | Usluga | Roba |
|---|---|---|
| 0 | razduženje 2.160, storno rabata −200 | isto |
| 1 | razduženje **2.400**, storno rabata 0 | uplata na račun 2.160, storno rabata −200 |

Povraćaj usluge −1.000 bez PDV uz 384 = 1: zaduženje −1.200. Ista roba daje +1.200.

Usluga 1.000 na dokumentu tipa 40 sa napomenom `STORNIRANJE PDV-A`: zaduženje −200.

## Dokazi
`P_UPIS_U_KEPU_USLUGE` 244–272, 275–279 (tip 40), 296–315 (384), 369–371 (sopstvene potrebe), 394–412, 425–460 (223), 512 (uslov unosa), `RM_` 538–851, posebno 735–770. Poziv: `P_UPIS_U_KEPU` 640 i 1075.

## Test na kopiji
Naći račun sa rabatom koji ima i robu i uslugu. Uporediti oba reda u KEPU sa naplaćenim iznosom.
