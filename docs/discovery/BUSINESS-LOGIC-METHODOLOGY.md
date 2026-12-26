# Metodologija rekonstrukcije poslovne logike

Cilj je specifikacija ponašanja koju korisnik može potvrditi, a test provjeriti. Cilj nije prevođenje SQL-a.

## Pet izvora, jedan zaključak

| Izvor | Šta otkriva | Ograničenje |
|---|---|---|
| Kod baze (DDL) | Formule, prioritete, izuzetke | Ne pokazuje klijenta ni upotrebu |
| Konfiguracija (`PARAMETAR`, `VRSTA_DOKUMENTA`, `KNJIZENJE_*`) | Koja je grana aktivna u firmi | Traži kopiju baze |
| Podaci | Šta se stvarno koristi i koji su rezultati | Može sadržati stare greške |
| Snimljen SQL promet klijenta na kopiji (Firebird Trace) | Logiku izvan baze i redoslijed koraka | Potreban je klijent u testnoj okolini |
| Korisnici i računovođa | Namjeru, izuzetke, zakonski razlog | Sjećanje nije potpuno |

Pravilo se smatra **potvrđenim** kada ga podržavaju najmanje dva nezavisna izvora, od kojih je jedan izmjeren rezultat. Kada se izvori ne slažu, razlika se zapisuje, a odlučuje vlasnik procesa.

## Postupak za jedan proces

1. **Ograniči.** Jedna vrsta dokumenta, jedan objekat, jedan način plaćanja.
2. **Pročitaj kod** bez komentara. Popiši parametre, tipove dokumenata i grane.
3. **Ukloni neaktivne grane** na osnovu stvarne konfiguracije. Zapiši ih, ali ih ne specificiraj.
4. **Snimi primjer** na kopiji: unos kroz stari klijent, uz trace i stanje tabela prije i poslije.
5. **Napiši pravilo** riječima i formulom, sa primjerom u brojevima.
6. **Napravi test** iz snimljenog primjera (ADR-0008).
7. **Potvrdi** sa vlasnikom procesa. Za finansije potpisuje i računovođa.

## Kartica pravila

```
ID:            BR-INV-001
Naziv:
Proces / tip dokumenta:
Pravilo:       (jednostavna rečenica i formula)
Zaokruživanje: (skala, način, trenutak)
Parametri:     (ID, vrijednost u firmi, učinak)
Dokazi:        (objekat u bazi, trace, primjer, osoba)
Primjer:       (ulaz → očekivani rezultat)
Propis:        (ako postoji)
Status:        HYPOTHESIS | VERIFIED | odbačeno
Odluka:        zadržati | ispraviti | ukinuti, ko i kada
```

Prefiksi: `INV` zalihe, `PRC` cijene, `DOC` dokumenti, `FIN` finansije, `TAX` porezi, `POS` maloprodaja, `PRD` proizvodnja, `PAY` zarade. Nabavka i reklamacije nemaju svoj prefiks: nabavka koristi opseg `BR-DOC-100` do `199`, a reklamacije `BR-DOC-200` do `299`.

## Prioritet

Prvo ono što istovremeno ima visok finansijski uticaj, čestu upotrebu i nejasno ponašanje. Pravila koja se ne koriste u posljednje dvije godine predlažu se za ukidanje.

## Pravna granica

Posmatranje rada, čitanje vlastitih podataka i opis ponašanja su osnova rada. Dekompilacija klijenta se **ne radi** bez pisanog mišljenja pravnika i uvida u ugovor. Tekst procedura se ne prepisuje u novi kod.
