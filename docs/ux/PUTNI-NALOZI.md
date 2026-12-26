# Putni nalozi: prototip

**Status:** `PROPOSED`, čeka ocenu vlasnika, računovođe i zaposlenih koji putuju. Svi ljudi, mesta, vozila i iznosi su izmišljeni.

Vlasnik je 26.12.2026. odgovorio da se putni nalozi pišu „U Numatrix-u“ (`REPORTED`). To je shvaćeno kao zahtev da se pišu u novom programu, jer u ACIS brojačima nema nijednog. Prazan obrazac firme nije dostavljen, pa sadržaj prati propise navedene ispod.

## Kako se isprobava

```
dotnet run --project prototypes/white-label/NexORIS.Desktop -- --profile numanovic --page travels
```

1. **Zahtev.** „Novi putni nalog“: putnik, odredište, zadatak, polazak i povratak. Program odmah računa dnevnice i najveću akontaciju. Čuva se sa F9.
2. **Odobrenje.** Na nalogu kliknite „Odobri“. „Prikaži dokument“ otvara popunjen nalog.
3. **Obračun.** Otvorite „Kasne“, pa „Unesi obračun“: stvarno vreme, računi i kratak izveštaj. Program računa isplatu ili povraćaj.
4. **Vozilo.** „Novi nalog za vozilo“, zatim svaka vožnja sa završnom kilometražom, i kad prođe ponoć. Nalog se zatvara kad se vozilo vrati. Pogrešna poslednja vožnja može da se obriše, a zatvoren nalog da se vrati na ispravku dok vozilo ne dobije sledeći.

![Putni nalozi](images/numatrix-putni-nalozi.png)

| Novi nalog | Obračun |
|---|---|
| ![Novi putni nalog](images/numatrix-novi-putni-nalog.png) | ![Obračun](images/numatrix-obracun-putnog-naloga.png) |

![Nalog za vozilo](images/numatrix-nalog-za-vozilo.png)

## Na čemu se zasniva

Propisi su pročitani 26.12.2026. na sajtu Paragrafa. Uredba važi za državne službenike i nameštenike, a ne za firmu. Ovde je uzor, jer obrazac i pravila firme nisu dostavljeni.

