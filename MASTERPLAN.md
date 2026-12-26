# NexORIS ERP: Masterplan v2.1

Kanonska verzija. Promene su navedene na kraju.

## Cilj

1. Razviti NexORIS kao ERP platformu koju mogu koristiti različite firme, iz jednog koda.
2. Kroz prvo izdanje, Numatrix, u firmi NUMANOVIĆ postepeno zameniti ACIS, uz očuvanje kontinuiteta rada, finansijske tačnosti, istorijskih podataka, poslovne logike i zakonske usklađenosti.

## Zahtjevi vlasnika

1. Nativna Windows desktop aplikacija, ne ERP u browseru.
2. Najveće performanse, pouzdanost, sigurnost i lakoća održavanja.
3. Očuvani i provjereni tokovi: računovodstvo, zalihe, veleprodaja, maloprodaja, nabavka, prodaja, zarade i finansije.
4. Zvanični fiskalni API (ESIR, L-PFR, smart kartica) i zvanični SEF API.
5. Automatski dnevni izvještaji, PDF, štampa i zakazano slanje e-poštom.
6. Kasnije WooCommerce integracija sa numanovic.com.
7. Izbor tehnologije na osnovu dokaza i mjerenja.
8. Jedan kod za sve firme: razlike su u podešavanjima, brendu, šablonima i paketu propisa države, bez posebnih verzija ([ADR-0012](docs/adr/0012-product-identity-and-single-codebase.md)).
9. Podaci svake firme su odvojeni, a to proverava server.
10. Modularni monolit sa centralnim backendom, osim ako mjerenja opravdaju drugačije.
11. Bez prekida rada postojećeg ERP-a.

## Principi

- **Dokaz prije dizajna.** Svaka tvrdnja nosi oznaku iz [AGENTS.md](AGENTS.md).
- **Paritet se dokazuje.** Novi modul je ispravan kada na istim ulazima daje isti rezultat kao ACIS, ili kada je razlika objašnjena i odobrena.
- **Jedan vlasnik podatka.** Za svaku poslovnu činjenicu u svakom trenutku piše samo jedan sistem.
- **Povratak je uvijek moguć.** Svaki korak ima isproban plan povratka prije puštanja.
- **Zakon ima prednost nad paritetom.** Ponašanje starog sistema koje nije usklađeno sa propisom ne prenosi se; o njemu odlučuju vlasnik i računovođa.
- **Prvo jedna firma koja radi.** Platforma se priprema u granicama koje ne odlažu zamenu ACIS-a. Druga firma dolazi posle dokazanog rada u prvoj.

## Izvan obima do odobrenja

Produkcijski kod, izmjene produkcijskog servera i baza, te stvarno slanje na SEF ili fiskalni sistem.

## Izvršenje

Faze i uslovi prelaska su u [ROADMAP.md](ROADMAP.md), a način postepene zamjene u [strategiji modernizacije](docs/plans/MODERNIZATION-STRATEGY.md).

## Razlike u odnosu na v2.0

Proizvod je dobio ime NexORIS i postao platforma za više firmi, sa Numatrixom kao prvim izdanjem. Zahtevi 8 i 9 i poslednji princip su novi. Faze, blokade i pravila pariteta nisu promenjeni.

## Razlike između v1.1 i v2.0

| Tema | v1.1 | v2.0 | Razlog |
|---|---|---|---|
| Klijent | "web klijent" | Nativna Windows aplikacija | v1.1 je bio u suprotnosti sa zahtjevom vlasnika |
| Pilot | Artikli i zalihe, zatim prodaja | Prvo samo čitanje i poređenje, pisanje tek nakon dokazanog pariteta | Dio obračuna zaliha je u starom klijentu, vidi [reviziju](docs/discovery/KNOWLEDGE-AUDIT.md) |
| Propisi | Provjeriti prije implementacije | Stalni registar sa rokovima | Novi PDV režim počinje 1.1.2027. |
| Offline rad poslovnica | Nije pomenut | Otvoreno arhitektonsko pitanje | Baza sadrži mehanizam sinhronizacije između lokacija |
