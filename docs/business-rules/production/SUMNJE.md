# Sumnja na greške: proizvodnja

Status svih: HYPOTHESIS. Ništa nije ispravljeno. „Izvršeno“: ponašanje je dobijeno na izolovanoj praznoj bazi sa izmišljenim podacima. Namera autora nije poznata. Da li pogađa firmu zavisi od parametara i podataka.

Već zapisano na drugom mestu i ovde se ne ponavlja: fakturna cena bez poreza sabira cenu sa porezom ([zalihe, 8](../stock-valuation/README.md)) i početni dokument ne nalazi plansku cenu za interni objekat ([D-18](../price-selection/SUMNJE.md)).

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-PRD-01 | Predajnica upisuje cenu iz normativa i kada je ona 0, preko planske cene | `RM_DNEVNIK_BIU0_CENA_TARIFA` 612–638 i tri parnjaka | izvršeno | Proizvod na zalihi vredi 0; prodaja ima preveliku zaradu | [009](BR-PRD-009.md) |
| S-PRD-02 | 253 = 1: grana za konačne normative je prazna, pa je konačna cena uvek 0 | `P_IZRAC_CENU_GOTOVOG_PROIZVODA` 120–123 | izvršeno, i uz popunjenu `PROIZV_KON` | Sve konačne predajnice po ceni 0 ako su 253 i 264 = 1 | [001](BR-PRD-001.md) |
| S-PRD-03 | Dokument sa stavkama u `*_DNEVNIK_FIN`: cena iz normativa se odmah prepiše poslednjom ulaznom cenom; isto i planska cena (pročitano) | `RM_DNEVNIK_FIN_AIU0_CENA_TARIFA` 149–190, `DNEVNIK_FIN_AIU0_CENA_TARIFA` 143–184 | izvršeno za obe; bez tog trigera početna daje 350 | Parametar 264 nema učinka | [009](BR-PRD-009.md) |
| S-PRD-04 | Ista kombinacija objekat, materijal, količina broji se jednom | `P_IZRAC_CENU_GOTOVOG_PROIZVODA` 45 | izvršeno: 350 umesto 550 | Preniska cena kada isti materijal ide u dva dela proizvoda | [002](BR-PRD-002.md) |
| S-PRD-05 | Istekao red normativa ulazi u cenu | isto, 45–48 | izvršeno | Zamenjen materijal se računa uz novi | [002](BR-PRD-002.md) |
| S-PRD-06 | Količina normativa ima 8 decimala, a obračun 4 | isto, 18 | izvršeno: 0 umesto 40; 100 umesto 50 | Greška kod malih količina skupog materijala | [002](BR-PRD-002.md) |
| S-PRD-07 | Poluproizvod ili materijal bez ulaza daje 0 bez poruke | isto, 59–80 | izvršeno | Cena je nepotpuna, a izgleda ispravno | [001](BR-PRD-001.md), [004](BR-PRD-004.md) |
| S-PRD-08 | Red sa radom ili ostalim troškom ne preračunava vrednost posle promene količine ili planske cene. Uzrok: rad se poredi sa ostalim troškom | `ARTIKAL_NORMATIV_PROIZV_BIU0` 98 i 100; isto u još četiri trigera | izvršeno u `PROIZVODNJA`; ostale pročitano | Kalkulacija ostaje na starim iznosima | [007](BR-PRD-007.md) |
| S-PRD-09 | Unet iznos rada, ostalog troška ili energije nestaje: odmah, pri unosu reda ili pri sledećoj izmeni. Red sa troškom bez rada dobija procenat rada −100 | isto, 76–101 i 172–188 | izvršeno; kasniji nestanak izvršen za energiju | Trošak ne može pouzdano da se unese kao iznos; ukupno se smanji bez poruke | [007](BR-PRD-007.md) |
| S-PRD-10 | Procenat energije, rada i troška uključuje osnovicu, pa se osnovica sabira više puta | isto, 182, 198, 214, 222–231 | izvršeno: 210 umesto 110 | Ukupno na redu previsoko i dva puta | [006](BR-PRD-006.md) |
| S-PRD-11 | Planska osnovica bez marže izostavlja rad | isto, 230 | izvršeno | Skok ukupnog sa 100 na 221 zbog marže od 1 % | [006](BR-PRD-006.md) |
| S-PRD-12 | Nabavna osnovica: energija po procentu uvek 0 | isto, 367–372 | izvršeno | Energija izostaje; to je podrazumevani osnov za trgovinu | [006](BR-PRD-006.md) |
| S-PRD-13 | Unos iznosa uz osnovicu 0 prekida upis; isto i promena osnova na osnovicu 0 kada red ima rad | isto, 174–176 i srodne | izvršeno za iznos energije i za promenu osnova | Greška pred korisnikom | [006](BR-PRD-006.md) |
| S-PRD-14 | Zamena materijala ostavlja vrednosti starog; promena objekta ne menja cene | `ARTIKAL_NORMATIV_PROIZV_AIU0` 104–111, `_BIU0` 102–145 | izvršeno | Prikazana kalkulacija ne odgovara materijalu | [005](BR-PRD-005.md) |
| S-PRD-15 | Tri tabele traže ID tarife u koloni šifre; dve važeće tarife prekidaju upis | `ARTIKAL_NORM_PROIZV_KON_BIU0` 54–72 i obe trgovinske | porez izvršen za sve tri; prekid za `PROIZV_KON` | Cena sa porezom jednaka ceni bez poreza | [003](BR-PRD-003.md) |
| S-PRD-16 | Dodavanje operacije na artikal vraća količinu na 1 i uzima prvi, moguće istekao red vrednosti | `ARTIKAL_OPERACIJA_RADA_BIU0` 14–37 | izvršeno | Pogrešna vrednost rada po komadu | [008](BR-PRD-008.md) |
| S-PRD-17 | Jedan red normativa bez artikla prazni `VW_GOT_PR_BEZ_NORMATIVA` | pogled, 12–13 | izvršeno | Kontrola kaže da svi proizvodi imaju normativ | [003](BR-PRD-003.md) |
| S-PRD-18 | Radni nalog nema strani ključ; brisanje ostavlja veze | 28 tabela sa `RADNI_NALOG_ID` | izvršeno za zaglavlja | Trošak vezan za nepostojeći nalog | [012](BR-PRD-012.md) |
| S-PRD-19 | Preračun po kursu menja samo cenu bez poreza; cena sa porezom i vrednosti ostaju stare do izmene količine | `RM_DNEVNIK_BIU0_CENA_TARIFA` 639–693, `DNEVNIK_BIU0_CENA_TARIFA` 626–676 | izvršeno za oba: cena 192, vrednost 1.600 umesto 1.920 | Vrednost zalihe ne odgovara ceni ako je 404 = 1 | [009](BR-PRD-009.md) |
| S-PRD-20 | Ista predajnica ima drugačiju cenu ako je artikal upisan ili ponovo izabran na postojećoj stavci, kada materijal i proizvod imaju različite stope poreza | `RM_DNEVNIK_BIU0_KALKULACIJA_DVA` 148–151, 822–840; `DNEVNIK_BIU0_KALKULACIJA_DVA` 140–143, od 831 | izvršeno za oba: 317,3077 umesto 375 | Zaliha i zarada zavise od načina unosa | [009](BR-PRD-009.md), [010](BR-PRD-010.md) |
| S-PRD-21 | Pri unosu reda normativa druga strana planske cene i njena vrednost ostaju 0; isto ostaje stara kada se cena i količina menjaju zajedno | `ARTIKAL_NORMATIV_PROIZV_BIU0` 77–81, 146–158; isto u još četiri | unos izvršen za svih pet | Planska kalkulacija nepotpuna | [005](BR-PRD-005.md) |
| S-PRD-22 | Cena × količina na redu normativa preko oko 9,22 miliona prekida upis | isto, 159–169 | izvršeno: 9.000.000 prolazi, 9.300.000 ne | Greška kod skupog materijala ili velike količine | [005](BR-PRD-005.md) |
| S-PRD-23 | Normativ po elementu računa vrednosti iz cena pre zamene materijala, a promena količine ih ne menja | `ARTIKAL_ELEMENT_NORMATIV_AIU0` 54–114 | izvršeno: 200 po ceni starog materijala | Prikazana vrednost ne odgovara materijalu | [003](BR-PRD-003.md) |

Nije greška, ali je važno: rad ne ulazi u cenu predajnice, materijal se ne razdužuje sam i odstupanje od normativa se nigde ne pokazuje (BR-PRD-001 i 011). To su granice baze; klijent možda radi više.
