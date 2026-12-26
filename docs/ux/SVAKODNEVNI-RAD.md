# Ekrani za svakodnevni rad: prototip

**Status:** `PROPOSED`, čeka probu sa zaposlenima. Odgovori vlasnika od 26.12.2026. su uneti. Svi artikli, kupci, cene, količine i korisnici su izmišljeni.

Ekrani dele iste podatke, pa se svaka radnja odmah vidi na ostalima. Program pamti samo dok je uključen: posle zatvaranja počinje od istog početnog stanja. Nema baze, fiskalnog uređaja ni kartice.

## Kako se isprobava

Windows računar sa .NET 10 SDK, iz korena repozitorijuma:

```
dotnet run --project prototypes/white-label/NexORIS.Desktop -- --profile numanovic --page sale
```

1. **Prodaja.** Ukucajte `300303`, pa Enter. Zatim `jastuk`, pa Enter. Upišite gotovinu i pritisnite F9. Program ispisuje kusur.
2. **Kartica artikla.** Otvorite isti artikal: prodaja je prva u prometu, a stanje je manje.
3. **Narudžbina.** U prodaji dodajte `trosed`, pritisnite F8, upišite kupca, dezen i avans, pa F9.
4. **Isporuka.** Na narudžbini kliknite „Sve je stiglo, spremno za isporuku“, zatim „Pošalji na isporuku“. Bez 30% uplate roba ne kreće. Primite ostatak i kliknite „Predato kupcu“.
5. **Popust.** U prodaji upišite popust i pošaljite upit. Gore desno kliknite „Radi: …“ i izaberite direktora: upit ga čeka na strani „Upiti za popust“. Vratite se na prodavca i naplatite.
6. **Dozvole.** Kao SuperAdministrator otvorite „Korisnici i dozvole“ i isključite nešto prodavcu, pa se prebacite na njega.
7. **Primaoci izveštaja.** Kao SuperAdministrator dodajte mejl ili korisnika, izveštaje, prodavnice i vreme. Prototip ništa ne šalje.

## Ekrani

| Prodaja | Narudžbine kupaca |
|---|---|
| ![Prodaja](images/numatrix-prodaja.png) | ![Narudžbine](images/numatrix-narudzbine.png) |
| Pretraga po šifri ili nazivu, i bez kvačica. Popust po stavci, više načina plaćanja, kusur. Upozorava kad radnja nema dovoljno slobodne robe. | Otvorene, kasne i isporučene. Vidi se šta je plaćeno, gde se roba čuva i šta čeka izradu ili nabavku. |

| Zalihe | Kartica artikla |
|---|---|
| ![Zalihe](images/numatrix-zalihe.png) | ![Kartica artikla](images/numatrix-kartica-artikla.png) |
| Slobodno, na stanju ili rezervisano, po objektima. Izdvaja artikle ispod minimuma. | Stanje po objektima, za koga se roba čuva i svaka promena sa dokumentom. |

![Nova narudžbina](images/numatrix-nova-narudzbina.png)

| Upiti za popust | Korisnici i dozvole |
|---|---|
| ![Upiti za popust](images/numatrix-upiti.png) | ![Korisnici i dozvole](images/numatrix-korisnici.png) |
| Direktor vidi celu korpu i iznose koji bi se stvarno naplatili, pa odobrava ili odbija. | Prekidač za ceo paket ili za svaku dozvolu, po korisniku. Izmena važi odmah i ostaje zapisana. |

![Primaoci dnevnih izveštaja](images/numatrix-primaoci.png)

## Na čemu se zasniva

