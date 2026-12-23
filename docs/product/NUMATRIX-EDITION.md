# Izdanje Numatrix

Numatrix je skup podešavanja, a ne poseban program. Sve je u dva fajla: [branding.json](../../config/company-profiles/numanovic/branding.json) i [company.json](../../config/company-profiles/numanovic/company.json).

| Stavka | Vrednost |
|---|---|
| Naziv u programu | Numatrix |
| Firma | NUMANOVIĆ |
| Izdanje | NUMANOVIĆ Edition |
| Oznaka platforme | Powered by NexORIS |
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

![Račun, primer](../branding/images/numanovic-light-document.png)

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
