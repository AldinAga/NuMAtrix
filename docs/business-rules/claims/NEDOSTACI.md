# Šta nedostaje za evidenciju reklamacija

Ovo je poređenje baze sa podacima koje evidencija reklamacija verovatno treba da ima. „Nema“ znači: **nema u izvozu strukture baze**. Ne znači da ih nema u klijentu, na papiru ili u drugom programu.

Spisak podataka i rokova preuzet je iz napomene o Zakonu o zaštiti potrošača u `docs/branding/DOCUMENT-CATALOG.md` (grana `claude/project-thread-7fqv37`, još nije u `main`; posle spajanja upisati link; red „Reklamacija“, čl. 63). Ta napomena upućuje na Paragraf, a to nije zvanično glasilo. Ovde nije proveravana i **nije pravno mišljenje**.

| Podatak iz napomene | Najbliže mesto u ACIS-u | Ocena |
|---|---|---|
| Podnosilac | kupac i kontakt u zaglavlju dokumenta | delimično: kupac u maloprodaji često nije upisan (pretpostavka) |
| Datum prijema reklamacije | datum servisnog dokumenta | delimično: dan unosa je podrazumevan |
| Roba | stavka dokumenta | delimično: nema veze sa stavkom računa ([BR-DOC-200](BR-DOC-200.md)) |
| Opis nedostatka | `OPIS`, `OPIS_1` do `OPIS_4`, `DEFEKT_KOD` | postoji na prijemu |
| Zahtev potrošača (popravka, zamena, umanjenje, raskid) | – | **nema** |
| Odluka i obrazloženje | tri oznake na izdatnici: ispravan, data zamena, neispravan | **nema** odluke; oznake opisuju samo kraj servisa |
| Izjašnjenje potrošača | `PRIMEDBA_NARUCILAC` na nalogu | **nema** saglasnosti ni datuma |
| Rok | `DATUM_PLANIRANOG_ZAVRSETKA` na nalogu | **nema** zakonskog roka, računanja ni upozorenja ([BR-DOC-205](BR-DOC-205.md)) |
| Mirovanje roka | – | **nema** |
| Rešenje i datum rešenja | `DATUM_ZAVRSETKA`, `DATUM_IZDAVANJA` | nepouzdano: podrazumevano je dan unosa |
| Potvrda o prijemu i njen datum | – | **nema** broja ni datuma potvrde |

## Šta još nedostaje

| Potrebno za rad | Stanje u bazi | Kartica |
|---|---|---|
| Jedan broj reklamacije koji povezuje račun, prijem, povraćaj, zamenu i isplatu | nema | BR-DOC-203 |
| Veza sa stavkom računa i provera ukupno vraćene količine | nema | BR-DOC-200, 201 |
| Prvobitna cena, rabat, PDV i nabavna cena na povraćaju | nema; uzimaju se današnje | BR-DOC-202 |
| Oznaka da vraćena roba nije za prodaju | nema | BR-DOC-203 |
| Polja za nameštaj: deo garniture, vrsta oštećenja, mesto, termin dolaska | nema | BR-DOC-204 |
| Slike uz reklamaciju | `ZAGLAVLJE_SLIKA` postoji; brojači su 0 | BR-DOC-204 |
| Garantni rok sa jedinicom i računanje isteka od datuma prodaje | samo broj bez jedinice | BR-DOC-205 |
| Razdvajanje garancije, zakonske odgovornosti i dobre volje | dve oznake na početnom prijemu i servisnom nalogu, bez pravila | BR-DOC-205 |
| Troškovi reklamacije i zahtev prema dobavljaču | dodatni trošak kao iznos; nema veze sa povraćajem dobavljaču | BR-DOC-204 |

## Spisak rokova

| Rok | Izvor koji imamo | Status |
|---|---|---|
| 8 dana | napomena iz čl. 63; značenje nije navedeno u izvoru koji smo dobili | **nije potvrđen zvaničnim izvorom** |
| 30 dana, nameštaj i tehnička roba | ista napomena | **nije potvrđen zvaničnim izvorom** |
| 15 dana, ostala roba | ista napomena | **nije potvrđen zvaničnim izvorom** |
| Mirovanje dok se potrošač izjašnjava | ista napomena | **nije potvrđeno zvaničnim izvorom** |

Dok pravnik ne potvrdi rokove prema Službenom glasniku, ne treba ih ugrađivati u program (P-RK-01). Eskalirano: `erp-business-director`.
