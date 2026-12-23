# Strategija licenciranja

**Stanje:** pripremljena je samo tačka proširenja. Licenciranje se ne razvija dok vlasnik ne odobri poslovni model. Odluka: [ADR-0016](../adr/0016-module-activation-and-licensing.md).

## Nepromenljiva pravila

1. Problem sa licencom nikada ne briše, ne šifruje i ne zaključava podatke firme.
2. Čitanje, štampa i izvoz svih podataka rade i bez važeće licence.
3. Započeta radnja se uvek završava. Licenca se proverava pre nove radnje, nikad usred knjiženja.
4. Zakonske obaveze imaju prednost: ispravka i storno izdatog dokumenta i slanje dospelih prijava moraju ostati mogući.
5. Nema skrivenog isključivanja na daljinu.

Prototip testom `Licence_problem_never_blocks_reading_or_export` potvrđuje samo da čitanje i izvoz prolaze proveru i bez licence. Sve ostalo, uključujući pravilo 1, zahtevi su za kasniju izradu.

## Šta mora da bude moguće

| Model | Šta se proverava |
|---|---|
| Po firmi, trajno ili pretplata | Firma i rok |
| Po modulu | Spisak modula |
| Po korisniku | Broj aktivnih korisnika |
| Po lokaciji | Broj lokacija |
| Probna okolina | Rok i vidljiva oznaka „PROBNO“ |
| Bez interneta | Potpisan fajl sa rokom, proveren javnim ključem |

Sve to pokriva jedno pitanje koje server postavlja: „sme li ova firma da pravi nove unose u ovom modulu?“ (`IEntitlements.MayWrite`). Trenutni odgovor je uvek „da“.

## Predlog ponašanja po isteku (nije odobreno)

Upozorenje pre isteka, zatim period odlaganja sa punim radom, pa samo čitanje i izvoz. Dužinu svakog koraka određuje vlasnik uz ugovor.

## Odluke koje nedostaju

Model naplate, cena, trajanje odlaganja, ko izdaje licence, uslovi podrške i ko odgovara za usklađenost sa propisima kod kupca.
