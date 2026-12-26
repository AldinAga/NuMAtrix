# BATCH-0014: ispravke opisa propisa i pravila

26.12.2026. Primenjene su ispravke sadržaja koje su navedene u izveštajima [0005](BATCH-0005-REPORT.md), [0006](BATCH-0006-REPORT.md) i [0008](BATCH-0008-REPORT.md), a pri objedinjavanju nisu unete. Svaka je prvo proverena: propisi u tekstu zakona i pravilnika, a kartice ponovnim unosom u praznu bazu napravljenu iz ACIS izvoza, sa izmišljenim podacima.

## Najvažnije za firmu

1. **Knjižna odobrenja i storno po stopama 20 % i 10 % ne umanjuju sami preliminarnu PDV prijavu.** Unose se u zbirnu evidenciju. PDV se umanjuje za period samo ako su uslovi ispunjeni pre podnošenja prijave, a najkasnije 10. u narednom mesecu. Uslovi se razlikuju za knjižno odobrenje i za storno ([VAT-2027](../compliance/VAT-2027.md)). Ako su ispunjeni, a unosa nema, prijava prikazuje prevelik PDV.
2. **SEF prima jednu zbirnu evidenciju po periodu**, pa se podaci prodavnica koje rade kao jedan korisnik SEF-a moraju spojiti pre slanja. To je provera u SEF-u, a ne tekst pravilnika.
3. **Otkup od poljoprivrednika:** kada je parametar 246 = 0, ili uz napomenu `POLJOPRIVREDA-PDV`, a poljoprivrednik ima `U_PDVU` = 1, ACIS PDV nadoknadu odmah upisuje u odbitak. Podešavanje firme nije poznato. Zakon traži da su nadoknada i roba plaćene. Prema vlasniku firma ne kupuje od poljoprivrednika, pa je ovo samo opis ACIS-a.
4. **Povraćaj** kome su polja `STORNO` ili „iz prošle godine“ prazna ACIS knjiži kao prodaju (povraćaj od kupca), odnosno kao nabavku (povraćaj dobavljaču), ako je količina uneta sa plusom.
5. **Račun čiji QR kod nije iz sistema eFiskalizacije, vodi na drugi račun ili je naknadno menjan** povlači zabranu rada od godinu dana, koja se izriče odmah.

## Šta je ispravljeno

| Dokument | Ispravka |
|---|---|
| [VAT-2027](../compliance/VAT-2027.md) | V-03, V-09, V-11, V-12, V-16, V-21, šifre izuzeća, korporativne kartice, API; novi redovi za storno, zbirnu evidenciju i prekid rada |
| [Zakonski okvir](../compliance/REGULATORY-BASELINE.md) | Pravilnik 129/2026, korporativne kartice, zabrana rada, eOtpremnica |
| [VAT-RECORDS](../integrations/sef/VAT-RECORDS.md), [API](../integrations/sef/API.md) | Pravilo o prekidu rada od 2027. obuhvata i prethodni porez. To raniji tekst nije video |
| [ADR-0009](../adr/0009-isolated-regulatory-adapters.md) | Dopunjen predlog; i dalje `Proposed`, odlučuje vlasnik |
| [BR-TAX-010](../business-rules/statutory-books/BR-TAX-010.md) | Račun 1.080 i odbitak 80 na otkup od 1.000; primeri odvojeni na unos stavke i direktan upis |
| [BR-TAX-013](../business-rules/statutory-books/BR-TAX-013.md), [BR-FIN-014](../business-rules/statutory-books/BR-FIN-014.md) | Običan unos stavke tipa 55 daje osnovicu 0 i PDV iz nabavne cene na stavci |
| [BR-PRC-013](../business-rules/price-selection/BR-PRC-013.md) | U konačnom skupu rabata nema; u početnom se upiše procenat, a iznosi se promene tek pri sledećoj izmeni količine, prodajne cene, fakturne cene bez PDV ili procenta rabata |
| [BR-PRC-064](../business-rules/line-calculation/BR-PRC-064.md) | Uvozni PDV se računa samo uz `U_PDVU` = 1 kod stranog dobavljača (tip 1) |
| [BR-DOC-006](../business-rules/line-calculation/BR-DOC-006.md) | Prazno `STORNO` ili `IZ_PROSLE_GODINE` deluje kao 1 |
| Registri, metodologija, napomene uz četiri slučaja u `parity/cases` | Usklađeni sa gornjim; R-50, R-51, U-70 do U-72 |

