# Numeracija dokumenata

Zadatak TASK-0002-005, rizik [R-06](../../RISK-REGISTER.md). Broj dodeljuje procedura `P_DODELI_BROJ_DOKUMENTA` (u nastavku P). Tok koda je `VERIFIED` iz strukture baze; ponašanje u firmi je `HYPOTHESIS`, jer podešavanja nemamo ([U-02](../../UNKNOWN-DATA.md)).

## Rezultat

1. **Dva istovremena korisnika mogu da dobiju isti broj.** Procedura uzima najveći broj i dodaje 1. Nema zaključavanja, brojača ni jedinstvenog ključa nad brojem. Proba na praznoj bazi: dve otvorene transakcije dobile su broj 1 i oba reda su sačuvana.
2. **Broj obrisanog poslednjeg dokumenta koristi se ponovo.** Posle brisanja dokumenta 3 sledeći opet dobija 3.
3. **Dnevna numeracija ne može da radi.** Račun prelazi najveći ceo broj od 32 bita i puca za svaki datum od 2022. godine.
4. **Broj koji počinje godinom raste za dve cifre pri svakom upisu.** Peti dokument puca zbog prekoračenja.
5. **Likvidatura uzima najveći broj iz pogrešne tabele** (sumnja D-1).
6. U bazi ne postoji pravilo koje numeraciju vraća na 1 početkom godine.

## Kada i kako nastaje broj

Triger posle upisa ili izmene dodeljuje broj kada je `OBJEKAT_ID` > 0, a `BROJ_DOKUMENTA` prazan (NULL). Broj zato nastaje i naknadno, kada dokument kasnije dobije objekat.

| Triger | Tabela koja dobija broj | Tabela iz koje se traži najveći |
|---|---|---|
| `ZAGLAVLJE_AIU0`, linija 78 | `ZAGLAVLJE` | `ZAGLAVLJE` |
| `RM_ZAGLAVLJE_AIU0`, linija 64 | `RM_ZAGLAVLJE` | `RM_ZAGLAVLJE` |
| `ZAGLAVLJE_LIKVIDATURA_AIU0`, linija 38 | `ZAGLAVLJE_LIKVIDATURA` | `RM_ZAGLAVLJE` |
| `RM_ZAGLAVLJE_LIKVIDATURA_AIU0`, linija 38 | `RM_ZAGLAVLJE_LIKVIDATURA` | `RM_ZAGLAVLJE` |

Početni i konačni skup broje se odvojeno. Isti posao zato može imati različit broj u ta dva skupa, osim ako klijent broj prenese.

## Opseg i oblik

Osnovno pravilo: najveći `BROJ_DOKUMENTA` + 1, a 1 ako dokumenata nema ili je najveći 0.

| Podešavanje | Vrednost | Opseg u kome se traži najveći broj |
|---|---|---|
| `NOMENKLATURA_NA_NIVOU_FIRME` | 0 | vrsta dokumenta i objekat |
| | 1 | vrsta dokumenta, cela firma |
| `NOMENKLATURA_ZA_KES_PLACANJE` | 0 | svi načini plaćanja zajedno |
| | različito od 0 | gotovina (način plaćanja 2) i ostalo posebno, pa ista vrsta ima po dva dokumenta sa istim brojem |
| `NOMENKLATURA_NA_NIVOU_DANA` | 1 | početni broj je godina, mesec, dan i 0001; uvek puca, vidi gore |
| `POCETAK_BROJ_DOK_JE_GODINA` | 1 | ispred broja se dopisuju dve cifre iz `OSNOVNI_PODACI.GODINA_RADA` |

Oznaka dokumenta je `OZNAKA_DOK_ZA_GOTOVINSKA_DOK` za način plaćanja 2, inače `OZNAKA_DOK_ZA_NEGOTOVINSKA_DOK`, a prazan tekst ako nije zadata. Prefiks i sufiks se upisuju u posebne kolone i ne ulaze u broj.

### Početni broj po objektu (parametar 285)

Važi samo kada je izračunati broj 1, parametar 285 je uključen, a vrsta dokumenta nema `BR_DOK_NE_FORMIRATI_PO_OBJEKTU` = 1.

- Korak K je brojčana vrednost parametra, ili `OBJEKAT.POCETNI_BROJ_DOKUMENTA` ako je veći od 1.
- `BROJ_OBJEKTA` > 0: broj = `BROJ_OBJEKTA` × K + 1. Objekat 3 i K = 1.000 daju 3001, pa 3002.
- Gotovina: osnova je deset puta veća, a zatim se dodaje 2 × K. Za isti primer prvi broj je 3 × 10.000 + 1 + 2.000 = 32001. Množenje sa deset postoji samo za K od 1.000, 10.000, 100.000 i 1.000.000. Za drugo K > 0 gotovina dobija 1 + 2 × K, bez broja objekta: K = 500 daje 1001.
- Za gotovinu se proverava da li broj već postoji, osim uz `DOZVOLITI_ISTI_BROJ_DOKUMENTA` = 1. Provera gleda samo `RM_ZAGLAVLJE`, i kada se broj dodeljuje konačnom dokumentu.

