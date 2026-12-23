# BR-DOC-107: Povraćaj dobavljaču i ranije raspoređeni trošak

- **Proces / tip dokumenta:** tip 3; znak količine je u BR-DOC-006
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Red povraćaja dobija minus **samo pri izmeni količine**, ako je `IZ_PROSLE_GODINE` = 0 i `STORNO` = 0 ([BR-DOC-006](../line-calculation/BR-DOC-006.md)), i računa se kao ulaz, istim formulama. (izvršeno, oba skupa)
   Red unet odmah sa `ULAZ` = 4 ostaje **+4**, sa ulaznim PDV 0, i povećava zalihu. Kasnija izmena cene ne menja znak, a daje **pozitivan** PDV. Uz `IZ_PROSLE_GODINE` ili `STORNO` jednako 1 **ili prazno** i izmena količine ostavlja plus. (izvršeno, oba skupa) Za prošlu godinu to izgleda namerno, vidi [BR-DOC-201](../claims/BR-DOC-201.md). (zaključak)
   Za tipove 55 do 58 (povraćaj iz ranijih godina, smer je sporan) vidi [BR-DOC-201](../claims/BR-DOC-201.md), tačka 10. Kod 56 i 58 red sa `ULAZ` = 4 ostaje +4. Posle upisa fakturne cene 100 ulazni PDV je 80 u konačnom. U početnom se nabavna cena tada ne menja, a PDV se računa na nabavnu vrednost: 60 ako je predložena nabavna cena 75, a 0 ako predloga nema. (izvršeno)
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

Znak, isti prijem (zaliha 10):

| Radnja | `ULAZ` | Vrednost | Ulazni PDV | Zaliha | Prosek |
|---|---:|---:|---:|---:|---:|
| izmena `ULAZ` = 4 | −4 | −400 | −80 | 6 | 116,6667 |
| unos odmah sa `ULAZ` = 4 | **4** | 400 | 0 | **14** | 107,1429 |
| zatim cena 90 | 4 | 360 | **72** | 14 | – |
| izmena uz `IZ_PROSLE_GODINE` = 1 ili `STORNO` = 1 | **4** | 400 | 80 | **14** | – |

## Dokazi
`KALKULACIJA` 144 (oznaka povraćaja) i grana količine; `P_AZURIRAJ_TRENUTNO_STANJE`. Primer E7, oba skupa. Tabela znaka je iz nezavisne provere.

## Test na kopiji
Naći artikle sa količinom 0 i nabavnim saldom različitim od 0 koji imaju dokument tipa 3. Naći redove tipa 3 sa `ULAZ` > 0. Uporediti cenu povraćaja sa nabavnom cenom prijema.
