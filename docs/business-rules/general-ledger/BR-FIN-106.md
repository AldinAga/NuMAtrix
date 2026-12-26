# BR-FIN-106: Pregledi dnevnika naloga

- **Proces / tip dokumenta:** pogledi za prikaz i izveštaj
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo

| Pogled | Šta vraća | Šta izostavlja | Dokaz |
|---|---|---|---|
| `IZV_FIN_DNEVNIK`, `RM_IZV_FIN_DNEVNIK` | stavke sa nalogom, kontom, objektom, korisnikom i dokumentom | stavku bez postojećeg dokumenta, vrste dokumenta, objekta, **vrste objekta**, korisnika, grupe, **konta** ili **naloga** | `izvršeno` za dokument, objekat, vrstu objekta, korisnika, konto i nalog; ostalo `pročitano` |
| `VW_IZV_FIN_SPECIFIKACIJA`, `VW_IZV_RM_FIN_SPECIFIKACIJA` | promet po kontu, kursu, datumu i datumu plaćanja | stavku bez postojećeg objekta ili konta | `izvršeno` za objekat |
| `VW_FIN_NALOG_DNEVNIK` | samo **početne** stavke čiji je `FIN_NALOG_ID` = 0 | sve ostale | `izvršeno` |
| `VW_FIN_POS_NALOG_DNEVNIK` | sve početne stavke, bez spajanja | – | `pročitano` |

- `IZV_FIN_DNEVNIK` je potpun samo ako u bazi postoje redovi sa `ID` 0 u zaglavlju dokumenta (sa važećom vrstom), objektu (**sa važećom vrstom objekta**) i korisniku **i ako svaka stavka ima postojeći nalog i postojeći konto**. Tada se stavka bez dokumenta spaja sa redovima `ID` 0. Stavku bez konta ili sa nepostojećim kontom ti redovi ne vraćaju, a konačni skup takve stavke prihvata ([BR-FIN-103](BR-FIN-103.md)). Da li ti redovi postoje `nije u bazi` (vidi se samo u podacima).
- U specifikaciji su kolone `SALDO_DUGUJE` i `SALDO_POTRAZUJE` **isto što i promet** duguje i potražuje, a ne razdvojen saldo. Saldo je `ukSALDO`, ali bez stavki kojima je jedna strana NULL: redovi 100 / 0, 50 / NULL i 0 / 11 daju promet 150 / 11 i saldo 89, a ne 139. (`izvršeno`, oba skupa)
- Specifikacija grupiše i po datumu i kursu, pa jedan konto ima više redova. Kolone u drugoj valuti ima samo konačni pogled.
- `VW_FIN_NALOG_DNEVNIK` je verovatno prazan okvir za ekran, a uslov menja klijent (`pretpostavka`).

## Zaokruživanje
Nema.

## Parametri
Nema.

## Primer
Uravnotežen nalog 100 / 100, bez redova sa `ID` 0 (`izvršeno`, oba skupa):

| Stavka | Dokument | Objekat | Iznos | U dnevniku | U specifikaciji |
|---:|---|---|---|---|---|
| 1 | da | da | duguje 100 | da | da |
| 2 | ne | da | potražuje 60 | **ne** | da |
| 3 | da | ne | potražuje 40 | **ne** | **ne** |

Dnevnik pokazuje 100 / 0, a specifikacija 100 / 60. Kada postoje redovi sa `ID` 0, dnevnik pokazuje sve tri stavke. Uz sve ostale podatke, stavka sa kontom NULL (60) i stavka sa nepostojećim kontom (40) i dalje izostaju. (`izvršeno`, oba skupa)

## Dokazi
`IZV_FIN_DNEVNIK` 92–103; `VW_IZV_FIN_SPECIFIKACIJA` 22–40; `VW_IZV_RM_FIN_SPECIFIKACIJA` 21–36; `VW_FIN_NALOG_DNEVNIK` 149–165.

## Test na kopiji
Uporediti broj stavki i zbirove svakog pogleda sa tabelom. Proveriti redove sa `ID` 0. Do tada izveštaje i kontrolu migracije graditi iz tabela, ne iz pogleda.
