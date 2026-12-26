# BR-PRC-021: Početni dokument sa cenom iz konačnih tabela

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-021 |
| Proces / tip dokumenta | Početni (RM) redovi |
| Parametri | 116 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

`RM_DOKUMENT` bira tabele:

| Vrednost | Zaglavlje | Akcije, cenovnik, stanje |
|---|---|---|
| 0 | `ZAGLAVLJE` | konačne |
| 1 | `RM_ZAGLAVLJE` | `RM_` |
| 100 | `RM_ZAGLAVLJE` | konačne; vrsta dokumenta se prevodi preko `VRSTA_DOKUMENTA_POC_KON` |

Okidač početnog dokumenta prvo računa sa 1. Ako je parametar 116 = 1 i način plaćanja **nije 2**, računa ponovo sa 100 i zamenjuje cene.
Na izlazu se posle drugog računa rabati ne upisuju ponovo. Red zato dobija cenu iz konačnih, a rabate iz `RM_` tabela.

## Zaokruživanje

Nema.

## Dokazi

`RM_DNEVNIK_BIU0_CENA_TARIFA`, linije 488–493 (ulaz) i 866–872 (izlaz); rabati 787–858 pre drugog računa.

## Primer

`RM_` akcija 8 % i rabat 2 = 6 %, `RM_` cenovnik 70. Konačna akcija 5 %, konačni cenovnik 100.

| Poziv | Neto | Rabat 1 | Rabat 2 |
|---|---|---|---|
| 1 | 70,0000 | 8,00 | 6,00 |
| 100 | 100,0000 | 5,00 | 0 |
| Red posle okidača uz 116 = 1 (izvedeno čitanjem) | 100,0000 | **8,00** | **6,00** |

## Test koji potvrđuje pravilo na kopiji

Pročitati 116. Napraviti različitu akciju u `RM_` i konačnim tabelama i uneti početni red.

## Napomene i sumnje

Prva dva reda su izvršena u sintetičkom modelu, treći nije. Sumnja D-20.
