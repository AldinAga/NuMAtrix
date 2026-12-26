# BR-DOC-200: Veza povraćaja sa prvobitnom prodajom

- **Proces / tip dokumenta:** povraćaj kupca, tip 4 (konačni i početni skup)
- **Status:** HYPOTHESIS (kod pročitan; primer izvršen na praznoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan; pitanja su u [PITANJA](../PITANJA-BATCH-0006.md)
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Veza se može upisati na tri mesta. Nijedno nije obavezno (izvršeno) i nijedno nije na nivou stavke (pročitano).

   | Mesto | Šta upisuje | Provera u bazi |
   |---|---|---|
   | `ZAGLAVLJE.ZAGLAVLJE_ID` | jedan izvorni dokument; 0 = nema veze | nema stranog ključa; prolazi i broj koji ne postoji |
   | `ZAGLAVLJE_VEZA.KREIRAN_OD_ZAGLAVLJE_ID` | jedan ili više izvornih dokumenata | strani ključ na isti skup; ista veza može dva puta |
   | `RM_ZAGLAVLJE_REF_DOK` | ID izvornog dokumenta (`KREIRAN_OD_ZAGLAVLJE_ID`, broj) i, kao tekst, broj i datum referentnog dokumenta i oznaka kupca | nema stranog ključa, prolazi i ID koji ne postoji (izvršeno); postoji samo u početnom skupu |

2. Baza ne poredi povraćaj sa izvornim dokumentom. Kupac, artikal, objekat i datum mogu biti različiti (izvršeno za kupca, artikal i datum).
3. Nijedna rutina ne čita ove veze za povraćaj. `ZAGLAVLJE_VEZA` čitaju samo storno avansa, zbirovi za jednu posebnu vrstu tabele i pogledi `ERR_NE_FORMIRANI_FIN_DOK` i `ERR_RM_NE_FORMIRANI_FIN_DOK` (pročitano). Ne vidi se da li ih klijent čita ili popunjava (nije u bazi).
4. Brisanje prodaje: prolazi ako je veza samo u `ZAGLAVLJE_ID`, pa povraćaj pokazuje na dokument kog nema. Odbija se ako postoji red u `ZAGLAVLJE_VEZA` (izvršeno).
5. `RM_ZAGLAVLJE_REF_DOK` po nazivima kolona služi za referentni fiskalni račun (zaključak). ID se mora poslati u unosu, jer triger za brojač ne postoji (izvršeno). Kolone za broj i vreme fiskalnog računa (`LPFR_INVOICENUMBER`, `LPFR_DATETIME`) ima i `RM_ZAGLAVLJE_VEZA_PU`; brojač je 0 (pročitano).
6. Početni podaci sadrže godinu rada i raspon datuma (`OSNOVNI_PODACI`). Ako firma svake godine otvara novu bazu, prodaja iz prošle godine nije u istoj bazi i prva dva mesta ne mogu da pokažu na nju (zaključak; pitanje Q-115).

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Prodaja kupcu A: 3 komada artikla 1. Svi redovi ispod su prihvaćeni bez poruke, u oba skupa.

| Povraćaj | Rezultat |
|---|---|
| kupac B, `ZAGLAVLJE_ID` = prodaja kupca A | `IZLAZ` −1, prodajna −130, PDV −26 |
| artikal 2, kog nema na računu | `IZLAZ` −1, sve cene 0 |
| `ZAGLAVLJE_ID` = 999999, dokument ne postoji | `IZLAZ` −1, prodajna −130 |
| bez veze, datum šest godina pre prodaje | `IZLAZ` −1, prodajna −130 |

## Dokazi
Tabele `ZAGLAVLJE`, `ZAGLAVLJE_VEZA`, `RM_ZAGLAVLJE_REF_DOK` i njihovi parnjaci; `data/catalog/foreign_keys.csv`; `P_STORNIRAJ_PDV_U_KIR` 130–141; `P_IZRACUNAJ_UK_VREDNOSTI_DOK` 458–463. Brojači u izvozu: `RM_ZAGLAVLJE_VEZA` 1, `ZAGLAVLJE_VEZA` 0, `RM_ZAGLAVLJE_REF_DOK` 0. To su gornje granice dodeljenih brojeva, ne broj redova.

## Test na kopiji
Prebrojati dokumente tipa 4 kod kojih je `ZAGLAVLJE_ID` 0, kod kojih pokazuje na dokument drugog kupca i kod kojih dokument ne postoji. Snimiti trace jednog povraćaja kroz klijent.
