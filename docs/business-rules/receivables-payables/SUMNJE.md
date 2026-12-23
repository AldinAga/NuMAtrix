# Sumnja na greške: potraživanja i obaveze

Nijedna nije ispravljena. Status svih: HYPOTHESIS. „Izvršeno“ je definisano u [README](README.md#oznake). Ponašanje je utvrđeno, namera nije. Da li pogađa firmu zavisi od klijenta, parametara i podataka.

Ranije poznate sumnje se ne ponavljaju: broj likvidature (D-1 do D-3, D-7 u [document-numbering](../../database/document-numbering.md)), datumi i rok (R-06 u [rm-twins](../../database/rm-twins.md)), obaveze preko konta kupca (N9 u [err-views](../../database/err-views.md)), uplate u knjigama (S-34, S-39, S-40) i storno avansa (S-13, S-36, S-37) u [zakonskim knjigama](../statutory-books/SUMNJE.md).

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-RP-01 | Zatvaranje nema nikakvu zaštitu: preplata, veza na nepostojeći red, na sebe ili na drugog partnera, izmena i brisanje zatvorenog računa | `FIN_NALOG_DNEVNIK`: nema ključa ni trigera za ta polja | izvršeno, oba skupa | Pogrešan saldo po računu i pogrešna opomena; ukupan saldo partnera ostaje ispravan | [200](BR-FIN-200.md) |
| S-RP-02 | `IZNOS_PREOSTALO` pri unosu je 0, isto kao kod plaćenog računa | podrazumevana vrednost domena | izvršeno, oba skupa | Neplaćen račun izgleda plaćen u izveštaju koji čita samo to polje | [200](BR-FIN-200.md) |
| S-RP-03 | Iznos vezanog avansa sa PDV je ceo broj, a PDV se računa kao razlika | tip kolone; `ZAGL_VEZA_KON_AVANS_BIU1` 86–88 | izvršeno, oba skupa | PDV avansa pogrešan do 0,50 po vezi | [203](BR-FIN-203.md) |
| S-RP-04 | Izmena ukupnog iznosa avansa ne briše staru nižu osnovicu i PDV | isto, 71–91 | izvršeno, oba skupa | Zbir po stopama veći od iznosa: 1.500 umesto 1.000 | [203](BR-FIN-203.md) |
| S-RP-05 | Kada nema važeće niže tarife, za nižu osnovicu se uzima viša stopa | isto, 51–58: promenljive se ne poništavaju | izvršeno, oba skupa | PDV po višoj stopi (100 na osnovicu 500) bez poruke da niža tarifa nedostaje | [203](BR-FIN-203.md) |
| S-RP-06 | Nulta osnovica ostaje i u nižoj kada se unese viša | isto, 107–113 | izvršeno, oba skupa | Osnovica niže stope 600 umesto 500, a PDV 50 | [203](BR-FIN-203.md) |
| S-RP-07 | Pri unosu veze sa avansom ne računa se ništa; storno u KIR ne čita vezani iznos | isto, 17–25; pretraga svih rutina | unos izvršen, KIR pročitano | Vezani iznos i storno PDV mogu da se razlikuju kod delimično iskorišćenog avansa | [203](BR-FIN-203.md) |
| S-RP-08 | Preuređenje kursa briše postojeći kurs kada novi nije nađen, jer se koristi procenat prethodnog reda | `P_PREUREDI_KURS` 31–38 i isti blokovi | izvršeno, oba skupa; i slučaj bez brisanja | Dokument ostaje bez kursa (uz 219 = 1, vrstu 3 i partnera dobija 0); rezultat zavisi od redosleda | [208](BR-FIN-208.md) |
| S-RP-09 | Procenat razlike se zaokružuje na ceo broj pre poređenja sa pragom | isto, 12, 33 | izvršeno | Menja se kurs ispod praga (2,56 % uz prag 2,9), a ne menja kurs iznad njega (2,47 % uz prag 2,4) | [208](BR-FIN-208.md) |
| S-RP-10 | Dva partnera sa istim kontom prekidaju celo preuređenje | isto, 246–249, 592–595 | izvršeno, oba skupa | Funkcija ne radi ako kupci ili dobavljači dele zbirni konto | [208](BR-FIN-208.md) |
| S-RP-11 | `PREUREDI_KURS_KOMPENZACIJE` ne radi za konačni skup i preskače prazan kurs | 15–36 | izvršeno | Kurs kompenzacija u konačnom nalogu ostaje 0 bez poruke | [208](BR-FIN-208.md) |
| S-RP-12 | Kurs za kompenzaciju i podelu troška traži se po datumu unosa reda | `P_PREUREDI_KURS` 62–65, 190–193, 408–411, 536–539 | izvršeno za kompenzaciju | Pogrešan kurs za naknadno unet dokument | [208](BR-FIN-208.md) |
| S-RP-13 | Promena kursa u zaglavlju ne preračunava stavke ni nalog | trigeri zaglavlja ne prate `KURS` | izvršeno, oba skupa | Kurs i iznos u valuti istog dokumenta se ne slažu | [208](BR-FIN-208.md), [209](BR-FIN-209.md) |
| S-RP-14 | Kurs za treću valutu: preuređenje upisuje opšti kurs iz tabele bez valute | `P_PRONADJI_KURS` 43–87 | izvršeno, oba skupa | Dokument u trećoj valuti dobija kurs druge valute | [207](BR-FIN-207.md) |
| S-RP-15 | `VW_CESIJA` konačnog skupa traži vrstu 768; `RM_KOMPENZACIJA` i `VW_RM_CESIJA` prikazuju iste dokumente | linije 33 i 84 | izvršeno | Cesija se ne vidi ili se meša sa kompenzacijom. Možda namerno | [206](BR-FIN-206.md) |
| S-RP-16 | Kompenzacija u dve cesije daje dvostruke redove u pregledu | `VW_CESIJA_DNEVNIK` 81–82 | izvršeno, oba skupa | Dupli zbir | [206](BR-FIN-206.md) |
| S-RP-17 | Brisanje plaćanja računa i kartice beleži se kao brisanje bona | `PLACANJE_RACUNA_BD0` 5, `PLACANJE_TEKUCI_RACUN_BD0` 5 | izvršeno | Druga baza zadržava obrisano plaćanje ili dira pogrešan bon, ako se zapis koristi | [202](BR-FIN-202.md) |
| S-RP-18 | Novčanice: broj 0 zadržava stari iznos; vraćeni iznos se ne računa | `PLACANJE_RACUNA_NOVCANICE_BIU1` 6–31 | izvršeno | Specifikacija apoena se ne slaže sa plaćanjem | [202](BR-FIN-202.md) |
| S-RP-19 | Zaduženje kontakta: vraćanje odsustva na 0 ne briše umanjenje; nova osnova se ne računa; staro umanjenje se oduzima i posle promene ugovorenog procenta | `KONTAKT_ZADUZENJE_OBRACUN_BIU0` 41, 78, 104 | izvršeno | Naplaćeno 6.000 umesto 8.000 | [212](BR-FIN-212.md) |
| S-RP-20 | Procenat umanjenja se odseca na ceo procenat | isto, 51, 64, 92, 118 | izvršeno | 1.200 umesto 1.250 | [212](BR-FIN-212.md) |
| S-RP-21 | Prazan `NUM_VREDNOST` parametra 307 briše konačno zaduženje; odsustvo veće od radnih dana daje minus | isto, 33–40, 67–70 | izvršeno | Zaduženje NULL ili negativno | [212](BR-FIN-212.md) |
| S-RP-22 | Specifikacija konta izostavlja redove bez objekta, a `SALDO_*` kolone su promet | `VW_IZV_FIN_SPECIFIKACIJA` 28–33 | izvršeno, oba skupa | Saldo 200 umesto 500 | [213](BR-FIN-213.md) |
| S-RP-23 | Zabrana i kreditni limit se nigde ne proveravaju; izmena zabrane se ne beleži za sinhronizaciju | pretraga svih rutina; `PP_ZABRANA_AI0` | izvršeno, oba skupa | Prodaja zabranjenom kupcu, ako klijent ne proverava | [211](BR-FIN-211.md) |
| S-RP-24 | Prvi upis iznosa avansa sa PDV ne pokreće obračun ako je kolona pri unosu izostavljena, jer se promena sa NULL ne prepoznaje | `ZAGL_VEZA_KON_AVANS_BIU1` 18–24; kolona bez podrazumevane vrednosti | izvršeno, oba skupa | Veza 1.200 sa iznosom bez PDV 0 i PDV 0, bez poruke | [203](BR-FIN-203.md) |
| S-RP-25 | Bez važeće više tarife na datum dokumenta stopa avansa je 0 | isto, 43–70 | izvršeno | Bez PDV 1.200 od 1.200, PDV 0, bez poruke | [203](BR-FIN-203.md) |
| S-RP-26 | Rok objekta partnera briše rok sa partnera i kada je za taj smer 0, dovoljno je da postoji rok za drugi smer; isti uslov na partneru daje negativan rok u konačnom | `ZAGLAVLJE_AIU0` 384–406, 451–473; `RM_ZAGLAVLJE_AIU0` 558–607, 656–700 | izvršeno, oba skupa | Račun kupcu sa rokom 30 dospeva odmah; u konačnom moguć rok −9 | [201](BR-FIN-201.md) |
| S-RP-27 | Početni ulazni dokument bez broja dokumenta partnera i bez broja otpremnice ne dobija rok dobavljača; konačni ga dobija | `RM_ZAGLAVLJE_AIU0` 565–595, 663–692 | izvršeno | Obaveza izgleda dospela na dan unosa; dva skupa daju različito dospeće | [201](BR-FIN-201.md) |
| S-RP-28 | Jedan red sa kursom više od oko 10,2 puta većim od novog prekida celo preuređenje | `P_PREUREDI_KURS` 33 i isti izrazi; `PREUREDI_KURS_KOMPENZACIJE` 30 | izvršeno, oba skupa | Nijedan kurs u periodu se ne ispravi; nađeni kurs 0, ili uz 219 = 1 nenađen srednji kurs, prekida i preuređenje kompenzacija | [208](BR-FIN-208.md) |
| S-RP-29 | Saldo specifikacije ne sadrži redove u kojima je jedna strana NULL, a promet ih sadrži | `VW_IZV_FIN_SPECIFIKACIJA` 27, početni 23 | izvršeno, oba skupa | Saldo 89 umesto 139. Kolona podrazumeva 0, pa samo uz izričito NULL | [213](BR-FIN-213.md) |
| S-RP-30 | Nađeni kurs 0, ili uz 219 = 1 nenađen srednji kurs, prepisuje dobar kurs nulom ako je prag veći od 0 i prethodno obrađeni red je dostigao prag | `P_PREUREDI_KURS` 31–38 i isti blokovi | izvršeno | Dokument dobija kurs 0 (118 postaje 0) | [208](BR-FIN-208.md) |

## Šta je provereno, a nije greška

- Ponovljeno preuređenje sa pragom 0 ne dira kurseve koji već postoje. Izvršeno.
- Kurs se ne briše kada je dokument bez kursa prvi u obradi. Izvršeno; zato se S-RP-08 u praksi vidi samo ponekad.
- Trigeri avansa u oba skupa daju iste iznose. Izvršeno.

## Prvo proveriti na kopiji

1. Da li su polja zatvaranja uopšte popunjena (S-RP-01, S-RP-02).
2. Redovi `ZAGL_VEZA_KON_AVANS` gde zbir osnovica nije jednak iznosu bez PDV (S-RP-03 do S-RP-06).
3. Dokumenti u valuti sa praznim kursom i datumom pre najstarijeg kursa (S-RP-08) i kursevi više od deset puta veći od važećeg (S-RP-28).
4. Partneri i objekti partnera kojima je popunjen samo jedan od dva roka (S-RP-26) i početni ulazni dokumenti bez oba broja (S-RP-27).
5. Broj redova u `KONTAKT_ZADUZENJE_OBRACUN`, `ZAGLAVLJE_CESIJA` i `DNEVNIK_KAMATA`. Nula znači da se modul ne koristi.
