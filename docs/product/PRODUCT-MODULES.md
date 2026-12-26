# Moduli proizvoda

Nazive je odredio vlasnik. Opisi i zavisnosti su predlog (`PROPOSED`) i nalaze se u [modules.json](../../config/defaults/modules.json), odakle ih program čita.

| Modul | Predloženi sadržaj | Zahteva | Tabele ACIS-a koje mu odgovaraju |
|---|---|---|---|
| NexORIS Executive | Pregled za upravu, dnevni izveštaj | | |
| NexORIS Finance | Glavna knjiga, potraživanja, obaveze, evidencije | | Finansije i knjige |
| NexORIS Treasury | Računi, plan plaćanja, likvidnost | Finance | Finansije i knjige |
| NexORIS Inventory | Artikli, zalihe, magacini | | Artikli, Zalihe |
| NexORIS Retail | Maloprodaja i kasa | Inventory, Pricing, Fiscal | Dokumenti, Fiskalno i kasa |
| NexORIS Wholesale | Ponude, porudžbine, otpreme, fakture | Inventory, Pricing | Dokumenti |
| NexORIS Procurement | Dobavljači, nabavka, prijem | Inventory | Dokumenti, Partneri |
| NexORIS Claims | Reklamacije, garancije, povrati | Inventory | Nije utvrđeno |
| NexORIS Pricing | Cenovnici, popusti, akcije | Inventory | Cene i akcije |
| NexORIS People | Kadrovi i zarade | | Zarade i kadrovi |
| NexORIS Fiscal | Fiskalni računi kroz paket propisa države | | Fiskalno i kasa |
| NexORIS Insights | Izveštaji i analize | | |
| NexORIS Connect | E-fakture, veb prodavnica i druge veze | | SEF |
| NexORIS Control | Administracija, audit, odobravanja (uvek uključen) | | Platforma |
| NexORIS Intelligence | Predviđanja i pomoć u analizi | | |
| NexORIS Production | Normativi i radni nalozi | Inventory | Proizvodnja |
| NexORIS Logistics | Isporuka i vozila | Inventory | Spoljna trgovina, vozni park |

Poslednja kolona se oslanja na [radnu mapu modula](../discovery/MODULE-DEPENDENCIES.md), koja još nije potvrđena.

## Nazivi u izdanju

Naziv se sastavlja od naziva proizvoda i naziva modula, pa isti kod prikazuje „NexORIS Executive“ ili „Numatrix Executive“. Pojedinačan naziv može da se zameni u `moduleNames`.

## Uključivanje modula

1. Izbor je u podešavanjima firme (`operational.enabledModules`) i traži odobrenje vlasnika procesa.
2. Program odbija izbor kome nedostaje neophodan modul.
3. Server proverava svaku radnju: dozvolu korisnika, zatim za nov unos i da li je modul aktivan i licenciran. Sakrivanje dugmeta nije zaštita.
4. Isključen modul ne briše podatke. Čitanje i izvoz ostaju mogući.

## Za odluku vlasnika

- **Executive, Insights i Intelligence se preklapaju.** Predlog: Executive prikazuje gotove pokazatelje upravi, Insights je za izveštaje svih službi, a Intelligence za predviđanja.
- **„NexORIS Intelligence“ je i deo arhitekture i modul.** Predlog: isti naziv, jer taj deo sistema radi samo za taj modul.
