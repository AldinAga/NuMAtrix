# Pokrivenost referentnog skupa

Pravi je `python parity/parity.py coverage`. Ne menjati ručno.

- Slučajeva: 211, sa 666 vrednosti prepisanih iz kartica pravila ili izračunatih ručno.
- Slučajeva bez takve vrednosti: 56. Oni samo snimaju ponašanje ili proveravaju da ACIS odbija unos.
- Tipovi dokumenata koje kod ACIS-a imenuje: 57 od 57.
- Kartice pravila: 111 od 162.

Pokriven tip znači da je dokument tog tipa unet i menjan na praznoj bazi. Ne znači da je tip u upotrebi u firmi, ni da su sve njegove opcije isprobane.

Kolona "Baza računa" kaže da li je baza sama upisala neku vrednost na stavku. Gde piše ne, vrednost u ACIS-u dolazi iz klijenta ili je nema, pa je može pokazati samo snimljen rad u ACIS-u.

## Tipovi dokumenata

| Tip | Baza računa | Slučajevi |
|---|---|---|
| 1 | da | TYP-001, TYP-032, LIN-019, LIN-020, LIN-021, LIN-022, LIN-023, LIN-024, LIN-029, PRC-023, PRD-001, PRD-002, PRD-004, PRD-005, PUR-001, PUR-002, PUR-003, PUR-004, PUR-005, PUR-006, PUR-007, PUR-008, RET-001, RET-002, RET-003, RET-004, RET-005, RET-006, RET-007, BOK-006, BOK-007, BOK-008, BOK-009, BOK-010, BOK-019, BOK-031, BOK-042, BOK-049, BOK-050, BOK-051, INV-001, INV-002, INV-003, INV-004, INV-005, INV-006, INV-007, INV-008, INV-009, INV-010, INV-011, INV-012 |
| 2 | da | TYP-002, LED-005, LED-007, LED-008, LED-009, LED-011, LED-012, LED-013, LIN-001, LIN-002, LIN-003, LIN-004, LIN-005, LIN-006, LIN-008, LIN-010, LIN-011, LIN-012, LIN-013, LIN-014, LIN-015, LIN-016, LIN-017, LIN-018, PRC-001, PRC-002, PRC-003, PRC-004, PRC-005, PRC-006, PRC-007, PRC-008, PRC-009, PRC-010, PRC-011, PRC-012, PRC-013, PRC-014, PRC-015, PRC-016, PRC-017, PRC-018, PRC-019, PRC-020, PRC-021, PRC-022, RET-001, RET-002, RET-005, RET-006, RET-007, BOK-001, BOK-002, BOK-003, BOK-004, BOK-005, BOK-019, BOK-020, BOK-028, BOK-029, BOK-030, BOK-032, BOK-033, BOK-034, BOK-035, BOK-036, BOK-037, BOK-038, BOK-039, BOK-040, BOK-041, BOK-043, BOK-044, BOK-048, INV-001, INV-002, INV-003, INV-004, INV-008, INV-009, INV-012 |
| 3 | da | TYP-003, PUR-007, BOK-016, BOK-017 |
| 4 | da | TYP-004, LIN-007, RET-001, RET-002, RET-003, RET-004, RET-005, RET-007, BOK-014, BOK-015, BOK-024, BOK-025 |
| 5 | da | TYP-005, LIN-030, PRD-004, PRD-005, INV-006 |
| 6 | da | TYP-006, LED-007, BOK-021, BOK-022, INV-006 |
| 7 | samo početni | TYP-007, PUR-006 |
| 8 | da | TYP-008 |
| 9 | ne | TYP-009 |
| 10 | da | TYP-010, LIN-025, INV-007, INV-012 |
| 11 | da | TYP-011, RET-005, BOK-023, BOK-047, INV-007 |
| 12 | da | TYP-012 |
| 13 | da | TYP-013 |
| 14 | da | TYP-014 |
| 15 | da | TYP-015, LIN-026, LIN-027, LIN-028, INV-011 |
| 16 | da | TYP-016 |
| 17 | da | TYP-017 |
| 18 | da | TYP-018 |
| 19 | da | TYP-016, TYP-017, TYP-018, TYP-019, TYP-045 |
| 20 | da | TYP-020 |
| 23 | ne | TYP-023 |
| 24 | ne | TYP-024 |
| 25 | ne | TYP-025 |
| 26 | da | TYP-026 |
| 27 | da | TYP-027 |
| 28 | da | TYP-028 |
| 29 | da | TYP-029 |
| 30 | da | TYP-030 |
| 31 | da | TYP-031 |
| 32 | ne | TYP-032 |
| 33 | da | TYP-033 |
| 34 | da | TYP-034 |
| 35 | samo početni | TYP-035 |
| 36 | da | TYP-036 |
| 37 | da | TYP-037 |
| 40 | da | TYP-040 |
| 43 | samo početni | TYP-043 |
| 44 | ne | TYP-044 |
| 45 | da | TYP-045 |
| 47 | samo početni | TYP-047 |
| 48 | da | TYP-048 |
| 49 | ne | TYP-049 |
| 51 | ne | TYP-051 |
| 52 | ne | TYP-052 |
| 53 | ne | TYP-053 |
| 55 | da | TYP-055, BOK-018, BOK-026, BOK-027, BOK-045, BOK-046 |
| 56 | samo početni | TYP-056, LIN-009 |
| 57 | da | TYP-057 |
| 58 | da | TYP-058 |
| 60 | ne | TYP-060 |
| 62 | da | TYP-062, BOK-013 |
| 63 | da | TYP-063, LED-013, BOK-011, BOK-012 |
| 64 | ne | TYP-064 |
| 65 | ne | TYP-065 |
| 70 | samo početni | TYP-070 |
| 77 | samo početni | TYP-077 |
| 78 | samo početni | TYP-078 |

