# BR-INV-006: Nabavna cena po kojoj se roba razdužuje

| Polje | Sadržaj |
|---|---|
| Proces | Upis artikla u stavku. `RM_DNEVNIK`: tipovi 2, 4, 6, 11, 28, 37, 48, 55, 56, 57, 58, 63. `DNEVNIK`: isti bez 56 i 58 |
| Status | HYPOTHESIS |
| Odluka | nije doneta |

## Pravilo

Cena se bira kada se na stavku upiše ili promeni artikal, ili kada se `ARTIKAL_POD_ID` promeni sa jedne vrednosti na drugu veću od nule. Kasnija promena količine je ne osvežava. Obračun se preskače ako stavka ima `STORNO = 1` ili `ISKLJUCI_SVE_TRIGERE = 1`.

Iz zbirne tabele čitaju se prosečna (`P`) i poslednja (`L`) nabavna cena bez poreza. Stavka u `RM_DNEVNIK` čita `RM_TRENUTNO_STANJE`, a stavka u `DNEVNIK` čita `TRENUTNO_STANJE`. Zatim, ovim redom:

| # | Uslov | Nabavna cena izlaza |
|---:|---|---|
| 1 | Prekidač „poslednja" uključen (vidi grešku ispod) | `L` |
| 2 | `L > 0` i `100 × \|P - L\| / L > 75` | `L` |
| 3 | `P < 0` ili `P > 999.999.999` | `L` ako je veće od 0, inače 0 |
| 4 | Ostalo | `P` |
| 5 | Parametar 22 uključen, `VRSTA_DOKUMENTA_ID` na spisku za komade (ispod tabele), `U_JEDINICI_MERE > 1` | rezultat se deli brojem komada |
| 6 | Parametar 325 uključen i planska cena postoji | planska cena, umesto svega iznad |

Spisak za komade se razlikuje po skupu:

- `RM_DNEVNIK`: 28, 30, 32, 33, 35, 46, 234, 254, 308, 711
- `DNEVNIK`: isti, i još 4, 7, 9, 10, 13, 45, 233, 255, 309, 743

Cena sa porezom prati isti izbor. Bez reda u zbirnoj tabeli cena je 0. Cena se zamrzava na stavci.

Parametar 116 (način plaćanja različit od 2) ponavlja izbor nad **konačnim** skupom. U nabavnu cenu ulazi samo ako su ispunjeni i vrsta dokumenta sa spiska i parametar 22.

**FIFO u bazi ne postoji.** `OBJEKAT.PRIMENITI_FIFO_METODU_U_IZ_DOK` i `FIFO_METODA_VAZI_I_ZA_PROD_CENU` čita samo `VW_OBJEKAT`. Prema komentaru kolone važe uz parametar 276. Komentar u proceduri kaže da bi se FIFO mogao uraditi „u kodu", dakle u klijentu. Klijent može prepisati cenu koju je dao triger.

## Greška u kodu: jedan prekidač upravlja drugim

`IZLAZNA_NABC_JE_POSLEDNJA_NABC` i `IZLAZNA_FAKC_JE_POSLEDNJA_FAKC` čitaju se u **istu** promenljivu. Ostaje druga vrednost. Test na Firebird 3 to potvrđuje. Posledice:

| Podešeno u objektu | Nabavna | Fakturna |
|---|---|---|
| Samo prekidač za nabavnu | prosečna | prosečna |
| Samo prekidač za fakturnu | **poslednja** | prosečna |

Prekidač za fakturnu cenu nikada ne utiče na fakturnu cenu.

## Prag 75 %

Upisan je u kod. `OBJEKAT.PROCENAT_KONTROLE_NAB_CENE` i `PROCENAT_KONTROLE_FAK_CENE` prema komentarima služe baš za to, ali ih u bazi čita samo `VW_OBJEKAT`.

## Zaokruživanje

Cene su `DECIMAL(17,4)`. Vrednost stavke je `cena × IZLAZ`, na 4 decimale.

## Parametri

`PARAMETAR` 22, 116, 276 (samo komentar), 325; kolone objekta `IZLAZNA_*`, `PRIMENITI_FIFO_*`, `PROCENAT_KONTROLE_*`.

## Dokazi

- `P_IZRAC_CENU_ZA_IZLAZ`: čitanje stanja 537–565 i 1018–1052; prekidači 1061–1065; izbor 1066–1123.
- `RM_DNEVNIK_BIU0_CENA_TARIFA`: uslov artikla 112, preskakanje 103–104, tipovi 269, komadi 708–734, upis 748–764, parametar 325 u 774–794, parametar 116 u 864–938.
- `DNEVNIK_BIU0_CENA_TARIFA`: tipovi 689, komadi 692–718, upis 732.

## Primeri

| `P` | `L` | Prekidač nabavne / fakturne | Nabavna izlaza |
|---:|---:|---|---:|
| 115 | 130 | 0 / 0 | 115 (razlika 11,54 %) |
| 115 | 130 | 1 / 0 | 115, očekivano 130 |
| 115 | 130 | 0 / 1 | 130, očekivano 115 |
| 175 | 100 | 0 / 0 | 175 (tačno 75 %, nije više od praga) |
| 176 | 100 | 0 / 0 | 100 |

## Test na kopiji

Pročitati oba prekidača za sve objekte. Uneti izlaz kroz klijent uz trace, uporediti `NAB_CENA_BEZ_P` sa pravilom i zabeležiti da li je klijent naknadno menja.
