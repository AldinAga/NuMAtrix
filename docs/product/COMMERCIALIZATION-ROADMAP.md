# Put do komercijalnog proizvoda

Prvo mora da uspe NUMANOVIĆ. Koraci nemaju datume, jer obim poslovne logike još nije izmeren. Faze razvoja su u [ROADMAP.md](../../ROADMAP.md).

| Korak | Uslov za prelazak | Kada |
|---|---|---|
| K0. Osnova | Identitet, šeme podešavanja, pravila izolacije i prototip tema (BATCH-0003) | Sada |
| K1. Jedna firma, jedan kod | Numatrix radi u produkciji, a u programu nema uslova vezanog za firmu | Faze 3 do 6 |
| K2. Druga probna firma | Izmišljena firma sa drugim brendom, modulima i lokacijama postavljena samo podešavanjima, bez nove verzije programa | Tokom faze 4 |
| K3. Pravna i poslovna priprema | Provera i zaštita žiga, prava na kod i fontove, ugovor, podrška, zaštita podataka | Pre prve ponude |
| K4. Prvi spoljni kupac | Ugovor, uvođenje, obuka i isproban izvoz podataka | Nakon K1 do K3 |
| K5. Više kupaca | Jedinstveno izdavanje verzija, licenciranje, merenje troška podrške | Nakon K4 |

## Jedinstveno izdavanje verzija

1. Svi kupci dobijaju istu verziju programa. Grane po kupcu nisu dozvoljene.
2. Verzija nosi oznaku `MAJOR.MINOR.PATCH`, beleške o izmenama i najmanju podržanu prethodnu verziju.
3. Pre nadogradnje: provera kompatibilnosti i backup čije je vraćanje provereno.
4. Migracije baze imaju redni broj i izvršavaju se redom. Izmena koja uklanja podatke ide tek u kasnijoj verziji od one koja ih prestane koristiti, da bi povratak bio moguć.
5. Brend, podešavanja, šabloni, dozvole i veze čuvaju se odvojeno od programa. Profil čuva samo razlike u odnosu na podrazumevane vrednosti, pa ih nadogradnja ne prepisuje.
6. Prvo probna okolina, zatim jedna firma, pa ostale.

## Zahtev kupca koji sistem ne podržava

Redom: podešavanje, šablon, prekidač funkcije, tačka proširenja, nova opšta funkcija za sve. Ako ništa od toga nije moguće, zahtev se odbija ili postaje spoljna integracija.
