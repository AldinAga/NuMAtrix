# Sumnje: glavna knjiga

Nijedna nije ispravljena. Status svih: HYPOTHESIS.

- `izvršeno`: ponašanje je dobijeno na praznoj Firebird 3 bazi sa izmišljenim podacima.
- `pročitano`: kod nije izvršen.
- Ponašanje je utvrđeno, a namera nije. Da li pogađa firmu zavisi od klijenta, parametara i podataka.

Direktno na glavnu knjigu mogu uticati S-GL-01, 03, 04, 08, 16, 17, 19 i 22. Ostale utiču na brojeve, prikaz ili održavanje.

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-GL-01 | Neuravnotežen nalog prolazi u oba skupa; baza nema proveru | `FIN_NALOG*`, bez trigera za saldo | izvršeno: 1.200 / 1.199,99 | Glavna knjiga koja nije u ravnoteži, ako klijent ili uvoz pogreši | [BR-FIN-102](BR-FIN-102.md) |
| S-GL-02 | Kontrola neuravnoteženih naloga ne prikazuje nalog čija je cela jedna strana NULL; i procedura vraća saldo NULL | `ERR_NEZATVORENI_NALOZI` 22 i par; `P_IZRACUNAJ_UK_VREDNOSTI_NAL` 17, 26 | izvršeno: 100 / NULL | Lažno „nema grešaka“. Kolona podrazumeva 0, pa nastaje samo izričitim upisom NULL | [BR-FIN-102](BR-FIN-102.md) |
| S-GL-03 | Zaključan, zatvoren i proknjižen nalog može da se menja i briše | trigeri `FIN_NALOG*`; `ZAKLJUCAN` ne čita nijedna rutina | izvršeno | Promena zatvorenog perioda bez traga | [BR-FIN-103](BR-FIN-103.md) |
| S-GL-04 | Stavka prihvata datum van perioda, suprotnu stranu konta i konto van upotrebe, iako komentari opisuju te kontrole | tabela `KONTO`, `KNJIZENJE_STRANA`, `OSNOVNI_PODACI` | izvršeno | Pogrešan period ili strana, ako upis nije prošao kroz klijent | [BR-FIN-103](BR-FIN-103.md) |
| S-GL-05 | Dva naloga iste grupe mogu imati isti broj: nalog sa objektom i bez njega, istovremeni unos, ručni broj | `P_DODELI_BR_FIN_NALOGA` 19–22, 95–97; nema jedinstvenog ključa | izvršeno: 1 i 1 | Nalog se ne može jednoznačno naći po grupi i broju; meša i parametar 145 | [BR-FIN-100](BR-FIN-100.md) |
| S-GL-06 | Parametar 285: brojčana vrednost NULL daje nalog bez broja; vrednost 0 uz `BROJ_OBJEKTA` 3 daje 1 umesto 10000. Početni broj objekta se množi sa brojem objekta | `P_DODELI_BR_FIN_NALOGA` 70–85 | izvršeno | Nalozi bez broja; preklapanje nizova. Zavisi od podešavanja | [BR-FIN-100](BR-FIN-100.md) |
| S-GL-07 | Planski nalozi dobijaju broj iz običnih naloga, pa su uzastopni planski nalozi jednaki | `FIN_NALOG_PLAN_BU0`, `RM_FIN_NALOG_PLAN_BI0` 8 | izvršeno: 1 i 1, 51 i 51 | Dupli brojevi plana. Generatori plana su 0, pa se verovatno ne koristi | [BR-FIN-100](BR-FIN-100.md) |
| S-GL-08 | 145 = 1: promena broja ili brisanje početnog ostavlja stari konačni; dva objekta sa istim brojem dele jedan konačni; datum se menja i na zaključanom | `RM_FIN_NALOG_AIU0` 13–32 | izvršeno | Prazni i višak konačni nalozi, pogrešan datum konačnog naloga | [BR-FIN-101](BR-FIN-101.md) |
| S-GL-09 | 145 = 1 i `BROJ` NULL: svako čuvanje početnog pravi još jedan konačni nalog | `RM_FIN_NALOG_AIU0` 15–18 | izvršeno: 3 posle unosa i dve izmene | Prazni nalozi; retko, jer podrazumevana vrednost broja nije NULL | [BR-FIN-101](BR-FIN-101.md) |
| S-GL-10 | Stanje konta se ne ažurira: procedura je prazna, a trigeri je i dalje pozivaju. Isključeni kod bi, uz ovakav redosled argumenata, menjao promet u suprotnom smeru | `P_AZURIRAJ_TREN_STANJE_KON_SUMA` 22–24; `FIN_NALOG_DNEVNIK_AIU0` 86–87 | izvršeno da se ne ažurira; smer samo pročitan | Svaki izveštaj iz tih tabela je prazan ili zastareo | [BR-FIN-104](BR-FIN-104.md) |
| S-GL-11 | Početni i konačni nalog imaju isti barkod: oznaka skupa je 1 i vrsta 183 u oba trigera | `FIN_NALOG_BU3` 45, 56 | izvršeno | Skeniranje može otvoriti pogrešan nalog | [BR-FIN-105](BR-FIN-105.md) |
| S-GL-12 | Broj firme sa jednom ili dve cifre daje barkod kraći za jedan znak, a sa šest i više cifara NULL | `FIN_NALOG_BU3` 24–43 | izvršeno: 35 umesto 36; NULL za 123456 | Pogrešno čitanje po položaju | [BR-FIN-105](BR-FIN-105.md) |
| S-GL-13 | Nalog se ne može označiti kao proknjižen kada je način plaćanja ≥ 10, ili objekat ili grupa ≥ 1000 | `FIN_NALOG_BU3` 46, 47, 114 | izvršeno: greška pretvaranja | Zastoj u knjiženju kada šifarnik poraste | [BR-FIN-105](BR-FIN-105.md) |
| S-GL-14 | Izveštaj dnevnika izostavlja stavke bez dokumenta, objekta ili korisnika, ako u tim tabelama nema reda sa `ID` 0. Stavke bez naloga ili bez postojećeg konta izostavlja uvek. Izostavlja i stavku čiji objekat nema važeću vrstu objekta | `IZV_FIN_DNEVNIK` 92–103 i par | izvršeno, i obrnuti slučaj | Ručna knjiženja nedostaju, dnevnik nije u ravnoteži | [BR-FIN-106](BR-FIN-106.md) |
| S-GL-15 | Specifikacija po kontima izostavlja stavke bez objekta, a kolone nazvane saldo sadrže promet; `ukSALDO` ne sadrži stavke sa jednom stranom NULL | `VW_IZV_FIN_SPECIFIKACIJA` 27–33 i par | izvršeno: 100 / 60 umesto 100 / 100 | Pogrešan saldo konta u izveštaju | [BR-FIN-106](BR-FIN-106.md) |
| S-GL-16 | Popuna šeme: stavka čije polje ne postoji dobija izraz prethodne stavke | `P_POPUNI_TABELU_KNJIZNJE_DOKUME` 17–25 | izvršeno | Pogrešan iznos na pogrešnom kontu, bez poruke | [BR-FIN-107](BR-FIN-107.md) |
| S-GL-17 | Šema i konta po artiklu nemaju zaštitu: dve varijante sa istim uslovom, dva reda konta, nepostojeći konto | `KNJIZENJE_VARIJANTA`, `ARTIKAL_*_KONTO*` | izvršeno za varijantu i kategoriju | Knjiženje zavisi od reda čitanja | [BR-FIN-108](BR-FIN-108.md) |
| S-GL-18 | Određivanje roditelja: konto bez neposrednog nadređenog dobija roditelja prethodnog konta, pa i konto najvišeg nivoa | `P_AZURIRAJ_RODITELJA_KONTO_NAD` 13–18 | izvršeno: 6 pod 204 | Pogrešni zbirovi po sintetici, ako se sabira po roditelju | [BR-FIN-109](BR-FIN-109.md) |
| S-GL-19 | Konto koji koriste samo konačni nalozi može da se obriše; `NEW_PROC_KUP_KAO_DOB` ga briše i sama i menja oznake svih partnera | `NEW_PROC_KUP_KAO_DOB` 46–58; nema stranog ključa | izvršeno | Stavke bez konta u glavnoj knjizi | [BR-FIN-109](BR-FIN-109.md) |
| S-GL-20 | Promena naziva partnera menja naziv konta koji dele i drugi partneri; bez mesta naziv postaje NULL; upisuje se staro mesto; mesto duže od 25 znakova prekida izmenu | `POSLOVNI_PARTNER_BU0` 10–16 | izvršeno | Pogrešan ili prazan naziv konta u izveštajima; partner se ne može preimenovati | [BR-FIN-109](BR-FIN-109.md) |
| S-GL-21 | Obrazac se traži kao šablon: `_` u nazivu pogađa drugi obrazac, prepisuje ga i briše mu detalje, ili procedura pada | `P_DODAJ_NOVI_OBRAZAC` 10–43 | izvršeno | Izgubljena definicija obrasca pri nadogradnji | [BR-FIN-110](BR-FIN-110.md) |
| S-GL-22 | Brisanje proknjiženog dokumenta ostavlja stavke u nalogu, a nalog je i dalje u ravnoteži | `ZAGLAVLJE_BD0`, `RM_ZAGLAVLJE_BD0`; nema stranog ključa | izvršeno | Knjiženje bez dokumenta, a nijedna kontrola ga ne prikazuje | [BR-FIN-111](BR-FIN-111.md) |

Ranije zapisano, ne ponavlja se ovde: upis uplata iz stavki u KEPU i trgovačku (S-34, S-39, S-40 u [statutory-books](../statutory-books/SUMNJE.md)) i ograničenja kontrolnih pogleda (N1, N4, N12–N14 u [err-views](../../database/err-views.md)).
