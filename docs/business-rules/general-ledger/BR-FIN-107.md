# BR-FIN-107: Šema automatskog knjiženja (`KNJIZENJE_*`)

- **Proces / tip dokumenta:** dokument vrste koja se knjiži u finansijski nalog
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
**Baza sadrži samo opis šeme. Nijedna rutina baze šemu ne izvršava i nijedna ne unosi stavke naloga.** (`pročitano`; pretraga svih procedura i trigera, i dve koje grade upit iz teksta) Izvršavanje je u klijentu (`pretpostavka`). Zato je ispod značenje polja iz komentara i ključeva, a ne dokazano ponašanje.

Struktura:

```
VRSTA_DOKUMENTA 1 ── n KNJIZENJE_VARIJANTA n ── 1 KNJIZENJE_USLOV (ima PRIORITET)
KNJIZENJE_VARIJANTA 1 ── n KNJIZENJE_DOKUMENTA (stavke šeme, redom po REDOSLED)
```

Stavka šeme, odnosno budući red naloga:

| Pitanje | Polja | Značenje |
|---|---|---|
| Strana | `DUGUJE` | 1 duguje, 0 potražuje (`zaključak` iz naziva) |
| Iznos za ceo dokument | `PO_ARTIKLU` = 0, `PROCEDURA_IZ_BAZE_ID`, `POLJE_IZ_PROCEDURE_ID` | izlazno polje jedne od obračunskih procedura |
| Iznos po stavkama | `PO_ARTIKLU` = 1, `POLJE_IZ_DNEVNIKA_ID` | polje stavke dokumenta; za raspodelu po vrsti, kategoriji ili kontu artikla |
| Izraz | `FUNKCIJA` | tekst; popuna je opisana ispod |
| Konto, sintetički | `KONTO_NAD_ID`, `GOTOVO_KONTO`, `NACIN_FORMIRANJA_ID` | dopuna do analitičkog konta: [BR-FIN-108](BR-FIN-108.md) |
| Konto, opisni | `KONTO_OPISNO_ID` | uloga konta (npr. zaliha, prihod), a stvarni konto daje artikal: [BR-FIN-108](BR-FIN-108.md) (`zaključak`) |
| Znak | `STORNO_KNJIZITI` | da li se iznos na izabranoj strani upisuje regularno ili kao storno |
| Nula | `KNJIZI_AKO_JE_NULA` | podrazumevano 0 |
| Isključena stavka | `STORNO` | takvu stavku treba zanemariti pri obradi |
| Ograničenja | `ARTIKAL_VRSTA_ID`, `USLUGE_NE_KNJIZITI`, `KNJIZITI_PO_SKLADISTU` | samo jedna vrsta artikla; bez usluga; po skladištu |
| Analitike | `KNJIZI_SE_PROFITNI_CENTAR` i srodne | traže se od korisnika pre knjiženja |

Pomoćni šifarnici: `KNJIZENJE_PROC_BAZE` (procedure), `KNJIZENJE_POLJE_PROC` (nazivi polja), `KNJIZENJE_PROC_POLJE` (koje polje ima koja procedura; čita ga pogled `VW_KNJIZENJE_PROC_POLJE`), `KNJIZENJE_POLJE_DNEVNIKA`. U poljima sa `POLJE_VRSTA` = 0 su nazivi za knjiženje, a 1 za specifikacije. `KNJIZENJE_STRANA` je šifarnik strana.

**Popuna izraza** (`P_POPUNI_TABELU_KNJIZNJE_DOKUME`, `izvršeno`): za stavke sa praznim `FUNKCIJA` upisuje naziv polja iz procedure (`PO_ARTIKLU` = 0) ili iz dnevnika (`PO_ARTIKLU` = 1). Postojeći izraz se ne menja. `PO_ARTIKLU` NULL ostaje prazno. Ako polje ne postoji, stavka dobija naziv **prethodne** obrađene stavke.

Šta baza ne proverava (`izvršeno`): dve varijante za istu vrstu i isti uslov; šemu čije su sve stavke na istoj strani. Koja varijanta pobeđuje `nije u bazi`.

Podrazumevana vrednost 0 u `KONTO_NAD_ID`, `KONTO_OPISNO_ID`, `NACIN_FORMIRANJA_ID` i `PROCEDURA_IZ_BAZE_ID` prolazi samo ako u tim tabelama postoji red sa `ID` 0. (`izvršeno` za `KONTO_NAD_ID` i `KONTO_OPISNO_ID`; ostalo `pročitano`)

Trag na stavci naloga: `KNJIZENJE_VARIJANTA_ID`, `TABELA_ZA_SPECIFICNA_KNJIZENJA`, `ID_U_TABELI_ZA_SPECIFICNA_KNJIZ`, `RED_RUCNO_PROKNJIZEN`. Iz njih se na stvarnim podacima može videti koja je šema i koja tabela konta upotrebljena.

### Deo koji baza ne sadrži
1. Izbor varijante: tumačenje uslova i prioriteta.
2. Poziv obračunske procedure i računanje izraza `FUNKCIJA`.
3. Određivanje konta i prosleđivanje na opštije nivoe.
4. Spajanje ili razdvajanje stavki po kontu, tarifi, objektu i vrsti artikla.
5. Provera ravnoteže i razlika od zaokruživanja.
6. Izbor grupe i naloga, upis stavki, postavljanje `PROKNJIZEN` i `NALOG_ID` na dokumentu.
7. Rasknjižavanje i ponovno knjiženje.
8. Prenos iz početnih u konačna knjiženja.

## Zaokruživanje
Nije u bazi. Nije poznato da li se zaokružuje izraz ili zbir i gde ide razlika.

## Parametri
Nijedna rutina baze ih ne čita za šemu. Klijent može imati svoje.

## Primer
Izmišljena šema za izlazni račun: osnovica 1.000, stopa 20 %, PDV 200.

| Redosled | Strana | Polje (izmišljen naziv) | Konto | Iznos |
|---:|---|---|---|---:|
| 1 | duguje | za naplatu | kupac | 1.200 |
| 2 | potražuje | osnovica | prihod | 1.000 |
| 3 | potražuje | PDV | obaveza za PDV | 200 |

Zbir: 1.200 = 1.200. Primer pokazuje kako se šema čita (`zaključak`); nalog sa istim iznosima je upisan ručno u [BR-FIN-102](BR-FIN-102.md).

Popuna izraza (`izvršeno`): stavka 1 pokazuje na polje `POLJE_A`, stavka 2 na nepostojeće polje 99. Obe dobijaju `POLJE_A`.

## Dokazi
Tabele i komentari `KNJIZENJE_*`; `P_POPUNI_TABELU_KNJIZNJE_DOKUME` 9–28; `VW_KNJIZENJE_PROC_POLJE` 6–11. Trigeri `*_BI` dodeljuju `ID`, a `*_AIU0` upisuju izmenu za sinhronizaciju. Gornje granice iz generatora: varijante 1.920, stavke šeme 3.081, uslovi 44, procedure 33, opisna konta 37, načini formiranja 17. To nisu brojevi redova.

## Test na kopiji
Izvesti svih deset tabela (U-03). Za jedan račun snimiti klijent (Firebird Trace) i uporediti stavke naloga sa šemom iz `KNJIZENJE_VARIJANTA_ID`.
