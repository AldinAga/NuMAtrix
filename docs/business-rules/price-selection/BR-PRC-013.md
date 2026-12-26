# BR-PRC-013: Akcija po iznosu

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-013 |
| Proces / tip dokumenta | Izlaz, bez provere tipa dokumenta u samoj proceduri |
| Parametri | 122, 159, 170, 260 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

Traži se posle obračuna reda, ako je parametar 260 veći od nule. Iznos je `PROD_VRED_SA_P` reda, dakle sa PDV-om.
Prag je zatvoren interval: `OD_IZNOSA ≤ iznos ≤ DO_IZNOSA`.

Redosled nivoa:

- 170 = 1: INT(1) za interne, inače PP(1), PPG(1); firma(1); zatim INT 2–5 ili PP 2–5, PPG 2–5; firma 2–5.
- 170 = 0: isti nosioci, vrste 1–5 redom.
- Interni dokument uz 159 = 1 preskače firmu.

Traženje **ne staje** na prvom nađenom nivou. Svi nivoi se pozivaju, a svaki popunjava samo prazna polja (BR-PRC-005). Vrsta 5 ovde znači „svi artikli“.

Firma za vrste 2–5 dodaje `PROD_VRED_SA_P` ostalih redova iste grupe. Parametar 260 proverava samo okidač; sama procedura ne proverava ni njega, ni tip dokumenta, ni oznaku objekta.

## Zaokruživanje

Iznos je DECIMAL(18,4). Neto i bruto po BR-PRC-011.

## Dokazi

- `P_NADJI_C_IZL_ZA_IZNOS`, linije 130–605.
- Pozivi: `DNEVNIK_BIU0_RACUN` 1210, `DNEVNIK_BIU0_RACUN_DVA` 708, `RM_DNEVNIK_BIU0_RACUN` 1090, `RM_DNEVNIK_BIU0_RACUN_DVA` 709, `RM_DNEVNIK_PRIV_BIU0_IZLAZ` 1211, `RM_DNEVNIK_PRIV_BIU0_IZLAZ_DVA` 693.
- `P_NADJI_C_IZL_INT_OBJ_ZA_IZN`, od linije 191, osam mesta: kraj se računa sa `OD_VREMENA`.

## Primer

| Slučaj | Rabat |
|---|---|
| PP 10 %, prag 1.000–5.000, iznos 1.000,00 | 10,00 |
| Isti, iznos 999,99 | 0 |
| INT 3 %, poslednji dan akcije, po iznosu | **0** |
| INT 3 %, poslednji dan akcije, po količini | 3,00 |

## Test koji potvrđuje pravilo na kopiji

Uneti akciju po iznosu za interni objekat i dokument na poslednji dan akcije.

## Napomene i sumnje

Poslednji dan je sumnja D-06. `OBJEKAT.POSTOJE_AKCIJE_IZL_PO_IZNOSU` postoji, ali ga nijedna procedura ili okidač ne čita (nalazi se samo u pogledu `VW_OBJEKAT`).
