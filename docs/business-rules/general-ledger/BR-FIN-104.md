# BR-FIN-104: Stanje konta se ne održava

- **Proces / tip dokumenta:** `KONTO_TRENUTNO_STANJE`, `KONTO_RM_TRENUTNO_STANJE`
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Tabele imaju kolone za početno stanje, promet i saldo konta. U bazi ih **ništa ne puni**. (`izvršeno`)
2. Trigeri stavki pozivaju `P_AZURIRAJ_TREN_STANJE_KON_SUMA`, a `P_AZURIRAJ_SVA_KONTA` je poziva za svaki konto. Telo te procedure je isključeno u celini (nalazi se u komentaru). Ista je sudbina starije `P_AZURIRAJ_TRENUTNO_STANJE_KONT`. (`pročitano`)
3. Stanje konta zato treba računati iz stavki: saldo = zbir `DUGUJE` − zbir `POTRAZUJE`, po skupu, kontu i periodu. (`zaključak`)
4. Isključeni kod je kao početno stanje uzimao naloge grupe čiji je `ID` 5. To je trag namene grupe 5, ne dokaz da se danas tako koristi. (`pročitano`, isključen kod)

Isključeni kod ne treba vraćati: trigeri šalju novu vrednost na mesto stare i obrnuto, pa bi se promet menjao u suprotnom smeru; promena konta na stavci ne bi umanjila stari konto. (`pročitano`, nije izvršeno)

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Stavka 100 na kontu, zatim izmena na 150, zatim `P_AZURIRAJ_SVA_KONTA`: u obe tabele 0 redova. Ručno upisan red sa prometom 7 ostaje 7 i posle nove izmene stavke i nove procedure. (`izvršeno`)

## Dokazi
`P_AZURIRAJ_TREN_STANJE_KON_SUMA` 22–24; `P_AZURIRAJ_SVA_KONTA` 5–9; `FIN_NALOG_DNEVNIK_AIU0` 86–87, `_AD0` 5–6; `RM_FIN_NALOG_DNEVNIK_AIU0` 214–220, `_AD0` 5–6. Generatori obe tabele u izvozu su 0, što odgovara tabelama bez unosa preko generatora.

## Test na kopiji
Prebrojati redove obe tabele. Ako ih ima, utvrditi da li ih klijent čita; ne prenositi ih u novi sistem.
