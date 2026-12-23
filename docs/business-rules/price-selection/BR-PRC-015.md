# BR-PRC-015: Redosled izvora ulazne cene

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-015 |
| Proces / tip dokumenta | Ulaz; tipovi po listi u okidačima `*_CENA_TARIFA` |
| Parametri | 79, 171, 172 (cenovnik); 122, 159, 170 (akcija) |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Odlučuje vlasnik. |

## Pravilo

Traži se prodajna cena za ulazni red:

1. Ulazna akcija (BR-PRC-016).
2. Cenovnik: samo `CENA_*`, najnoviji po datumu. Cenovnik kupca, rang i objekat kupca se ne koriste.
3. Prodajna cena iz stanja.

Prelaz sa koraka 1 na 2, pa na 3, zavisi od **bruto** cene akcije, jer su neto i bruto zamenjeni (D-13). Ako je bruto cena akcije NULL ili 0, cena akcije se odbacuje i kada je neto uneta. Rabat iz akcije ostaje.

Cenovnik na ulazu **nema uslov datuma**. Cenovnik sa budućim datumom već važi.
Vraćaju se i prosečna i poslednja nabavna i fakturna cena. Pravilo od 75 % je isto kao u BR-PRC-014, uz dodatni uslov: ako je količina na stanju negativna, uzima se poslednja cena. Oznake objekta se ne čitaju.

## Zaokruživanje

Kao BR-PRC-010 i 014.

## Dokazi

`P_IZRAC_CENU_ZA_ULAZ`, linije 131–133 i 335–337: akcija; 181–210 i 385–414: cenovnik; 138 i 342: uslov prelaza; 240–288 i 444–490: stanje; 508–551: izbor nabavne i fakturne.

## Primer

Datum dokumenta 15.06.2025, jedini cenovnik je od 01.07.2025 sa cenom 100, stanje 200.

| Smer | Neto |
|---|---|
| Ulaz | **100,0000** |
| Izlaz (BR-PRC-008) | 200,0000 |

Akcija neto 100, bruto 0, cenovnik 150: ulaz dobija **150,0000**, a ne 100 (izvedeno čitanjem linija 138 i 342).

## Test koji potvrđuje pravilo na kopiji

Napraviti cenovnik sa sutrašnjim datumom i uneti ulaz danas.

## Napomene i sumnje

Sumnja D-14.