## Pitanja

| Za koga | Pitanje |
|---|---|
| Računovođa | Šta je dokument tipa 55? (Q-16) U koje polje idu fakture OE, N i SS sa šifrom koju čl. 29a ne pominje? |
| Ministarstvo finansija | Ulazi li u prijavu evidencija uneta posle 12. zbog prekida rada SEF-a? (U-71) |
| Podrška SEF | Je li zbirna evidencija jedna po PIB-u ili po korisniku SEF-a? |
| Pravnik | Važi li zabrana rada za jednu radnju ili za celu firmu? (U-72) |

## Odgovori vlasnika, 26.12.2026.

| Tema | Odgovor | Gde je upisano |
|---|---|---|
| Otkup od poljoprivrednika | Ne | Q-23, U-70 zatvoreni |
| PDV režim od 1.1.2027. | Art Computer je pisano potvrdio podršku; verzija: „latest“, čitamo kao najnoviju. Prema vlasniku, ta verzija je instalirana. Tekst nismo videli | U-08, R-01 |
| Zarade | Zakonski obračun se kupuje; učinak i sati se vode u Numatrixu | [Zarade](../business-rules/payroll/README.md#praviti-ili-kupiti) |

## Kako je provereno

- Tri nezavisna pregleda, svaki od agenta koji nije pisao ispravke: pravni, finansijski i pregled celine. Sva tri su u prvom krugu tražila izmene, i one su unete.
- Finansijski validator je svojim skriptama ponovio unose u oba skupa. Brojevi u izmenjenim tabelama su tačni; ispravljena su objašnjenja i uslovi, na primer odakle dolazi PDV kod tipa 55.
- Pravni validator je uporedio izmenjene tvrdnje sa članovima propisa. Najvažnija dopuna: PDV se po knjižnom odobrenju i stornu umanjuje samo pod uslovima iz čl. 21 i 44 Zakona o PDV.
- Drugi, uži krug potvrdio je ispravke i tražio još nekoliko tačno navedenih izmena teksta. Unete su rečima validatora i pregledača, bez trećeg kruga. Članovi 21 i 44 Zakona o PDV pri tome su još jednom pročitani.
- Referentni skup ACIS-a: 211 od 211 slučajeva isto, dva puta. U `parity/cases` su promenjene samo napomene.
- Testovi: 22 za `tools/governance`, 22 za `tools/metadata`, 6 za `tools/config` i 35 za `parity`; `validate.py` i provera podešavanja bez grešaka.

## Šta nije provereno

- Akt o izmeni 129/2026 nije nađen kao poseban dokument, pa je početak primene čl. 20b (V-16) `HYPOTHESIS`.
- Službeni glasnik nije otvoren. Zakon o PDV i Zakon o fiskalizaciji čitani su kod izdavača Paragraf.
- Nije poznato šta klijent ACIS-a upisuje i kojim redom. Kartice ostaju `HYPOTHESIS` do kopije baze.
- Demo okruženja nisu korišćena.
- Obični unosi za tip 55, prazna polja na povraćaju, dobavljač sa `U_PDVU` = 0 i artikal sa obe stope izvršeni su u posebnim probama i nemaju slučaj u `parity/`. Predlog: dodati ih kao slučajeve.
- Testovi prototipova nisu uključeni u CI, što je izveštaj 0005 tražio. To nije ispravka sadržaja, pa nije rađeno ovde.

## Sledeće

Računovođa odgovara na Q-16. Potvrditi sa Art Computerom da li instalirana verzija ACIS-a šalje zbirnu evidenciju i prethodni porez u SEF. Kada stigne kopija baze, proveriti tip 55 i povraćaje sa praznim oznakama.
