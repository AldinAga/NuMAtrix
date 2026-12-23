# BR-PRC-012: Akcija po količini

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-012 |
| Proces / tip dokumenta | Izlaz; tipovi 2, 4, 6, 11, 28, 37, 48, 56, 58, 63 |
| Parametri | 122, 159, 170, 259 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

Traži se posle BR-PRC-001, iz okidača reda, ako je parametar 259 veći od nule. Nađene vrednosti zamenjuju cenu, rabate i oznaku porekla.

Dodatni uslovi: parametar 259 = 1 i `OBJEKAT.POSTOJE_AKCIJE_IZL_PO_KOLICINI` > 0.
Prag je zatvoren interval: `OD_KOLICINE ≤ količina ≤ DO_KOLICINE`.

Redosled nivoa:

- 170 = 1: INT(1) za interne, inače PP(1), PPG(1); firma(1); zatim INT 2–5 ili PP 2–5, PPG 2–5; firma 2–5.
- 170 = 0: isti nosioci, vrste 1–5 redom.
- Interni dokument uz 159 = 1 preskače firmu.

Traženje **ne staje** na prvom nađenom nivou. Svi nivoi se pozivaju, a svaki popunjava samo prazna polja (BR-PRC-005). Vrsta 5 ovde znači „svi artikli“.

Količina: PP, PPG i INT gledaju samo tekući red. Firma za proizvođača, kategoriju, dobavljača i „sve“ dodaje ostale redove istog dokumenta iz iste grupe. Za vrstu artikal ne dodaje.

## Zaokruživanje

Količina je DECIMAL(18,4). Neto i bruto se dopunjavaju po BR-PRC-011.

## Dokazi

- `P_NADJI_C_IZL_ZA_KOLICINU`, linije 121–134: uslovi; 154–629: pozivi; 649–681: PDV.
- `P_NADJI_C_IZL_FIRMA_ZA_KOL`, linije 110–240: zbir po dokumentu.
- Pozivi: `DNEVNIK_BIU0_RACUN` 392, `RM_DNEVNIK_BIU0_RACUN` 383, `RM_DNEVNIK_PRIV_BIU0_IZLAZ` 317.

## Primer

Prag je 5 do 9.

| Akcije | Količina | Rezultat |
|---|---|---|
| PP 10 % | 5 | rabat 10,00 |
| PP 10 % | 9,5 | rabat 0 (rupa ako sledeći prag počinje od 10) |
| PP 10 %; firma po kategoriji 3 % i neto 80 | 5 | neto 80,0000, bruto 96,0000, rabat 10,00 |
| Firma po kategoriji 3 %; u dokumentu već 4 | 3 | rabat 3,00 (zbir 7) |
| PP po kategoriji 3 %; u dokumentu već 4 | 3 | rabat 0 |

## Test koji potvrđuje pravilo na kopiji

Na kopiji prebrojati akcije sa `DO_KOLICINE` > 0. Uneti granične količine 5; 9; 9,5 i 10.

## Napomene i sumnje

- Okidači u `PROC_RAB2` do `PROC_RAB5` upisuju rabat 1 (D-04).
- Okidači konačnih dokumenata prosleđuju `RM_DOKUMENT` = 1 (D-05).
- Rezultat firme zavisi od redosleda unosa redova: ranije uneti redovi se ne preračunavaju u ovoj proceduri.
