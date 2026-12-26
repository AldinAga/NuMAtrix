# BR-FIN-212: Obračun zaduženja kontakta

- **Proces / objekti:** `KONTAKT_ZADUZENJE`, `KONTAKT_ZADUZENJE_OBRACUN`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
Služi za redovno mesečno zaduživanje (usluga po ugovoru). Cenu opisuje [BR-PRC-022](../price-selection/BR-PRC-022.md).

- osnova = `ZADUZENJE_OSNOVNO` × `PROC_UGOVORENOG_ZADUZENJA` / 100
- umanjenje (posebno za opravdano i neopravdano odsustvo) = osnova / radni dani × dani odsustva × (procenat / 100)
- konačno = zaokruženo (osnova − oba umanjenja)

Kada se računa [izvršeno osim gde piše]:

1. **Pri unosu se ne računa ništa**; konačno ostaje 0.
2. Promena artikla: nova cena sa PDV postaje osnovno zaduženje; umanjenja se ne računaju ponovo, nego se oduzimaju stara. [pročitano]
3. Promena ugovorenog procenta (na vrednost > 0): osnova i konačno se računaju ponovo, a svako umanjenje samo ako su njegovi dani, njegov procenat i radni dani veći od 0. Inače se oduzima **staro umanjenje**.
4. Promena dana, procenta umanjenja ili radnih dana: odgovarajuće umanjenje i konačno, ali samo ako su dani odsustva i radni dani > 0. **Vraćanje odsustva na 0 ne briše umanjenje.**
5. Promena osnovnog zaduženja: ne računa se ništa.
6. Donja granica ne postoji: više dana odsustva od radnih daje negativno zaduženje.

Uslovi, koeficijenti i fiksni iznosi iz `KONTAKT_ZADUZENJE` ne prenose se u obračun trigerom. [pročitano]

## Zaokruživanje
Konačno na broj decimala iz 307. Procenat umanjenja / 100 se **odseca na 2 decimale**: 12,5 % se računa kao 12 %, a 33,33 % kao 33 %. Ugovoreni procenat nema tu grešku. Osnova i osnova po radnom danu odsecaju se na 6 decimala, a umanjenje se zaokružuje na 4; bez toga se rezultat razlikuje do 0,001. [izvršeno]

## Parametri
307, kolona `NUM_VREDNOST`: nema reda ili negativno = 0 decimala; red postoji, a vrednost je prazna = **konačno zaduženje NULL**. [izvršeno]

## Primer
Osnovno 10.000, 20 radnih dana, opravdano 100 %, neopravdano 50 %, 307 ne postoji:

| Izmena, redom | Umanjenje opr. / neopr. | Konačno |
|---|---|---|
| unos | 0 / 0 | **0** |
| ugovoreno 80 % | 0 / 0 | 8.000 |
| opravdano 5 dana | 2.000 / 0 | 6.000 |
| opravdano 0 dana | **2.000** / 0 | **6.000** (treba 8.000) |
| neopravdano 3 dana | 2.000 / 600 | 5.400 |
| osnovno 20.000 | 2.000 / 600 | **5.400** |

Osnovno 10.000, zaostalo umanjenje 2.000 uz 0 dana, ugovoreno promenjeno na 50 %: konačno **3.000**, a ne 5.000.
Posebno: 12,5 % za 20 dana daje umanjenje 1.200 umesto 1.250. Odsustvo 30 od 20 dana daje −5.000.
307 = 2, osnovno 1.000,37, ugovoreno 33,33 %: 333,42.

## Dokazi
`KONTAKT_ZADUZENJE_OBRACUN_BIU0` 9–27 (artikal), 30–71 (procenat), 74–124 (dani); 51, 64, 92, 118 (odsecanje). Nema `RM_` para.

## Test na kopiji
Prebrojati redove. Ako ih nema, modul se ne koristi i pravilo se ukida. Ako ih ima, ponoviti račun po formuli i izdvojiti razlike.
