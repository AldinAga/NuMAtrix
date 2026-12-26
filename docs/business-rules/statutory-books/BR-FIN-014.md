# BR-FIN-014: KPD

- **Proces / tip dokumenta:** `P_UPIS_U_KPD`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Značenje skraćenice KPD nije navedeno u bazi. Kolone odgovaraju delu KPR. Redom:

1. Zbirovi robe i usluga zajedno.
2. Tip 55: svi iznosi dobijaju suprotan znak.
3. `RACUN_BEZ_PDV_DOBUPDV` = fakturna vrednost bez PDV − rabat 1 − rabat 2 − rabat 3.
4. `RACUN_SA_PDV_DOBUPDV` = to + plaćeni PDV.
5. `PDV_ODBITI` = ceo plaćeni PDV.
6. Osnovice i PDV po stopama, nabavna i prodajna vrednost.

Partner se uopšte ne čita. Dobavljač van PDV, strani dobavljač, avans, neodbitni PDV i `NE_TREBA_KNJIGA` nemaju posebno pravilo. Parametar 178 se čita, ali se ne koristi.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Nema parametara sa efektom.

## Primer
Ulaz 1.000 bez PDV, rabat 100, 20 % i 500 bez PDV, 10 %: račun 1.400 / 1.630, `PDV_ODBITI` 230, osnovice 900 i 500, PDV 180 i 50.

Tip 55, 1.000 bez PDV, 20 %: račun −1.000 / −1.200, `PDV_ODBITI` −200, osnovica −1.000, PDV −200. Iznosi su upisani direktno; običan unos stavke daje osnovicu 0 i PDV iz nabavne cene na stavci, podrazumevano prosečne (primer u [BR-TAX-013](BR-TAX-013.md#primer)).

## Dokazi
`P_UPIS_U_KPD` 65–166 (tip 55: 99–115; izmena 124; unos 149), početni od 167.

## Test na kopiji
Utvrditi kada klijent zove KPD i ima li tabela redove.
