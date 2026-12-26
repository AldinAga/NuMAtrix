# BR-PRC-006: Do pet rabata iz akcije

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-006 |
| Proces / tip dokumenta | Izlaz; početni (RM) i konačni dokument |
| Parametri | 254 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Odlučuje vlasnik posle merenja. |

## Pravilo

Akcija ima `RABAT` i `RABAT_2` do `RABAT_5`. Rabati 2–5 imaju oznaku „na bruto“ (`RABAT_n_NA_BRUTO`). Prenos u `P_IZRAC_CENU_ZA_IZLAZ` zavisi od vrednosti `RM_DOKUMENT`:

| `RM_DOKUMENT` | Vraćeno |
|---|---|
| 0 i 100 | samo rabat 1; rabati 2–5 ostaju 0 |
| 1 | rabat 1–4; rabat 5 samo ako je rabat 4 veći od nule |

Okidač upisuje rabat n u `PROC_RABn` ako je veći od nule. Kod tipova 6, 28, 37, 48, 57, 58 upis se preskače ako parametar 254 nije 1.
Kod nosilaca PP i kontakt, u početnom dokumentu i opštoj akciji, rabat 5 se u listu postavlja na **stalnu vrednost 5**.
Pretvaranje rabata u iznos stavke obrađuje zadatak 001.

## Zaokruživanje

Rabati su NUMERIC(5,2).

## Dokazi

- `P_IZRAC_CENU_ZA_IZLAZ`, linije 98–99 (konačni) i 581–604 (početni); uslov za rabat 5 u liniji 600.
- `P_NADJI_CENU_IZLAZ_PP`, linija 765, i `P_NADJI_CENU_IZLAZ_KONTAKT`, linija 765: stalna vrednost 5.
- `RM_DNEVNIK_BIU0_CENA_TARIFA`, linija 281: parametar 254; upis rabata je posle linije 787.

## Primer

Akcija sa rabatima 1, 2, 3, 4 i 6 %.

| Slučaj | R1 | R2 | R3 | R4 | R5 |
|---|---|---|---|---|---|
| Konačni, nosilac PP | 1 | 0 | 0 | 0 | 0 |
| Početni, nosilac PP | 1 | 2 | 3 | 4 | **5** |
| Početni, nosilac kontakt | 1 | 2 | 3 | 4 | **5** |
| Početni, nosilac firma | 1 | 2 | 3 | 4 | 6 |
| Početni, PP, bez rabata 4 | 1 | 2 | 3 | 0 | 0 |

## Test koji potvrđuje pravilo na kopiji

Na kopiji uneti istu akciju za PP i za firmu. Uporediti `PROC_RAB1` do `PROC_RAB5` u početnom i konačnom dokumentu. Prebrojati akcije koje imaju `RABAT_4` > 0.

## Napomene i sumnje

Sumnje D-01, D-02 i D-03.
