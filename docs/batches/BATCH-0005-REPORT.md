# Izveštaj: BATCH-0005

**Datum:** 24.12.2026. · **Status:** isporučen, čeka pregled vlasnika

## Zaključak

Specifikacija za fiskalne račune, smart karticu, SEF i eOtpremnicu je napisana i upoređena sa preuzetim zvaničnim dokumentima. Pokazuje šta sme da se uradi kada nestane veze ili struje, a da ne nastane dupli ili izgubljen dokument. Ponašanje pravih sistema nije isprobano: ništa nije poslato ni pravim ni probnim državnim sistemima, i nijedan nalog nije otvoren.

## Traži pažnju odmah

1. **Rok kartica i sertifikata.** Prema obaveštenju o obnovi važe 3 godine, pa kartice izdate do 23.3.2024. ističu do 23.3.2027. Bez važeće kartice kasa ne izdaje račun. Stvarni datumi se vide u ePorezi > ESF > Administracija > Zahtev za obnovu. „Odbij“ ne pritiskati. [Detalji](../integrations/fiscalization/SECURITY-ELEMENT.md)
2. **eOtpremnica već važi** ako firma snabdeva javni sektor, ili prima ili prevozi akciznu robu. Za ostale privatne firme, i za sopstvene prenose između magacina i radnji, važi od 1.10.2027. [Detalji](../integrations/eotpremnica/SPEC.md)
3. **PDV od januara 2027.** Prijava se pravi iz SEF-a. Neke evidencije u nju ulaze samo preko zbirne evidencije, pa pogrešno storniranje može udvostručiti PDV. [Detalji](../integrations/sef/VAT-RECORDS.md)
4. **Podrazumevane lozinke.** ACIS šema ih predviđa (S-02 u [SECURITY.md](../../SECURITY.md)). Proveriti sa administratorom i Art Computerom da ih nijedan nalog ne koristi.

Pitanja po osobama: [PITANJA-ZA-POTVRDU](../integrations/PITANJA-ZA-POTVRDU.md).

## Glavni nalazi

| Nalaz | Posledica |
|---|---|
| Svaka radnja mora imati svoj ispravan L-PFR; V-PFR je dodatak, a ne zamena | Rezervni uređaj po radnji. Kazna 300.000 do 2.000.000 dinara |
| Nijedan zvanični tekst ne kaže šta PFR radi kada isti zahtev stigne dva puta | Isti zahtev se nikad ne šalje ponovo; ishod se dokazuje rednim brojem kartice |
| PFR ne proverava iznose plaćanja | Proveru mora da radi ERP |
| Povraćaj i kopija konačnog računa posle avansa nisu objašnjeni ni u jednom pročitanom tekstu | Sistem mora da stane i pita, do odgovora Poreske uprave |
| Stranice protokola za vezu sa PFR-om uklonjene su iz javne pomoći | Protokol mora da se dobije preko proizvođača ili portala |
| SEF opisuje zaštitu od duplog slanja samo za slanje faktura i ne navodi koliko traje; prazna pretraga ne dokazuje da faktura nije primljena | Posle nejasnog ishoda: sačekati, pretražiti SEF, pa ponoviti samo isti zahtev sa istim ID-om. Ako je ponavljanje odbijeno ili je rok prošao, a faktura nije nađena, odlučuje čovek |
| Ćutanje privatnog kupca na e-fakturu na kraju znači odbijanje | Potrebno praćenje rokova |
| Baza ACIS-a ne sprečava dva računa za istu prodaju i nema stanje „ishod nepoznat“ | Ne prenositi tu strukturu u novi sistem |
| Bruto iznos avansa se čuva bez decimala u dve ACIS tabele, možda nekorišćene | Moguća razlika u PDV-u, izračunata iz koda, a ne isprobana; proveriti na kopiji baze |

Da li je programu koji samo hrani odobreni ESIR potrebno sopstveno odobrenje, nije potvrđeno. Tražiti pisani odgovor Poreske uprave.

## Isporučeno

| Zadatak | Rezultat |
|---|---|
| 001 | [Pravila fiskalnih računa](../integrations/fiscalization/RULES.md) |
| 002 | [Veza sa PFR-om i oporavak](../integrations/fiscalization/PFR-PROTOCOL.md) |
| 003 | [Kartica i sertifikat](../integrations/fiscalization/SECURITY-ELEMENT.md) |
| 004 | SEF: [API](../integrations/sef/API.md), [PDV evidencije](../integrations/sef/VAT-RECORDS.md), [polja fakture](../integrations/sef/UBL-MAPPING.md) |
| 005 | [eOtpremnica](../integrations/eotpremnica/SPEC.md) |
| 006 | [Šta ACIS šema već čuva](../database/regulatory-schema.md) |
| 007 | [Lokalni simulator PFR-a](../../prototypes/mock-pfr/README.md) |
| 008 | [Lokalni simulator SEF-a i eOtpremnice](../../prototypes/mock-sef/README.md) |
| 009 | [Pitanja](../integrations/PITANJA-ZA-POTVRDU.md), [pregled](../integrations/README.md) i ovaj izveštaj |

## Provere

