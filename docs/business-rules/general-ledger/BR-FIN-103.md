# BR-FIN-103: Šta baza ne sprečava: zaključan nalog, datum, konto

- **Proces / tip dokumenta:** unos, izmena i brisanje naloga i stavki
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Oznake i podešavanja ispod postoje, ali ih nijedan triger naloga ne proverava. Ako firma ima takvo ograničenje, ono je u klijentu (`pretpostavka`) i ne važi za upis mimo njega.

| Očekivano ograničenje | Podatak | Šta baza radi | Dokaz |
|---|---|---|---|
| Zaključan, zatvoren ili proknjižen nalog se ne menja | `ZAKLJUCAN`, `ZATVOREN`, `PROKNJIZEN` na nalogu | unos, izmena i brisanje stavke i zaglavlja prolaze | `izvršeno` |
| Datum je u poslovnom periodu | `OSNOVNI_PODACI.RADI_SE_OD_DATUMA`, `RADI_SE_DO_DATUMA` | stavka sa 1.1.2010. prolazi u periodu 2026. Period čita samo kontrolni pogled `ERR_DOK_VAN_TEKUCE_GODINE`, i to samo za početne dokumente, ne i za stavke naloga (`pročitano`) | `izvršeno` |
| Datum stavke jednak datumu naloga | oba `DATUM` | nezavisni su; stavka može i bez datuma | `izvršeno` |
| Konto dozvoljava samo jednu stranu | `KONTO.UVEK_SE_KNJIZI_NA_STRANI` (0 obe, 1 duguje, 2 potražuje) | suprotna strana prolazi | `izvršeno` |
| Konto je u upotrebi | `KONTO.NE_KORISTI_SE` | prolazi | `izvršeno` |
| Obavezno mesto troška | `KONTO.KNJIZI_SE_MESTO_TROSKA` | prolazi i bez njega | `izvršeno` |
| Obavezan profitni centar, portfolio, radna jedinica, objekat | ostale `KNJIZI_SE_*` na kontu | nijedna rutina ih ne čita | `pročitano` |
| Ručna ispravka dozvoljena | `FIN_NALOG_GRUPA.RUCNA_ISPRAVKA_DOZVOLJENA` | nijedna rutina je ne čita | `pročitano` |
| Korisnik ne sme da knjiži | `KORISNIK.NIJE_DOZVOLJENO_KNJIZENJE` | nijedna rutina je ne čita | `pročitano` |

Šta baza ipak sprečava, i gde se dva skupa razlikuju (`izvršeno`):

| Radnja | Konačni | Početni |
|---|---|---|
| Brisanje naloga koji ima stavke | odbijeno | odbijeno |
| Stavka sa nepostojećim kontom | **prolazi** | odbijeno |
| Stavka bez konta (NULL) | prolazi | prolazi |
| Nalog sa nepostojećom grupom | **prolazi** | odbijeno |
| Brisanje konta koji ima stavke | **prolazi**, stavka ostaje bez konta | odbijeno |
| Stavka bez naloga: kolona izostavljena | prolazi (NULL) | odbijeno ako nema naloga sa `ID` 0 |
| Stavka bez naloga: NULL | prolazi | prolazi |

Stavka bez naloga ne ulazi ni u zbir ni u kontrolu ravnoteže. (`pročitano`)

`ISKLJUCI_SVE_TRIGERE` = 1 na stavci preskače upis u KEPU i trgovačku knjigu pri unosu i izmeni, ali ne i brisanje reda knjige pri brisanju stavke. (`pročitano`) Veza sa knjigama je u [BR-FIN-003](../statutory-books/BR-FIN-003.md).

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Nalog od 5.5.2026. sa `ZAKLJUCAN` = `PROKNJIZEN` = `ZATVOREN` = 1. Dodata je stavka 10, zatim izmenjena na 11, promenjen je datum i broj naloga, dodata je stavka sa datumom 1.1.2010. i potražna stavka na kontu koji dozvoljava samo duguje. Sve je prihvaćeno u oba skupa. (`izvršeno`)

## Dokazi
Spisak trigera i ključeva u tabelama `FIN_NALOG`, `RM_FIN_NALOG`, `FIN_NALOG_DNEVNIK`, `RM_FIN_NALOG_DNEVNIK`, `KONTO`; komentari kolona. Reč `ZAKLJUCAN` ne postoji ni u jednoj proceduri ni trigeru baze. Strani ključevi: [rm-twins](../../database/rm-twins.md).

## Test na kopiji
Prebrojati: stavke izvan perioda firme; stavke čiji se datum razlikuje od naloga; stavke na zabranjenoj strani ili na kontu van upotrebe; konačne stavke bez konta i bez naloga; naloge menjane posle zaključavanja (`DATUM_RADA` je datum nastanka, pa promena možda nije vidljiva).
