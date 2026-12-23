# BR-FIN-102: Stavka naloga, zbir i ravnoteža

- **Proces / tip dokumenta:** sve stavke `FIN_NALOG_DNEVNIK` i `RM_FIN_NALOG_DNEVNIK`
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Stavka ima konto, datum, `DUGUJE` i `POTRAZUJE`. Oba iznosa su u osnovnoj valuti; iznosi u drugoj valuti su u posebnim kolonama. (`pročitano`, komentar kolone)
2. Zbirovi (`P_IZRACUNAJ_UK_VREDNOSTI_NAL`, `izvršeno`):
   - ukupno duguje = zbir `DUGUJE`; ukupno potražuje = zbir `POTRAZUJE`;
   - saldo = ukupno duguje − ukupno potražuje.
3. Zbir se ne čuva. Računa se pri svakom pozivu, pa je posle izmene ili brisanja stavke odmah tačan. (`izvršeno`)
4. **Baza ne proverava da je saldo 0.** Neuravnotežen nalog prolazi i potvrdu transakcije. (`izvršeno`)
5. Jedina kontrola su pogledi `ERR_NEZATVORENI_NALOZI` (početni) i `ERR_NEZATVORENI_NALOZI_KON` (konačni). Oni ne sprečavaju unos; neko mora da ih otvori. Bez tolerancije su: prijavljuju i razliku 0,01. (`izvršeno`)

| Slučaj | Ponašanje | Dokaz |
|---|---|---|
| Nalog bez stavki | sva tri zbira su NULL, ne 0 | `izvršeno` |
| Skup različit od 0 i 1 | sva tri zbira su NULL | `izvršeno` |
| Sve vrednosti jedne strane su NULL | saldo NULL; kontrolni pogled **ne prijavljuje** nalog | `izvršeno` |
| Izostavljena kolona iznosa | 0 | `izvršeno` |
| Oznaka `STORNO` na stavci | ne menja zbir | `izvršeno` |
| Negativan iznos; obe strane u istoj stavci | prihvata se | `izvršeno` |
| Druga valuta i kurs | nisu u zbiru | `pročitano` |

Saldo iz ove procedure i `ukSALDO` iz specifikacije nisu isti kada je jedna strana stavke NULL: procedura oduzima zbirove, a specifikacija sabira razlike po redu ([BR-FIN-213](../receivables-payables/BR-FIN-213.md)).

## Zaokruživanje
Iznosi se pri upisu zaokružuju na 4 decimale, polovina naviše po apsolutnoj vrednosti: 0,00005 postaje 0,0001, a 0,00004 postaje 0. Zbir se ne zaokružuje dodatno. Ravnoteža na 2 decimale može imati razliku na trećoj ili četvrtoj. (`izvršeno` zaokruživanje, `zaključak` za ravnotežu)

## Parametri
Nema. Parametar 220 se čita u trigeru stavke, ali je grana prazna.

## Primer
Izmišljen izlazni račun: osnovica 1.000, stopa 20 %, PDV 200, ukupno 1.200. Konta su izmišljena (`izvršeno`, oba skupa):

| Konto | Duguje | Potražuje |
|---|---:|---:|
| 2040 | 1.200 | 0 |
| 6040 | 0 | 1.000 |
| 4700 | 0 | 200 |
| **Ukupno** | **1.200** | **1.200** |

| Izmena | Zbir | Kontrolni pogled |
|---|---|---|
| nema | 1.200 / 1.200 / saldo 0 | prazan |
| PDV 199,99 | 1.200 / 1.199,99 / 0,01 | prikazuje 0,01 |
| stavka PDV obrisana | 1.200 / 1.000 / 200 | prikazuje 200 (saldo `izvršeno`, pogled `zaključak`) |
| samo jedna stavka, `DUGUJE` 100, `POTRAZUJE` NULL | 100 / NULL / NULL | **prazan** |

## Dokazi
`P_IZRACUNAJ_UK_VREDNOSTI_NAL` 10–28; `ERR_NEZATVORENI_NALOZI` 15–22 i parnjak; domen iznosa `NUMERIC(18,4)`. Ograničenja kontrole su i u [err-views, N14](../../database/err-views.md).

## Test na kopiji
Za svaki nalog uporediti zbirove, uz zamenu NULL sa 0. Isto po dokumentu (`ZAGLAVLJE_ID`). Prebrojati stavke sa NULL iznosom, sa obe strane, sa negativnim iznosom i sa trećom ili četvrtom decimalom.
