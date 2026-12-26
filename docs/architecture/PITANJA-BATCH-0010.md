# Pitanja: bezbednost, backup i rad bez veze

BATCH-0010, 26.12.2026. Uz svako pitanje stoji predlog, pa je dovoljno odgovoriti „može" ili napisati šta se menja. **Odgovore administratora o sadašnjem stanju slati u privatni razgovor projekta, ne u ovaj repozitorijum, jer je javan.** Lozinke, PIN i ključeve ne slati nikome.

## Vlasnik

| # | Pitanje | Predlog |
|---|---|---|
| 1 | Šta radnja mora da može kada pukne veza sa centralom? (U-14) | Prodaja robe iz radnje, nova porudžbina sa avansom, isporuka porudžbine koju vodi ta radnja, povraćaj sopstvenog računa uz poslovođu. Ostalo čeka vezu |
| 2 | Koliko dugo najviše? (U-14) | 72 sata, da se pokrije vikend |
| 3 | Sme li se kupcu bez veze obećati roba iz centralnog magacina? | Da, uz napomenu da se rok naknadno potvrđuje |
| 4 | Koliko unetog posla u kancelariji sme da se izgubi kada centralni server otkaže, i koliko sme da stoji? (U-16) | Najviše 5 minuta posla, nastavak u roku od 1 sata. Prodaja u radnjama se ne prekida |
| 5 | Mogu li se obezbediti drugi server, zasebna mašina za kopije i druga lokacija? | Da, u drugom objektu firme. Zakon o računovodstvu za elektronski čuvane isprave traži rezervnu bazu na drugoj lokaciji |
| 6 | Koja radna mesta postoje i ko danas odobrava popust, povraćaj gotovine, storno, razliku na popisu i plaćanje? | Početni spisak uloga je u [IDENTITY-ACCESS-AUDIT.md](IDENTITY-ACCESS-AUDIT.md) |
| 7 | Ko sme da vidi nabavne cene i maržu, a ko zarade? | Nabavne cene: nabavka, cene, računovodstvo, direktor. Zarade: samo obračun zarada i osoba koju vlasnik odredi |
| 8 | Ima li radnji u kojima radi samo jedna osoba, pa nema ko drugi da odobri? | Dozvoliti do određenog iznosa, uz dnevni spisak vlasniku |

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
| 4 | Potpada li firma pod Zakon o informacionoj bezbednosti (91/2025)? Prema pročitanom delu ne | Pravnik |

## Dobavljač L-PFR-a

Radi li uređaj duže od 48 sati bez interneta, i može li da radi na računaru odvojenom od kase? (Uz pitanja iz PR 7.)
