# Provjera naslijeđene analize

Predmet: folder `ACIS/` iz projekta (23.12.2026.). Metoda: vlastiti parser DDL-a (`tools/metadata`), poređenje red po red, i druga, nezavisna provjera stvarnim Firebirdom. Zaključci ranijeg elaborata nisu korišteni.

## Zaključak

Inventar i katalozi strukture su **tačni**. Katalog zavisnosti je **nepouzdan** i zamijenjen je. Elaborat opisuje drugačiji paket fajlova od onog koji je dostavljen. Najvažnije ograničenje je sadržajno: baza ne pokazuje cijelu poslovnu logiku.

## Šta je potvrđeno

| Stavka | Elaborat | Nezavisno | |
|---|---:|---:|---|
| Tabele | 934 | 934 | ✓ |
| Kolone | 18.851 | 18.851 | ✓ |
| Procedure | 199 | 199 | ✓ |
| Trigeri | 1.271 | 1.271 | ✓ |
| Pogledi | 499 | 499 | ✓ |
| Generatori | 959 | 959 | ✓ |
| Domeni | 47 | 47 | ✓ |
| Strani ključevi | 518 | 518 | ✓ |
| Eksplicitni indeksi | 8 | 8 | ✓ |
| Zavisnosti | 12.962 | 4.684 jedinstvena para | ✗ |

Tijela svih procedura, pogleda i trigera u CSV-u jednaka su izvornom DDL-u, uz zanemarene razmake, veličinu slova i znakove izvan ASCII. Ovo potvrđuje poklapanje sa eksportom, ne i sa živom bazom; za to je potrebna RDB$ provjera na kopiji.

### Provjera Firebird kompajlerom

DDL je učitan u **praznu, privremenu** bazu na Firebirdu 3.0.11 (`tools/verification/engine_check.py`). Broj tabela, kolona, pogleda, procedura, trigera, generatora i stranih ključeva jednak je katalogu. Firebird je sam izračunao zavisnosti i potvrdio **svih 4.684 veza** iz novog kataloga; nijedna nije nedostajala i nijedna nije bila suvišna. Izuzetak po dogovoru: veza trigera sa vlastitom tabelom i sistemske tabele ne vode se u katalogu.

## Greške i kontradikcije

| # | Nalaz | Posljedica |
|---|---|---|
| K-01 | Elaborat navodi 12.962 zavisnosti, `ELABORAT.md` 5.924, a dostavljeni CSV za MAIN ima 5.924 reda, od toga 5.770 jedinstvenih. Skup od 12.962 nije dostavljen. | Broj 12.962 ne koristiti. |
| K-02 | CSV zavisnosti sadrži 94 veze koje postoje samo u komentarima (ugašen kod). | Ugašena logika izgleda kao aktivna. |
| K-03 | Istom CSV-u nedostaje 227 stvarnih veza, uglavnom iz spajanja oblika `FROM a, b`. Primjer: `P_AZURIRAJ_TRENUTNO_STANJE` čita `RM_ZAGLAVLJE` i `ZAGLAVLJE`, a katalog to ne navodi. | Centralne tabele izgledaju manje povezane nego što jesu. |
| K-04 | Elaborat opisuje CSV sa separatorom tačka-zarez, kolonama za linije i 5.585 definicija. Dostavljeni su fajlovi sa zarezom, bez linija i sa 3.978 definicija. | Elaborat i katalog su iz dvije različite obrade. |
| K-05 | Zapisani SHA-256 i veličina MAIN fajla (9.348.178 bajtova) ne odgovaraju dostavljenom fajlu (9.348.138). Zaglavlje dostavljenog fajla je naknadno redigovano, što objašnjava bar dio razlike. | Važeći su hash i veličina iz `data/catalog/summary.json`. |
| K-06 | `SefTabeleIzOsnovneBaze.sql` ne sadrži SEF tabele. To je ponovljen eksport SUF baze; razlikuje se samo zaglavlje. | SEF tabele su opisane u MAIN eksportu, ali izvor koji je naziv fajla obećavao nedostaje (U-06). |
| K-07 | Taj fajl nije redigovan, iako elaborat tvrdi suprotno. | Sigurnosni nalaz S-01. |
| K-08 | Masterplan v1.1 predlaže web klijent. | Suprotno zahtjevu vlasnika; ispravljeno u v2.0. |
| K-09 | 628 znakova koji se ne mogu dekodirati nisu problem kodne strane trigera. Nalaze se u komentarima čiji je tekst više puta pogrešno konvertovan. | Izvršni kod nije pogođen; ti komentari su djelimično nečitljivi. |
| K-10 | 55 od 199 procedura ima lokalne promjenljive duže od 31 znaka (24 različita naziva). Firebird 3.0.11 ih odbija, pa se baza iz ovog eksporta **ne može obnoviti bez izmjena**. | SQL eksport nije zamjena za backup. Razlog nije poznat: moguće je da procedure potiču iz drugačije verzije Firebirda. Provjeriti tačnu verziju servera (U-10). |

## Šta je ranija analiza propustila

1. **Dio logike je u klijentu.** Trigeri nad `RM_DNEVNIK` ne ažuriraju zalihe; komentar navodi da je to 2013. prebačeno u kod. Komentari u šemi knjiženja upućuju na programski modul `untFormula`. Nijedna procedura za upis u KIR, KPR, KEPU i trgovačku knjigu robe nema pozivaoca u bazi, pa ih vjerovatno poziva klijent ili se ne koriste.
2. **Dva paralelna knjiženja.** 102 tabele imaju `RM_` parnjaka. Komentari ih zovu početna i konačna knjiženja, a postoje parametri i grupe naloga kojima se dokumenti izostavljaju iz konačnih. Značenje u praksi mora objasniti računovođa (U-04).
3. **Skoro nema indeksa po poslovnim uslovima.** Osim primarnih, stranih i jedinstvenih ključeva, postoji 8 indeksa u cijeloj bazi. `ZAGLAVLJE` ima samo primarni ključ: nema indeksa po datumu, objektu, partneru ni vrsti dokumenta. `RM_TRENUTNO_STANJE` nema indeks po artiklu i objektu.
4. **Brojevi dokumenata nisu zaštićeni.** Broj se računa kao `MAX+1`, bez jedinstvenog ograničenja u bazi.
5. **Baza ne odbija neispravne podatke.** Jedno CHECK ograničenje i nijedan `EXCEPTION` u izvršnom kodu. Umjesto toga postoje 93 pogleda `ERR_*` koji naknadno traže greške. To je gotov popis poznatih problema i vrijedan izvor za BATCH-0002.
6. **Konfiguracija mijenja ponašanje.** Rutine čitaju 94 različita parametra po broju, bez naziva. Bez sadržaja tabele `PARAMETAR` kod se ne može pouzdano protumačiti.

## Šta DDL ne može dokazati

Koje su tabele i trigeri stvarno u upotrebi, broj redova, statistiku indeksa, prava pristupa, postavke servera, dinamički SQL i sve što radi klijent. Vrijednosti generatora su gornja granica dodijeljenih ID-jeva, ne broj redova.
