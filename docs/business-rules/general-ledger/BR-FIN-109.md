# BR-FIN-109: Kontni plan i pomoćne procedure

- **Proces / tip dokumenta:** `KONTO`, `KONTO_NAD` i njihove promene
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. `KONTO_NAD` je hijerarhija sintetičkih konta (`RODITELJ_ID`), a `KONTO` osnovni konto na kojem se knjiži, sa vezom `KONTO_NAD_ID`. Oznaka ima najviše 10 znakova i jedinstvena je u svakoj od dve tabele. (`izvršeno`)
2. Baza ne proverava da oznaka konta počinje oznakom nadređenog, ni broj cifara (`KONTO_VRSTA.BR_CIFARA`, `VRSTA_KONTO_NAD.BR_CIFARA`). (`izvršeno` za oznaku, `pročitano` za cifre)
3. Ostale tabele (`KONTO_POD`, `KONTO_PODKONTO`, `KONTO_DETALJI`, `KONTO_CG`, `KONTO_TREEVIEW`) imaju samo strukturu.

| Procedura ili triger | Šta radi | Ograničenje | Dokaz |
|---|---|---|---|
| `P_AZURIRAJ_RODITELJA_KONTO_NAD` | roditelj = konto čija je oznaka kraća za poslednji znak | ako takav ne postoji, konto dobija roditelja **prethodno obrađenog** konta | `izvršeno` |
| `P_DODAJ_NOVO_KONTO_NAD` | unosi oznaku i naziv ako oznaka ne postoji | ne postavlja vrstu ni roditelja; postojeći naziv ne menja | `izvršeno` |
| `POSLOVNI_PARTNER_BU0` | promena naziva partnera menja naziv oba njegova konta u: naziv na 25 znakova + mesto | menja i konto koji dele drugi partneri; bez mesta naziv konta postaje NULL; uzima **staro** mesto i stara konta i kada se menjaju u istoj izmeni; ako je naziv mesta duži od 25 znakova, izmena naziva partnera **pada sa greškom** | `izvršeno` |
| `NEW_PROC_KUP_KAO_DOB` | svim partnerima prepisuje naziv konta nazivom partnera i dodeljuje oznaku: kupac `122111`, dobavljač `252111`, plus `ID` partnera na 4 cifre; briše konta sa početkom `122111` koja nisu ničiji konto kupca | vidi ispod | `izvršeno` |

`NEW_PROC_KUP_KAO_DOB` je izgleda jednokratna radnja (`pretpostavka`). Ne pokretati je:
- briše konto i kada ga koriste stavke **konačnog** naloga;
- ako su konto kupca i dobavljača isti, ostaje oznaka kupca;
- partner sa `ID` ≥ 10000 zaustavlja celu proceduru greškom.

**Promena kontnog okvira.** Tabele `KONTO_PROMENA_PRIPREMA`, `KONTO_PROMENA_DNEVNIK` i `KONTO_NAD_PROMENA_DNEV` čuvaju staru i novu oznaku i `OBRADJEN_RED`; na kontu su `IZVRSENA_PROMENA` i `OZNAKA_PRE_IZMENE`. Obrada `nije u bazi`. Stavke naloga pokazuju na `ID` konta, ne na oznaku, pa promena oznake menja izgled i starih izveštaja. (`zaključak`) Generator dnevnika promena je 2.099, dakle promena se verovatno dešavala.

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Oznake redom po `ID`: 2, 20, 204, 2040, 99, 6, 60. Posle `P_AZURIRAJ_RODITELJA_KONTO_NAD` (`izvršeno`):

| Konto | Roditelj | Ispravno |
|---|---|---|
| 2 | nema | da |
| 20 | 2 | da |
| 204 | 20 | da |
| 2040 | 204 | da |
| 99 | **204** | ne, 9 ne postoji |
| 6 | **204** | ne, konto je najvišeg nivoa |
| 60 | 6 | da |

Ponovno izvršavanje daje isto.

## Dokazi
`P_AZURIRAJ_RODITELJA_KONTO_NAD` 9–19; `P_DODAJ_NOVO_KONTO_NAD` 8–26; `POSLOVNI_PARTNER_BU0` 8–17; `NEW_PROC_KUP_KAO_DOB` 14–58; `KONTO_IDX1`, `UNQ1_KONTO_NAD`.

## Test na kopiji
Naći konta nivoa 1 koja imaju roditelja i konta čija oznaka ne počinje oznakom roditelja. Prebrojati konta sa praznim nazivom i konta koja deli više partnera.
