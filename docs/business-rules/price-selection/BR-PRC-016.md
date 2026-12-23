# BR-PRC-016: Ulazna akcija

| Polje | Vrednost |
|---|---|
| ID | BR-PRC-016 |
| Proces / tip dokumenta | Ulaz |
| Parametri | 122, 159, 170 |
| Propis | Nije utvrđen u ovom zadatku. |
| Status | HYPOTHESIS |
| Odluka | Predlog: ispraviti. Odlučuje vlasnik. |

## Pravilo

Nivoi:

- 170 = 1: INT(1) za interne, inače PP(1), PPG(1); firma(1); zatim INT 2–5 ili PP 2–5, PPG 2–5; firma 2–5.
- 170 = 0: isti nosioci, vrste 1–5 redom. Interni dokument uz 159 = 1 preskače firmu.
- Vrsta 5 znači „svi artikli“ (bez ključa).

Traženje staje kada **neto cena** ili rabat **nije NULL**; sama bruto cena ga ne zaustavlja. Akcija sa samim nulama zato zaustavlja traženje.
Akcija važi po datumu i satu servera, kao u BR-PRC-004. Na nivou se uzima samo najnovija akcija (`DATUM` opadajuće, jedan red). Od pet rabata koristi se samo prvi. Pragovi količine se ne proveravaju.
Kada je 122 = 1, uslov se ne čita iz zaglavlja: postavlja se na uslov 2 i smatra ispunjenim. Akcija sa `AKCIJA_USLOV_ID` = 2 zato važi za svaki način plaćanja.

## Zaokruživanje

Preračun valute: samo bruto se množi kursom; zaokruživanje na 4 decimale.

## Dokazi

- `P_NADJI_CENU_ULAZ`, linije 95–223.
- `P_NADJI_CENU_ULAZ_PP`, linije 98–100: stalne vrednosti; 141–331: jedan red; 340–353 i 1125–1138: valuta.
- `P_NADJI_CENU_ULAZ_PP_GRUPA`: telo je prazno.
- `P_IZRAC_CENU_ZA_ULAZ`, linije 131–133 i 335–337: prijem rezultata zamenjenim redosledom.

## Primer

| Akcija | Neto | Bruto | Rabat |
|---|---|---|---|
| PP neto 100, bruto 120, rabat 5 %, rabat 2 = 3 % | **120,0000** | **100,0000** | 5,00 (rabat 2 = 0) |
| Strana valuta, neto 100, bruto 120, kurs 117,2 | **14.064,0000** | **100,0000** | 0 |
| PPG rabat 5 % | iz stanja | iz stanja | **0** |
| PP sa nulama; firma rabat 5 % | iz stanja | iz stanja | **0** |
| 122 = 1, plaćanje 3: uslov 2 daje 12 %, opšta 5 % | iz stanja | iz stanja | **12,00** |

## Test koji potvrđuje pravilo na kopiji

Prebrojati redove u `AKCIJA_ULAZ_DNEVNIK` sa cenom većom od nule. Ako postoje, ponoviti prvi red na kopiji.

## Napomene i sumnje

Za prelaz na cenovnik videti BR-PRC-015. Sumnje D-13, D-15, D-16 i D-17.
