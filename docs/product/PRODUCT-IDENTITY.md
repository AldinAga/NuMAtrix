# Identitet proizvoda

Izvor: zahtev vlasnika od 23.12.2026. Odluka: [ADR-0012](../adr/0012-product-identity-and-single-codebase.md).

| Naziv | Šta je | Gde se koristi |
|---|---|---|
| **NexORIS** (NexORIS ERP) | Samostalna ERP platforma za više firmi | Proizvod, kod, tehnička dokumentacija |
| **Numatrix** | Prvo prilagođeno izdanje, bez NexORIS oznaka na ekranima i dokumentima | Ono što vide korisnici u firmi NUMANOVIĆ |
| **NUMANOVIĆ** | Prva firma koja uvodi sistem | Podaci i podešavanja firme |
| **ACIS** | Postojeći ERP koji se analizira i postepeno zamenjuje | Samo kao naziv starog sistema |

## Pravila

- Velika i mala slova su obavezna: `NexORIS`, `Numatrix`, `NUMANOVIĆ`. Provera brendinga odbija drugačije napisane nazive.
- NexORIS nije proizvod firme Art Computer, nije nadogradnja ACIS-a i nije povezan sa njima. To se ne sme ni nagovestiti.
- U kodu je koren imena uvek `NexORIS` (na primer `NexORIS.Core`). `Numatrix` i `NUMANOVIĆ` postoje samo u `config/` i `assets/`, ne u programu.
- Objekti stare baze, izvorni eksporti i nalazi o ACIS-u zadržavaju stare nazive.

## Slogani

- Enterprise Intelligence
- Celokupno poslovanje. Jedan sistem.

## Šta je preimenovano, a šta nije

| Referenca | Postupak |
|---|---|
| „ACIS Next Gen“ u naslovu README-a i definiciji orkestratora | Zamenjeno sa NexORIS |
| „ACIS“ u analizama, katalogu, alatima, ADR-0001 do 0011 i izveštajima | Ostaje, jer označava stari sistem ili istorijski zapis |
| GitHub repozitorijum | Vlasnik ga je nazvao `NuMAtrix`. To je naziv repozitorijuma, ne proizvoda |
| Lokalni folder `ACIS` i `acis-next-gen` | Ostaje dok vlasnik ne odluči drugačije |
