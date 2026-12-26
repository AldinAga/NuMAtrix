# BR-FIN-108: Izbor konta po artiklu, grupi, kategoriji, vrsti i objektu

- **Proces / tip dokumenta:** automatsko knjiženje robe i usluga
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
**Redosled izbora konta ne postoji u bazi.** Nijedna procedura ni triger ne čita konto iz ovih tabela, osim dodele `ID` i sinhronizacije. Pogledi ih samo prikazuju, bez spajanja nivoa. (`pročitano`)

Šesnaest tabela istog sastava, po tri osobine:

| Nivo | Sintetički konto | Sintetički, za objekat | Osnovni konto | Osnovni, za objekat |
|---|---|---|---|---|
| Artikal | `ARTIKAL_KONTO` | `ARTIKAL_KONTO_OBJ` | `ARTIKAL_KONTO_OSNOVNO` | `ARTIKAL_KONTO_OSNOVNO_OBJ` |
| Grupa | `ARTIKAL_GRUPA_KONTO` | `ARTIKAL_GRUPA_KONTO_OBJ` | `ARTIKAL_GRUPA_KONTO_OSN` | `ARTIKAL_GRUPA_KONTO_OSN_OBJ` |
| Kategorija | `ARTIKAL_KATEG_KONTO` | `ARTIKAL_KATEG_KONTO_OBJ` | `ARTIKAL_KATEG_KONTO_OSN` | `ARTIKAL_KATEG_KONTO_OSN_OBJ` |
| Vrsta | `ARTIKAL_VRSTA_KONTO` | `ARTIKAL_VRSTA_KONTO_OBJ` | `ARTIKAL_VRSTA_KONTO_OSN` | `ARTIKAL_VRSTA_KON_OS_OBJ` |

- Tabele „osnovno“ pokazuju na `KONTO`, ostale na `KONTO_NAD`. (`zaključak` iz naziva i komentara u `TROSAK_VRSTA_KONTO`; stranog ključa nema)
- Svaka ima 37 kolona konta po ulozi: zaliha, prihod, troškovi, ulazni i izlazni PDV, rashod, otpis, upotreba, prodaja, nabavka, odobrenja, popusti, rate, kasa skonto, korekcija i odstupanja, direktni i indirektni troškovi, proizvodnja, vanbilansna konta, šest rezervnih, kalo. (`pročitano`)
- Konto zalihe: kod ulaza zaduženje, kod izlaza razduženje. `KONTO_2_ZALIHA_ID` je kontra konto. (`pročitano`, komentar)
- `KNJIZENJE_USLOV_ID`, podrazumevano 1, dozvoljava drugačiji red po uslovu knjiženja.
- Konto nije zaštićen: nepostojeći konto prolazi. Dva reda za isti artikal i uslov takođe. (`izvršeno` za kategoriju, isti sastav ključeva u ostalima)
- 0 i NULL verovatno oba znače „nije zadato“, jer starije kolone nemaju izričitu podrazumevanu vrednost, a domen daje 0. (`zaključak`)

Predlog redosleda za proveru, **nije nađen u kodu** (`pretpostavka`): objekat pre opšteg; artikal, grupa, kategorija, vrsta; osnovni pre sintetičkog; prazna uloga prelazi na sledeći nivo.

Dopuna sintetičkog konta (`NACIN_FORMIRANJA_ID` u šemi, iz komentara kolone):

| Vrednost | Način |
|---:|---|
| 0 | dopuniti nulama do kraja |
| 1 | po objektu |
| 2 | po tarifi |
| 3 | po objektu i tarifi |
| 4 | po vrsti artikla |

Generator šifarnika je 17, pa verovatno postoji više načina nego što ih komentar navodi.

Drugi izvori konta (`pročitano`, kolone; upotreba `nije u bazi`):

| Izvor | Kolone |
|---|---|
| Objekat | `KONTO_OBJEKTA_ID`, `KONTO2_ID`, konta dnevnog pazara po načinu plaćanja `KONTO_ID_DP_*`, prelazni račun, nefiskalni promet |
| Objekat, način vrednovanja | `U_FINK_SA_PDV`: objekat se zadužuje sa PDV ili bez njega |
| Partner | `KONTO_KUP`, `KONTO_DOB` (obavezna veza na `KONTO`, podrazumevano 1) |
| Kategorija partnera | `KONTO_KUP_NAD_ID`, `KONTO_DOB_NAD_ID` |
| Tarifa, tarifni broj, carinska stopa | `KONTO_ID` |
| Banka, kasa, blagajna, korisnik | više kolona `KONTO_*` |
| Skladište | konto skladišta, prihoda i troškova |
| Vrsta troška | `TROSAK_VRSTA_KONTO`: osnovni konto odmah; ili sintetički, pa korisnik bira među njegovim kontima; ili ništa (komentar tabele) |
| Specijalna konta | `KONTO_SPECIJALNO`, po broju; u bazi se koriste samo 19–23 i 234, u kontrolama ([err-views](../../database/err-views.md)) |

## Zaokruživanje
Nema.

## Parametri
Nisu nađeni.

## Primer
Kategorija 1 ima jedan red sa kontom prihoda 99999, koji ne postoji, i drugi sa kontom 1, za isti uslov. Oba reda su prihvaćena. (`izvršeno`) Koji bi važio, baza ne kaže.

## Dokazi
Definicije 16 tabela i 12 pogleda `VW_ARTIKAL_*KON*`; redosled kolona pogleda je upoređen skriptom, bez razlika. Za nivo artikla pogleda nema. Generatori u izvozu: `ARTIKAL_KONTO_OSNOVNO` 135, `ARTIKAL_VRSTA_KONTO` 11, `ARTIKAL_KONTO` 1, a za trinaest ostalih 0. To ukazuje na dva korišćena nivoa: osnovni konto po artiklu i sintetički po vrsti (`zaključak`, proveriti brojem redova).

## Test na kopiji
Prebrojati redove svih 16 tabela i popunjene kolone. Naći konta koja ne postoje i duple redove. Na stavkama naloga prebrojati `TABELA_ZA_SPECIFICNA_KNJIZENJA`: vrednosti pokazuju koje je tabele klijent stvarno koristio.
