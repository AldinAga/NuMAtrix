# Plan detaljne analize robno-materijalnog poslovanja

## Obim

Ulaz robe, prodaja, povrati, interni prenos, popis, nivelacija, otpis, rezervacije i vrednovanje zaliha, za veleprodaju, maloprodaju i materijal. Proizvodnja se obrađuje samo na granici: izdavanje materijala i prijem gotovih proizvoda.

## Pitanja na koja analiza mora odgovoriti

1. Kada se zaliha stvarno mijenja: pri unosu, zatvaranju, knjiženju ili prelasku u konačna knjiženja?
2. Po kojoj se cijeni roba razdužuje: prosječnoj, posljednjoj ili FIFO? Komentari pominju sve tri, uz podešavanje po objektu.
3. Kada je dozvoljena negativna zaliha i kako se tada računa nabavna cijena?
4. Koji je tačan redoslijed prioriteta za prodajnu cijenu, akciju, rabat (do pet) i način plaćanja?
5. Kako se zaokružuje cijena, vrijednost stavke, PDV i zbir dokumenta?
6. Šta se dešava pri naknadnoj izmjeni starog ulaznog dokumenta?
7. Kako povrat iz prošle godine utiče na količinu, vrijednost i PDV?
8. Kako se zalihe prenose u novu godinu?

## Koraci

| # | Aktivnost | Polazni objekti | Rezultat |
|---|---|---|---|
| 1 | Popis vrsta dokumenata u upotrebi, sa brojem i vrijednošću | `VRSTA_DOKUMENTA`, `TIP_DOKUMENTA`, `(RM_)ZAGLAVLJE` | Matrica dokument × učinak na zalihe |
| 2 | Životni ciklus dokumenta | `ZATVOREN`, `ZAKLJUCAN`, `PROKNJIZEN`, `STORNO`, `RELATIVNO`, `VRSTA_DOKUMENTA_POC_KON` | Dijagram stanja |
| 3 | Obračun stavke | Osam trigera nad `(RM_)DNEVNIK` | Formule i tabela odlučivanja po izmijenjenom polju |
| 4 | Izbor cijene | `P_IZRAC_CENU_*`, `P_NADJI_*`, `AKCIJA_*`, `CENOVNIK*` | Jedan algoritam prioriteta |
| 5 | Stanje i vrednovanje | `P_AZURIRAJ_TRENUTNO_STANJE`, `(RM_)TRENUTNO_STANJE` | Pravila vrednovanja; poređenje zbira stavki i zbirne tabele |
| 6 | Popis i nivelacija | `*_POPIS`, `*_NIVELACIJA`, `NIVELACIJA*` | Pravila razlika |
| 7 | Rezervacije i narudžbe | `P_AZURIRAJ_REZERV*`, `P_AZURIRAJ_NARUCENE_KOLICINE` | Definicija raspoložive količine |
| 8 | Veza sa knjigama | `P_UPIS_U_KEPU`, trgovačka knjiga, `KIR`, `KPR`, `KNJIZENJE_*` | Mapa: dokument → knjige → konta |
| 9 | Kvalitet podataka | 93 pogleda `ERR_*` | Popis stvarnih grešaka i uticaj na migraciju |

## Referentni primjeri

Najmanje 20 dokumenata u prvom krugu:

- ulaz sa zavisnim troškovima; ulaz u stranoj valuti
- veleprodajni račun sa jednim i sa tri rabata
- maloprodajni račun u gotovini i karticom; avans i konačni račun
- povrat kupca iz iste i iz prošle godine; povrat dobavljaču
- prenos veleprodaja → maloprodaja; popis sa viškom i manjkom; nivelacija; otpis; storno

Svaki se unosi mijenjanjem različitog polja (cijena bez PDV-a, cijena sa PDV-om, vrijednost, rabat, marža), jer to mijenja smjer obračuna.

## Acceptance kriteriji

- [ ] Svaka korištena vrsta dokumenta ima opisan učinak na količinu, vrijednost, knjige i konta
- [ ] Ponovljeni zbir stavki jednak je zbirnoj tabeli, ili je svaka razlika objašnjena
- [ ] Svaki od 20 primjera ima test sa brojevima iz ACIS-a
- [ ] Pravila potvrdili magacin, komercijala i računovođa
- [ ] Na svih 8 pitanja postoji odgovor sa dokazom
