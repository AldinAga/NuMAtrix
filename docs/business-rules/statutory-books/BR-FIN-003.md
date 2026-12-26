# BR-FIN-003: Ponovno knjiženje i brisanje

- **Proces / tip dokumenta:** sve knjige
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Procedura prebroji redove istog dokumenta. Ako red postoji, menja ga. Ako ne postoji, unosi ga. Nema brisanja pa ponovnog unosa, pa ponovljeno knjiženje ne pravi duplikat.
2. Po čemu se traži postojeći red:

   | Knjiga | Brojanje | Izmena |
   |---|---|---|
   | KIR, KID usluge | `ZAGLAVLJE_ID` + `RED_USLUGA` | isto |
   | KEPU, trgovačka | `ZAGLAVLJE_ID` + `RED_USLUGA`, za robu i oznaka drugog reda | isto (nivelacija u konačnom: bez oznake drugog reda) |
   | **KID roba** | samo `ZAGLAVLJE_ID` | `ZAGLAVLJE_ID` + `RED_USLUGA` = 0 |
   | **KPR, KPD** | samo `ZAGLAVLJE_ID` | samo `ZAGLAVLJE_ID` |

   Kod KID robe zato postoji rupa: ako dokument ima samo red usluga, red robe se niti unosi niti menja (S-35).
3. Posledica: ako dokument ima još neki red sa istim ključem, i on dobija iznose dokumenta. To pogađa:
   - KPR: redove zavisnih troškova (BR-TAX-015);
   - KIR: storno redove avansa i redove troškova, koji imaju `RED_USLUGA` = 0. To važi i kada je storno red nastao pre prvog upisa dokumenta: tada se red dokumenta ne unosi, a storno red postaje red dokumenta;
   - KEPU i trgovačku knjigu: redove **uplata iz finansijskog naloga** (S-34). Uplata nosi `ZAGLAVLJE_ID` dokumenta i `FIN_NALOG_DNEVNIK_ID`, a procedure tu kolonu ne proveravaju. Pogođen je red sa istim `RED_USLUGA`. Kod tipova sa razduženjem uplata postaje 0, a red dobija razduženje dokumenta. Kod tipova sa zaduženjem uplata ostaje, ali red dobija i zaduženje. Ako postoji samo red uplate, on se prepiše i red dokumenta ne nastaje.
4. Red usluga se unosi samo ako ima iznosa. Ako već postoji, menja se i na nulu.
5. Ako dokument naknadno dobije `NE_TREBA_KNJIGA` = 1, procedura izlazi pre upisa. Stari red ostaje sa starim iznosima.
6. Izmena ne vraća sve kolone na početak: u KIR ostaje `INO_POSEDUJE_PRAVO` kada se kupac promeni iz stranog u domaći.
7. Brisanje zaglavlja briše redove KEPU i trgovačke knjige. Redovi KIR, KPR i KID imaju strani ključ bez kaskade, pa brisanje dokumenta ne uspeva dok red postoji. Za KPD u izvozu nema takvog ključa, pa red može ostati bez dokumenta.
8. Uplata iz finansijskog naloga dobija red u KEPU ili trgovačkoj tek kada se oznaka ili iznos stavke **izmeni**. Stavka uneta odmah sa oznakom ne dobija red (S-39). Skidanje oznake briše red, osim u trgovačkoj knjizi konačnog naloga, gde red ostaje ako stavka nije bila označena za KEPU (S-40).

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Nema.

## Primer
1. Račun 1.000 + 200 PDV u KIR ima i ručno dodat storno red sa `PDV_OPSTA_STOPA` = −200. Zbir PDV je 0. Posle ponovnog knjiženja oba reda imaju osnovicu 1.000 i PDV 200, pa je zbir PDV **400**.
2. Račun stranom kupcu od 1.000: `INO_POSEDUJE_PRAVO` = 1.000. Kupac se menja u domaćeg i dokument se ponovo knjiži: osnovica 1.000, PDV 200, a `INO_POSEDUJE_PRAVO` ostaje **1.000**.
3. KEPU: izlaz 1.000 + 200 PDV i uplata 700 iz naloga na istom dokumentu.

| Trenutak | Red dokumenta | Red uplate |
|---|---|---|
| pre ponovnog knjiženja | razduženje 1.200 | uplata 700 |
| posle | razduženje 1.200 | razduženje **1.200**, uplata **0** |

Isto je u trgovačkoj knjizi i u početnim knjigama. Kod ulaza sa prodajnom vrednošću 1.800 oba reda imaju zaduženje 1.800, a uplata 700 ostaje.

## Dokazi
KIR 217, 414–520 (izmena), 520 (kolona nije u spisku); `P_UPIS_REDA_U_KPR` 57 i 64–107; KPD 117 i 124; KEPU 549–599; `P_UPIS_U_TRGOVACKU_KNJIGU` 556–586; `P_UPIS_U_KEPU_USLUGE` 471–507; KID 111–114 i 153–173, početni 272–275; KIR 175. Redovi uplata: `FIN_NALOG_DNEVNIK_BIU0` 97–128, `FIN_NALOG_DNEVNIK_AIU0` 58–72, `RM_FIN_NALOG_DNEVNIK_AIU0` 92–127 i 186–200. Brisanje: `ZAGLAVLJE_BD0`, `RM_ZAGLAVLJE_BD0` i strani ključevi u izvozu. Sva tri primera su izvršena; uplate su upisali stvarni trigeri.

## Test na kopiji
Na kopiji naći dokumente sa više od jednog reda KIR (`RED_USLUGA` = 0) i KPR po zaglavlju i proveriti da li su iznosi isti. Isto za KEPU i trgovačku knjigu: redovi sa popunjenim `FIN_NALOG_DNEVNIK_ID` čije je razduženje ili zaduženje različito od 0. Zatim ponovo proknjižiti jedan stornirani avans i uporediti stanje pre i posle.
