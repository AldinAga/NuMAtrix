# BR-DOC-104: Kontrola troška: šta baza proverava

- **Proces / tip dokumenta:** `P_IZRACUNAJ_PROC_ZAV_TR`, `ERR_NE_PROKNJ_TROSAK_PODELA`, `ERR_ROB_DOK_UL_BEZ_NABC`, `IZV_KPR_TROSAK`, `TROSAK`, `TROSAK_DNEVNIK`
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Baza nema proveru „zbir troška na redovima = zbir računa troška“. (pročitano)
2. `P_IZRACUNAJ_PROC_ZAV_TR` po imenu treba da pomogne raspodeli, ali (izvršeno, oba skupa):
   - vraća zbir iznosa, ne procenat: neto za dobavljača u PDV-u, a **bruto** za dobavljača van PDV-a;
   - ne koristi ulazni ID dokumenta, pa za svaki dokument daje isti broj;
   - spaja račun troška sa dokumentom po **ID računa**, umesto po `ZAGLAVLJE_ID`;
   - množi iznos brojem redova robe.

   Zove je samo klijent, ako je uopšte zove (pretpostavka). U bazi nema pozivaoca (pročitano).
3. `ERR_NE_PROKNJ_TROSAK_PODELA` prikazuje neproknjižene račune **koji imaju podelu**. Neproknjižen račun bez podele se ne vidi, a ni to da podela nije 100 %. (izvršeno)
4. `ERR_ROB_DOK_UL_BEZ_NABC` prikazuje dokument za red sa ulazom i nabavnom vrednošću tačno 0. Prazna vrednost se ne prikazuje. (izvršeno) Red bez fakturne cene koji ima trošak nema vrednost 0, pa se ne prikazuje. (zaključak iz E17)
5. `TROSAK` je pogled na zaglavlja vrste 237 (`RM_TROSAK`: 236), a `TROSAK_DNEVNIK` na sve račune troška, bez uslova. Trošak može da ima svoj dokument ili da visi na robnom; baza ne razlikuje ta dva slučaja. (pročitano)
6. `IZV_KPR_TROSAK` polazi od računa troška. Konačni izostavlja račun čiji objekat nema vrstu ili mesto; početni ga zadržava. (pročitano)

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Račun prevoza 400, ID 1, na dokumentu 10 sa dva reda:

| Poziv | Rezultat | Očekivano po imenu |
|---|---|---|
| dokument 10; dokument 1 ne postoji | prazno | 400 ili procenat |
| dokument 10; postoji i dokument 1 sa jednim redom | 400 | 400, slučajno tačno |
| dokument 777, koji ne postoji | **400** | prazno |
| dokument 1 dobije još jedan red | **800** | 0, jer nema trošak |

## Dokazi
`P_IZRACUNAJ_PROC_ZAV_TR` 10–15 i 19–24; `ERR_NE_PROKNJ_TROSAK_PODELA` 22–27; `ERR_ROB_DOK_UL_BEZ_NABC` 32–37; `TROSAK` 84; `IZV_KPR_TROSAK` 137–154. Primeri E3 i E12.

## Test na kopiji
Napraviti upit zbir redova naspram računa troška (BR-DOC-101). Snimanjem SQL prometa proveriti da li klijent zove `P_IZRACUNAJ_PROC_ZAV_TR`.
