# BR-FIN-003: Ponovno knjiženje i brisanje

- **Proces / tip dokumenta:** sve knjige
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Procedura prebroji redove istog dokumenta. Ako red postoji, menja ga. Ako ne postoji, unosi ga. Nema brisanja pa ponovnog unosa, pa ponovljeno knjiženje ne pravi duplikat.
2. Pretraga ide po `ZAGLAVLJE_ID` i `RED_USLUGA` (KIR, KID, KEPU, trgovačka), a u KEPU i trgovačkoj i po oznaci drugog reda. **KPR i KPD traže samo po `ZAGLAVLJE_ID`.**
3. Posledica: ako dokument ima još neki red sa istim ključem, i on dobija iznose dokumenta. To pogađa:
   - KPR: redove zavisnih troškova (BR-TAX-015);
   - KIR: storno redove avansa i redove troškova, koji imaju `RED_USLUGA` = 0.
4. Red usluga se unosi samo ako ima iznosa. Ako već postoji, menja se i na nulu.
5. Ako dokument naknadno dobije `NE_TREBA_KNJIGA` = 1, procedura izlazi pre upisa. Stari red ostaje sa starim iznosima.
6. Izmena ne vraća sve kolone na početak: u KIR ostaje `INO_POSEDUJE_PRAVO` kada se kupac promeni iz stranog u domaći.
7. Brisanje zaglavlja briše redove KEPU i trgovačke knjige. Redovi KIR, KPR i KID imaju strani ključ bez kaskade, pa brisanje dokumenta ne uspeva dok red postoji. Za KPD u izvozu nema takvog ključa, pa red može ostati bez dokumenta.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Nema.

## Primer
1. Račun 1.000 + 200 PDV u KIR ima i ručno dodat storno red sa `PDV_OPSTA_STOPA` = −200. Zbir PDV je 0. Posle ponovnog knjiženja oba reda imaju osnovicu 1.000 i PDV 200, pa je zbir PDV **400**.
2. Račun stranom kupcu od 1.000: `INO_POSEDUJE_PRAVO` = 1.000. Kupac se menja u domaćeg i dokument se ponovo knjiži: osnovica 1.000, PDV 200, a `INO_POSEDUJE_PRAVO` ostaje **1.000**.

## Dokazi
KIR 217, 414–520 (izmena), 520 (kolona nije u spisku); `P_UPIS_REDA_U_KPR` 57 i 64–107; KPD 117 i 124; KEPU 549–599; KIR 175. Brisanje: `ZAGLAVLJE_BD0`, `RM_ZAGLAVLJE_BD0` i strani ključevi u izvozu. Oba primera su izvršena.

## Test na kopiji
Na kopiji naći dokumente sa više od jednog reda KIR (`RED_USLUGA` = 0) i KPR po zaglavlju i proveriti da li su iznosi isti. Zatim ponovo proknjižiti jedan stornirani avans i uporediti stanje pre i posle.
