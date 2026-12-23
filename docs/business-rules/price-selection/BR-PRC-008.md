# BR-PRC-008: Izbor cenovnika i ranga cene

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-008 |
| Proces / tip dokumenta | Izlaz |
| Parametri | 171, 172, 186 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: zadržati. Odlučuje vlasnik posle merenja na kopiji. |

## Pravilo

1. Određuju se cenovnik i rang kupca:
   - ako je 186 = 1 i dokument ima objekat kupca: prvo `PP_OBJEKAT_CENOVNIK` (objekat kupca + objekat), pa `PP_OBJEKAT.CENOVNIK`; rang je iz `PP_OBJEKAT`;
   - inače, ili ako je rezultat 0: `POSLOVNI_PARTNER.CENOVNIK_ID` i `RANG_CENE_U_CENOVNIKU`.
2. Ako kupac ima cenovnik, traži se samo u njemu. Ako nema, u svim cenovnicima objekta.
3. Uslovi: `DATUM` ≤ datum dokumenta, `NE_KORISTITI_SE_U_DOKUMENTU` = 0, isti `ZA_ARTIKAL_POD` i `ARTIKAL_POD_ID`.
4. Redosled: datum opadajuće, zatim broj cenovnika opadajuće; uzima se prvi.
5. Rang bira kolone: 2 → `CENA_2_*`, 3 → `CENA_3_*`, 0, manje od 0 ili NULL → `CENA_*`.

Rang 1 i svaki rang veći od 3 ne čitaju nijednu cenu. Tada važi cena iz stanja.
Ako artikal nije u cenovniku kupca, opšti cenovnik se **ne** gleda.

## Zaokruživanje

Cene su NUMERIC(17,4).

## Dokazi

- `P_IZRAC_CENU_ZA_IZLAZ`, linije 143–182 i 635–674: cenovnik i rang.
- Linije 197–219 i 688–710: prethodna provera postojanja, bez datuma i cenovnika kupca.
- Linije 220–503 i 711–994: čitanje cene.

## Primer

Cenovnik 1: 100 / 90 / 80 (rang 0 / 2 / 3). Stanje: 200.

| Slučaj | Neto |
|---|---|
| Rang 0 | 100,0000 |
| Rang 1 | 200,0000 |
| Rang 2 | 90,0000 |
| Rang 3 | 80,0000 |
| Kupac ima cenovnik u kom nema artikla | 200,0000 |
| Dva cenovnika istog datuma, brojevi 1 (100) i 2 (110) | 110,0000 |
| Jedini cenovnik je od budućeg datuma | 200,0000 |

## Test koji potvrđuje pravilo na kopiji

Prebrojati partnere i objekte sa rangom različitim od 0, 2 i 3. Za jednog uneti red i proveriti da li cena dolazi iz stanja.

## Napomene i sumnje

Rang 1 je sumnja D-08. Značenje ranga nije opisano u DDL-u.
