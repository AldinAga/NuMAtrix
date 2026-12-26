# BR-INV-003: Stanje nula ili negativno

| Polje | Sadržaj |
|---|---|
| Proces | Potpuni preračun, `ROUND(KOLICINA, 2) <= 0` |
| Status | HYPOTHESIS |
| Odluka | nije doneta |

## Pravilo

Uslovi se proveravaju ovim redom.

| Uslov | Prosečna nabavna i fakturna | Prosečna prodajna |
|---|---|---|
| `ROUND(UKUPAN_ULAZ, 2) ≠ 0` | `Σ (ULAZ × cena) / UKUPAN_ULAZ`: prosek **svih ulaza ikada**, bez korekcija | vidi sledeći red |
| `ROUND(UKUPAN_IZLAZ, 2) ≠ 0` | bez uticaja | `Σ (IZLAZ × prodajna cena) / UKUPAN_IZLAZ` |
| Nema nijednog ulaza | 0 | kao iznad |
| Nema ni ulaza ni izlaza | 0 | 0 |

- Negativan prosek se zamenjuje poslednjom ulaznom cenom (BR-INV-004).
- Prosek se dakle **ne briše** na nuli i ne zadržava prethodnu vrednost.
- Količina od 0,004 ima `ROUND = 0` i ide ovim putem, iako `KOLICINA` ostaje 0,0040.
- Vrednosni ostatak se ne vidi: `0 × prosek = 0`, a u saldu stavki može ostati iznos.
- Kada sledeći ulaz vrati stanje iznad nule, važi BR-INV-002 nad celom istorijom. Ostatak tada prelazi na novu robu.

## Zabrana negativnog stanja

`DOZVOLJENO_NEGATIVNO_STANJE` postoji u `OBJEKAT` i `(RM_)TRENUTNO_STANJE`. Čitaju ga samo pogledi. Nijedna procedura ni triger ga ne proverava, a u bazi nema nijednog izuzetka (`EXCEPTION`). Baza zato ne sprečava minus. Kontrola, ako postoji, je u klijentu. Komentar kolone u `OBJEKAT` potvrđuje samo namenu, ne i algoritam.

## Zaokruživanje

Kao u BR-INV-002: brojilac na 2 decimale, rezultat na 4. Izuzetak: korekcija vrednosti ima 4 decimale i oduzima se posle zaokruživanja (457–460), pa ostatak može da ostane. Ulaz 10 × 100 i korekcija 50,005 daju 100,0005. Grana se bira po količini zaokruženoj na 2 decimale.

## Dokazi

`P_AZURIRAJ_TRENUTNO_STANJE`, linije 454–487, 531–546 i 643–670, 714–729 (`RM_`); 1163 i 1234, 1344 i 1415 (konačni). Početne vrednosti 0: linije 42–47.

Razlika skupova: samo `RM_` pri izmeni postojećeg reda ima granu za `UKUPAN_IZLAZ = 0` (481–486). Brojilac je tada najčešće 0, pa je i rezultat isti.

## Primeri

| Slučaj | Količina | Prosečna nabavna |
|---|---:|---:|
| Ulaz 10 × 100, izlaz 10 × 100 | 0 | 100,0000 |
| Ulaz 10 × 100, izlaz 15 × 100 | -5 | 100,0000 |
| Isto, pa ulaz 10 × 120 | 5 | (1000 + 1200 - 1500) / 5 = **140,0000** |
| Samo izlaz 5 × 0 | -5 | 0,0000 |
| Isto, pa ulaz 10 × 100 | 5 | (1000 - 0) / 5 = **200,0000** |

U trećem i petom redu prosek je viši od svake plaćene cene. Razlika između cene izlaza iz minusa i cene naknadnog ulaza pada na preostalu robu.

## Test na kopiji

1. Naći artikle čije je stanje bar jednom bilo negativno i uporediti prosek sa najvišom ulaznom cenom.
2. Za artikle sa količinom 0 izračunati saldo stavki. Svaki iznos različit od nule je skriveni ostatak.
