# BR-TAX-006: KIR: oporezivanje razlike u ceni

- **Proces / tip dokumenta:** napomena sadrži `TURISTICKA AGENCIJA`, `POLOVNA DOBRA`, `UMETNICKA DELA`, `KOLEKCIONARSKA DOBRA` ili `ANTIKVITETI`; 501 ≠ 1
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Razlika R = prodajna vrednost sa PDV posle rabata − nabavna vrednost sa PDV, za ceo dokument.
2. PDV opšte stope = R × s / (100 + s), uvek po opštoj stopi.
3. Osnovica opšte stope = R − PDV. Osnovica posebne stope = 0.
4. `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` = nabavna vrednost sa PDV.
5. Za vrste dokumenata 793, 794, 795 i 796 osnovica i oslobođeno su 0, a PDV ostaje.
6. Ako je 501 = 1, napomena nema efekta.
7. Posle toga važe grane iz BR-TAX-001 i 002: strani ili oslobođeni kupac bez `PDV_SE_PLACA` ima osnovicu i PDV 0, a oslobođeno ostaje nabavna vrednost. Uz `PDV_SE_MOZE_ODBITI` = 1 PDV je 0, a osnovica ostaje.

Kod ne proverava znak: prodaja ispod nabavne daje negativnu osnovicu i PDV. Napomena važi za ceo dokument, ne po artiklu. Osnovica posebne stope se postavlja na 0, ali **PDV posebne stope ne** (S-06).

## Zaokruživanje
PDV i `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` se zaokružuju na **2 decimale**, polovina od nule. Osnovica ostaje na 4 decimale. Primer: prodaja 99,99 i nabavno 33,33 bez PDV, 20 %: PDV 13,33 (tačno 13,332), osnovica 66,6620, oslobođeno 40,00 (tačno 39,996).

## Parametri
501.

## Primer
Prodaja 1.200 sa PDV, nabavno 840 sa PDV, 20 %: R = 360, PDV = 360 × 20 / 120 = 60, osnovica 300, oslobođeno 840. Provera: 300 + 60 + 840 = 1.200.

Vrsta dokumenta 793: osnovica 0, PDV 60, oslobođeno 0.

Strani kupac, prodaja 1.000 bez PDV, nabavno 840 sa PDV: 1.000 / 1.000, osnovica 0, PDV 0, oslobođeno 840, ino 1.000.

Prodaja 840, nabavno 1.200: osnovica −300, PDV −60.

Prodaja 1.100 sa PDV po stopi 10 %, nabavno 770 sa PDV: R = 330, `PDV_OPSTA_STOPA` 55, osnovica 275, a u redu ostaje i `PDV_POSEBNA_STOPA` = **100**.

## Dokazi
`P_UPIS_U_KIR` 297–335; razlika 323, osnovica 327, vrste 793–796 328–332.

## Test na kopiji
Naći dokumente sa ovim napomenama. Ako ih nema, pravilo je mrtvo za firmu i ne treba ga prenositi bez potvrde.
