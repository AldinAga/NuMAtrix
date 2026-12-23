# BR-PRC-017: Marža po akciji

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-017 |
| Proces / tip dokumenta | Izlaz ako je parametar 124 = 1; ulaz ako je 119 = 1 |
| Parametri | 119, 122, 124, 266, 267, 325 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

| Smer | Redosled |
|---|---|
| Izlaz | interni: INT 1–5; ostali: PP 1–5; zatim firma 1–5. PPG se **ne poziva**. |
| Ulaz | interni: INT 1–5; ostali: PP 1–5, PPG 1–5; zatim firma 1–5 |

Staje se čim marža nije NULL; marža 0 takođe zaustavlja traženje. Parametri 159, 170, 520 i 544 se ne čitaju.
Na nivou važi najnovija akcija. Datum se poredi bez vremena. Pragovi se ne proveravaju. Vrsta 5 su svi artikli.
Kada je 122 = 1, poseban uslov važi samo za način plaćanja 2 i `AKCIJA_USLOV_ID` = 2.
Ako ništa nije nađeno, marža je 0. Na ulazu se vraćaju i planske cene; na izlazu ih `P_IZRAC_MARZU_ZA_IZLAZ` ne prenosi.
Ako je na ulazu marža 0, a 266 ili 267 je 1, okidač uzima uobičajenu maržu iz `ARTIKAL`.
Kada je 325 = 1, izlazni red dobija planske cene iz **ulazne** marže i one zamenjuju nabavnu cenu.

## Zaokruživanje

Marža je NUMERIC(5,2).

## Dokazi

- `P_NADJI_MARZU_IZLAZ`, linije 59–119; `P_NADJI_MARZU_ULAZ`, linije 59–139.
- `P_IZRAC_MARZU_ZA_IZLAZ`, linija 69, i `P_IZRAC_MARZU_ZA_ULAZ`, linija 71: početni dokument šalje `RM_DOKUMENT` = 2.
- `RM_DNEVNIK_BIU0_CENA_TARIFA`, linije 162 i 291: parametri 119 i 124.

## Primer

| Slučaj | Marža |
|---|---|
| Izlaz, PP 20 % | 20,00 |
| Izlaz, PP 0 %, firma 20 % | 0,00 |
| Izlaz, PPG 20 % | **0,00** |
| Ulaz, PPG 20 % | 20,00 |
| Izlaz, INT 20 %, konačni interni dokument | 20,00 |
| Izlaz, INT 20 %, početni interni dokument | **0,00** |

## Test koji potvrđuje pravilo na kopiji

Na kopiji ponoviti četvrti i šesti red. Prebrojati akcije marže sa nosiocem 2 i 4.

## Napomene i sumnje

- Sumnje D-18 i D-19.
- Sa vrednošću 100 (BR-PRC-021) marža se i dalje čita iz `RM_` tabela, a cena iz konačnih (D-20).
