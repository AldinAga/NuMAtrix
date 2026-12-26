# Pitanja: bezbednost, backup i rad bez veze

BATCH-0010, 26.12.2026. **Odgovore administratora o sadašnjem stanju slati u privatni razgovor projekta, ne u ovaj repozitorijum, jer je javan.** Lozinke, PIN i ključeve ne slati nikome.

## Vlasnik

**Vlasnik je 26.12.2026. prihvatio predložene odgovore („Može"), a rok od 24 sata izabrao posebno.** Istog dana je odobrio i ADR-0017 do ADR-0020. Tri podatka koja predlozi nisu sadržali dopunio je kasnije istog dana, i ti odgovori važe umesto ranijih predloga:

1. **Prodaju posle 24 sata produžava samo vlasnik.** Kada on nije dostupan, ne produžava niko.
2. **Zarade vide** obračun zarada, direktor i zamenici direktora. Vlasnik svakom korisniku uključuje i isključuje dozvole, kao paket ili pojedinačno.
3. **Niko u radnji ne odobrava sam** povraćaj ili popust, već šalje upit direktoru ili zameniku. Popust do 5 % daju šef salona i menadžer maloprodaje bez upita, a veći ide kao upit.

Popust po vrednosti ugovora sa sajta (preko 300.000 RSD 3 %, preko 600.000 RSD 5 %, preko 900.000 RSD 7 %) važi samo u beogradskim salonima (vlasnik, 26.12.2026). Program ga računa sam, pa je tumačenje da ne traži upit. Popusti se ne sabiraju (vlasnik, 26.12.2026), ni uz upit. Predlog: kada su moguća oba, važi veći. Tumačenje da svaki povraćaj ide direktoru ili zameniku potvrđuje vlasnik.

| # | Pitanje | Prihvaćen odgovor |
|---|---|---|
| 1 | Šta radnja mora da može kada pukne veza sa centralom? (U-14) | Prodaja robe iz radnje, nova porudžbina sa avansom, još jedan avans i obična isporuka za porudžbinu koju vodi ta radnja, kopija sopstvenog računa, povraćaj sopstvenog računa, povraćaj avansa kupcu i popust uz odobrenje iz tačke 3 (način, telefonom i jednokratnim kodom, je predlog), račun za avans uplaćen preko banke kada centrala javi telefonom, popis kase, prijem najavljene robe. Povraćaj i kopija računa koji je imao avans stoje i kada veza radi, dok ne odgovore Poreska uprava i računovođa. Ostalo čeka vezu |
| 2 | Koliko dugo najviše? (U-14) | **Odgovoreno 26.12.2026: do 24 sata.** Posle toga nove prodaje staju dok vlasnik ne produži; započeto se završava uz poslovođu. Ako nema ni interneta, L-PFR može da stane ranije, kod jednog proizvoda posle 48 sati |
| 3 | Sme li se kupcu bez veze obećati roba iz centralnog magacina? | Da, uz napomenu da se rok naknadno potvrđuje |
| 4 | Koliko unetog posla u kancelariji sme da se izgubi kada centralni server otkaže, i koliko sme da stoji? (U-16) | Najviše 5 minuta posla, a ako je pre toga pukla veza između dve lokacije, onda sve od tog prekida. Unos se nastavlja u roku od 1 sata u radno vreme, redovan rad istog dana posle provere zbirova. Prodaja u radnjama se ne prekida |
| 5 | Mogu li se obezbediti drugi server, zasebna mašina za kopije i druga lokacija? | Da, oba u drugom objektu firme (koji objekat i oprema, utvrđuje se sa administratorom), i da mašinu za kopije održava druga osoba, ne administrator baze. Zakon o računovodstvu za elektronski čuvane isprave traži rezervnu bazu na drugoj lokaciji |
| 6 | Koja radna mesta postoje i ko danas odobrava popust, povraćaj gotovine, storno, razliku na popisu i plaćanje? | Počinje se od spiska uloga u [IDENTITY-ACCESS-AUDIT.md](IDENTITY-ACCESS-AUDIT.md). Ko danas šta odobrava, proverava se sa zaposlenima |
| 7 | Ko sme da vidi nabavne cene i maržu, a ko zarade? | Nabavne cene: nabavka, cene, računovodstvo, direktor. Prodavac ih ne vidi. Zarade: vidi tačku 2 |
| 8 | Ima li radnji u kojima radi samo jedna osoba, pa nema ko drugi da odobri? | Bez izuzetka: upit ide direktoru ili zameniku (tačka 3) |
| 9 | Kada se računar radnje pokvari, a na fiskalnoj kartici ima račun koji rezervni računar ne poznaje: sme li poslovođa da odobri nove prodaje pre nego što se taj račun pronađe? | Ne. Radnja čeka dok se račun ne pronađe, jer bi ista prodaja mogla da se izda dva puta |

## Administrator

| # | Pitanje | Zašto |
|---|---|---|
| 1 | Broj radnji, kasa i računara po objektu, i verzije Windowsa (U-12, U-17) | Broj čvorova i rezervnih računara |
| 2 | Vrsta internet veze po objektu, postoji li rezervna, i ide li sav internet radnje kroz centralu | L-PFR treba da ima sopstveni put do interneta |
| 3 | Rade li radnje danas direktno na centralnoj bazi (U-13) | Šta se menja za korisnike |
| 4 | Postoji li Windows domen | Kasnija prijava Windows nalogom |
| 5 | Imaju li računari TPM 2.0 i šifrovan disk | Zaštita PIN-a i podataka kod krađe |
| 6 | Ima li svaka radnja UPS za računar, L-PFR i ruter | Nestanak struje |
| 7 | Veličina baze i prirast po mesecu | Prostor i trajanje vraćanja |
| 8 | Raspored kopija i datum poslednjeg uspešnog vraćanja (U-15) | Poređenje sa predlogom |
| 9 | Na kom računaru radi L-PFR, i imaju li terminali za kartice svoju vezu (U-18) | Šta radi kada pukne veza |

## Računovođa i pravnik

| # | Pitanje | Ko |
|---|---|---|
| 1 | Sme li svaka radnja da ima svoj niz brojeva dokumenata, i jesu li dozvoljene preskočene vrednosti posle kvara? | Računovođa |
| 2 | Važe li rokovi čuvanja iz člana 28 Zakona o računovodstvu za sve naše evidencije, i ima li dužih? (U-26) | Računovođa |
| 3 | Koliko se čuva evidencija prijava i pristupa, i kako se zaposleni obaveštavaju o njoj? | Pravnik |
| 4 | Šta se od ličnih podataka mora obrisati iz evidencije izmena, a šta sačuvati? | Pravnik |
| 5 | Kada otkaže računar radnje i nema rezervnog: sme li se nova prodaja kucati ručno u odobreni ESIR? | Pravnik, dobavljač ESIR-a |
| 6 | Potpada li firma pod Zakon o informacionoj bezbednosti (91/2025)? Prema pročitanom delu ne | Pravnik |

## Dobavljač L-PFR-a

Radi li uređaj duže od 48 sati bez interneta, i može li da radi na računaru odvojenom od kase? (Uz pitanja iz PR 7.)
