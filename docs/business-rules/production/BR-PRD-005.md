# BR-PRD-005: Red normativa: odakle cena materijala i kada se osvežava

- **Proces / tip dokumenta:** upis i izmena normativa
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Kada se upiše ili promeni **materijal**, triger radi redom [izvršeno, osim gde piše drugačije]:
   - ako red nema objekat, preuzima objekat i grupu sa artikla;
   - ako objekat postoji, prepisuje cene iz **početne** zbirne tabele `RM_TRENUTNO_STANJE` za taj objekat i materijal. To važi i za normative konačnih dokumenata.

   | Kolona na redu | Izvor |
   |---|---|
   | `STVARNA_CENA_*` | prosečna nabavna |
   | `NABAVNA_CENA_*` | poslednja nabavna |
   | `PRODAJNA_CENA_*` | prodajna |
   | `PLANSKA_CENA_*` | ručno; druga strana se računa preko poreza **samo pri izmeni cene postojećeg reda** |

   - ako materijala nema u zbirnoj tabeli, cene su 0.
2. Cene su **slika trenutka**. Nova nabavna cena, izmena drugog polja i izmena količine ih ne osvežavaju [izvršeno].
3. Vrednosti (`*_VRED_*`) posle upisa ostaju 0, osim planske. Pune se tek pri sledećoj promeni količine [izvršeno]. Planska vrednost pri upisu postoji samo za stranu cene koja je uneta: druga strana cene ostaje 0, pa je i njena vrednost 0 [izvršeno, svih pet tabela].
4. Zamena materijala daje nove cene, ali vrednosti ostaju od **starog** materijala do promene količine [izvršeno].
5. Promena objekta treba da donese cene iz novog objekta. Triger ih upiše, ali se izmena izgubi: cene ostaju od starog objekta [izvršeno].
6. Kada se u istoj izmeni promene planska cena i količina, druga strana cene ostaje stara [izvršeno].
7. Cena × količina preko oko 9,22 miliona prekida upis reda greškom prekoračenja [izvršeno].
8. Cenu predajnice ovo ne menja, jer se ona računa iz dokumenata (BR-PRD-001). Red normativa je samo prikaz i kalkulacija [zaključak].

## Zaokruživanje
Vrednost = cena × količina (8 decimala), na 4 decimale.

## Parametri
Nema.

## Primer
| Korak | Stvarna cena | Stvarna vrednost |
|---|---:|---:|
| upis 2 × A, prosek 100 | 100 | **0** |
| prosek na zalihi postaje 200, količina 3 | **100** | 300 |
| materijal zamenjen sa B, prosek 50 | 50 | **300** |
| objekat promenjen u drugi | 50 | 300 |

Planska cena, porez 20 %, količina 2:

| Korak | Cena bez poreza | Cena sa porezom | Vrednost bez poreza | Vrednost sa porezom |
|---|---:|---:|---:|---:|
| unos cene bez poreza 100 | 100 | **0** | 200 | **0** |
| izmena na 101 | 101 | 121,2 | 202 | 242,4 |
| izmena na 200 zajedno sa količinom 3 | 200 | **121,2** | 600 | **363,6** |

Unos samo cene sa porezom 130 daje cenu i vrednost bez poreza 0. Granica: cena 9.000.000 uz količinu 1 prolazi, 9.300.000 ne.

## Dokazi
`ARTIKAL_NORMATIV_PROIZV_AIU0` 54–78 (objekat), 79–112 (cene i vrednosti iz stanja pre upisa). `ARTIKAL_NORMATIV_PROIZV_BIU0` 77–81 i 146–158 (planska cena), 102–145 (promena objekta), 159–169 (količina). Isto u ostale četiri tabele.

## Test na kopiji
Uporediti `STVARNA_VRED_BEZ_P` sa cena × količina i `STVARNA_CENA_BEZ_P` sa sadašnjim prosekom. Proveriti da li klijent ima dugme za osvežavanje cena.
