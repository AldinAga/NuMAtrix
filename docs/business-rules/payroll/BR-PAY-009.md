# BR-PAY-009: Obustave: dug, rate i kontrola

- **Proces / tip dokumenta:** obustave od zarade, početni skup
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Baza čuva dug, rate, iznos ili procenat na neto ili bruto, ali **ne računa obustavu, ne umanjuje dug i ne proverava zakonsku ili bilo koju drugu granicu**. Ni zaokruživanje isplate iz oznake ne radi. `pročitano`
2. Preostalo = ukupan dug − ukupno plaćeno − uplaćen kredit. Pogled `ERR_ZARADA_OBUSTAVE` ga poredi sa preostalim ratama × iznos rate, uz dozvoljeno odstupanje 0,5. Praznina u broju rata je opisana u [err-views](../../database/err-views.md), N22.
3. `P_PROVERI_OBUSTAVE` za jedan **početni** obračun poredi obustave u dnevniku zarada i u dnevniku obustava, po radniku. Razlike upisuje u `TMP_OBUSTAVE`. Pre toga briše celu tabelu. `izvršeno`
4. Radnik sa obustavom koji **nema red u dnevniku zarada ne prijavljuje se**. Druga petlja je namenjena baš tome, ali pre poređenja postavi pogrešan zbir na 0. Prijavljuje samo negativan zbir, i to drugi put, sa iznosom obustave 0. `izvršeno`. Zbir iz dnevnika zarada se u toj petlji ne vraća na početak, pa radnik bez reda nasleđuje vrednost prethodnog; posle radnika sa negativnim zbirom moguć je lažan nalaz: radnik 1 −15, radnik 2 +20, radnik 3 bez reda zarade sa obustavom 44 prijavljen je kao 0 / −15. `izvršeno`
5. Isto važi kada su obustave u dnevniku zarada prazne (NULL). `izvršeno`
6. Pošto se `TMP_OBUSTAVE` briše cela i nema oznaku obračuna ni korisnika, dva istovremena korisnika mogu mešati nalaze. `zaključak`
7. Za konačni skup ne postoji takva kontrola. `pročitano`

## Zaokruživanje
Poređenje je tačno na 4 decimale, bez tolerancije.

## Parametri
Nema. Komentar kolone `ZARADA_OBUSTAVA.NEOPOREZIVI_IZNOS` kaže da takva obustava uvećava poresko umanjenje; baza to ne radi.

## Primer
| Radnik | U dnevniku zarada | U dnevniku obustava | Nalaz |
|---|---:|---:|---|
| a | 100 | 100 | – |
| b | 100 | 80 | prijavljen |
| c | 100 | nema | prijavljen, 0 |
| d | 0 | 70 | prijavljen |
| e | nema reda | 60 | **nije prijavljen** |
| f | prazno | 40 | **nije prijavljen** |

## Dokazi
`P_PROVERI_OBUSTAVE` 8–9, 10–32, 33–58 (greška u 40; 40–57 nasleđena vrednost). `VW_ZARADA_OBUSTAVA_OBRACUN` 90–94. Primeri K1–K5, X7.

## Test na kopiji
Uporediti oba dnevnika spajanjem u oba smera, sa praznim kao 0. Rezultat uporediti sa procedurom.
