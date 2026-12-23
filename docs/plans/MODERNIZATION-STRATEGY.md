# Strategija postepene modernizacije

## Pristup

Zamjena tok po tok ("strangler"). ACIS ostaje u radu dok svaki tok u novom sistemu ne dokaže paritet. Nema jednokratnog prelaska.

## Koraci

| Korak | ACIS | Novi sistem | Povratak |
|---|---|---|---|
| 0. Stabilizacija | Radi kao danas | Ne postoji. Provjereni backup, izolacija starih servera, PDV 2027. | Nije potreban |
| 1. Ogledalo | Jedini piše | Čita jednosmjernu kopiju, prikazuje zalihe i kartice | Ugasiti novi sistem |
| 2. Sjena | Jedini piše | Računa isti rezultat paralelno i poredi, bez posljedica | Ugasiti novi sistem |
| 3. Pilot | Piše sve osim jednog toka u jednom objektu | Piše taj tok, ACIS dobija rezultat | Unos se vraća u ACIS, dokumenti se prenose po provjerenoj listi |
| 4. Širenje | Sve manje tokova | Objekat po objekat, tok po tok | Po objektu |
| 5. Gašenje | Arhiva samo za čitanje | Jedini sistem | Do isteka dogovorenog perioda |

## Pravila

1. **Čitanje iz ACIS-a ne smije ga usporiti.** Izvor je replika ili vraćena kopija, a ne direktan upit na produkciji. Način preuzimanja dogovara se sa administratorom i Art Computerom.
2. **U ACIS bazu se ne piše mimo ACIS-a.** Trigeri i klijent imaju pravila koja nisu vidljiva. Za korak 3 potreban je podržan uvoz ili premještanje cijelog zatvorenog toka.
3. **Dnevno usaglašavanje** količina, vrijednosti, broja dokumenata i PDV-a. Neobjašnjena razlika zaustavlja širenje.
4. **Prelazak na granici perioda**, najbolje na početku mjeseca, uz računovođu. Kraj godine i PDV rokovi su zabranjeni termini.
5. **Fiskalni račun izdaje samo jedan sistem** za dati prostor i uređaj.
6. **Istorija se ne prepravlja.** Stari dokumenti ostaju kakvi jesu; popravke su novi, označeni zapisi.

## Prvi kandidat za pisanje

Izabrati nakon faze 2. Dobar kandidat ima malo veza, nizak finansijski rizik i jasnog vlasnika, npr. popis u jednom magacinu ili priprema narudžbi. Prodaja na kasi, zarade i glavna knjiga **nisu** dobri prvi kandidati.

## Migracija podataka

Redoslijed: šifarnici, partneri i artikli, početna stanja, otvorene stavke, pa istorija. Posebno provjeriti:

- WIN1250 u UTF-8, uključujući ranije pogrešno konvertovane tekstove
- vrijednosti 0 umjesto NULL u kolonama `_ID`: domen `DN_ID_NULL` ima podrazumijevanu vrijednost 0
- decimalnu preciznost i zbirove
- veze bez stranog ključa i duple brojeve dokumenata
- godišnje baze, ako postoje, i iste ID-jeve u različitim godinama

Svaka probna migracija ima kontrolne zbirove po objektu, kontu i mjesecu, i ponovljiva je od nule.

## Alternativa koju vrijedi zatražiti

Ponuda Art Computera za noviju verziju, uvoz podataka i podršku. Čak i ako se odbije, daje mjerilo troška i pokazuje da li postoji podržan način razmjene podataka.
