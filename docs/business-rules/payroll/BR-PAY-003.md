# BR-PAY-003: Koji ugovor i koji koeficijent važe

- **Proces / tip dokumenta:** `RM_RADNIK_ZARADA`, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Ugovor je red `RM_RADNIK_ZARADA_OSNOVNO` istog radnika, iste radne jedinice i iste oznake početnih knjiženja, koji važi na dan `DO_DATUMA` reda. `pročitano`
2. **Vrsta zarade i `RM_RADNIK_ZARADA_OSNOVNO_ID` se ne proveravaju.** Ako odgovara više ugovora, uzima se prvi koji baza vrati, bez zadatog redosleda. `izvršeno`
3. Kada se ugovor promeni usred meseca, na ceo red se primenjuje ugovor koji važi poslednjeg dana. Srazmeru daje samo podela na dva reda. `izvršeno`
4. Koeficijent k se računa samo ako vrsta zarade ima `RACUNA_SE_KOEFICIJENT` = 1. To je zbir sedam koeficijenata: opšti, osnovni, zvanje, specijalizacija, rukovodeća funkcija, posebni i ostali uslovi. `izvršeno`
5. Koeficijent se čita samo iz ugovora sa vrstom zarade 1. Ako ih je više, **svi se sabiraju**. `izvršeno`
6. Ako je zbir 0, manji od 0 ili prazan, k = 1. Jedan prazan koeficijent čini ceo zbir praznim. `izvršeno`

## Zaokruživanje
Koeficijent se u početnom skupu vodi na 4 decimale, a u konačnom na 2 ([rm-twins](../../database/rm-twins.md), „Razlike u tabelama sa posledicom“).

## Parametri
ID vrste zarade 1 je upisan u kod.

## Primer
| Slučaj | Iznos |
|---|---:|
| M 100.000, koeficijenti 1,2 + 0,0345 | 123.450,01 (tačno je 123.450,00) |
| isti radnik dobije drugi važeći ugovor sa koeficijentom 1,2 | 243.450 |
| koeficijent 1,2, a jedan od ostalih šest je prazan | 100.000 |
| dva ugovora: 120.000 za vrstu 1, 60.000 za vrstu 96; red je za vrstu 96 i pokazuje na drugi ugovor | 120.000 |
| 100.000 do 14.6, 200.000 od 15.6; red za ceo jun | 200.000 |

## Dokazi
`RM_RADNIK_ZARADA_BIU0` 67–83, 147–167, 202–227, 291–311, 330–350, 403–428. Primeri D1–D4, E1–E2.

## Test na kopiji
Prebrojati radnike sa više istovremeno važećih ugovora i, posebno, sa više ugovora za vrstu 1.