## Kartice pravila sa slučajem

| Kartica | Pravilo | Slučajevi |
|---|---|---|
| [BR-DOC-200](../docs/business-rules/claims/BR-DOC-200.md) | Veza povraćaja sa prvobitnom prodajom | RET-002, RET-007 |
| [BR-DOC-201](../docs/business-rules/claims/BR-DOC-201.md) | Količina povraćaja, znak i povraćaj iz prošle godine | RET-003, RET-004 |
| [BR-DOC-202](../docs/business-rules/claims/BR-DOC-202.md) | Cena, rabat i nabavna cena na povraćaju | RET-001 |
| [BR-DOC-203](../docs/business-rules/claims/BR-DOC-203.md) | Ishodi reklamacije: popravka, zamena, povraćaj novca, otpis | RET-005, RET-006 |
| [BR-FIN-100](../docs/business-rules/general-ledger/BR-FIN-100.md) | Broj finansijskog naloga | LED-001 |
| [BR-FIN-101](../docs/business-rules/general-ledger/BR-FIN-101.md) | Početni nalog pravi konačni (parametar 145) | LED-002 |
| [BR-FIN-102](../docs/business-rules/general-ledger/BR-FIN-102.md) | Stavka naloga, zbir i ravnoteža | LED-003 |
| [BR-FIN-103](../docs/business-rules/general-ledger/BR-FIN-103.md) | Šta baza ne sprečava: zaključan nalog, datum, konto | LED-004 |
| [BR-FIN-111](../docs/business-rules/general-ledger/BR-FIN-111.md) | Veza dokumenta i finansijskog naloga | LED-005 |
| [BR-DOC-001](../docs/business-rules/line-calculation/BR-DOC-001.md) | Redosled trigera i tip dokumenta | TYP-001, TYP-002, TYP-003, TYP-004, TYP-005, TYP-006, TYP-007, TYP-008, TYP-009, TYP-010, TYP-011, TYP-012, TYP-013, TYP-014, TYP-015, TYP-016, TYP-017, TYP-018, TYP-019, TYP-020, TYP-023, TYP-024, TYP-025, TYP-026, TYP-027, TYP-028, TYP-029, TYP-030, TYP-031, TYP-032, TYP-033, TYP-034, TYP-035, TYP-036, TYP-037, TYP-040, TYP-043, TYP-045, TYP-047, TYP-048, TYP-049, TYP-051, TYP-052, TYP-053, TYP-055, TYP-056, TYP-057, TYP-058, TYP-060, TYP-062, TYP-063, TYP-064, TYP-065, TYP-070, TYP-077, TYP-078 |
| [BR-DOC-002](../docs/business-rules/line-calculation/BR-DOC-002.md) | Poslednja promenjena kolona određuje obračun | LIN-002 |
| [BR-DOC-003](../docs/business-rules/line-calculation/BR-DOC-003.md) | ZATVOREN kao jednokratna brava | LIN-003 |
| [BR-DOC-004](../docs/business-rules/line-calculation/BR-DOC-004.md) | ISKLJUCI_SVE_TRIGERE gasi obračun reda | LIN-004 |
| [BR-DOC-005](../docs/business-rules/line-calculation/BR-DOC-005.md) | Unos reda ne pokreće obračun vrednosti | LIN-005, LIN-006 |
| [BR-DOC-006](../docs/business-rules/line-calculation/BR-DOC-006.md) | Znak količine na povraćaju | LIN-007 |
| [BR-DOC-007](../docs/business-rules/line-calculation/BR-DOC-007.md) | Odstupanja RM_DNEVNIK od DNEVNIK | LIN-009 |
| [BR-DOC-008](../docs/business-rules/line-calculation/BR-DOC-008.md) | Količina i pakovanja | LIN-007, LIN-008 |
| [BR-PRC-051](../docs/business-rules/line-calculation/BR-PRC-051.md) | Prodajna cena na izlazu pre rabata | LIN-010 |
| [BR-PRC-052](../docs/business-rules/line-calculation/BR-PRC-052.md) | Rabat kupcu: procenti u iznose | LIN-011 |
| [BR-PRC-053](../docs/business-rules/line-calculation/BR-PRC-053.md) | Rabat kupcu: iznos u procenat | LIN-012 |
| [BR-PRC-054](../docs/business-rules/line-calculation/BR-PRC-054.md) | Neto prodajna cena i vrednost | LIN-013, LIN-014 |
| [BR-PRC-055](../docs/business-rules/line-calculation/BR-PRC-055.md) | Unos neto cene određuje rabat | LIN-015 |
| [BR-PRC-056](../docs/business-rules/line-calculation/BR-PRC-056.md) | Osnovica rabata: vrednost bez ili sa PDV | LIN-016 |
| [BR-PRC-057](../docs/business-rules/line-calculation/BR-PRC-057.md) | PDV na izlaznom redu | LIN-013, LIN-017 |
| [BR-PRC-058](../docs/business-rules/line-calculation/BR-PRC-058.md) | Promena količine i razlika u ceni na izlazu | LIN-001 |
| [BR-PRC-059](../docs/business-rules/line-calculation/BR-PRC-059.md) | Akcija po količini i po iznosu | PRC-012, PRC-013 |
| [BR-PRC-060](../docs/business-rules/line-calculation/BR-PRC-060.md) | Strana valuta u redu | LIN-018, LIN-019 |
| [BR-PRC-061](../docs/business-rules/line-calculation/BR-PRC-061.md) | Fakturna i neto cena na ulazu | LIN-020 |
| [BR-PRC-062](../docs/business-rules/line-calculation/BR-PRC-062.md) | Rabat dobavljača | LIN-021 |
| [BR-PRC-063](../docs/business-rules/line-calculation/BR-PRC-063.md) | Zavisni troškovi nabavke | LIN-022 |
| [BR-PRC-064](../docs/business-rules/line-calculation/BR-PRC-064.md) | Carina i troškovi za osnovicu PDV-a | LIN-029 |
| [BR-PRC-065](../docs/business-rules/line-calculation/BR-PRC-065.md) | Nabavna cena i vrednost na ulazu | LIN-019 |
| [BR-PRC-067](../docs/business-rules/line-calculation/BR-PRC-067.md) | Unos marže, razlike ili prodajne cene na ulazu | LIN-023 |
| [BR-PRC-068](../docs/business-rules/line-calculation/BR-PRC-068.md) | Unos nabavne cene na ulazu iz magacina | LIN-030 |
| [BR-PRC-069](../docs/business-rules/line-calculation/BR-PRC-069.md) | Ulazni PDV u redu | LIN-024 |
| [BR-PRC-070](../docs/business-rules/line-calculation/BR-PRC-070.md) | Red popisa | LIN-025 |
| [BR-PRC-071](../docs/business-rules/line-calculation/BR-PRC-071.md) | Nivelacija: razlika i PDV | TYP-015, LIN-026, LIN-027, LIN-028 |
| [BR-PRC-072](../docs/business-rules/line-calculation/BR-PRC-072.md) | Nivelacija: unos marže, razlike i stare cene | TYP-015 |
| [BR-PRC-073](../docs/business-rules/line-calculation/BR-PRC-073.md) | Početne cene ulaznog reda | LIN-019 |
| [BR-PRC-074](../docs/business-rules/line-calculation/BR-PRC-074.md) | Početne cene izlaznog reda | LIN-001 |
| [BR-PAY-001](../docs/business-rules/payroll/BR-PAY-001.md) | Šta baza računa, a šta ne | PAY-001 |
| [BR-PAY-002](../docs/business-rules/payroll/BR-PAY-002.md) | Iznos reda zarade: sati, dani i procenat | PAY-001, PAY-003 |
| [BR-PAY-003](../docs/business-rules/payroll/BR-PAY-003.md) | Koji ugovor i koji koeficijent važe | PAY-005 |
| [BR-PAY-004](../docs/business-rules/payroll/BR-PAY-004.md) | Ponovni obračun i ručna izmena reda | PAY-002, PAY-004 |
| [BR-PAY-005](../docs/business-rules/payroll/BR-PAY-005.md) | Bolovanje, porodiljsko i vrste po proseku | PAY-004 |
| [BR-PAY-008](../docs/business-rules/payroll/BR-PAY-008.md) | Zbirovi obračuna i po radniku | TYP-044 |
| [BR-PRC-001](../docs/business-rules/price-selection/BR-PRC-001.md) | Redosled izvora izlazne cene | PRC-001, PRC-002, PRC-003, PRC-004, PRC-005 |
| [BR-PRC-002](../docs/business-rules/price-selection/BR-PRC-002.md) | Redosled nosilaca i vrsta akcije za izlaznu cenu | PRC-006 |
| [BR-PRC-003](../docs/business-rules/price-selection/BR-PRC-003.md) | Uslov akcije: način plaćanja ili isporuke | PRC-011 |
| [BR-PRC-004](../docs/business-rules/price-selection/BR-PRC-004.md) | Važenje akcije u vremenu i izbor između više akcija | PRC-010 |
| [BR-PRC-005](../docs/business-rules/price-selection/BR-PRC-005.md) | Spajanje vrednosti iz više akcija | PRC-007 |
| [BR-PRC-006](../docs/business-rules/price-selection/BR-PRC-006.md) | Do pet rabata iz akcije | PRC-008, PRC-009 |
| [BR-PRC-008](../docs/business-rules/price-selection/BR-PRC-008.md) | Izbor cenovnika i ranga cene | PRC-014, PRC-015, PRC-016, PRC-017, PRC-018 |
| [BR-PRC-009](../docs/business-rules/price-selection/BR-PRC-009.md) | Poseban cenovnik po načinu plaćanja | PRC-019 |
| [BR-PRC-010](../docs/business-rules/price-selection/BR-PRC-010.md) | Cena u stranoj valuti | PRC-020, PRC-021 |
| [BR-PRC-011](../docs/business-rules/price-selection/BR-PRC-011.md) | Dopuna neto ili bruto cene iz akcije | PRC-022 |
| [BR-PRC-012](../docs/business-rules/price-selection/BR-PRC-012.md) | Akcija po količini | PRC-012 |
| [BR-PRC-013](../docs/business-rules/price-selection/BR-PRC-013.md) | Akcija po iznosu | PRC-013 |
| [BR-PRC-015](../docs/business-rules/price-selection/BR-PRC-015.md) | Redosled izvora ulazne cene | PRC-023 |
| [BR-PRD-001](../docs/business-rules/production/BR-PRD-001.md) | Cena gotovog proizvoda po normativu | PRD-001 |
| [BR-PRD-002](../docs/business-rules/production/BR-PRD-002.md) | Koji redovi normativa ulaze u cenu | PRD-002 |
| [BR-PRD-005](../docs/business-rules/production/BR-PRD-005.md) | Red normativa: odakle cena materijala i kada se osvežava | PRD-003 |
| [BR-PRD-009](../docs/business-rules/production/BR-PRD-009.md) | Predajnica: nabavna cena proizvoda | PRD-004, PRD-005 |
| [BR-DOC-100](../docs/business-rules/purchasing/BR-DOC-100.md) | Zavisni trošak dokumenta se u bazi ne raspoređuje na redove | PUR-001 |
| [BR-DOC-101](../docs/business-rules/purchasing/BR-DOC-101.md) | Trošak upisan na red: put do nabavne cene i proseka | PUR-002, PUR-003 |
| [BR-DOC-102](../docs/business-rules/purchasing/BR-DOC-102.md) | Račun zavisnog troška: osnovica i PDV | PUR-004 |
| [BR-DOC-103](../docs/business-rules/purchasing/BR-DOC-103.md) | Podela računa troška po mestima troška | PUR-005 |
| [BR-DOC-105](../docs/business-rules/purchasing/BR-DOC-105.md) | Narudžbina, prijem i otvorena količina | TYP-007, TYP-008, PUR-006 |
| [BR-DOC-107](../docs/business-rules/purchasing/BR-DOC-107.md) | Povraćaj dobavljaču i ranije raspoređeni trošak | PUR-007 |
| [BR-DOC-108](../docs/business-rules/purchasing/BR-DOC-108.md) | Nabavka u stranoj valuti i kurs | PUR-008 |
| [BR-FIN-200](../docs/business-rules/receivables-payables/BR-FIN-200.md) | Otvorena stavka i zatvaranje u finansijskom nalogu | LED-006 |
| [BR-FIN-201](../docs/business-rules/receivables-payables/BR-FIN-201.md) | Dospeće potraživanja i obaveze | LED-012 |
| [BR-FIN-203](../docs/business-rules/receivables-payables/BR-FIN-203.md) | Veza konačnog računa i avansa | LED-013 |
| [BR-FIN-207](../docs/business-rules/receivables-payables/BR-FIN-207.md) | Izbor kursa | LED-010 |
| [BR-FIN-208](../docs/business-rules/receivables-payables/BR-FIN-208.md) | Naknadno preuređenje kursa | LED-011 |
| [BR-FIN-001](../docs/business-rules/statutory-books/BR-FIN-001.md) | Ko pokreće knjiženje i koji datum važi | BOK-030, BOK-031 |
| [BR-FIN-002](../docs/business-rules/statutory-books/BR-FIN-002.md) | Redni broj u knjizi | BOK-019 |
| [BR-FIN-003](../docs/business-rules/statutory-books/BR-FIN-003.md) | Ponovno knjiženje i brisanje | BOK-002, BOK-004 |
| [BR-FIN-004](../docs/business-rules/statutory-books/BR-FIN-004.md) | Zbirovi dokumenta koji ulaze u knjige | BOK-001 |
| [BR-FIN-005](../docs/business-rules/statutory-books/BR-FIN-005.md) | KEPU, roba: iznos i strana knjige | BOK-019, BOK-020 |
| [BR-FIN-006](../docs/business-rules/statutory-books/BR-FIN-006.md) | KEPU, roba: maloprodaja, dnevni pazar i sopstvene potrebe | BOK-036, BOK-037, BOK-038, BOK-039, BOK-040 |
| [BR-FIN-007](../docs/business-rules/statutory-books/BR-FIN-007.md) | KEPU: drugi red za razliku u ceni i PDV | BOK-044, BOK-045, BOK-046 |
| [BR-FIN-008](../docs/business-rules/statutory-books/BR-FIN-008.md) | KEPU, roba: povraćaj, interni izlaz, otpis i nivelacija | BOK-021, BOK-022, BOK-023, BOK-024, BOK-025, BOK-026, BOK-027, BOK-047 |
| [BR-FIN-009](../docs/business-rules/statutory-books/BR-FIN-009.md) | KEPU, usluge | BOK-028 |
| [BR-FIN-010](../docs/business-rules/statutory-books/BR-FIN-010.md) | Trgovačka knjiga, roba | BOK-019, BOK-020 |
| [BR-FIN-011](../docs/business-rules/statutory-books/BR-FIN-011.md) | Trgovačka knjiga, usluge | BOK-028 |
| [BR-FIN-012](../docs/business-rules/statutory-books/BR-FIN-012.md) | KID, roba | BOK-001, BOK-028, BOK-043 |
| [BR-FIN-013](../docs/business-rules/statutory-books/BR-FIN-013.md) | KID, usluge | BOK-041 |
| [BR-FIN-014](../docs/business-rules/statutory-books/BR-FIN-014.md) | KPD | BOK-006, BOK-018 |
| [BR-TAX-001](../docs/business-rules/statutory-books/BR-TAX-001.md) | KIR, roba: domaći obveznik | BOK-001 |
| [BR-TAX-002](../docs/business-rules/statutory-books/BR-TAX-002.md) | KIR, roba: strani i oslobođeni kupac | BOK-003, BOK-005, BOK-048 |
| [BR-TAX-003](../docs/business-rules/statutory-books/BR-TAX-003.md) | KIR, usluge | BOK-028, BOK-029 |
| [BR-TAX-004](../docs/business-rules/statutory-books/BR-TAX-004.md) | KIR: avansni račun i storno avansa | BOK-011, BOK-012 |
| [BR-TAX-005](../docs/business-rules/statutory-books/BR-TAX-005.md) | KIR: napomena ELEKTRONSKA DOPUNA | BOK-032, BOK-033 |
| [BR-TAX-006](../docs/business-rules/statutory-books/BR-TAX-006.md) | KIR: oporezivanje razlike u ceni | BOK-034, BOK-035 |
| [BR-TAX-007](../docs/business-rules/statutory-books/BR-TAX-007.md) | Povraćaj kupca: KIR ili KPR | BOK-014, BOK-015 |
| [BR-TAX-008](../docs/business-rules/statutory-books/BR-TAX-008.md) | KPR: domaći dobavljač u sistemu PDV | BOK-006, BOK-007 |
| [BR-TAX-009](../docs/business-rules/statutory-books/BR-TAX-009.md) | KPR: dobavljač van sistema PDV | BOK-008, BOK-049 |
| [BR-TAX-010](../docs/business-rules/statutory-books/BR-TAX-010.md) | KPR: poljoprivrednik | BOK-009, BOK-050, BOK-051 |
| [BR-TAX-011](../docs/business-rules/statutory-books/BR-TAX-011.md) | KPR: strani dobavljač i uvoz | BOK-010 |
| [BR-TAX-012](../docs/business-rules/statutory-books/BR-TAX-012.md) | KPR: avans, storniranje i elektronska dopuna | BOK-013 |
| [BR-TAX-013](../docs/business-rules/statutory-books/BR-TAX-013.md) | KPR: tip 55 | BOK-018 |
| [BR-TAX-014](../docs/business-rules/statutory-books/BR-TAX-014.md) | Povraćaj dobavljaču: KPR ili KIR | BOK-016, BOK-017 |
| [BR-TAX-015](../docs/business-rules/statutory-books/BR-TAX-015.md) | KPR: zavisni trošak i ponovno knjiženje | BOK-042 |
| [BR-INV-001](../docs/business-rules/stock-valuation/BR-INV-001.md) | Količina na stanju | INV-001, INV-005, INV-006, INV-007, INV-010 |
| [BR-INV-002](../docs/business-rules/stock-valuation/BR-INV-002.md) | Vrednost i prosečna cena kada je stanje pozitivno | INV-001, INV-009 |
| [BR-INV-003](../docs/business-rules/stock-valuation/BR-INV-003.md) | Stanje nula ili negativno | INV-004 |
| [BR-INV-004](../docs/business-rules/stock-valuation/BR-INV-004.md) | Poslednja ulazna cena i marže | INV-011 |
| [BR-INV-005](../docs/business-rules/stock-valuation/BR-INV-005.md) | Vrednosna korekcija bez količine | INV-012 |
| [BR-INV-006](../docs/business-rules/stock-valuation/BR-INV-006.md) | Nabavna cena po kojoj se roba razdužuje | INV-008 |
| [BR-INV-007](../docs/business-rules/stock-valuation/BR-INV-007.md) | Naknadna izmena ulaza i preračun izlaza | INV-002, INV-003, INV-008 |