| Ponašanje u prototipu | Osnov |
|---|---|
| Slobodno je stanje umanjeno za rezervisano | `BR-INV-001` u [PR 4](https://github.com/AldinAga/NuMAtrix/pull/4) |
| Prodaja preko slobodne količine upozorava, ali ne zabranjuje | Vlasnik, 26.12.2026; tako radi i ACIS (`BR-INV-003`) |
| Prodavac ne vidi nabavnu cenu | Vlasnik, 26.12.2026. Isto važi za dokumente nabavke u prototipu |
| Roba kreće tek kad je plaćeno najmanje 30% | Vlasnik, 26.12.2026. |
| Ostatak se plaća pri isporuci, osim ako ugovor kaže čekovi, kredit ili drugo | Vlasnik, 26.12.2026. Kod „drugi dogovor“ mora da se upiše šta je dogovoreno: `PROPOSED` |
| Šef salona i menadžer maloprodaje daju do 5% bez pitanja | Vlasnik, 26.12.2026. |
| Ostali, i svaki veći popust, šalju upit direktoru ili zameniku | Vlasnik, 26.12.2026. Da veći popust šefa salona ide istim putem je naše tumačenje |
| Dozvole uključuje i isključuje SuperAdministrator, po korisniku, u paketu ili pojedinačno | Vlasnik, 26.12.2026. Raspored dozvola po paketima je `PROPOSED` |
| Zarade vide direktor, zamenici i obračun zarada | Vlasnik, 26.12.2026. |
| Primaoci dnevnih izveštaja unose se u podešavanjima | Vlasnik, 26.12.2026. Pravila spiska: [DELIVERY.md](../integrations/daily-reports/DELIVERY.md#spisak-primalaca) |
| Količinski popust: preko 300.000 RSD 3%, preko 600.000 RSD 5%, preko 900.000 RSD 7% | [Sajt firme](https://numanovic.com/korisnicki-servis/), pročitano 26.12.2026. |
| Količinski popust važi samo u beogradskim salonima | Vlasnik, 26.12.2026. U prototipu je to Prodavnica 1, a Prodavac 2 radi u prodavnici bez tog popusta |
| Popusti se ne sabiraju, važi veći | [Uslovi korišćenja](https://numanovic.com/uslovi-koriscenja/), tačka 4.2. Vlasnik, 26.12.2026. potvrdio je da se ne sabiraju; da se tada daje veći je naše tumačenje |
| Prag se računa na robu bez usluga, po ceni sa PDV-om pre popusta | `PROPOSED` |
| Odobren popust važi jednom, samo za celu prikazanu korpu, bez roka | `PROPOSED` |
| Narudžbina ima dezen, napomenu, rok u danima, prodavca i avans | `REPORTED`: polja viđena u izveštaju iz ACIS-a koji je dostavio vlasnik |
| Kusur samo od gotovine, zaokruživanje po stavci, rok od 21 dana, izgled i redosled polja | `PROPOSED`, izbor za prototip |

## Pitanja za vlasnika i zaposlene

Vode se kao `U-36` i `U-80` u [registru](../../UNKNOWN-DATA.md).

1. Kad radnja nema dovoljno slobodne robe, da li prodaju treba zabraniti ili samo upozoriti? **Odgovor: upozoriti.**
2. Sme li da se isporuči narudžbina koja nije cela plaćena? **Odgovor: roba kreće sa najmanje 30%, a ostatak se plaća pri isporuci ako ugovor ne kaže drugačije.**
3. Ko sme da da popust i do kog procenta? **Odgovor: šef salona i menadžer maloprodaje do 5%, ostalo uz upit.**
4. Da li je avans obavezan već kad se narudžbina prima, ili tek pre isporuke?
5. Da li se i roba koju kupac odmah nosi vodi kao narudžbina ili ugovor?
6. Sme li prodavac da vidi nabavnu cenu? **Odgovor: ne.**
7. Koje šifre objekata zaposleni zaista koriste?
8. Šta nedostaje na ovim ekranima, a u ACIS-u se koristi svaki dan?
9. Važi li količinski popust u svim salonima, ili samo u Beogradu kako piše na sajtu? **Odgovor: samo u Beogradu.**
10. Da li se količinski popust sabira sa popustom koji daje šef salona? **Odgovor: ne sabiraju se.** Prototip uzima veći.
11. Računa li se prag za količinski popust sa uslugama, kao što su prevoz i montaža?
12. Koliko dugo važi odobren popust?

Putni nalozi imaju svoj ekran i svoja pitanja: [PUTNI-NALOZI.md](PUTNI-NALOZI.md).

## Čega nema

Storno i povraćaj (dozvola postoji, ekran ne), otkazivanje sačuvane narudžbine i povraćaj avansa, prodaja firmama sa PIB-om, fiskalni račun, štampa, prenos između objekata, čekovi i kredit kao način uplate, broj rata, prijava lozinkom. Lozinka namerno nedostaje: u prototipu se svako prebacuje na bilo kog korisnika da bi se dozvole videle. Pravila za avans i fiskalizaciju ovde nisu proverena.
