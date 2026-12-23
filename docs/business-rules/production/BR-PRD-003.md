# BR-PRD-003: Pet tabela normativa i tabela po elementu

- **Proces / tip dokumenta:** matični podaci
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Pet tabela imaju iste kolone. Svaki red je jedan materijal za jedan artikal [pročitano, poređeno skriptom]:

   | Tabela | Namena po imenu | Podrazumevani osnov | Veza na artikal | Traženje poreza | Čita je obračun |
   |---|---|---|---|---|---|
   | `ARTIKAL_NORMATIV_PROIZVODNJA` | proizvodnja | Planska Vrednost | nema ključa | po ID tarife | **da** |
   | `ARTIKAL_NORMATIV_PROIZV_KON` | proizvodnja, konačni | Planska Vrednost | nema ključa | po šifri tarife | ne |
   | `ARTIKAL_NORMATIV_PROVERA` | provera | Planska Vrednost | nema ključa | po ID tarife | ne |
   | `ARTIKAL_NORMATIV_TRGOVINA` | trgovina | Nabavna Vrednost | ključ, kaskadno brisanje | po šifri tarife | ne |
   | `ARTIKAL_NORMATIV_TRGOV_KON` | trgovina, konačni | Nabavna Vrednost | ključ, kaskadno brisanje | po šifri tarife | ne |

   „Ne“ znači: osim sopstvenih trigera nijedna rutina baze je ne čita. Pretpostavka: čita je klijent.
2. Obračun na redu je isti u svih pet (BR-PRD-005 do 007). Jedina razlika je porez. U tri tabele ID tarife se traži u koloni `SIFRA`. Ako se ID i šifra razlikuju, cena sa porezom ostaje jednaka ceni bez poreza [izvršeno].
3. Dve važeće tarife istog materijala: `PROIZVODNJA` uzima poslednju unetu, a `PROIZV_KON` prekida upis greškom [izvršeno]. Isto važi za `PROVERA`, odnosno obe trgovinske tabele [pročitano].
4. `ARTIKAL_ELEMENT_NORMATIV` je normativ za deo proizvoda (`ARTIKAL_ELEMENT`). Triger upisuje objekat, grupu i cene materijala. Vrednosti se računaju **samo pri upisu ili zameni materijala**, i to iz cena pre zamene; promena količine ih ne menja [izvršeno].
5. `DNEVNIK_ELEMENT` i `RM_DNEVNIK_ELEMENT` čuvaju materijal po elementu za konkretan dokument. Komentar u bazi kaže da je to put kada kupac bira materijal. Baza im samo dodeljuje ID; ne prave stavku dokumenta niti menjaju zalihu [pročitano].
6. `ARTIKAL_NORMATIV_DETALJI` čuva dimenzije i koeficijente. Komentar kaže da bi količina normativa trebalo da se osveži sama. U bazi se to **ne događa** [izvršeno].
7. Tri proizvodne tabele dozvoljavaju nepostojeći artikal i ostaju posle brisanja materijala [`PROIZVODNJA` izvršeno; ostale pročitano].
8. `VW_GOT_PR_BEZ_NORMATIVA` daje artikle vrste 2 bez reda u `PROIZVODNJA`. Jedan red sa praznim `ARTIKAL_ID` čini pogled potpuno praznim. Proizvod koji ima samo uslugu nije na spisku [izvršeno].

## Zaokruživanje
Količina 8 decimala, cene i vrednosti 4, procenti 2.

## Parametri
Nema.

## Primer
Materijal ima tarifu sa ID 7, šifrom 20 i stopom 20 %. Planska cena je naknadno promenjena na 100 (pri unosu reda druga strana cene ostaje 0, BR-PRD-005).

| Tabela | Planska cena sa porezom |
|---|---:|
| `PROIZVODNJA`, `PROVERA` | 120 |
| `PROIZV_KON`, `TRGOVINA`, `TRGOV_KON` | **100** |

## Dokazi
`ARTIKAL_NORMATIV_PROIZV_BIU0` 54–75; `ARTIKAL_NORM_PROIZV_KON_BIU0` 54–73, isto u trgovinskim. Poređenje `BIU0` i `AIU0` trigera: osim naziva tabele nema drugih razlika. `ARTIKAL_ELEMENT_NORMATIV_AIU0` 54–114. `VW_GOT_PR_BEZ_NORMATIVA` 11–13.

Triger za sinhronizaciju: `PROIZVODNJA`, `PROVERA` i `TRGOVINA` pri upisu i izmeni; `PROIZV_KON` samo pri izmeni; `TRGOV_KON` i element nemaju ga [pročitano].

## Test na kopiji
Prebrojati redove po tabeli i datum poslednje izmene. Prazne tabele izbaciti iz obima. Uporediti `TARIFA.ID` i `TARIFA.SIFRA`.
