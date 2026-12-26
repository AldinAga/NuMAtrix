# Izveštaj: BATCH-0016, putni nalozi

**Datum:** 26.12.2026. · **Status:** isporučen, čeka ocenu vlasnika

## Zaključak

U prototipu Numatrixa sada može da se napiše putni nalog, odobri, obračuna i prikaže za štampu. Isto važi za nalog za vozilo sa vožnjama i kilometražom. Svi ljudi, mesta, vozila i iznosi su izmišljeni. Slike, uputstvo, propisi i pitanja: [PUTNI-NALOZI.md](../ux/PUTNI-NALOZI.md).

Ovo je prototip za razgovor, a ne početak produkcijske aplikacije (ADR-0001).

## Šta je utvrđeno o propisima

- Uredba o naknadi troškova važi za državne službenike. Za firmu je samo uzor, dok računovođa ne da akt firme.
- Nalog za vozilo nije obavezan za putničko vozilo firme koje vozi za sopstvene potrebe. Za kombi i kamion obaveza nije nađena, ali nije ni potvrđeno da je nema.
- Dnevnica od 3.471 RSD je neoporezivi iznos iz poreskog zakona, a ne propisana dnevnica firme.

## Provere

Na Linuxu, ekrani kroz Wine. Na Windowsu ih GitHub pokreće pri svakoj izmeni PR-a.

| Provera | Rezultat |
|---|---|
| Računanje i pravila, sa ranijim testovima biblioteka | 181 od 181 |
| Ekrani: rad, izgled i ponašanje, u oba brenda, obe teme i oba jezika | 115 od 115 |
| Nezavisan pregled koda i slika | Tri kruga: prva dva su odbila, treći je prihvatio |
| Nezavisna provera propisa | Dva kruga; u drugom je ostala jedna netačna rečenica, koja je ispravljena predloženim tekstom |

Pregledi su našli greške koje su ispravljene. Najvažnije:

- preveliki iznos ili daleki datum je rušio ekran;
- vožnja preko ponoći nije mogla da se upiše;
- pogrešna kilometraža je ostajala zauvek i blokirala vozilo;
- dva preklopljena puta iste osobe su računala dnevnicu dvaput;
- upisana vožnja je mogla da se izgubi bez pitanja.

Dva sitnija nalaza trećeg kruga ispravio je i proverio autor, bez četvrtog kruga.

## Ograničenja

- Prazan obrazac firme i njen akt o dnevnicama nisu dostavljeni.
- Program još niko od zaposlenih nije isprobao, niti je pogledan na pravom Windows računaru.
- Propisi su čitani na Paragrafu, a ne u Službenom glasniku.
- Posao je uradila glavna sesija; pregled su radili zasebni subagenti.
- Šta prototip nema: [spisak](../ux/PUTNI-NALOZI.md#čega-nema).

## Rizik

Pravila za državne službenike mogu da se uzmu kao pravila firme (`R-55`). Zato na obračunu piše da ih potvrđuje računovođa.

## Sledeći korak

Vlasnik odgovara na četiri pitanja, a računovođa na šest (`U-75`). Posle toga se dodaju pravila firme i, ako treba, inostranstvo i sopstveni automobil.
