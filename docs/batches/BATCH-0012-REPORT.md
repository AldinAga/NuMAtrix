# BATCH-0012: nova baza i prenos podataka iz ACIS-a

**Datum:** 26.12.2026. · **Stanje:** predlog, čeka vlasnika · **Zadaci:** [TASK-0012-001 do 005](../../tasks/BATCH-0012/)

Ovo je predlog i mali probni program. Svi podaci su izmišljeni. Produkcijski server i podaci nisu korišćeni, a produkcijski kod nije pisan.

## Zaključak

Predložena je baza za artikle, cene, objekte, partnere, stanje robe i dokumente. Vlasnik je 26.12.2026. odlučio da novi sistem 2027. počinje prazan, a da stara dokumenta ostaju u ACIS-u. Zato se ne prenosi istorija, nego **početno stanje na izabrani dan**: artikli, važeće cene i akcije, partneri, stanje robe, otvorene porudžbine i neplaćeni iznosi. Dan i ovaj sadržaj vlasnik još treba da potvrdi.

Izmišljena firma je uneta u praznu ACIS bazu, preneta u novu i upoređena polje po polje: **nijedna razlika nije nastala u prenosu**. Program je izdvojio 10 promena cene kod kojih neto i PDV u samom ACIS-u ne daju bruto; uzrok je opisan u nalazu 3. To pokazuje da postupak radi, a ne da će stvarni podaci proći bez pitanja.

| Šta | Gde |
|---|---|
| Model baze i razlozi | [DATA-MODEL](../database/new-model/DATA-MODEL.md), [ADR-0022](../adr/0022-core-data-model-and-stock-movements.md) |
| Odakle dolazi svaki podatak | [MIGRATION-MAPPING](../database/new-model/MIGRATION-MAPPING.md), [ADR-0023](../adr/0023-migration-and-reconciliation.md) |
| Kako se prenos proverava | [RECONCILIATION](../database/new-model/RECONCILIATION.md) |
| Početno stanje na dan početka | [OPENING-STATE](../database/new-model/OPENING-STATE.md), [ADR-0024](../adr/0024-opening-state-instead-of-history.md) |
| Pitanja sa predlozima | [PITANJA-BATCH-0012](../database/new-model/PITANJA-BATCH-0012.md) |
| Probni program | [prototypes/data-model](../../prototypes/data-model/README.md) |

## Predlog ukratko

- Stanje robe se računa samo iz promena koje se ne mogu naknadno menjati. Greška se ispravlja novim dokumentom.
- Jedan dokument sa stanjima umesto dva skupa tabela, početnog i konačnog.
- Prenos ništa ne pogađa. Ako značenje šifre nije potvrđeno, ceo dokument se zadržava i ispisuje.
- Istorija se jednom učita u pomoćnu bazu da bi se stanje robe izračunalo iz proverenih dokumenata. Iz nje se pravi nova baza bez istorije, a pomoćna se briše.
- Posebni programi porede obe baze sa ACIS-om: stanje, iznose, cene, akcije i svako preneto polje.
- Model radi na PostgreSQL-u 18 i na Firebirdu 5, jer baza još nije izabrana.

## Provere

| Provera | Rezultat |
|---|---|
| Ispravni podaci, oba skupa knjiženja | 303 dokumenta i 853 stavke u svakom; 0 razlika; stanje ACIS-a ponovo izračunato iz dokumenata na sva 243 mesta (artikal i objekat). Novo stanje je isto na 240, a na 3 je ACIS istu rezervisanu robu brojao u dva objekta |
| Podaci sa greškama i neobičnim redovima | Loši redovi su zadržani ili prijavljeni, nijedan od pripremljenih slučajeva ne prekida prenos, a ostatak se i dalje slaže. Tri vrste greške ACIS nije ni dozvolio da se unesu |
| Namerno pokvarena nova baza | Otkrivena je svaka od 58 pripremljenih izmena, i izmena vrednosti u svakoj koloni nove baze koja nosi prenete podatke, kao i nestala, lažna ili drugačije označena poruka za prenete redove, po jedna od svake vrste |
| Prodajna cena | Ista kao u ACIS proceduri za 20 kupaca, 3 objekta, 60 artikala i 3 datuma. Važi kada cenovnik ima cenu za taj dan. Kada je nema, ACIS uzima trenutnu cenu iz tabele stanja, a model cenu objekta na dan dokumenta ili nijednu. |
| Cena sa akcijama | Cena i popusti isti kao u ACIS proceduri za 8 partnera, 2 objekta, 2 načina plaćanja, 5 dana i 16 artikala |
| Početno stanje | Stanje 236 mesta, 3 otvorene porudžbine, avansi i neplaćeni iznosi: nijedna razlika nije nastala u prenosu, u oba skupa. Zbirovi po partneru jednaki su glavnoj knjizi. Provereno i za 1.1.2027, kada više nema važećih akcija. Program staje ako pomoćna baza ne odgovara ACIS kopiji, a kontrola ne prolazi ako je bilo koji dokument zadržan, konto partnera nije na spisku ili u knjizi nema nijednog otvorenog iznosa |
| Veći obim | 90.900 dokumenata i 255.900 stavki: prenos 53 sekunde, poređenje 106 sekundi, po jedno merenje na računaru u oblaku. Mereno pre dodavanja akcija i početnog stanja, i nije ponovljeno |
| Kolone | Sve 1.303 kolone iz 28 tabela imaju upisanu odredbu; 157 se prenosi, 22 odlučuju o postupku, 57 služi samo početnom stanju, a za 221 značenje nije poznato |
| Nezavisna provera | Tri kruga su tražila ispravke (rezervacije, iznosi popisa, izbor cenovnika, prazna polja, poruke). Posle njih su pregled koda i provera iznosa potvrdili tu verziju. Akcije i početno stanje su provereni posebno: iznosi su se slagali od početka, a tri kruga su tražila da se svaki nedostatak u podacima prijavi. Četvrti krug je potvrdio izmenu c13beb4. Provera je sopstvenim računom dobila iste iznose, količine i stanje, bez razlike. Proveravali su AI agenti, ne računovođa |

