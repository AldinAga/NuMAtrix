# Ekrani za svakodnevni rad: prototip

**Status:** `PROPOSED`, čeka ocenu vlasnika i zaposlenih. Svi artikli, kupci, cene i količine su izmišljeni.

Četiri ekrana dele iste podatke, pa se svaka radnja odmah vidi na ostalima. Program pamti samo dok je uključen: posle zatvaranja počinje od istog početnog stanja. Nema baze, fiskalnog uređaja ni kartice.

## Kako se isprobava

Windows računar sa .NET 10 SDK, iz korena repozitorijuma:

```
dotnet run --project prototypes/white-label/NexORIS.Desktop -- --profile numanovic --page sale
```

1. **Prodaja.** Ukucajte `300303`, pa Enter. Zatim `jastuk`, pa Enter. Upišite gotovinu i pritisnite F9. Program ispisuje kusur.
2. **Kartica artikla.** Otvorite isti artikal: prodaja je prva u prometu, a stanje je manje.
3. **Narudžbina.** U prodaji dodajte `trosed`, pritisnite F8, upišite kupca, dezen i avans, pa F9.
4. **Isporuka.** Na narudžbini kliknite „Sve je stiglo, spremno za isporuku“, primite ostatak uplate i isporučite.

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

## Na čemu se zasniva

| Ponašanje u prototipu | Osnov |
|---|---|
| Slobodno je stanje umanjeno za rezervisano | `BR-INV-001` u [PR 4](https://github.com/AldinAga/NuMAtrix/pull/4) |
| Prodaja preko slobodne količine upozorava, ali ne zabranjuje | `BR-INV-003`: ACIS ne zabranjuje negativno stanje |
| Narudžbina ima dezen, napomenu, rok u danima, prodavca i avans | `REPORTED`: polja viđena u izveštaju iz ACIS-a koji je dostavio vlasnik |
| Kusur samo od gotovine, zaokruživanje po stavci, rok od 21 dana, izgled i redosled polja | `PROPOSED`, izbor za prototip |

## Pitanja za vlasnika i zaposlene

Odgovori se vode kao `U-36` u [registru](../../UNKNOWN-DATA.md).

1. Kad radnja nema dovoljno slobodne robe, da li prodaju treba zabraniti ili samo upozoriti?
2. Sme li da se isporuči narudžbina koja nije cela plaćena? Ko to odobrava?
3. Ko sme da da popust i do kog procenta?
4. Da li je avans obavezan i koliki?
5. Da li se i roba koju kupac odmah nosi vodi kao narudžbina ili ugovor?
6. Sme li prodavac da vidi nabavnu cenu? Prototip je ne prikazuje nikome.
7. Koje šifre objekata zaposleni zaista koriste?
8. Šta nedostaje na ovim ekranima, a u ACIS-u se koristi svaki dan?

Putni nalozi imaju svoj ekran i svoja pitanja: [PUTNI-NALOZI.md](PUTNI-NALOZI.md).

## Čega nema

Storno i povraćaj, otkazivanje sačuvane narudžbine i povraćaj avansa, prodaja firmama sa PIB-om, fiskalni račun, štampa, prenos između objekata, prava korisnika. Pravila za avans i fiskalizaciju ovde nisu proverena.
