# BR-FIN-110: Bilansi, zaključni list i obrasci

- **Proces / tip dokumenta:** tabele za godišnje izveštaje
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Iznose u bilansu stanja, bilansu uspeha i zaključnom listu **ne računa nijedna rutina baze**. Postoje samo tabele i trigeri za `ID`. (`pročitano`)
2. Pravilo je zapisano u podacima, a tumači ga klijent (`pretpostavka`):

| Podatak | Gde |
|---|---|
| Koji sintetički konto ulazi u koji izveštaj i da li se oduzima | `KONTO_NAD`: `ULAZI_U_*`, `ZA_*_ODUZMI`, `AOP_*`, `REZULTAT_ZA_*`; drugi raspored u `KONTO_NAD_BILANSI` |
| Koja strana konta se uzima | `KONTO_NAD_BILANSI.STRANA_KNJIZENJA`; prazno znači saldo, za bruto duguje, za ispravku vrednosti potražuje, za neto saldo (komentar) |
| Da li treba i nalog zatvaranja | `ZA_BS_TREBA_I_ZAVRSNI_NALOG` i srodne |
| Zbirni redovi | tekst u `IZRAZ_ZA_RACUNANJE`. U `ZAKLJUCNI_LIST` je ta kolona broj, a u bilansima tekst |

3. Obrasci (`OBRAZAC`, `OBRAZAC_DETALJI`) su noviji, opšti oblik istog. `P_DODAJ_NOVI_OBRAZAC` unosi ili menja zaglavlje i **uvek briše sve njegove detalje**; `P_DODAJ_NOVI_OBRAZAC_DETALJ` zatim dodaje detalj po detalj. (`izvršeno`)
   - Detalj za nepostojeći obrazac se tiho preskače. Isti detalj dva puta daje dva reda. (`izvršeno`)
   - Naziv i oznaka porede se kao šablon, pa znak `_` zamenjuje bilo koji znak. Poziv za `BILANS_A` može prepisati obrazac `BILANSXA`, a kada postoje oba, pada sa greškom. (`izvršeno`)
4. Zatvaranje klasa i otvaranje nove godine `nije u bazi`. Jedini trag je grupa 5 u isključenom kodu ([BR-FIN-104](BR-FIN-104.md)).

## Zaokruživanje
Nije u bazi. Kolone imaju 4 decimale.

## Parametri
Nema.

## Primer
Obrazac `BILANS_A` / `V1` sa dva detalja. Ponovni poziv `P_DODAJ_NOVI_OBRAZAC` sa novim nazivom: naziv je promenjen, detalja je 0. (`izvršeno`)

## Dokazi
`P_DODAJ_NOVI_OBRAZAC` 10–43; `P_DODAJ_NOVI_OBRAZAC_DETALJ` 50–150; tabele `BILANS_*`, `ZAKLJUCNI_LIST`, `KONTO_NAD_BILANSI` i njihovi `RM_` parovi. Generatori svih bilansnih tabela su 0, osim `RM_BILANS_STANJA_NOVI` 139; `OBRAZAC` 71 i `OBRAZAC_DETALJI` 3.316.

## Test na kopiji
Prebrojati redove bilansnih tabela i `KONTO_NAD_BILANSI`. Za jednu zatvorenu godinu ponovo izračunati zaključni list iz stavki i uporediti sa predatim.