| Ponašanje u prototipu | Osnov | Oznaka |
|---|---|---|
| Nalog pre polaska, sa putnikom, mestom i ciljem, datumima, smeštajem, ishranom, dnevnicom, akontacijom, prevozom i time ko snosi troškove | [Uredba o naknadi troškova](https://www.paragraf.rs/propisi/uredba_o_naknadi_troskova_i_otpremnini_drzavnih_sluzbenika_i_namestenika.html), čl. 5 | `VERIFIED` za službenike, `PROPOSED` za firmu |
| Akontacija u visini procenjenih troškova; prototip to primenjuje kao najviši iznos | ista uredba, čl. 6 | isto |
| Od 8 do 12 sati pola dnevnice, od 12 do 24 cela, računato od polaska do povratka | ista uredba, čl. 10 | isto |
| Tačno 8 i tačno 12 sati je pola dnevnice, a posle svaka 24 sata brojanje počinje iznova | uredba to za put u zemlji ne kaže; za inostranstvo ima slično pravilo u čl. 24 | `HYPOTHESIS`, potvrđuje računovođa |
| Obračun sa računima i kartama u roku od 3 dana posle puta | ista uredba, čl. 13 | `VERIFIED` za službenike, `PROPOSED` za firmu |
| Dnevnica 3.471 RSD | neoporezivi iznos, [Zakon o porezu na dohodak građana](https://www.paragraf.rs/propisi/zakon-o-porezu-na-dohodak-gradjana.html), čl. 18 st. 1 t. 2; usklađuje se jednom godišnje, a novi iznos se primenjuje od prvog dana meseca posle objavljivanja (čl. 12a). Iznos je pročitan 26.12.2026. i proverava se ponovo početkom 2027. | iznos `VERIFIED`; dnevnicu određuje akt firme. Oslobođenje važi za dnevnicu „utvrđenu na način i u skladu sa propisima nadležnog državnog organa“. Da li to za firmu znači brojanje po uredbi, tumači računovođa |
| Naknada za put je pravo zaposlenog prema opštem aktu i ugovoru | [Zakon o radu](https://www.paragraf.rs/propisi/zakon_o_radu.html), čl. 118 st. 1 t. 2 i 3 | `VERIFIED` |
| Nalog za vozilo: broj, poslovno ime, sedište i adresa firme, mesto i datum izdavanja, vozač, marka, tip i registarska oznaka, relacija, vožnje sa vremenom i kilometražom, zadržavanja, potpisi, i da je vozilo preuzeto bez vidljivih nedostataka; gorivo po izboru; važi 30 dana; samo evidencija izdatih naloga može biti elektronska, a nalozi se čuvaju 5 godina | [Pravilnik o putnim nalozima](https://www.paragraf.rs/propisi_download/pravilnik_o_sadrzini_nacinu_izdavanja_i_vodjenju_putnih_naloga_i_nacinu_vodjenja_evidencije_o_izdatim_putnim_nalozima.pdf), čl. 3 do 5 | sadržaj obrasca `VERIFIED`; za firmu `PROPOSED`, kao interna evidencija |
| Za **putničko vozilo firme** nalog nije obavezan kad se vozi za sopstvene potrebe | [Zakon o prevozu putnika](https://www.paragraf.rs/propisi/zakon_o_prevozu_putnika_u_drumskom_saobracaju.html), čl. 5 st. 1 | `VERIFIED` |
| Za **kombi i kamion** obaveza nije nađena, pa je nalog izbor firme | pravilnik se ne odnosi na teretna vozila, a [Zakon o prevozu tereta](https://www.paragraf.rs/propisi/zakon_o_prevozu_tereta_u_drumskom_saobracaju.html) ne pominje putni nalog (`VERIFIED`); isto tumači [Paragraf](https://www.paragraf.rs/100pitanja/preduzetnici/ne-obaveznost_izdavanja_putnih_naloga_za_putnicka_i_teretna_vozila_pocev_od_1322017_godine.html) iz 2016. (`REPORTED`) | `PROPOSED`; nije potvrđeno da nijedan drugi propis to ne traži. Vrstu vozila određuje saobraćajna dozvola |
| Jedna osoba nema dva puta u isto vreme, da se isti sati ne plate dvaput | izbor za prototip | `PROPOSED` |
| Put do 30 dana i iznos do 10.000.000 RSD; preko toga program traži proveru | zaštita od greške u kucanju, podaci probne firme | `PROPOSED` |
| Jedno vozilo ima samo jedan otvoren nalog; svaka vožnja nastavlja kilometražu prethodne | izbor za prototip | `PROPOSED` |
| Zahtev i obračun odobrava ista ovlašćena osoba | izbor za prototip | `PROPOSED` |

## Pitanja

Odgovori se vode kao `U-75` u [registru](../../UNKNOWN-DATA.md).

**Za vlasnika**

1. Da li pod putnim nalogom mislite na put zaposlenog, na nalog za vozilo ili na oba? Prototip ima oba.
2. Ko odobrava put, a ko obračun? Ko odobrava direktoru?
3. Da li zaposleni putuju i u inostranstvo?
4. Da li se na put ide i sopstvenim automobilom?

**Za računovođu** (pitanje 9 i za vlasnika)

5. Koliku dnevnicu propisuje akt firme i kako se umanjuje kad je ishrana obezbeđena?
6. Kako se broje dnevnice za put duži od 24 sata, i šta važi za tačno 8 i tačno 12 sati?
7. Da li je rok od 3 dana za obračun u redu za firmu?
8. Kako se knjiže akontacija, troškovi i razlika?
9. Da li firma želi nalog za vozilo kao internu evidenciju, i da li ga vi tražite kao dokaz za gorivo i troškove?
10. Da li se 30 dana važenja naloga za vozilo broji od dana izdavanja ili od narednog dana?

## Čega nema

Put u inostranstvo i devizne dnevnice, porez na iznos preko neoporezivog, računanje umanjenja dnevnice, računanje naknade za sopstveni automobil, isplata i knjiženje, prilaganje slike računa, izmena sačuvanog zahteva, prava korisnika i spisak izdatih naloga za štampu. Prototip akontaciju iz odobrenog naloga smatra isplaćenom. Vreme se poredi sa današnjim datumom, a ne sa satom.

Propisi su čitani na Paragrafu; originali u Službenom glasniku i mišljenja ministarstava nisu provereni.
