# BR-INV-002: Vrednost i prosečna cena kada je stanje pozitivno

| Polje | Sadržaj |
|---|---|
| Proces | Potpuni preračun, `ROUND(KOLICINA, 2) > 0` |
| Status | HYPOTHESIS |
| Odluka | nije doneta |

## Pravilo

Za svaku od šest cena, bez poreza i sa porezom (`*` = `BEZ_P` ili `SA_P`):

| Cena | Kolona stavke | Upisuje se u |
|---|---|---|
| nabavna | `NAB_CENA_*` | `PROSECNA_NAB_CENA_*` |
| fakturna | `FAK_CENA_*`: cena **pre rabata** dobavljača, ne `FAK_C_BEZRAB_*` | `PROSECNA_FAK_CENA_*` |
| prodajna | `PROD_CENA_*`: cena pre rabata kupcu | `PROSECNA_PROD_CENA_*` |

```
saldo   = Σ (ULAZ × cena stavke) - Σ (IZLAZ × cena stavke) + korekcija (BR-INV-005)
prosek  = saldo / KOLICINA
```

- Izlaz se skida po ceni **upisanoj na izlaznoj stavci**, ne po ceni koja važi u trenutku preračuna.
- Zbir ide od prve do poslednje stavke. Redosled dokumenata nema uticaja na ovaj prosek.
- Ako je prosek negativan, uzima se poslednja ulazna cena (BR-INV-004). Za fakturnu cenu isto važi i za NULL.
- NULL koji preostane upisuje se kao 0.
- Zbirna tabela **nema** upisanu nabavnu vrednost zalihe. Čitalac je mora dobiti kao `KOLICINA × PROSECNA_NAB_CENA_*`. Kolone `UKUPAN_ULAZ_IZNOS` i `UKUPAN_IZLAZ_IZNOS` nijedna rutina baze ne puni.

Korekcija postoji samo za nabavnu i fakturnu cenu, ne i za prodajnu.

## Zaokruživanje

1. `količina × cena` ima 8 decimala, zbir takođe.
2. `saldo` se upisuje u `DECIMAL(15,2)`: prvo zaokruživanje, na 2 decimale, polovina ide dalje od nule (1,005 daje 1,01).
3. Količnik ima 6 decimala i odseca se; upis u `DECIMAL(17,4)` zaokružuje na 4.

Osnova je cena stavke (4 decimale), a ne `NAB_VRED_*`. Zato saldo može odstupiti od zbira vrednosti stavki.

## Parametri

Nema svojih. Nasleđuje ih od BR-INV-001 i od pravila po kojima je nastala cena stavke.

## Dokazi

| Deo | `RM_` | Konačni |
|---|---|---|
| Saldo | 121–134, 159–172 | 832–845, 870–883 |
| Prosek, postojeći red | 490–529, 549–564 | 1193, 1252 |
| Prosek, novi red | 673–712, 732–747 | 1374, 1433 |

## Primeri

| Slučaj | Računanje | Prosek |
|---|---|---:|
| Ulaz 10 × 100, ulaz 10 × 130, izlaz 5 × 115 | (1000 + 1300 - 575) / 15 | 115,0000 |
| Ulaz 10 × 100, izlaz 4 × 100, povrat kupca -1 × 120 | (1000 - 400 + 120) / 7 | 102,8571 |

U drugom primeru zbir stavki je 720,00, a `KOLICINA × prosek` = 719,9997. Razlika potiče od 4 decimale cene.

Veća količina: 7000 komada, vrednost stavke 1.000.000,00, cena 142,8571. Saldo je 999.999,70, dakle 0,30 manje od vrednosti dokumenta.

Prodajni prosek nema isto značenje: ulaz 10 × 150, izlaz 5 × 300 daje saldo 0 i prosek 0,0000, iako je na stanju 5 komada.

## Test na kopiji

Ponovo izračunati šest proseka iz stavki i uporediti ih sa tabelom. Razliku podeliti na: zaokruživanje, nevažeći (zastareo) red i nepoznato.
