# BR-DOC-107: Povraćaj dobavljaču i ranije raspoređeni trošak

- **Proces / tip dokumenta:** tip 3; znak količine je u BR-DOC-006
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Red povraćaja dobija količinu sa minusom ([BR-DOC-006](../line-calculation/BR-DOC-006.md)) i računa se kao ulaz, istim formulama. (izvršeno)
2. U primeru je predložena cena 100, dakle fakturna, bez zavisnog troška, iako je prosek 110. (izvršeno; izbor cene: [izbor ulazne cene](../price-selection/README.md))
3. Zavisni trošak prijema se ne umanjuje. Povraćaj zato razdužuje zalihu za vrednost robe **bez** troška, a trošak vraćene robe prelazi na robu koja ostaje. (izvršeno)
4. Ako se i na red povraćaja upiše trošak sa minusom, prosek ostaje isti. To mora da uradi klijent ili korisnik. (izvršeno)
5. Kada se vrati sve, na zalihi od 0 komada ostaje vrednost jednaka trošku. Sledeći prijem je preuzima u prosek (mehanizam: [BR-INV-003](../stock-valuation/BR-INV-003.md)). (izvršeno)
6. Baza ne proverava da li je vraćena količina veća od primljene, ni da li dokument povraćaja ima vezu sa prijemom. (pročitano)
7. Knjiženje povraćaja: [BR-TAX-014](../statutory-books/BR-TAX-014.md) i Q-14.

## Zaokruživanje
Kao kod ulaza.

## Parametri
Nema posebnih.

## Primer
Prijem 10 × 100 sa troškom 100: prosek 110.

| Korak | Vrednost reda povraćaja | Ostaje | Prosek |
|---|---:|---:|---:|
| povraćaj 4 po 100 | −400 | 6 komada, 700 | **116,6667** |
| isti, sa troškom −40 | −440 | 6 komada, 660 | 110 |
| povraćaj svih 10 po 100 | −1.000 | 0 komada, **100** | 0 |
| zatim novi prijem 10 × 100 bez troška | – | 10 komada, 1.100 | **110** |

## Dokazi
`KALKULACIJA` 144 (oznaka povraćaja) i grana količine; `P_AZURIRAJ_TRENUTNO_STANJE`. Primer E7, oba skupa.

## Test na kopiji
Naći artikle sa količinom 0 i nabavnim saldom različitim od 0 koji imaju dokument tipa 3. Uporediti cenu povraćaja sa nabavnom cenom prijema.
