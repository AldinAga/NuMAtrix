# BR-DOC-101: Trošak upisan na red: put do nabavne cene i proseka

- **Proces / tip dokumenta:** ulaz, `KALKULACIJA` i `KALKULACIJA_DVA`, `P_AZURIRAJ_TRENUTNO_STANJE`
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
Formule reda su u [BR-PRC-063](../line-calculation/BR-PRC-063.md), [BR-PRC-065](../line-calculation/BR-PRC-065.md) i [BR-INV-002](../stock-valuation/BR-INV-002.md). Ovde je samo put celog iznosa.

1. Nabavna vrednost reda = neto fakturna vrednost + zavisni trošak + carinski trošak. Prosek objekta se računa iz količine × `NAB_CENA_BEZ_P`, uz saldo na 2 decimale (BR-INV-002), pa trošak ulazi u prosek tek posle upisa na red **i** posle preračuna stanja. (izvršeno, oba skupa)
2. Kontrola: zbir `NAB_VRED_BEZ_P` svih redova = roba + raspoređeni trošak = količina × prosek, do zaokruživanja proseka. (izvršeno)
3. **Raspodela preko procenta gubi iznos.** Procenat troška podeljen sa 100 odseca se na 4 decimale. Raspodela preko iznosa čuva zbir ako onaj ko upisuje sam rasporedi ostatak. (izvršeno)
4. **Izmena količine posle raspodele menja trošak reda**, iako je račun prevoza fiksan. Nov trošak = R4(fakturna vrednost **pre rabata** × R2(procenat) / 100), po BR-PRC-063. Zato je samo približno srazmeran, uz rabat je veći od srazmernog, a vraćanje stare količine ne vraća stari iznos. Zbir redova više nije jednak računu, i to se nigde ne prijavljuje. (izvršeno)
5. **Trošak poslat u istoj naredbi sa količinom ili fakturnom cenom se gubi**: računa se iz starog procenta, koji je 0. Pri unosu reda sa svim poljima ostaje upisan trošak, a nabavna vrednost je 0. Redosled zato mora biti: red, količina, cena, pa trošak. (izvršeno)
6. Red sa cenom 0: trošak ulazi u nabavnu vrednost, a procenat ostaje 0. Sledeća izmena količine briše trošak. (izvršeno)
7. Prazan (NULL) trošak ne pokreće obračun: nabavna vrednost ostaje stara. Sledeća izmena količine vraća trošak iz procenta. (izvršeno)

## Zaokruživanje
Trošak na redu: 4 decimale. Procenat: 4 decimale u koloni, odsečen pri računanju. Prosek po BR-INV-002.

## Parametri
Nema za zavisni trošak. Za carinsku osnovicu: 491 (BR-PRC-064).

## Primer
Isti prijem kao u BR-DOC-100, prevoz 400. Raspodelu je upisala skripta umesto klijenta. **Osnove su primeri, ne utvrđeno pravilo firme.**

| Osnova | Trošak 1 / 2 | Nabavna 1 / 2 | Zbir | Prosek 1 / 2 |
|---|---|---|---:|---|
| po vrednosti | 100 / 300 | 1.100 / 3.300 | 4.400 | 110 / 660 |
| po količini | 266,6667 / 133,3333 | 1.266,6667 / 3.133,3333 | 4.400 | 126,6670 / 626,6660 |

4.000 robe + 400 troška = 4.400 zalihe u oba slučaja.

Ostalo:
- Trošak 500 na tri jednaka reda od 1.500: procenat 11,1111 daje 3 × 166,65 = **499,95**; iznosi 166,6667 + 166,6667 + 166,6666 daju 500.
- Po vrednosti, zatim red 1 sa 10 na 9 komada: trošak reda 90, zbir redova **390**, račun 400.
- 10 × 100, rabat 10 %, trošak 45. Količina 11: trošak **55** (srazmerno bi bilo 49,50). Povratak na 10: **55,60**, ne 45.
- U istoj naredbi `ULAZ` = 12 i trošak 100, na red 10 × 100: trošak **0**, nabavna 1.200.

## Dokazi
`KALKULACIJA_DVA` 260–282 (iznos i procenat); `KALKULACIJA` 991–1004, 1101; `P_IZRAC_NAB_VR` 26–84. Primeri E1, E2, E14, E17. Formula iz tačke 4: nezavisna provera na 400 nasumičnih redova, 0 razlika.

## Test na kopiji
Za svaki prijem uporediti zbir `VRED_ZAVISNIH_TROSKOVA` redova sa zbirom računa troška istog dokumenta. Odvojiti razlike do 1 dinara (zaokruživanje) od većih.
