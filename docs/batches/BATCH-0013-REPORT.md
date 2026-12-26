# Izveštaj: BATCH-0013, veza sa sajtom numanovic.com

**Datum:** 26.12.2026. · **Status:** isporučen, čeka pregled vlasnika

## Zaključak

Veza je opisana i isprobana sa izmišljenim podacima: na lokalnoj zameni za prodavnicu i na pravom WooCommerce-u 11.4.1, instaliranom samo za probu. Na pregledanim javnim stranama sajta **nema korpe**: kupac zove salon ili šalje upit. Zato je predlog da se prvo povežu samo cene i dostupnost, a porudžbine tek ako vlasnik želi prodaju preko sajta. Prava veza je po planu tek posle Faze 4. Ništa nije slato na pravi sajt niti je iko pokušao prijavu.

## Isporučeno

- [Specifikacija](../integrations/web-shop/SPEC.md): artikli, cene, zalihe, porudžbine, kupci, statusi, kvarovi, faze uvođenja
- [Pitanja za vlasnika, pravnika i računovođu](../integrations/web-shop/PITANJA.md)
- [ADR-0026](../adr/0026-sales-channel-adapter.md), predlog
- [Lokalna zamena za prodavnicu i testovi](../../prototypes/mock-shop/README.md)

## Glavni nalazi

| Nalaz | Posledica |
|---|---|
| Zvanično uputstvo ne opisuje ponovno slanje poruke koja nije stigla, a posle uzastopnih grešaka slanje se gasi. Dva zvanična teksta navode različit broj, pet i sedam; programski kod verzije 11.4.1 gasi ga posle sedme | ERP sam čita porudžbine; poruke sa sajta su samo ubrzanje |
| Prodavnica ne nudi izmenu pod uslovom „samo ako se nije promenilo" | Zaliha može biti pogrešna jedan ciklus, pa se poslednji komad može prodati dvaput. Bez korpe ovaj problem ne postoji |
| Povraćaj novca kroz WooCommerce je podrazumevano uključen kada se povraćaj upiše programski | Veza nikada ne upisuje povraćaj |
| Izbor cene u ACIS-u završava nulom kada ništa ne nađe (BR-PRC-001) | Nulta cena se ne objavljuje, velika promena čeka čoveka |
| ACIS ima tabele za web porudžbine, bez cene i bez plaćanja; brojači su im na nuli | Verovatno nisu korišćene; ne prenositi ih u novi model |
| Precrtana cena kod sniženja je zakonski pojam: najniža u 30 dana pre početka sniženja | Pitanje za pravnika (U-64); ERP mora da pamti ponuđene cene |

## Provere

| Provera | Rezultat |
|---|---|
| Imenovani slučajevi na lokalnoj zameni: duple, izgubljene i zakasnele poruke, prekid rada, vraćanje iz kopije, ručne izmene | 120 testova, svi prolaze |
| Nasumični tokovi na lokalnoj zameni | 60 stalnih, i 380 dodatnih tokom izrade, bez razlike |
| Pravi WooCommerce 11.4.1, lokalno, prazna instalacija | Zamena posle tri ispravke odgovara isto na sva pitanja probe; tri nasumična toka sa izgubljenim porukama, bez razlike u zalihama, cenama i porudžbinama |
| Nezavisni pregled koda i nezavisna provera novca i zaliha | Prva tri kruga tražila su ispravke, posle poslednje su oba pregledača prihvatila klijenta. Uputstvo, izmene zamene i `real_run.py` nastali posle probe na pravom WooCommerce-u nisu ponovo pregledani |

## Ograničenja

- Verzija prodavnice, dodaci, izgled i zaštita na hostingu pravog sajta nisu poznati (U-60).
- Javne strane su čitane kao tekst; dugme koje iscrtava skript moglo je da ostane neprimećeno.
- Proba na pravom WooCommerce-u bila je bez dodataka, bez PDV-a u prodavnici i sa malo podataka. Brzina i opterećenje nisu mereni.
- Artikli sa varijantama, setovi i kuponi nisu isprobani.

## Potrebno od vlasnika

Pitanja 2, 4 i 6 u [PITANJA](../integrations/web-shop/PITANJA.md): upiti danas, zaliha i cena za sajt, probna kopija sajta. Vlasnik je 26.12.2026. odgovorio: sajt ostaje katalog sa upitom, šifre su iste kao u ACIS-u, a posle povezivanja cene se menjaju samo u ERP-u.

## Sledeće

Poređenje šifara i cena na probnoj kopiji sajta, samo čitanjem. To je faza 0 iz specifikacije.