## Kartice bez slučaja

| Kartica | Pravilo |
|---|---|
| [BR-DOC-204](../docs/business-rules/claims/BR-DOC-204.md) | Servisna evidencija: prijem, nalog, izdatnica |
| [BR-DOC-205](../docs/business-rules/claims/BR-DOC-205.md) | Rokovi, statusi i garancija |
| [BR-DOC-206](../docs/business-rules/claims/BR-DOC-206.md) | Serijski broj kao dokaz porekla robe |
| [BR-FIN-104](../docs/business-rules/general-ledger/BR-FIN-104.md) | Stanje konta se ne održava |
| [BR-FIN-105](../docs/business-rules/general-ledger/BR-FIN-105.md) | Oznaka `PROKNJIZEN` i barkod naloga |
| [BR-FIN-106](../docs/business-rules/general-ledger/BR-FIN-106.md) | Pregledi dnevnika naloga |
| [BR-FIN-107](../docs/business-rules/general-ledger/BR-FIN-107.md) | Šema automatskog knjiženja (`KNJIZENJE_*`) |
| [BR-FIN-108](../docs/business-rules/general-ledger/BR-FIN-108.md) | Izbor konta po artiklu, grupi, kategoriji, vrsti i objektu |
| [BR-FIN-109](../docs/business-rules/general-ledger/BR-FIN-109.md) | Kontni plan i pomoćne procedure |
| [BR-FIN-110](../docs/business-rules/general-ledger/BR-FIN-110.md) | Bilansi, zaključni list i obrasci |
| [BR-PRC-050](../docs/business-rules/line-calculation/BR-PRC-050.md) | Osnovna veza cene i vrednosti, bez i sa PDV |
| [BR-PRC-066](../docs/business-rules/line-calculation/BR-PRC-066.md) | Prodajna cena pri izmeni ulaza |
| [BR-PRC-075](../docs/business-rules/line-calculation/BR-PRC-075.md) | Popis u režimu promene nabavnih cena komisiona |
| [BR-PAY-006](../docs/business-rules/payroll/BR-PAY-006.md) | Razlika u iznosu i u procentu |
| [BR-PAY-007](../docs/business-rules/payroll/BR-PAY-007.md) | Stopa poreza, umanjenje i osnovice u zaglavlju obračuna |
| [BR-PAY-009](../docs/business-rules/payroll/BR-PAY-009.md) | Obustave: dug, rate i kontrola |
| [BR-PAY-010](../docs/business-rules/payroll/BR-PAY-010.md) | Učinak: koja cena operacije važi |
| [BR-PAY-011](../docs/business-rules/payroll/BR-PAY-011.md) | Učinak: količina, vreme, dodatak i grupa |
| [BR-PAY-012](../docs/business-rules/payroll/BR-PAY-012.md) | Zarada po dokumentu |
| [BR-PAY-013](../docs/business-rules/payroll/BR-PAY-013.md) | Pogodnosti i ostatak godišnjeg odmora |
| [BR-PRC-007](../docs/business-rules/price-selection/BR-PRC-007.md) | Akcija „svi artikli“ kao najniži prioritet |
| [BR-PRC-014](../docs/business-rules/price-selection/BR-PRC-014.md) | Nabavna i fakturna cena uz izlaznu cenu |
| [BR-PRC-016](../docs/business-rules/price-selection/BR-PRC-016.md) | Ulazna akcija |
| [BR-PRC-017](../docs/business-rules/price-selection/BR-PRC-017.md) | Marža po akciji |
| [BR-PRC-018](../docs/business-rules/price-selection/BR-PRC-018.md) | Način plaćanja po akciji |
| [BR-PRC-019](../docs/business-rules/price-selection/BR-PRC-019.md) | Rok plaćanja |
| [BR-PRC-020](../docs/business-rules/price-selection/BR-PRC-020.md) | Uslovi na nivou dokumenta |
| [BR-PRC-021](../docs/business-rules/price-selection/BR-PRC-021.md) | Početni dokument sa cenom iz konačnih tabela |
| [BR-PRC-022](../docs/business-rules/price-selection/BR-PRC-022.md) | Cena iz cenovnika za zaduženje kontakta |
| [BR-PRD-003](../docs/business-rules/production/BR-PRD-003.md) | Pet tabela normativa i tabela po elementu |
| [BR-PRD-004](../docs/business-rules/production/BR-PRD-004.md) | Normativ u više nivoa i ciklusi |
| [BR-PRD-006](../docs/business-rules/production/BR-PRD-006.md) | Red normativa: energija, rad, ostali trošak, marža i ukupno |
| [BR-PRD-007](../docs/business-rules/production/BR-PRD-007.md) | Red normativa: rad ili trošak zaustavlja preračun |
| [BR-PRD-008](../docs/business-rules/production/BR-PRD-008.md) | Operacije rada na artiklu |
| [BR-PRD-010](../docs/business-rules/production/BR-PRD-010.md) | Predajnica: šta se menja naknadno |
| [BR-PRD-011](../docs/business-rules/production/BR-PRD-011.md) | Utrošak materijala uz predajnicu |
| [BR-PRD-012](../docs/business-rules/production/BR-PRD-012.md) | Radni nalog i radna lista |
| [BR-DOC-104](../docs/business-rules/purchasing/BR-DOC-104.md) | Kontrola troška: šta baza proverava |
| [BR-DOC-106](../docs/business-rules/purchasing/BR-DOC-106.md) | Ulazni red plana, ponude i narudžbine |
| [BR-DOC-109](../docs/business-rules/purchasing/BR-DOC-109.md) | Carinska stopa i uvozni podaci |
| [BR-FIN-202](../docs/business-rules/receivables-payables/BR-FIN-202.md) | Plaćanje računa, novčanice i rate |
| [BR-FIN-204](../docs/business-rules/receivables-payables/BR-FIN-204.md) | Likvidatura i nalog za prenos |
| [BR-FIN-205](../docs/business-rules/receivables-payables/BR-FIN-205.md) | Kompenzacija |
| [BR-FIN-206](../docs/business-rules/receivables-payables/BR-FIN-206.md) | Cesija |
| [BR-FIN-209](../docs/business-rules/receivables-payables/BR-FIN-209.md) | Preračun u drugu valutu na dokumentu i u nalogu |
| [BR-FIN-210](../docs/business-rules/receivables-payables/BR-FIN-210.md) | Kamata i kasa skonto |
| [BR-FIN-211](../docs/business-rules/receivables-payables/BR-FIN-211.md) | Zabrana, kreditni limit, opomene, IOS i izvod banke |
| [BR-FIN-212](../docs/business-rules/receivables-payables/BR-FIN-212.md) | Obračun zaduženja kontakta |
| [BR-FIN-213](../docs/business-rules/receivables-payables/BR-FIN-213.md) | Kontrolni pogledi i finansijska specifikacija |
| [BR-TAX-016](../docs/business-rules/statutory-books/BR-TAX-016.md) | Oznaka POPDV reda u knjigama |
| [BR-INV-008](../docs/business-rules/stock-valuation/BR-INV-008.md) | Ko i kada preračunava stanje |
