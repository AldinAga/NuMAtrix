# Izveštaj: BATCH-0017, dozvole, popusti i primaoci izveštaja

**Datum:** 26.12.2026. · **Status:** isporučen, čeka ocenu vlasnika

## Zaključak

Odgovori vlasnika od 26.12.2026. sada se vide na ekranima prototipa. Novo je:

- **Upiti za popust.** Šef salona i menadžer maloprodaje daju do 5% sami. Sve ostalo ide direktoru ili zameniku, koji vidi celu korpu i stvarne iznose.
- **Isporuka.** Roba kreće kad je plaćeno najmanje 30%. Ostatak se plaća pri predaji, osim ako ugovor kaže drugačije.
- **Korisnici i dozvole.** SuperAdministrator uključuje i isključuje dozvole po korisniku, u paketu ili pojedinačno.
- **Primaoci izveštaja.** U podešavanjima se unose mejlovi ili korisnici, izveštaji, prodavnice, dani i vreme.
- **Količinski popust** sa sajta firme računa se sam, samo u beogradskim salonima, i ne sabira se sa upisanim (vlasnik, 26.12.2026).

Slike, uputstvo, osnov svakog pravila i pitanja: [SVAKODNEVNI-RAD.md](../ux/SVAKODNEVNI-RAD.md). Podaci su izmišljeni. Prototip nema bazu firme, fiskalnu vezu, lozinku ni slanje pošte.

## Zavisnosti

Spisak primalaca je iz BATCH-0015 (PR 18), koji mora biti spojen pre ovog ili zajedno sa njim. BATCH-0016 (putni nalozi) menja iste datoteke prototipa: ko se spaja drugi, ponavlja testove ekrana.

## Provere

Na Linuxu, kroz Wine. Na Windowsu ih GitHub pokreće pri svakoj izmeni PR-a.

| Provera | Rezultat |
|---|---|
| Računanje, dozvole i ostale biblioteke | 215 od 215 |
| Rad na ekranima: kucanje, tasteri, dugmad | 31 od 31 |
| Izgled: svaka stranica, oba brenda, obe teme, oba jezika, dve veličine prozora | 22 od 22 |
| Ponašanje ranijih ekrana | 63 od 63 |
| Nezavisan pregled koda i slika | Dva kruga. Prvi je tražio ispravke, a drugi je prihvatio prototip za pokazivanje vlasniku |

Pregled je našao tri greške zbog kojih prototip nije bio za pokazivanje. Ispravljene su i imaju test:

- korpa je nestajala ako prodavac nema dozvolu za narudžbine;
- prodavac je mogao da otvori primere dokumenata sa nabavnim cenama i zaradama;
- direktor je video pogrešan iznos kad važi i količinski popust.

Ispravljeno je i šest sitnijih nalaza. Drugi krug je našao da se odobrenje dato za veliku korpu moglo iskoristiti samo za jeftin deo. Sada važi samo za celu prikazanu korpu. Tu ispravku i dve sitnije proverio je autor testovima, bez trećeg kruga. Bez novog pregleda je i ograničenje količinskog popusta na beogradske salone, uneto posle odgovora vlasnika.

## Ograničenja

- Odobren popust nema rok i nije vezan za kupca. Važi i ako je onaj ko ga je dao kasnije blokiran.
- Povraćaj traži odobrenje, ali ekran za povraćaj ne postoji.
- Čekovi i kredit su samo dogovor u narudžbini, ne i način uplate. Broj rata se ne vodi.
- Dozvole su prekidači sa dva položaja. Predlog iz BATCH-0010 ima treći položaj, „kao u paketu“; o tome se odlučuje pre pravog programa.
- `config/defaults/company.json` nije menjan: tamo je granica popusta još prazna, a prodaja u minus zabranjena.
- Posao je uradila glavna sesija; navedeni agenti nisu pokretani, osim recenzenta.

## Rizik

R-60: dozvole u prototipu nisu zaštita.

## Sledeći korak

Proba sa prodavcem i šefom salona, pa odgovori na U-36 i U-80. Sledeći predlog: povraćaj sa upitom, prijem robe i prenos između objekata.