- Testovi: 133 za PFR i 95 za SEF i eOtpremnicu, svi prolaze. Koriste samo lokalni simulator i izmišljene podatke, i ne dokazuju kako rade pravi sistemi.
- Svaki deo su proverili agenti koji ga nisu pisali, u najviše četiri kruga. Prvi krug je našao puteve do dvostrukog računa i dvostruke fakture; ispravljeni su i pokriveni testovima.
- Preostala poznata ograničenja: ako poslovođa donese pogrešnu odluku, drugi potpis je i dalje moguć, ali ga dnevna provera prijavljuje. Ako se izgubi zapis o slanju, a SEF pretraga ne vidi fakturu, moguća je druga faktura, koju nalazi uporedna provera. Pun spisak je u README simulatora.
- Pravna čitanja su rad agenata, ne pravni savet. Izmena 80/2026 je čitana u izdanju Paragrafa, a obaveštenje o obnovi kartica preko sažetka.
- CI ne pokreće testove iz `prototypes/`; pokrenuti su u ovoj sesiji.

## Potrebne izmene u zajedničkim dokumentima

Nisu urađene u ovom PR-u, da se ne sudare sa otvorenim granama.

| Dokument | Izmena |
|---|---|
| `docs/adr/0009` (predložen; odlučuje vlasnik) | Sačuvan ID je potreban, ali nije dovoljan. Fiskalni račun ne ide kroz outbox i ne šalje se dvaput. Upit nije dokaz da dokument ne postoji. Proba kvarova u demo okruženju |
| `docs/compliance/REGULATORY-BASELINE.md` | eOtpremnica: sopstveni prenosi, „privatni“ znači obveznik PDV-a, akcizna roba, evidentiranje bez veze. Pravilnik 129/2026 je objavljen 18.12.2026. Izmena 80/2026 i zabrana rada |
| `docs/compliance/VAT-2027.md` (PR 4) | Ispravke u tabeli ispod |
| `UNKNOWN-DATA.md` | U-06: i baza otpremnica (SEO) nedostaje. U-14: L-PFR traži proveru vremena najmanje na 48 sati. U-18: dodati isteke kartica i rezervne uređaje. Nova: odobrenje za ERP, pribavljanje protokola, povraćaj posle avansa |
| `RISK-REGISTER.md` | Istek kartica; radnja bez ispravnog L-PFR-a; zabrana zbog QR koda; dupli dokument posle nejasnog ishoda; jedan API ključ za ACIS i novi sistem |
| `docs/database/README.md` | Red za `regulatory-schema.md` |
| `PROJECT-STATUS.md`, `docs/HANDOVER.md`, `docs/testing/README.md` | Stanje BATCH-0005; testovi prototipova u CI |

### Ispravke za VAT-2027.md

Izvor: [pravilnik do 129/2026](https://www.efaktura.gov.rs/tekst/11719/pravilnik-o-izmenama-i-dopunama-pef-18122026.php) (dokument 11728) i zakon do 80/2026 (11026) na zvaničnom sajtu eFaktura, i dokumenti preliminarne prijave; pročitao i potvrdio `legal-compliance-specialist`.

| Mesto | Ispravka |
|---|---|
| „Šta nije provereno“ | API za preliminarnu prijavu postoji: priprema, čitanje i analitika. Operacija predaje nije nađena |
| V-03 | Od izmena 129/2026 samo članovi 1(2), 6, 8 i 11 do 15 počinju sa periodima 2027; ostalo je na snazi od 26.12.2026. To su članovi akta o izmeni, a ne prečišćenog pravilnika |
| V-12 | Zabrana prvog evidentiranja posle 12. je u članu 28d prečišćenog teksta; rok je u 28a i u članu 4a zakona |
| Kategorije oslobođenja | U odeljak 3 idu SS sa PDV-RS-36b-4, sve Z, i O samo sa PDV-RS-61. Ostale O, kao i R, idu u odeljak 5 |
| Storno i knjižna odobrenja | Za S20 i S10 ulaze samo preko zbirne evidencije |
| Zbirna evidencija | Jedna po periodu, kao provera u SEF-u od 1.4.2026, a ne tekst pravilnika |
| Korporativne kartice | Prvo račun, pa e-faktura; dodati avanse i rok od 7 dana za javni sektor |
| Prekid rada SEF-a | Pravilo pokriva prekid poslednjeg dana roka; SEF je zatvoren od 01 do 06 h |
| V-16 | Član 20b verovatno već na snazi od 26.12.2026. (`HYPOTHESIS`) |
| V-21 | Akcizna roba od 1.1.2026. |

## Odluke

Nijedan ADR nije prihvaćen niti promenjen. Predlozi u specifikacijama nose oznaku `PROPOSED`. PR je otvoren sa nove grane sa jednim commit-om, po odluci vlasnika; zato pojedinačni commit-i po zadatku nisu vidljivi.

## Sledeći korak

Vlasnik proverava rok kartica i odgovara na pitanja iz odeljka „Prvo ovo“. Adapteri se ne pišu pre kraja Faze 2. Kada vlasnik otvori demo naloge, prva proba su ponovljeno slanje i prekid veze.
