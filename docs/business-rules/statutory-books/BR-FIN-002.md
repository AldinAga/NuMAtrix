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
3. Ako je parametar 144 = 1, broj se preuzima iz početnog dokumenta (`RM_KEPU`) sa istim objektom, brojem i oznakom, čija se vrsta zove kao konačna sa prefiksom `RM_`. Broj se uzima iz reda robe početnog dokumenta.
4. Svaki red troši broj: red robe, red usluga i drugi red. Dokument koji ima samo usluge zato dobija i prazan red robe sa svojim brojem. Izuzetak je 144 = 1, ako je nađen početni dokument sa redom robe u `RM_KEPU` (`KEPU_AI0` 65–85); inače su brojevi uzastopni. Tada red robe, drugi red robe i red usluge istog dokumenta dobijaju isti broj, na primer 3 i 3.
5. Ako vrsta dokumenta ima `KEPU_KNJIGA` = 1, triger zaglavlja upisuje prazan red odmah pri otvaranju dokumenta. Broj tada nastaje pre knjiženja i odražava redosled otvaranja dokumenata. To važi u celini samo za **konačni** dokument. Početni sa `NACIN_PLACANJA_ID` = 2 (gotovina, po opisu kolone `AKCIJA_USLOV.TABELA_ZA_USLOV`) ne dobija prazan red: broj nastaje tek kada se dokument knjiži. Naknadna promena načina plaćanja red ne dodaje.
   - Uslov u početnom trigeru gleda i parametar 136, ali se 136 čita tek posle uslova. Zato nema efekta: red se preskače i za 0 i za 1.
6. Dva istovremena unosa mogu dobiti isti broj, jer se najveći broj čita bez zaključavanja (izvedeno iz načina rada transakcija, nije izvršeno).

## Zaokruživanje
Nema iznosa.

## Parametri
144. Parametar 136 se čita, ali bez efekta (tačka 5).

## Primer
Objekat bez redova u KEPU. Ulaz robe dobija broj 1. Zatim izlaz robe dobija broj 2. Zatim račun samo sa uslugom: prazan red robe dobija 3, a red usluge 4.

Otvaranje dokumenta čija vrsta ima `KEPU_KNJIGA` = 1:

| Način plaćanja | Konačni | Početni, 136 = 0 ili 1 |
|---|---|---|
| 1 ili prazan | prazan red | prazan red |
| 2 | prazan red | nema reda |

## Dokazi
`KEPU_AI0` i `RM_KEPU_AI0` (telo); `ZAGLAVLJE_AIU0` 189–232 i `RM_ZAGLAVLJE_AIU0` 269–325 (prazan red), posebno 285 (uslov za način plaćanja) i 326–330 (kasno čitanje 136); `P_UPIS_U_KEPU` 599 i 640. Brojevi 1 do 4 dobijeni su izvršavanjem. Za prazan red su izvršeni samo ti blokovi dva trigera, a ne celi trigeri.

## Test na kopiji
Za jedan objekat i godinu izlistati `RBR_U_KEPU` po datumu: naći duplikate, rupe i brojeve čiji redosled ne prati datum. Proveriti da li brojanje počinje od 1 u novoj godini.
