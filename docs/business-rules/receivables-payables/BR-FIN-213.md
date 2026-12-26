# BR-FIN-213: Kontrolni pogledi i finansijska specifikacija

- **Proces / objekti:** `ERR_ZADUZENJA_PP_BEZ_ZAGL`, `ERR_ZADUZENJA_PP_BEZ_ZAGL_K`, `ERR_OBAVEZE_PP_BEZ_ZAGL_K`, `VW_IZV_FIN_SPECIFIKACIJA`, `VW_IZV_RM_FIN_SPECIFIKACIJA`, `FIN_SPECIFIKACIJA*`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
**Dug ili obaveza bez dokumenta.** Pogledi su opisani u [err-views, N9](../../database/err-views.md). Za otvorene stavke je važno:
1. Red bez `ZAGLAVLJE_ID` ne može da se veže za račun preko dokumenta. [zaključak]
2. Zaduženje se nalazi preko konta kupca. [izvršeno]
3. **Obaveze se traže preko konta kupca umesto konta dobavljača**, pa obaveza na kontu dobavljača izostaje. Ovaj pogled nema početni par. [izvršeno]
4. Uplate bez dokumenta nisu predmet ovih pogleda: zaduženja gledaju samo `DUGUJE`, obaveze samo `POTRAZUJE`. [pročitano]

**Specifikacija konta.** Pogled grupiše redove po kontu, kursu, datumu i dospeću:
1. saldo (`ukSALDO`) = zbir razlika (`DUGUJE` − `POTRAZUJE`) **po redu**. Red u kojem je jedna strana NULL ulazi u promet, ali ne i u saldo; [izvršeno, oba skupa]
2. `SALDO_DUGUJE` i `SALDO_POTRAZUJE` su **prometi**, isti kao `ukDUGUJE` i `ukPOTRAZUJE`, a ne saldo po strani; [izvršeno]
3. redovi čiji `OBJEKAT_ID` ne postoji u šifarniku objekata (0 ili prazno) **izostaju**. [izvršeno za 0]
4. Polja zatvaranja se ne koriste, pa pogled ne daje otvorene stavke. [pročitano]

`FIN_SPECIFIKACIJA_DNEVNIK` je korisnički spisak konta sa oznakama šta se sabira, oduzima i množi. Rutina koja ga izvršava ne postoji u bazi. [pročitano]

## Zaokruživanje
Nema.

## Parametri
Specijalna konta 19, 20, 21 (zaduženja) i 22, 23, 234 (obaveze), upisana u poglede.

## Primer
Konto kupca: duguje 1.200, potražuje 1.000, i duguje 300 sa objektom 0. Konto dobavljača istog partnera: potražuje 900, bez dokumenta.

| Pogled | Rezultat | Stvarno |
|---|---|---|
| specifikacija, konto kupca | promet 1.200 / 1.000, saldo **200**, `SALDO_DUGUJE` 1.200 | saldo 500 |
| specifikacija, redovi 100 / 0, 50 / NULL, 0 / 11 | promet 150 / 11, saldo **89** | saldo 139 |
| zaduženja bez dokumenta | 1.200 i 300 | isto |
| obaveze bez dokumenta | **nema redova** | 900 |

## Dokazi
`VW_IZV_FIN_SPECIFIKACIJA` 23–40 (27: razlika po redu; u početnom 23); `ERR_ZADUZENJA_PP_BEZ_ZAGL_K` 110–120; `ERR_OBAVEZE_PP_BEZ_ZAGL_K` 110–118 (115: spoj preko konta kupca). Početni pogled specifikacije nema kolone za drugu valutu; ostalo je isto.

## Test na kopiji
Prebrojati redove na kontima partnera bez objekta i uporediti saldo pogleda sa zbirom naloga. Obaveze pretražiti ispravljenim upitom preko konta dobavljača.
