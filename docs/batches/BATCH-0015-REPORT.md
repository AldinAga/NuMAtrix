# Izveštaj: BATCH-0015, primaoci dnevnih izveštaja iz podešavanja

**Datum:** 26.12.2026. · **Status:** isporučen, čeka pregled vlasnika

## Zaključak

Program za slanje više nema upisane primaoce. Čita spisak koji SuperAdministrator uređuje: korisnik ili mejl adresa, koji izveštaji, koje prodavnice, kojim danima i u koliko sati. Izmena važi bez ponovnog pokretanja programa. Ovo je i dalje prototip na izmišljenim podacima, koji šalje samo u test sanduče na istom računaru.

Ekran za unos nije u ovom batchu. Radi se u BATCH-0017 i koristi isti spisak.

- [Pravila spiska i slanja](../integrations/daily-reports/DELIVERY.md)
- [Prototip i komande](../../prototypes/daily-reports/README.md)

## Pravila koja su izabrana

Vlasnik je tražio polje za unos. Ova pravila su predlog i lako se menjaju:

- Novi primalac dobija izveštaje od sledećeg termina, ništa unazad.
- Druga osoba je uvek novi red.
- Kada je primalac uklonjen, isključen ili sužen, poruka koja čeka se povlači.
- Proširen izbor izveštaja važi i za zakasnele i konačne izveštaje ranijih dana.
- Slanje imena kupaca na upisanu adresu je dozvoljeno, uz upozorenje.

## Šta je provereno

| Provera | Rezultat |
|---|---|
| Testovi slanja | 87 od 87 prolazi (Linux) |
| Testovi white-label prototipa, sa novim spiskom | 184 od 184 prolazi (Linux) |
| Nezavisan pregled koda | Tri kruga sa ispravkama, zatim odobreno |
| Nezavisna bezbednosna provera | Prvi krug: dve obavezne ispravke. Drugi krug: potvrđeno za prototip na izmišljenim podacima. Kasnije izmene je pregledao samo pregled koda |

Najvažnije greške koje su pregledi našli: nova osoba u postojećem redu dobijala je ranije izveštaje sa imenima kupaca, a kratko blokiran korisnik ostajao je bez konačnog izveštaja. Obe su ispravljene i imaju test.

## Ograničenja

- Pravi server za poštu, prijava i Windows nisu isprobani.
- Prava primaoca se ne proveravaju, samo da li je korisnik aktivan. Spisak uslova pre rada sa stvarnim podacima je u [DELIVERY.md](../integrations/daily-reports/DELIVERY.md).
- Koje izveštaje ACIS danas šalje ostaje nepoznato (U-40). To ne zaustavlja razvoj.

## Sledeći korak

Povezivanje sa ekranom iz BATCH-0017.
