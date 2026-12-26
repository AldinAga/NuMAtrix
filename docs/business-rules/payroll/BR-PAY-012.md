# BR-PAY-012: Zarada po dokumentu

- **Proces / tip dokumenta:** `RM_ZAGLAVLJE_RADNIK_ZARADA`, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Služi za zaradu vezanu za dokument, npr. po prodaji ili montaži (`zaključak` iz veze sa dokumentom i akcijom).

1. Računa se samo pri **izmeni** reda. Unos ne računa ništa. `izvršeno`
2. Četiri načina: osnovica × procenat / 100; fiksan iznos; sati × cena sata; količina × cena po jedinici mere. `izvršeno`
3. Važi način čije je polje **poslednje izmenjeno**. Ako je u jednoj izmeni promenjeno više polja, prednost ima: količina ili cena po jedinici, pa sati ili cena sata, pa fiksno, pa procenat ili osnovica. `izvršeno` za sate i procenat, ostalo `pročitano`
4. Komentar kolone navodi **obrnut** redosled: procenat, fiksno, sat, jedinica mere. `pročitano`
5. Ako je bilo koji činilac izabranog načina 0, zarada ostaje stara. `izvršeno`
6. Konačna tabela nema računanje. `pročitano`

## Zaokruživanje
4 decimale; nema zaokruživanja na 2.

## Parametri
Nema u trigeru. Ugovorene vrednosti po radniku su u `RADNIK_ZAGLAVLJE_AKCIJA_ZARADA`; prenos na dokument `nije u bazi`.

## Primer
| Korak | Zarada |
|---|---:|
| unos: osnovica 10.000, procenat 5 | **0** |
| procenat 6 | 600 |
| fiksno 400 | 400 |
| osnovica 20.000 (fiksno i dalje 400) | 1.200 |
| fiksno 0; procenat 0 | ostaje **1.200** |
| zajedno: 8 sati, cena 500, procenat 1 | 4.000 |
| količina 3; zatim cena 12,3456 | 4.000; 37,0368 |

## Dokazi
`RM_ZAGLAVLJE_RADNIK_ZARADA_BIU0` 6–20, 23–64. Primeri M1–M9.

## Test na kopiji
Naći redove sa popunjenom osnovicom i procentom, a zaradom 0, i redove kod kojih je popunjeno više od jednog načina.
