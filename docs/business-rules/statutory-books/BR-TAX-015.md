# BR-TAX-015: KPR: zavisni trošak i ponovno knjiženje

- **Proces / tip dokumenta:** `P_UPIS_TROSKA_U_KPR`, `P_UPIS_REDA_U_KPR`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Zavisni trošak ulazi u KPR kao poseban red. Nosi `ZAGLAVLJE_ID` robnog dokumenta i svoj `ZAGLAVLJE_TROSAK_ID`. Iznosi su prepisani iz `ZAGLAVLJE_TROSAK`, bez obračuna.
2. Ako trošak ima oznaku `NAPOMENE_ZA_PDV_U_KIR_ID`, nastaje i red u KIR sa istom osnovicom i PDV.
3. Kada se knjiži robni dokument, traže se **svi** redovi KPR istog zaglavlja, bez uslova da nisu trošak:
   - ako postoji samo red troška, red dokumenta ne nastaje, a red troška dobija iznose dokumenta;
   - ako postoje oba, oba dobijaju iznose dokumenta, a oznaka troška postaje 0.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Nema.

## Primer
Robni ulaz: 1.400 bez PDV, PDV 230. Trošak prevoza na istom dokumentu: 50 bez PDV, PDV 10 (20 %). Zbir odbitka dva ulazna podatka je 240.

Posle ponovnog knjiženja robnog dokumenta oba reda imaju račun 1.400 / 1.630 i `PDV_ODBITI` 230. Zbir odbitka je **460**, a PDV troška od 10 više nije u knjizi. Razlika prema ulaznim podacima je 220.

## Dokazi
`P_UPIS_REDA_U_KPR` 57 (brojanje) i 64–107 (izmena); isto u početnom delu. `P_UPIS_TROSKA_U_KPR` (telo). Izvršen je deo iz tačke 3; tačke 1 i 2 su pročitane.

## Test na kopiji
Na kopiji naći dokumente sa više redova KPR i istim iznosima. Zatim ponovo proknjižiti jedan robni dokument sa troškom.
