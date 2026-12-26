# BR-FIN-105: Oznaka `PROKNJIZEN` i barkod naloga

- **Proces / tip dokumenta:** proknjižen ili rasknjižen nalog, oba skupa
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Kada se `PROKNJIZEN` na nalogu promeni sa jedne ne-NULL vrednosti na drugu (`izvršeno`):
- veće od 0: upisuje se barkod;
- 0: barkod postaje crtica.

To je jedino što baza radi pri promeni oznake `PROKNJIZEN`. Ravnoteža se ne proverava.

Sastav barkoda, redom:

| Deo | Dužina | Izvor |
|---|---:|---|
| `ART` | 3 | stalno |
| firma | 4 ili 5 | `OSNOVNI_PODACI.AC_PP_ID_KAO_KORISNIK_ACIS_A` |
| godina | 4 | `OSNOVNI_PODACI.GODINA_RADA`, ne datum naloga |
| skup | 1 | uvek 1, i u konačnim i u početnim |
| način plaćanja | 1 | nalog |
| objekat | 3 | nalog, sa vodećim nulama |
| vrsta | 4 | uvek 0183 |
| broj | 12 | nalog, sa vodećim nulama |
| grupa | 3 | `ID` grupe, sa vodećim nulama |

Za broj firme sa jednom ili dve cifre deo ima 4 znaka, a za tri i više 5. Opis kolone predviđa 5. (`izvršeno`)

| Slučaj | Ponašanje | Dokaz |
|---|---|---|
| Način plaćanja ≥ 10, objekat ≥ 1000 ili grupa ≥ 1000 | izmena `PROKNJIZEN` **pada sa greškom** | `izvršeno` |
| Način plaćanja, objekat ili broj firme NULL | barkod je NULL | `izvršeno` |
| Broj firme sa šest i više cifara | barkod je NULL | `izvršeno` |
| Grupa NULL | poslednji deo izostaje: 33 znaka umesto 36 | `izvršeno` |
| Broj promenjen posle knjiženja | barkod ostaje stari | `izvršeno` |
| Nalog unet odmah kao proknjižen | barkod ostaje prazan | `izvršeno` |
| `PROKNJIZEN` iz NULL u 1 | barkod se ne menja | `izvršeno` |

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Firma 12345, godina 2026, način plaćanja 1, objekat 7, broj 42, grupa 1 daju, i za početni i za konačni nalog:

`ART` `12345` `2026` `1` `1` `007` `0183` `000000000042` `001`, spojeno 36 znakova. Za firmu 12 deo je `0012`, ukupno 35 znakova. (`izvršeno`)

## Dokazi
`FIN_NALOG_BU3` 16–139; `RM_FIN_NALOG_BU3` je isti. Konstante 1 i 183 su u linijama 45 i 56.

## Test na kopiji
Naći barkodove koji se ponavljaju u oba skupa i između njih, i najveće vrednosti za način plaćanja, objekat i grupu na nalozima. Utvrditi da li se barkod naloga uopšte skenira.
