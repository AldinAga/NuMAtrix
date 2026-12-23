# BR-FIN-001: Ko pokreće knjiženje i koji datum važi

- **Proces / tip dokumenta:** svi dokumenti; svih deset procedura
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. U bazi nema poziva procedura za knjige. Pretpostavka: poziva ih klijent. Jedini pozivi u bazi su između njih: roba poziva usluge (KIR, KID, KEPU, trgovačka), a KIR i KPR upisuju red jedna drugoj (BR-TAX-007, BR-TAX-014).
2. Procedura ne proverava da li je dokument proknjižen, zatvoren ili zaključan.
3. Procedura ne proverava da li vrsta dokumenta pripada knjizi. `VRSTA_DOKUMENTA.TREBA_KNJIGA` i `TRGOVACKA_KNJIGA` ne čita nijedna rutina u bazi.
4. KIR, KPR, KID i KPD primaju **svaki** tip dokumenta za koji su pozvane. KEPU i trgovačka knjiga imaju spisak tipova (BR-FIN-005).
5. `NE_TREBA_KNJIGA` = 1 na zaglavlju sprečava upis samo u KIR (roba i usluge) i KPR.
6. Datum:
   - KEPU i trgovačka knjiga upisuju `DATUM` = `DATUM_DOKUMENTA`;
   - KIR, KPR, KID i KPD nemaju kolonu datuma. Pogledi daju `DATUM_DOKUMENTA`, `DATUM_KNJIZENJA` i `DATUM_PROMETA` iz zaglavlja, a uslov perioda nije u bazi (pretpostavka: bira ga klijent). Naknadna promena datuma zaglavlja premešta red u drugi period bez traga u knjizi.
7. `RM_DOKUMENT`: parna vrednost 0–8 znači konačni dokument, neparna 1–9 početni (`RM_`). KPR, KPD i KID za robu primaju samo 0 i 1. Pomoćni zbirovi takođe rade samo za 0 i 1.

## Zaokruživanje
Nema iznosa.

## Parametri
367 (komision, samo KPR; BR-TAX-008).

## Primer
Ulazna faktura (tip 1) od 1.500 bez PDV, nabavna i prodajna vrednost 1.500, za koju je pozvana procedura za **KIR**: red nastaje, `UK_NAKNADA_BEZ_P` = 1.500, `OSNOVICA_OPSTA_STOPA` = 1.500, `PDV_OPSTA_STOPA` = 0. Procedura ne odbija pogrešan tip.

## Dokazi
`P_UPIS_U_KIR` 163–184, 175 (izlaz); `P_UPIS_U_KPR` 198–227, 210; `P_UPIS_U_KEPU` 205–222, 281–333. Odsustvo poziva: pretraga svih procedura i trigera u izvozu. Spoljni poziv iz klijenta DDL ne pokazuje.

## Test na kopiji
Uključiti praćenje upita (trace) na kopiji i proknjižiti po jedan dokument svake vrste. Zabeležiti koje procedure klijent zove, kojim redom i sa kojim `RM_DOKUMENT`. Zatim uporediti filter datuma u izveštajima KIR i KPR.
