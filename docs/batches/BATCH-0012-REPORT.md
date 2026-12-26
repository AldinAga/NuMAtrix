# BATCH-0012: nova baza i prenos podataka iz ACIS-a

**Datum:** 26.12.2026. · **Stanje:** predlog, čeka vlasnika · **Zadaci:** [TASK-0012-001 do 004](../../tasks/BATCH-0012/)

Ovo je predlog i mali probni program. Svi podaci su izmišljeni. Produkcijski server i podaci nisu korišćeni, a produkcijski kod nije pisan.

## Zaključak

Predložena je baza za artikle, cene, objekte, partnere, stanje robe i dokumente. Izmišljena firma je uneta u praznu ACIS bazu, preneta u novu i upoređena polje po polje: **nijedna razlika nije nastala u prenosu**. Program je izdvojio 10 promena cene kod kojih neto i PDV u samom ACIS-u ne daju bruto; uzrok je opisan u nalazu 3. To pokazuje da postupak radi, a ne da će stvarni podaci proći bez pitanja.

| Šta | Gde |
|---|---|
| Model baze i razlozi | [DATA-MODEL](../database/new-model/DATA-MODEL.md), [ADR-0022](../adr/0022-core-data-model-and-stock-movements.md) |
| Odakle dolazi svaki podatak | [MIGRATION-MAPPING](../database/new-model/MIGRATION-MAPPING.md), [ADR-0023](../adr/0023-migration-and-reconciliation.md) |
| Kako se prenos proverava | [RECONCILIATION](../database/new-model/RECONCILIATION.md) |
| Pitanja sa predlozima | [PITANJA-BATCH-0012](../database/new-model/PITANJA-BATCH-0012.md) |
| Probni program | [prototypes/data-model](../../prototypes/data-model/README.md) |

## Predlog ukratko

- Stanje robe se računa samo iz promena koje se ne mogu naknadno menjati. Greška se ispravlja novim dokumentom.
- Jedan dokument sa stanjima umesto dva skupa tabela, početnog i konačnog.
- Prenos ništa ne pogađa. Ako značenje šifre nije potvrđeno, ceo dokument se zadržava i ispisuje.
- Drugi program zatim poredi novu bazu sa ACIS-om: stanje, iznose, sve cene sa datumima i svako preneto polje. Do kraja probnog rada to se ponavlja svake noći.
- Model radi na PostgreSQL-u 18 i na Firebirdu 5, jer baza još nije izabrana.

## Provere

| Provera | Rezultat |
|---|---|
| Ispravni podaci, oba skupa knjiženja | 303 dokumenta i 853 stavke u svakom; 0 razlika; stanje ACIS-a ponovo izračunato iz dokumenata na sva 243 mesta (artikal i objekat). Novo stanje je isto na 240, a na 3 je ACIS istu rezervisanu robu brojao u dva objekta |
| Podaci sa greškama i neobičnim redovima | Loši redovi su zadržani ili prijavljeni, nijedan od pripremljenih slučajeva ne prekida prenos, a ostatak se i dalje slaže. Tri vrste greške ACIS nije ni dozvolio da se unesu |
| Namerno pokvarena nova baza | Otkrivena je svaka od 52 pripremljene izmene, i izmena vrednosti u svakoj koloni nove baze koja nosi prenete podatke, kao i nestala, lažna ili drugačije označena poruka za prenete redove, po jedna od svake vrste |
| Prodajna cena | Ista kao u ACIS proceduri za 20 kupaca, 3 objekta, 60 artikala i 3 datuma. Važi kada cenovnik ima cenu za taj dan. Kada je nema, ACIS uzima trenutnu cenu iz tabele stanja, a model cenu objekta na dan dokumenta ili nijednu. Akcije, koje ACIS gleda pre cenovnika, nisu obuhvaćene |
| Veći obim | 90.900 dokumenata i 255.900 stavki: prenos 53 sekunde, poređenje 106 sekundi, po jedno merenje na računaru u oblaku |
| Kolone | Svih 988 kolona iz 18 tabela ima upisanu odredbu; 129 se prenosi, 11 odlučuje o postupku, a za 201 značenje nije poznato |
| Nezavisna provera | Tri kruga su tražila ispravke (rezervacije, iznosi popisa, izbor cenovnika, prazna polja, poruke). Posle njih su pregled koda i provera iznosa potvrdili izmenjenu verziju. Provera je sopstvenim računom dobila iste iznose, količine i stanje, bez razlike. Proveravali su AI agenti, ne računovođa |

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

## Šta nije dokazano

- Ništa nije probano na stvarnim podacima. Koje tabele i kolone firma koristi i dalje se ne zna (U-01).
- Poređenje ne može da otkrije pogrešno upisano značenje šifre. To potvrđuju ljudi (R-39).
- Za kolone koje se ne prenose, razlog je upisan prema nazivu, bez proučavanja svake.
- Obračun nabavne cene u novom sistemu, knjiženje, plaćanja, fiskalni računi i kupci iz maloprodaje nisu obuhvaćeni.
- Koji iznosi važe kod popisa, smer kursa i PDV na prenosnicama potvrđuje računovođa (pitanja 17 do 19). Otkup od poljoprivrednika firma nema (odgovor vlasnika, 26.12.2026).
- Svi dokumenti se prenose kao proknjiženi, jer ih ACIS tako računa u stanje. Promet se zato ne sme čitati iz nove baze dok se ne objasne ACIS oznake (pitanje 7).
- Akcije i posebne cene kupaca nisu prenete (pitanje 21), pa nova baza još ne sme da služi za davanje cene kupcu.
- Ako firma vodi posebne cenovnike po načinu plaćanja ili po adresi kupca (pitanje 15), model mora da se dopuni. Program takve cenovnike po načinu plaćanja zadržava, a cenovnike po adresi ne čita.
- Lista prihvaćenih razlika i plan konačnog prelaska nisu napravljeni.
- Zaštita proknjiženih dokumenata postoji samo za PostgreSQL.
- Testovi sa bazama ne rade na GitHubu, jer traže ACIS izvoz koji nije u repozitorijumu.

## Zavisnosti

Grana polazi od objedinjenih paketa 0002 do 0011, koji su spojeni u `main` (PR 13). Koristi alat iz BATCH-0008 i pravila iz BATCH-0002 i 0006. PostgreSQL 18 nije odobren (ADR-0005).

## Sledeći korak

Kada stigne izolovana kopija i vlasnik odobri rad na njoj: popis šifara i kolona koje imaju podatke, zatim prvi prenos sa spiskom zadržanih redova.