Izlaz programa: [results](../../prototypes/data-model/results/).

## Nalazi o ACIS-u

Ponovljeno na praznoj ACIS bazi sa izmišljenim podacima. Na stvarnim podacima nije provereno.

1. **Promena broja komada u paketu menja staro stanje robe**, jer ACIS i stare prodaje deli današnjim brojem. Menja se i prosečna nabavna cena.
2. Kada objekat ima poseban objekat za rezervacije, a dokument prazno polje drugog objekta, ACIS taj dokument bez upozorenja ne računa u stanje.
3. Uz jedno podešavanje, PDV kod promene cene računa se na iznos koji već sadrži PDV: 4,00 umesto 3,33 na razliku od 20,00.
4. Podrazumevana valuta je 0 u konačnom, a 1 u početnom skupu, pa valuta 1 možda znači da je niko nije izabrao.
5. Ako objekat ima poseban objekat za rezervacije, a za artikal ništa nije rezervisano, ACIS u polja za rezervisano i raspoloživo upisuje prazno umesto nule. Izveštaj koji sabira ta polja može da preskoči takve artikle.
6. ACIS u stanje upisuje cenu iz najnovijeg cenovnika i kada on tek treba da počne da važi.
7. Ako objekat ima dva cenovnika sa istim datumom, prodaja uzima onaj sa većim brojem, a tabela stanja onaj koji je kasnije unet. Cena na ekranu stanja tada može da se razlikuje od cene u prodaji.

8. Tabela u kojoj bi ACIS držao zbir po kontima ostaje prazna, jer je procedura koja je puni prazna. Početna dugovanja se zato porede sa odštampanim bruto bilansom.
9. Baza ne čuva koliko je po stavci porudžbine isporučeno, nego samo vezu između dokumenata. Isporučeno se računa po artiklu.
10. Kada niko ne unese datum isporuke, ACIS upisuje dan unosa.

## Šta nije dokazano

- Maloprodajna vrednost na početku može da se razlikuje od zbira starih dokumenata. U probi je za jedan objekat 961.762,10 prema 750.816,33, jer stara dokumenta čuvaju cenu svog dana. Računovođa bira od koje se počinje (pitanje 28).
- Program ne može da dokaže da je knjiga potpuna. Delimično zatvorena ili delimično proknjižena knjiga ne može da se prepozna. Program ispisuje račune i prijeme koji nisu proknjiženi; u izmišljenoj firmi ih je većina.
- Kako ACIS program u praksi povezuje isporuke i rezervacije sa porudžbinom nije poznato (bez rada u samom programu).
- PDV avansa i broj avansnog fiskalnog računa se ne prenose (pitanje 25).
- Početno stanje se otvara za sve objekte istog dana. Kretanje prodavnica jedne po jedne nije rešeno.

- Ništa nije probano na stvarnim podacima. Koje tabele i kolone firma koristi i dalje se ne zna (U-01).
- Poređenje ne može da otkrije pogrešno upisano značenje šifre. To potvrđuju ljudi (R-39).
- Za kolone koje se ne prenose, razlog je upisan prema nazivu, bez proučavanja svake.
- Obračun nabavne cene u novom sistemu, knjiženje, plaćanja, fiskalni računi i kupci iz maloprodaje nisu obuhvaćeni.
- Koji iznosi važe kod popisa, smer kursa i PDV na prenosnicama potvrđuje računovođa (pitanja 17 do 19). Otkup od poljoprivrednika firma nema (odgovor vlasnika, 26.12.2026).
- Svi dokumenti se prenose kao proknjiženi, jer ih ACIS tako računa u stanje. Promet se zato ne sme čitati iz nove baze dok se ne objasne ACIS oznake (pitanje 7).
- Akcije za kontakte, dobavljače, proizvođače i kategorije, kao i popusti po količini ili iznosu, zadržavaju se (pitanje 21). Dok je i jedna akcija zadržana, nova baza ne sme da služi za davanje cene kupcu.
- Ako firma vodi posebne cenovnike po načinu plaćanja ili po adresi kupca (pitanje 15), model mora da se dopuni. Program takve cenovnike po načinu plaćanja zadržava, a cenovnike po adresi ne čita.
- Lista prihvaćenih razlika nije napravljena. Plan prelaska je predlog bez probe.
- Zaštita proknjiženih dokumenata postoji samo za PostgreSQL.
- Testovi sa bazama ne rade na GitHubu, jer traže ACIS izvoz koji nije u repozitorijumu.

## Zavisnosti

Grana polazi od objedinjenih paketa 0002 do 0011, koji su spojeni u `main` (PR 13). Koristi alat iz BATCH-0008 i pravila iz BATCH-0002 i 0006. PostgreSQL 18 nije odobren (ADR-0005).

## Sledeći korak

Kada stigne izolovana kopija i vlasnik odobri rad na njoj: popis šifara i kolona koje imaju podatke, zatim prvi prenos sa spiskom zadržanih redova.