## Početak godine

Najveći broj se ne ograničava datumom ni godinom. Numeracija može da krene od 1 samo ako nova godina ima novu bazu, ako se stari dokumenti uklone ili ako broj zadaje klijent. Ime baze sa oznakom godine upućuje na prvo ([U-07](../../UNKNOWN-DATA.md)), ali to nije potvrđeno.

## Proba

```bash
python tools/verification/numbering_check.py --main MAIN.sql
```

Skripta učitava proceduru iz izvoza u novu praznu bazu Firebird 3.0.11, sa izmišljenim redovima. Pokrenuto 23. decembra 2026:

| Slučaj | Dobijeni brojevi |
|---|---|
| tri obična dokumenta | 1, 2, 3 |
| brisanje poslednjeg, pa novi | 3 |
| gotovina i ostalo posebno | 1, 2 i 1, 2 |
| godina na početku | 261, 26262, 2626263, 262626264, zatim greška prekoračenja |
| dnevna numeracija | greška prekoračenja na prvom dokumentu |
| parametar 285, objekat 3, K = 1.000 | 3001, 3002; gotovina 32001 |
| dve otvorene transakcije | 1 i 1, oba reda sačuvana |

Prekoračenje dnevne numeracije: 26 × 100.000.000 = 2.600.000.000, a granica je 2.147.483.647.

## Provera duplikata na kopiji

[`tools/verification/duplicate_numbers.sql`](../../tools/verification/duplicate_numbers.sql) samo čita. Na izmišljenim podacima našla je tačno tri namerno napravljena duplikata. Pogledi `ERR_*DUPLI_DOK*` nisu dovoljni: grupišu i po oznaci, a `ID` u njima je zbir ID-jeva ([err-views.md](err-views.md), N10).

Pre tumačenja rezultata treba znati podešavanja vrste: upit obuhvata i obe tabele likvidature, a NULL u podešavanjima tumači kao i procedura. Uz odvojenu gotovinu isti broj nije greška, ako se dokumenti razlikuju po oznaci.

## Sumnje na greške u starom sistemu

| Br. | Uslov | Šta se dešava | Dokaz |
|---|---|---|---|
| D-1 | upis likvidature | Najveći broj se traži u `RM_ZAGLAVLJE`, ne u tabeli koja dobija broj. Dok u `RM_ZAGLAVLJE` nema novog dokumenta iste vrste, svaka likvidatura dobija isti broj: 1, 1, 1, a posle početnog dokumenta 7 dva puta 8 | izvršeno |
| D-2 | `RM_ZAGLAVLJE_LIKVIDATURA_AIU0` | Poziv ima jedan argument manje, pa oznaka dnevne numeracije stiže na mesto načina plaćanja. Gotovina se broji kao ostalo, a dnevna numeracija se ne primenjuje | izvršeno |
| D-3 | postoji red u `NOMENKLATURA_DOKUMENTA` za vrstu | `ZAGLAVLJE_AIU0` i oba trigera likvidature zatim čitaju `NOMENKLATURA_DOK_PREFIKS` po `ID` = vrsta dokumenta, umesto po koloni vrste. Dobijaju tuđ prefiks ili nijedan, i pogrešan opseg numeracije (objekat ili cela firma): proba je dala 801 iz niza drugog objekta. `RM_ZAGLAVLJE_AIU0` koristi ispravnu proceduru | izvršeno |
| D-4 | nema takvog reda, a prefiks je uključen na vrsti | Oznaka da je prefiks uključen se pročita, ali prefiks ostaje prazan (isti trigeri kao D-3) | čitanje |
| D-5 | odvojena gotovina, a `NACIN_PLACANJA_ID` je NULL | Takav dokument ne ulazi ni u jedan niz, pa sledeći može da dobije njegov broj | izvršeno |
| D-6 | parametar 285, brojčana vrednost 0, objekat bez broja | Prvi dokument dobija 10000, a sa brojem objekta 1 | izvršeno |
| D-7 | oznaka dokumenta duža od tri znaka | `OZNAKA_DOK` u tabelama likvidature ima 3 znaka, a oznaka može imati 13. Upis pada sa greškom skraćivanja | izvršeno |

## Za novi sistem (`PROPOSED`)

Broj dodeljuje baza iz zaključanog reda po vrsti, objektu i godini, u istoj transakciji sa dokumentom, uz jedinstveni ključ nad tim kolonama. Obrisan broj se ne koristi ponovo. Da li su rupe u nizu dozvoljene i koji opseg je obavezan odlučuju računovođa i vlasnik.

## Ograničenja

- Proba je radila nad procedurom, bez trigera i klijenta. Klijent može da zadaje broj ili da čuva dokumente jedan po jedan.
- D-1 do D-3 i D-5 do D-7 izvršeni su na praznoj bazi sa izmišljenim redovima, a D-4 je samo pročitan. Ništa nije izvršeno na kopiji. Test za D-1: dve likvidature iste vrste i objekta bez novog dokumenta između njih.
- Broj finansijskog naloga i broj cenovnika dodeljuju druge procedure i nisu obrađeni ovde.
