# BR-FIN-002: Redni broj u knjizi

- **Proces / tip dokumenta:** sve knjige
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
| Knjiga | Redni broj |
|---|---|
| KIR, KPR, KID, KPD | Nema posebnog broja. Pogledi prikazuju `ID` reda kao `REDNI_BROJ`. `ID` ide redom upisa, ne redom datuma, i može imati rupe |
| KEPU | `RBR_U_KEPU` = najveći broj istog objekta + 1. Dodeljuje triger posle unosa. Nema uslova godine |
| Trgovačka knjiga | Kolona `RBR_U_KNJIZI` postoji, ali je nijedna rutina u bazi ne puni |

Za KEPU redom:
1. Objekat je `KEPU.OBJEKAT_ID`, a ako je prazan, objekat zaglavlja.
2. Prvi red objekta dobija 1.
3. Ako je parametar 144 = 1, broj se preuzima iz početnog dokumenta (`RM_KEPU`) sa istim objektom, brojem i oznakom, čija se vrsta zove kao konačna sa prefiksom `RM_`.
4. Svaki red troši broj: red robe, red usluga i drugi red. Dokument koji ima samo usluge zato dobija i prazan red robe sa svojim brojem.
5. Ako vrsta dokumenta ima `KEPU_KNJIGA` = 1, triger zaglavlja upisuje prazan red odmah pri otvaranju dokumenta. Broj tada nastaje pre knjiženja i odražava redosled otvaranja dokumenata.
6. Dva istovremena unosa mogu dobiti isti broj, jer se najveći broj čita bez zaključavanja (izvedeno iz načina rada transakcija, nije izvršeno).

## Zaokruživanje
Nema iznosa.

## Parametri
144.

## Primer
Objekat bez redova u KEPU. Ulaz robe dobija broj 1. Zatim izlaz robe dobija broj 2. Zatim račun samo sa uslugom: prazan red robe dobija 3, a red usluge 4.

## Dokazi
`KEPU_AI0` i `RM_KEPU_AI0` (telo); `ZAGLAVLJE_AIU0` 189–232 i `RM_ZAGLAVLJE_AIU0` oko 270–322 (prazan red); `P_UPIS_U_KEPU` 599 i 640. Brojevi 1 do 4 dobijeni su izvršavanjem.

## Test na kopiji
Za jedan objekat i godinu izlistati `RBR_U_KEPU` po datumu: naći duplikate, rupe i brojeve čiji redosled ne prati datum. Proveriti da li brojanje počinje od 1 u novoj godini.
