# BR-INV-005: Vrednosna korekcija bez količine

| Polje | Sadržaj |
|---|---|
| Proces | Vrsta dokumenta 875 |
| Status | HYPOTHESIS |
| Odluka | nije doneta |

## Pravilo

1. Uzimaju se stavke sa `ULAZ = 0` i `IZLAZ = 0` na dokumentu vrste 875. Komentar u kodu ih naziva korekcijama nabavne ili fakturne vrednosti.
2. `Σ NAB_VRED_*` i `Σ FAK_VRED_*` tih stavki dodaju se na odgovarajući saldo.
3. Dok je stanje pozitivno, ceo iznos ulazi u prosek, podeljen na **trenutnu** količinu.
4. Kada je stanje nula ili manje, korekcija se oduzima iz proseka ulaza i nema uticaja.
5. Prodajna cena se ne koriguje.

Datum korekcije nema uticaja. Kako se roba prodaje, isti iznos pada na sve manje komada. Kada se roba potpuno razduži po ispravljenoj ceni, saldo se zatvara.

`P_AZURIRAJ_TREN_STANJE_U_DOK` i `P_AZUR_TREN_STANJE_POGLED` ne poznaju vrstu 875 (BR-INV-007 i README).

## Zaokruživanje

Zbir korekcija je `DECIMAL(18,4)`. Dodaje se na saldo `DECIMAL(15,2)`.

## Dokazi

`P_AZURIRAJ_TRENUTNO_STANJE`, linije 187–252 i 457–460 (`RM_`); 898–963 i 1163 i dalje (konačni). ID 875 je upisan u kod.

## Primer

| Korak | Količina | Prosek |
|---|---:|---:|
| Ulaz 10 × 100, korekcija +50 | 10 | 105,0000 |
| Izlaz 10 × 105 | 0 | 100,0000 |

Posle drugog koraka saldo stavki je 1000 + 50 - 1050 = 0, a prikazani prosek je ponovo 100.

## Test na kopiji

Popisati dokumente vrste 875 i proveriti da li je neka njihova stavka imala količinu. Za svaki artikal uporediti prosek pre i posle korekcije.
