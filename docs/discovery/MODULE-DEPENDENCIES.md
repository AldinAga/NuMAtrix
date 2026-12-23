# Zavisnosti između poslovnih modula

Tabele su razvrstane u 14 kandidata za module prema nazivu (`tools/metadata/modules.py`). 14 tabela ostalo je nerazvrstano. Ovo je **radna hipoteza** dok je ne potvrde korisnici procesa. Puna matrica: `data/catalog/module_coupling.csv`.

| Modul | Tabela | Napomena |
|---|---:|---|
| Finansije i knjige | 201 | Uključuje PDV evidencije |
| Zarade i kadrovi | 174 | Najizolovaniji veliki modul |
| Platforma | 100 | Korisnici, parametri, meni, sinhronizacija |
| Artikli | 87 | |
| Dokumenti | 78 | Jezgro sistema |
| Cijene i akcije | 71 | |
| Partneri i CRM | 55 | |
| Organizacija i šifarnici | 43 | |
| Proizvodnja | 31 | |
| SEF | 23 | Osim dodjele ID-a, nijedna rutina u bazi ih ne koristi |
| Fiskalno i kasa | 23 | |
| Zalihe | 21 | |
| Spoljna trgovina, vozni park | 13 | |

## Najjače veze (iz SQL koda)

Broj je broj parova rutina i tabela, čitanje ili pisanje.

| Iz | U | Veza | Značenje |
|---|---|---:|---|
| Cijene | Dokumenti | 157 | Izbor cijene čita ranije dokumente |
| Finansije | Dokumenti | 97 | Knjige se pune iz zaglavlja i stavki |
| Dokumenti | Artikli | 67 | |
| Finansije | Organizacija | 65 | Konta i pravila su na objektu |
| Dokumenti | Zalihe | 60 | |
| Dokumenti | Finansije | 55 | Trigeri zaglavlja pišu u KEPU; ostalo su čitanja kurseva, grupa i naloga |
| Cijene | Platforma | 50 | Parametri mijenjaju obračun |

```mermaid
flowchart TD
  DOC["Dokumenti"] --> ITEM["Artikli"]
  DOC --> STOCK["Zalihe"]
  DOC <--> FIN["Finansije i knjige"]
  PRICE["Cijene i akcije"] <--> DOC
  STOCK --> DOC
  FIN --> ORG["Objekti"]
  PRICE --> PLAT["Parametri"]
  HR["Zarade i kadrovi"] -. slabo .-> DOC
  SEF["SEF i fiskalno"] -. preko klijenta .-> DOC
```

## Šta to znači za redoslijed rada

1. **Dokumenti, cijene i zalihe su jedna cjelina.** Ne mogu se zamijeniti zasebno. Zato je ona prva za detaljnu analizu.
2. **Kružne veze** dokumenti ↔ cijene i dokumenti ↔ finansije treba prekinuti u novom dizajnu: cijena je čist proračun, a knjiženje reaguje na proknjižen dokument.
3. **Zarade su najlakše za odvajanje**, ali sadrže najosjetljivije podatke. Moguća je i odluka da se koristi specijalizovan program.
4. **SEF i fiskalizacija** povezani su samo preko klijenta. Granica je čista, pa se mogu dizajnirati kao zasebni adapteri.
5. **`PARAMETAR` i `VRSTA_DOKUMENTA` su skrivena zavisnost svih modula.** Bez njihovog sadržaja nijedan modul nije potpuno opisan.

Statička analiza ne vidi veze koje pravi klijent, pa su stvarne veze jače od prikazanih.
