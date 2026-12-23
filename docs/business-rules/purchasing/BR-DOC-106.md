# BR-DOC-106: Ulazni red plana, ponude i narudžbine

- **Proces / tip dokumenta:** `DNEVNIK_PLAN_BIU0_NABAVKA` (tip 13), `DNEVNIK_PONUDA_BIU0_ULAZ` (29), `DNEVNIK_PRIV_BIU0_ULAZ` (7, 35, 47; početni i 78), `RM_DNEVNIK_PRIV_BI0_ULAZ_DVA`
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
Ovi redovi ne ulaze u zalihu i prosek. Računaju se istim pomoćnim rutinama kao kalkulacija (BR-PRC-061 do 065), uz ova odstupanja.

1. Zavisni trošak i carina na redu od 10 × 100 (izvršeno):

| Tabela | Unos troška 100: nabavna | Zatim količina 11 |
|---|---:|---|
| `DNEVNIK_PLAN`, `RM_DNEVNIK_PLAN`, `DNEVNIK_PONUDA` | **100** | 1.210, trošak 110 |
| `RM_DNEVNIK_PONUDA` | 1.000, bez efekta | 1.100, trošak 0 |
| `DNEVNIK_PRIV` | 1.000, bez efekta | 1.100, trošak 0 |
| `RM_DNEVNIK_PRIV` | **100** | **0** |
| `DNEVNIK`, `RM_DNEVNIK` (za poređenje) | 1.100 | 1.210, trošak 110 |

   Plan i ponuda su obrađeni u [rm-twins, R-14](../../database/rm-twins.md).

   Unos troška kao **procenta** (`PROC_ZAVISNIH_TROSKOVA`): na konačnoj narudžbini nema efekta odmah, ali ga sledeća izmena količine primeni. Početna ponuda se ponaša isto. (izvršeno) Na planu (oba skupa) i konačnoj ponudi procenat, kao i iznos, odmah svodi nabavnu vrednost na sam trošak (14 × 35 i 12 %: 58,80); sledeća izmena količine je ispravlja (16 komada: 627,20). (izvršeno) Na početnoj narudžbini procenat briše fakturnu cenu kao i iznos, tačka 2. (izvršeno)
2. **Početna narudžbina: unos zavisnog troška briše fakturnu cenu i vrednost reda.** Grana troška radi sa vrednostima koje nije učitala, a završni deo trigera ih upiše kao 0. Ponovni unos cene vraća fakturnu vrednost, ali se nabavna računa sa troškom iz procenta, a kolona troška ostaje stara: 14 × 35, trošak 60, zatim cena 40 daje 560 + 60, a nabavnu 628,544. Unos carinskog troška tu nema efekta. (izvršeno)
3. Unos broja pakovanja (izvršeno; ispravno ponašanje kalkulacije je u [BR-DOC-008](../line-calculation/BR-DOC-008.md)):

| Tabela | Paketi | Palete | Komercijalno pakovanje |
|---|---|---|---|
| konačni plan, ponuda, narudžbina | bez efekta | bez efekta | bez efekta |
| početna ponuda | bez efekta | bez efekta | bez efekta |
| početni plan | količina iz **starog broja paleta** | bez efekta | ispravno |
| početna narudžbina | količina iz **starog broja paleta** | bez efekta | ispravno |

   U kodu je provera za palete napisana kao druga provera za pakete, pa prepisuje rezultat prve. Važi kada artikal ima broj komada na paleti.
4. Cena u valuti: konačni plan, ponuda i narudžbina uvek množe kursom zaglavlja i ne čitaju parametar 79. Početni plan i narudžbina ga čitaju. Početna ponuda ne reaguje na cenu u valuti. (izvršeno)
5. `RM_DNEVNIK_PRIV_BI0_ULAZ_DVA` je drugi prolaz: marža, prodajna i nabavna cena. Konačni skup ga nema, pa ručno upisana nabavna cena na konačnoj narudžbini ne menja vrednost. (pročitano)
6. Zatvoren red (`ZATVOREN` = 1) se preskače samo u početnoj ponudi i narudžbini. Početna ponuda uz to u `CENA_FORMIRANA` upisuje oznake `001` i `002`. (pročitano)
7. Finansijski ulaz (`DNEVNIK_FIN_BIU0_RACUN_ULAZ`; tipovi 1, 3, 5, 23, 36, 62, 70) nema granu za unos zavisnog troška ni carine, u oba skupa. (pročitano) Konačni čita tuđe zaglavlje: [R-01](../../database/rm-twins.md).

## Zaokruživanje
Kao u BR-PRC-061 do 065.

## Parametri
79 (samo početni skup u ovim tabelama).

## Primer
Početna narudžbina, 10 × 100:

| Korak | Fakturna cena | Fakturna vrednost | Trošak | Nabavna | Marža |
|---|---:|---:|---:|---:|---:|
| cena 100 | 100 | 1.000 | 0 | 1.000 | 0 |
| trošak 100 | **0** | **0** | 100 | **100** | −100 |
| količina 11 | 0 | 0 | 100 | **0** | 0 |

Procenat na konačnoj narudžbini: 8 × 25 i 15 %, trošak ostaje 0. Zatim količina 9: trošak 33,75, nabavna 258,75.

Procenat na planu i ponudi, 14 × 35 (490) i 12 %:

| Tabela | Posle procenta: trošak / nabavna | Zatim količina 16 |
|---|---:|---:|
| `DNEVNIK_PLAN`, `RM_DNEVNIK_PLAN`, `DNEVNIK_PONUDA` | 58,80 / **58,80** | 67,20 / 627,20 |
| `RM_DNEVNIK_PONUDA` | 0 / 490 | 67,20 / 627,20 |

Paketi: u paketu 10, na paleti 200, količina 7. Unos 3 paketa: kalkulacija 30, početni plan **0**, početna narudžbina **7** (0,035 stare palete × 200).

Valuta: cena 50, kurs 0,0085, parametar 79 = 0. Kalkulacija 5.882,3529; konačni plan, ponuda i narudžbina **0,4250**.

## Dokazi
Trošak: `RM_DNEVNIK_PRIV_BIU0_ULAZ` 795–860, 987–988; `DNEVNIK_PLAN_BIU0_NABAVKA` 559–600; procenat, početna ponuda 232. Paketi: početni plan 185 i 197, početna narudžbina 191 i 205; konačni plan 158 naspram 171–195. Valuta: konačni plan 160–169, početni 173; narudžbina 163–172 i 181. Primeri E10, E11, E13, E15.

## Test na kopiji
Proveriti da li se u narudžbinama uopšte unosi trošak ili pakovanje. Naći početne redove narudžbine sa troškom i fakturnom vrednošću 0.
