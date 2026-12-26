# BR-PRC-053: Rabat kupcu: iznos u procenat

- **Proces / tip dokumenta:** `RACUN`; izmena `VRED_RAB1`–`VRED_RAB5`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Triger prosleđuje svih pet iznosa, a procente kao 0.
2. Rutina ide od petog ka prvom i obrađuje samo prvi iznos različit od nule: p5 = r5 × 100 / (O − r1 − r2 − r3 − r4); p4 = r4 × 100 / (O − r1 − r2 − r3); p3 = r3 × 100 / (O − r1 − r2); p2 = r2 × 100 / (O − r1); p1 = r1 × 100 / O. Uz oznaku „na bruto” delilac je O.
3. Kad je obrađen r2, računa se i p3. Kad je obrađen r1, računaju se i p2, p3. Ostali procenti su 0.
4. Neto cena se zatim računa iz tih procenata (BR-PRC-054). Ako je p1 = 0, u `PROC_RAB1` se upisuje ukupni procenat iz neto cene (BR-PRC-055).
5. Uneti iznos ostaje upisan, ali neto vrednost nastaje iz procenta na 2 decimale, pa se ne slaže tačno sa O − iznos.

## Zaokruživanje
Procenat R2. Neto cena R4 iz zaokruženog procenta.

## Parametri
Nema parametara.

## Primer
O = 1000, q = 10, cena 100 / 120.

- Samo `VRED_RAB1`: O = 583.3100, q = 7, cena 83.3300, r1 = 50 → p1 = 8.57; neto cena 76.1886, neto vrednost 533.3202 (umesto 533.3100).
- Red ima p1 = 10 (r1 = 100). Unosi se `VRED_RAB2` = 50 → p2 = R2(50 × 100 / 900) = 5.56, p1 = 0. Neto cena = R4(100 × 0.9444) = 94.4400, `PROC_RAB1` = 5.56. `VRED_RAB1` ostaje 100.0000.
- `VRED_RAB4` = 100 na redu bez rabata → p4 = 10.00, neto 90.0000, `PROC_RAB1` = 10.00, `VRED_RAB4` = 0.0000. Sledeća promena `IZLAZ` = 11 daje oba rabata: neto cena 81.0000, neto vrednost 891.0000 (umesto 990.0000).
- Red ima p1 = 10 i p2 = 5 (iznosi 100 i 45). Unosi se `VRED_RAB1` = 50. Obrađuje se r2, jer nije 0: p2 = R2(45 × 100 / 950) = 4.74. Zatim i `PROC_RAB1` = 4.74, a neto cena je 95.2600. Kupac dobija 4.74 % umesto oba rabata. Isto je kad je umesto drugog upisan četvrti ili peti rabat od 5 %.

## Dokazi
`P_IZRAC_RAB_KUPCU` 64–69, 116–203; `RACUN` 648–684. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji ponoviti drugi i treći slučaj i proveriti neto cenu.

## Sumnja na grešku u postojećem kodu
1. Kad red ima više rabata, unos bilo kog iznosa (1–5) ostavlja samo poslednji iznos različit od nule; za iznos 1 to važi kad je neki kasniji iznos <> 0. Kupcu se obračuna 5.56 % umesto 15 %, odnosno 4.74 % umesto oba rabata. Samo unos iznosa 1 na redu bez kasnijih rabata radi ispravno.
2. Kad je obrađeni rabat drugi do peti, isti rabat se upiše i kao `PROC_RAB1` i kao svoj procenat, pa sledeća izmena obračuna rabat dvaput.
3. Iznos četvrtog rabata se upiše kao 0 (linija 66 dodeljuje pogrešnu promenljivu).
