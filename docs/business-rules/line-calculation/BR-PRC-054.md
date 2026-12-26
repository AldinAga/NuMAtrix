# BR-PRC-054: Neto prodajna cena i vrednost

- **Proces / tip dokumenta:** `RACUN`, `RACUN_DVA`; `PROD_C_BEZRAB_*`, `PROD_V_BEZRAB_*` (naziv „bezrab” označava cenu posle odbijenog rabata)
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Put bez PDV (standardno, BR-PRC-056):

1. n = `PROD_CENA_BEZ_P`. Za svaki rabat i = 1..5: n = R4(n − O6(n × pi / 100)); uz „na bruto” (i = 2..5): n = R4(n − O6(bruto cena × pi / 100)). O6(x) = odsecanje na 6 decimala, pre oduzimanja.
2. `PROD_C_BEZRAB_BEZP` = n; `PROD_V_BEZRAB_BEZP` = R4(n × q).
3. `PROD_C_BEZRAB_SAP` = Rc(R4(n × (1 + st/100))); `PROD_V_BEZRAB_SAP` = Rv(R4(cena × q)).
4. Uz parametar 569 = 1: vrednost sa PDV = Rv(R4(vrednost bez PDV × (1 + st/100))), cena = Rc(R4(vrednost / q)).

Put sa PDV: isto, ali od `PROD_CENA_SA_P`, uz Rc posle svakog rabata; zatim cena bez PDV = R4(cena × 100 / (100 + st)) i vrednost bez PDV = R4(cena bez PDV × q).

Neto vrednost nije bruto vrednost minus zbir rabata; računa se iz zaokružene neto cene.

Upis `PROC_RAB1`: ako je `PROC_RAB1` = 0, rutina za neto cenu vraća ukupni procenat svih rabata. Grane prodajne cene, prodajne vrednosti, cene u valuti i iznosa rabata ga upisuju u `PROC_RAB1`. Grane količine i procenta rabata ga ne upisuju.

Pri unosu `PROD_VRED_*` neto cena se računa sa starim procentima 4 i 5, iako se oni u redu brišu (BR-PRC-052).

## Zaokruživanje
R4 posle svakog rabata. Iznos rabata se pre oduzimanja odseca na 6 decimala, pa neto cena može biti za 0.0001 veća nego kad se računa bez odsecanja. Rc i Rv: parametri 565 i 566, samo iznosi sa PDV.

## Parametri
565, 566, 569. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
q = 7, `PROD_CENA_SA_P` = 99.99, `PROD_CENA_BEZ_P` = 83.3250, p1 = 7.5, st = 20: neto cena 77.0756, neto vrednost 539.5292, cena sa PDV 92.4907, vrednost sa PDV 647.4349. Iznos rabata 43.7456 (583.2750 − 43.7456 = 539.5294, razlika 0.0002).

Uz 569 = 1: vrednost sa PDV 647.4350. Uz 565 = 566 = 2 i 569 = 0: 92.4900 i 647.4300; uz 569 = 1: 92.4900 i 647.4400.

Odsecanje: cena 83.6961, q = 13.02, p1 = 14.10, p2 = 0.39. Posle prvog rabata 71.8950. Drugi: 71.8950 × 0.39 / 100 = 0.2803905, odsečeno 0.280390; neto cena R4(71.614610) = 71.6146, neto vrednost 932.4221.

Dvostruki rabat: cena 100, q = 10, p1 = 0, p2 = 10. Unos `PROD_CENA_BEZ_P` = 110: neto cena 99.0000, ali `PROC_RAB1` = 10.00. Zatim `IZLAZ` = 11: neto cena 89.1000, neto vrednost 980.1000 (treba 99.0000 i 1089.0000).

Vrednost uz rabat 4: cena 100, q = 10, p1 = p4 = 10. Unos `PROD_VRED_BEZ_P` = 1100: neto cena 89.1000, a `PROC_RAB4` = 0.00. Zatim `IZLAZ` = 11: neto cena 99.0000, neto vrednost 1089.0000 (treba 89.1000 i 980.1000).

## Dokazi
`P_IZRAC_PROD_VR_BEZ_RABAT` 76–217; `RACUN` 440–481, 614–646, 757–803, 855–898; `RACUN_DVA` 300–335. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji uporediti za sve izlazne redove `PROD_VRED_BEZ_P` − zbir rabata sa `PROD_V_BEZRAB_BEZP`; prikazati raspodelu razlika.

## Sumnja na grešku u postojećem kodu
1. Dvostruki rabat: `PROC_RAB1` = 0, a neki od rabata 2–5 nije. Unos prodajne cene ili vrednosti (dinarske ili u valuti) upiše ukupni procenat u `PROC_RAB1`. Svaka sledeća izmena reda ga obračuna još jednom. Samo izmene količine ne izazivaju upis.
2. Unos prodajne vrednosti kad su `PROC_RAB1` <> 0 i rabat 4 ili 5 <> 0: rabati 4 i 5 nestaju iz reda, pa sledeća izmena povećava neto cenu i PDV. Kad je `PROC_RAB1` = 0, ukupni procenat iz tačke 1 slučajno nadoknađuje obrisani.
3. Izmena procenta 2 ili 3 zajedno sa njegovom oznakom „na bruto” u istoj naredbi: iznos koristi novu, a cena staru oznaku (`RACUN` 616, 625). Primer: cena 100, q = 10, p1 = 10, p2 = 5 na bruto → `VRED_RAB2` = 50.0000, a neto vrednost 855.0000 (treba 850.0000). Izmena same oznake ne pokreće obračun.
