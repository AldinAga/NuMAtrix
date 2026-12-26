# Izdanje Numatrix

Numatrix je skup podešavanja, a ne poseban program. Sve je u dva fajla: [branding.json](../../config/company-profiles/numanovic/branding.json) i [company.json](../../config/company-profiles/numanovic/company.json).

| Stavka | Vrednost |
|---|---|
| Naziv u programu | Numatrix |
| Firma | NUMANOVIĆ |
| Izdanje | NUMANOVIĆ Edition |
| Oznaka platforme | Ne prikazuje se. Umesto nje stoji „NUMANOVIĆ Edition“ (odluka vlasnika od 23.12.2026, zamenjuje raniju oznaku „Powered by NexORIS“) |
| Boje | Glavna `#593B7A`, sekundarna `#8A6BB1`, akcenat `#C7A96B`, svetla pozadina `#F7F5F2`, tamni tekst `#1C1A20` |
| Slogan | Celokupno poslovanje. Jedan sistem. |
| Tamna pozadina | `#1C1A20` |
| Oblik | Zaobljen: prozori i kartice 20, dugmad i polja 14, statusi i pretraga potpuno okrugli |
| Font | Gotham Rounded kada licenca bude potvrđena; do tada Nunito, otvoren zaobljen font |
| Logo | [Numatrix paket](../../assets/branding/numatrix), 18 fajlova bez izmena |
| Logo na dokumentima | [Zvanični logo firme](../../assets/branding/numanovic), široka ljubičasta verzija, u sredini zaglavlja kao na starom memorandumu |
| Sajt | https://numanovic.com |
| Jezik, valuta, propisi | Srpski latinica, RSD, Republika Srbija |

![Numatrix, svetla tema](../branding/images/numanovic-light-executive.png)

![Numatrix, tamna tema](../branding/images/numanovic-dark-executive.png)

## Moji predlozi koje treba pogledati

- **Dugmad u tamnoj temi** su u boji akcenta `#C7A96B`, jer ni beli ni tamni tekst na `#8A6BB1` ne dostiže čitljivost 4,5:1.
- **Pomoćne nijanse** za ivice, prigušen tekst, izabrane redove, statuse i grafikon.
- **Na računu stoji logo firme**, a ne Numatrix logo, jer račun izdaje firma, a ne program.
- **Ljubičasta u logotipu firme** (`#4D3667`) tamnija je od glavne Numatrix boje (`#593B7A`). Logo nije prebojen, a tekst ispod njega je crn.

## Dokumenti

Podaci su izmišljeni, a zbirovi se računaju iz stavki. Sadržaj dokumenata pre stvarne upotrebe potvrđuju računovođa i pravnik.

Isti izgled ima [37 vrsta dokumenata](../branding/DOCUMENT-CATALOG.md), od ponude do zakonskih knjiga. Dva osnovna primera su:

- **Račun:** broj, datumi i rok u jednom redu, kupac i mesto isporuke, opis ispod naziva artikla, osnovica, PDV i istaknut iznos za uplatu.
- **Dnevni pregled ugovora:** po uzoru na dnevni izveštaj iz ACIS-a: ugovori sa stavkama, zbir po prodavcu sa brojevima ugovora i po dobavljaču sa artiklima, rok isporuke u danima, uz zbir dana na vrhu. Šifre i nazivi se ne seku, a sva tri dela moraju da daju isti zbir. Ugovoreni rok i planirani datum isporuke su odvojeni podaci, kao u ACIS-u, i ne moraju da se poklapaju. Objekat i datum ugovora stoje jednom, u zaglavlju, jer se izveštaj odnosi na jedan dan i jednu prodavnicu.

![Račun, primer](../branding/images/numanovic-light-invoice.png)

![Dnevni pregled ugovora, primer](../branding/images/numanovic-light-report.png)

## Gde se ime NexORIS još vidi

U nazivu programskog fajla (`NexORIS.Desktop.exe`), njegovoj ikoni u Windows Exploreru i folderu sa lokalnim podacima. Ako neko u firmi sam objavi izmenu izgleda, kasnije isporuke programa je ne menjaju, pa ni oznaku u njoj. Naziv i ikona prečice rešavaju se u instalaciji za firmu, koja još ne postoji.

## Nedostaje

| Šta | Posledica dok ne stigne |
|---|---|
| Vektorska verzija logotipa firme (SVG, PDF ili CDR) | Koristi se slika, oštra u štampi do oko 11 cm širine |
| Licenca za font Gotham Rounded, uključujući ugradnju u program i PDF | Koristi se Nunito |
| Potvrda da podaci sa starog memoranduma još važe, pun naziv firme i status u PDV-u | U zaglavlju su prazna mesta. Profil ostaje u stanju `draft` i ne može da se aktivira |
| Spisak lokacija, magacina i salona | Prazno |
| Metod vrednovanja zaliha i početak poslovne godine | Potvrđuje računovođa |
| Koji moduli su potrebni i kojim redom | Prazno; prototip prikazuje sve |

Osetljivi podaci (računi, ključevi, PIN) ne upisuju se u repozitorijum, koji je javan.
