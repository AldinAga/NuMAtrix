# BR-PRC-069: Ulazni PDV u redu

- **Proces / tip dokumenta:** `KALKULACIJA`, `KALKULACIJA_DVA`, `POPIS`, `NIVELACIJA`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Osnovica na ulazu:

- bez carine i troška za PDV: `FAK_VRED_BEZ_P` − zbir pet rabata;
- inače: carinska osnovica + carina + trošak za PDV (BR-PRC-064);
- firma nije u PDV-u, ili dobavljač nije u PDV-u a nije ulaz iz magacina: osnovica 0.

`PLACENI_PDVi` = R4(osnovica × ulazna stopa i / 100). Ako je dobavljač poljoprivrednik u smislu rutine: stope 1–3 su 0, a `PLACENI_PDV_POLJOP` = R4(osnovica × poljoprivredna stopa / 100); važi samo ako je dobavljač označen i kao u PDV-u.

U popisu i nivelaciji osnovica je `NAB_VRED_BEZ_P`, sa stopama prodajne tarife.

## Zaokruživanje
R4, bez prethodnog zaokruživanja osnovice (razlika prema BR-PRC-057).

## Parametri
Nema parametara.

## Primer
q = 10, fakturna 83.3333, st = 20, bez rabata: osnovica 833.3330, `PLACENI_PDV1` = 166.6666. Fakturna 100, rabati 10 % i 5 %: osnovica 855.0000, `PLACENI_PDV1` = 171.0000.

## Dokazi
`P_IZRAC_PLAC_PDV` 18–58; `KALKULACIJA` 947–987; `KALKULACIJA_DVA` 524–544; `POPIS` 319–325; `NIVELACIJA` 208–215. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji uporediti zbir `PLACENI_PDV_ZBIRNO` po kalkulaciji sa PDV-om sa ulazne fakture.

## Sumnja na grešku u postojećem kodu
U test okruženju dobavljač poljoprivrednik koji nije označen kao u PDV-u dobija PDV nadoknadu 0. Kako su takvi dobavljači označeni u firmi: UNKNOWN.
