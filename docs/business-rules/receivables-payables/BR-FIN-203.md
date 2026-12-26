# BR-FIN-203: Veza konačnog računa i avansa

- **Proces / objekti:** `ZAGL_VEZA_KON_AVANS`, `RM_ZAGL_VEZA_KON_AVANS`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
Red povezuje dva dokumenta (`ZAGLAVLJE_ID` i `KREIRAN_OD_ZAGLAVLJE_ID`) i čuva iznos bez PDV, sa PDV, PDV, i osnovice i PDV po višoj, nižoj i nultoj stopi. Koji je od dva dokumenta račun, a koji avans, baza ne kaže. Po imenu tabele, avans je „kreiran od“. [zaključak]

1. **Pri unosu se ništa ne računa.** Red ostaje kakav je poslat; stope i tarife ostaju 0. [izvršeno]
   Kolona `IZNOS_VEZANOG_DOK_SA_PDV_OM` nema podrazumevanu vrednost: ako se pri unosu izostavi, ostaje **NULL**. [izvršeno]
2. Pri izmeni triger prati sedam polja i obrađuje **samo jedno**. Ako je promenjeno više, važi poslednje po ovom redosledu: bez PDV, sa PDV, PDV, viša osnovica, viši PDV, niža osnovica, niži PDV. [izvršeno]
   Promena sa NULL na iznos, ili obrnuto, **ne prepoznaje se kao promena**. Ako je iznos sa PDV pri unosu izostavljen, njegov prvi upis ne računa ništa. Obračun radi tek kada je stara vrednost bila broj, pa i 0. [izvršeno, oba skupa]
3. Stope: zbir tri stope tarife vrste 1 (viša) i vrste 2 (niža) koja važi na datum dokumenta `ZAGLAVLJE_ID`. **Ako na taj datum ne važi nijedna viša tarifa, stopa je 0**: iznos bez PDV jednak je iznosu sa PDV, a PDV je 0, bez poruke. [izvršeno]
4. Šta se računa (V = viša stopa, N = niža):

| Promenjeno | Računa se |
|---|---|
| sa PDV | bez = sa × 100 / (100 + V); PDV = sa − bez; viša osnovica i viši PDV = ceo iznos |
| bez PDV | sa = bez × (1 + V/100), na ceo broj; PDV = sa − bez; viša = ceo iznos |
| PDV | samo ako stari iznos sa PDV nije 0: bez = sa − PDV; viša osnovica = PDV × 100 / V; viši PDV = PDV |
| viša osnovica | viši PDV po V; **niža osnovica = bez − viša; niži PDV = PDV − viši PDV** |
| niža osnovica | samo niži PDV po N |
| viši PDV, niži PDV | ništa |
| nulta osnovica | ne prati se |

5. **Iznos sa PDV je ceo broj.** Kolona je celobrojna, pa baza zaokružuje na ceo dinar. PDV se zatim računa kao razlika i nosi celu grešku. [izvršeno]
6. Izmena ukupnog iznosa ne briše raniju podelu na nižu stopu, pa zbir osnovica postaje veći od iznosa. [izvršeno]
7. Ostatak na nižoj osnovici sadrži i nultu osnovicu. [izvršeno]
8. Ako niža tarifa ne važi na taj datum, za nju se koristi viša stopa. [izvršeno]
9. Baza dozvoljava isti avans više puta, zbir veza veći od avansa i vezu dokumenta sa samim sobom. [izvršeno za duplikat i vezu sa sobom; zbir je posledica]
10. Nijedna procedura ne čita ovu tabelu. Storno avansa u KIR računa se iz stavki dokumenta, ne iz ovde upisanog iznosa: [BR-TAX-004](../statutory-books/BR-TAX-004.md). Delimično iskorišćen avans zato ne utiče na storno koji baza upiše. [pročitano]

## Zaokruživanje
Iznos bez PDV i PDV: **odsecanje** na 2 decimale kada se polazi od iznosa sa PDV (1.250 / 1,2 = 1.041,6667 daje 1.041,66). Iznos sa PDV: ceo broj, polovina naviše. Osnovice po stopama čuvaju se na 4 decimale.

## Parametri
Nema. Stope dolaze iz `TARIFA`. Primer koristi izmišljene stope 20 i 10.

## Primer
| Izmena | Bez | Sa | PDV | Viša osn. / PDV | Niža osn. / PDV |
|---|---|---|---|---|---|
| unos: sa = 1.200 | 0 | 1.200 | 0 | 0 / 0 | 0 / 0 |
| sa: 0 → 1.200 | 1.000 | 1.200 | 200 | 1.000 / 200 | 0 / 0 |
| sa: **NULL** → 1.200 | **0** | 1.200 | **0** | 0 / 0 | 0 / 0 |
| sa: 0 → 1.200, nema više tarife | **1.200** | 1.200 | **0** | 1.200 / 0 | 0 / 0 |
| sa = 1.250 | 1.041,66 | 1.250 | 208,34 | 1.041,66 / 208,34 | 0 / 0 |
| sa = 1.200,50 | 1.000,83 | **1.201** | 200,17 | 1.000,83 / 200,17 | 0 / 0 |
| bez = 1.000,50 | 1.000,50 | **1.201** | **200,50** | 1.000,50 / 200,50 | 0 / 0 |
| unos 1.500 / 1.750 / 250, pa viša osn. = 1.000 | 1.500 | 1.750 | 250 | 1.000 / 200 | 500 / 50 |
| isto, pa sa = 1.200 | 1.000 | 1.200 | 200 | 1.000 / 200 | **500 / 50** |

U redu sa iznosom bez PDV 1.000,50 PDV na tu osnovicu po 20 % je 200,10, ukupno 1.200,60. Baza daje 200,50, to jest 0,40 više. U poslednjem redu osnovice daju 1.500, a dokument 1.000.

## Dokazi
`ZAGL_VEZA_KON_AVANS_BIU1` 17–25 (šta se prati), 43–70 (tarifa), 71–116 (računanje). Početni parnjak se razlikuje samo po zaglavlju iz kog čita datum; svi primeri daju isto. Početna tabela nema strani ključ za `ID_ZAGLAVLJA_IZV_O_KNJIZENJU`.

## Test na kopiji
Uporediti zbir osnovica i PDV po stopama sa ukupnim iznosom u svakom redu. Uporediti iznos sa PDV sa vrednošću vezanog dokumenta: razlike do 0,50 pokazuju zaokruživanje na ceo dinar. Sabrati veze po avansu i uporediti sa avansom.
