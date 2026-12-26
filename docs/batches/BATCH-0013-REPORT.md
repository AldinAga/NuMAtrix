# Izveštaj: BATCH-0013, veza sa sajtom numanovic.com

**Datum:** 26.12.2026. · **Status:** isporučen, čeka pregled vlasnika · **Zavisi od:** PR 13 (objedinjeni paketi 0002 do 0011)

## Zaključak

Veza je opisana i isprobana na lokalnoj zameni za prodavnicu, sa izmišljenim podacima. Na pregledanim javnim stranama sajta **nema korpe**: kupac zove salon ili šalje upit. Zato je predlog da se prvo povežu samo cene i dostupnost, a porudžbine tek ako vlasnik želi prodaju preko sajta. Prava veza je po planu tek posle Faze 4. Ništa nije slato na pravi sajt niti je iko pokušao prijavu.

## Isporučeno

- [Specifikacija](../integrations/web-shop/SPEC.md): artikli, cene, zalihe, porudžbine, kupci, statusi, kvarovi, faze uvođenja
- [Pitanja za vlasnika, pravnika i računovođu](../integrations/web-shop/PITANJA.md)
- [ADR-0026](../adr/0026-sales-channel-adapter.md), predlog
- [Lokalna zamena za prodavnicu i testovi](../../prototypes/mock-shop/README.md)

## Glavni nalazi

| Nalaz | Posledica |
|---|---|
| Zvanično uputstvo ne opisuje ponovno slanje poruke koja nije stigla, a posle uzastopnih grešaka slanje se gasi. Dva zvanična teksta navode različit broj: pet i sedam | ERP sam čita porudžbine; poruke sa sajta su samo ubrzanje |
| Prodavnica ne nudi izmenu pod uslovom „samo ako se nije promenilo" | Zaliha može biti pogrešna jedan ciklus, pa se poslednji komad može prodati dvaput. Bez korpe ovaj problem ne postoji |
| Povraćaj novca kroz WooCommerce je podrazumevano uključen kada se povraćaj upiše programski | Veza nikada ne upisuje povraćaj |
| Izbor cene u ACIS-u završava nulom kada ništa ne nađe (BR-PRC-001) | Nulta cena se ne objavljuje, velika promena čeka čoveka |
| ACIS ima tabele za web porudžbine, bez cene i bez plaćanja; brojači su im na nuli | Verovatno nisu korišćene; ne prenositi ih u novi model |
| Precrtana cena kod sniženja je zakonski pojam: najniža u 30 dana pre početka sniženja | Pitanje za pravnika (U-64); ERP mora da pamti ponuđene cene |

## Provere

PROVERE

## Ograničenja

- Verzija prodavnice, dodaci, izgled i zaštita na hostingu pravog sajta nisu poznati (U-60).
- Javne strane su čitane kao tekst; dugme koje iscrtava skript moglo je da ostane neprimećeno.
- Artikli sa varijantama, setovi i kuponi nisu isprobani.

## Potrebno od vlasnika

Prvih šest pitanja u [PITANJA](../integrations/web-shop/PITANJA.md). Najvažnije je prvo: katalog sa upitom, ili prodaja preko sajta.

## Sledeće

Poređenje šifara i cena na probnoj kopiji sajta, samo čitanjem. To je faza 0 iz specifikacije.
