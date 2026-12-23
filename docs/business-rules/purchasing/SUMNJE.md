# Sumnje na greške u starom sistemu: nabavka

Nijedna nije ispravljena. Status svih: HYPOTHESIS. „Izvršeno“ znači da je ponašanje dobijeno na izolovanoj Firebird 3 bazi sa izmišljenim redovima. Ponašanje je utvrđeno; namera i uticaj na firmu nisu.

Greške plana, ponude i finansijskog ulaza koje su već opisane (R-01, R-07, R-08, R-14) su u [rm-twins](../../database/rm-twins.md), a greške obračuna reda u [BR-PRC-061](../line-calculation/BR-PRC-061.md) do 064.

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-NB-01 | Početna narudžbina: unos zavisnog troška, iznosa ili procenta, postavlja fakturnu cenu i vrednost na 0; sledeća izmena količine i nabavnu | `RM_DNEVNIK_PRIV_BIU0_ULAZ` 795–860, 987–988 | izvršeno | Narudžbina bez cene; pogrešna procena nabavke | [BR-DOC-106](BR-DOC-106.md) |
| S-NB-02 | `P_IZRACUNAJ_PROC_ZAV_TR` ne gleda traženi dokument, spaja po pogrešnom ID-ju i množi brojem redova | 10–15, 19–24 | izvršeno, oba skupa | Ako je klijent koristi za raspodelu, trošak je tuđ ili višestruk | [BR-DOC-104](BR-DOC-104.md) |
| S-NB-03 | Ispravka već obračunatog računa troška uz pravo na odbitak (`PDV_SE_MOZE_ODBITI` = 1), partner u PDV-u: nov neto ostavlja stari bruto i daje PDV −20. Nov bruto ostavlja stari neto i PDV | `ZAGLAVLJE_TROSAK_BIU0` 62, 118–133 | izvršeno, oba skupa | Pogrešan PDV i osnovica u KPR, jer se iznosi samo prepisuju (BR-TAX-015) | [BR-DOC-102](BR-DOC-102.md) |
| S-NB-04 | Povraćaj dobavljaču ne umanjuje zavisni trošak; trošak vraćene robe prelazi na ostatak ili sledeći prijem | ponašanje reda tipa 3 | izvršeno, oba skupa | Prosek 116,6667 umesto 110; vrednost 100 na 0 komada | [BR-DOC-107](BR-DOC-107.md) |
| S-NB-05 | Trošak poslat u istoj naredbi sa količinom ili cenom postaje 0 | `KALKULACIJA` 555–560, 1101 | izvršeno, oba skupa | Nabavna vrednost bez troška, ako klijent šalje sve odjednom | [BR-DOC-101](BR-DOC-101.md) |
| S-NB-06 | Izmena količine ponovo računa trošak reda iz procenta na 2 decimale i vrednosti pre rabata, iako je račun fiksan; razlika se ne prijavljuje | `KALKULACIJA` 555–560 | izvršeno, oba skupa | Zaliha i račun troška se ne slažu: 390 prema 400; uz rabat 45 postaje 55, pa 55,60 posle vraćanja količine | [BR-DOC-101](BR-DOC-101.md) |
| S-NB-07 | Delimičan prijem zatvara celu narudžbinu (vrste sa spiska) ili je ne umanjuje | `P_AZURIRAJ_NARUCENE_KOLICINE` 27–48 | izvršeno | Naručeno 0 ili 100 umesto 60, i kada je prijem storniran; dupla ili izostala nabavka | [BR-DOC-105](BR-DOC-105.md) |
| S-NB-08 | Konačnu narudžbinu zatvara početni dokument vrste 233 sa istim brojem u `ZAGLAVLJE_ID` | isto, 165–169 | izvršeno; mehanizam već u R-09 | Naručeno 0 umesto 100 | [BR-DOC-105](BR-DOC-105.md) |
| S-NB-09 | Unos paketa: količina se odmah prepiše iz broja paleta; unos paleta nema efekta | početni plan 185, 197; početna narudžbina 191, 205 | izvršeno | 3 paketa po 10 daju 0 ili staru količinu umesto 30 | [BR-DOC-106](BR-DOC-106.md) |
| S-NB-10 | Konačni plan, ponuda i narudžbina uvek množe kursom, bez parametra 79 | konačni plan 160–169; ponuda 159–168; narudžbina 163–172 | izvršeno | Uz 79 različito od 1 cena 0,4250 umesto 5.882,3529 | [BR-DOC-106](BR-DOC-106.md) |
| S-NB-11 | `P_PREUREDI_KURS` briše kurs dokumenta bez kursa u listi, zavisno od prethodnog reda | 29–38 i parnjaci | izvršeno za početno zaglavlje | Gubi se ručno upisan kurs | [BR-DOC-108](BR-DOC-108.md) |
| S-NB-12 | `P_PREUREDI_KURS` upisuje kurs iz `KURS` i dokumentima treće valute | ceo tok; `P_PRONADJI_KURS` 43–87 | izvršeno | U zaglavlju 118 umesto 102. Obračun reda i dalje koristi 102 ako za taj dan postoji zapis u `KURS_DNEVNIK` | [BR-DOC-108](BR-DOC-108.md) |
| S-NB-13 | Preklopljene veze artikla sa carinskom stopom zaustavljaju unos reda | `P_PRONADJI_ID_CARINSKE_STOPE` 26–31 | izvršeno | Ne može se uneti nijedan red za taj artikal; sa PDV tarifom to ne važi | [BR-DOC-109](BR-DOC-109.md) |
| S-NB-14 | Istekla carinska stopa daje carinu 0 bez poruke, i na starom redu posle izmene datuma i količine | `P_NADJI_CARINSKU_STOPU` 27–50 | izvršeno, oba skupa | Carina 5.860 nestaje iz nabavne vrednosti | [BR-DOC-109](BR-DOC-109.md) |
| S-NB-15 | Isti carinski kod ne može da se upiše na dva artikla | ključ `UNQ1_ARTIKAL_CARINSKI_KOD` | izvršeno | Ako više artikala ima isti kod, evidencija je nepotpuna | [BR-DOC-109](BR-DOC-109.md) |
| S-NB-16 | Trošak partnera van PDV-a: oslobođene nabavke su bruto ili neto, zavisno od redosleda unosa | `ZAGLAVLJE_TROSAK_BIU0` 190 i 205 | izvršeno, oba skupa | 480 ili 400 za isti račun | [BR-DOC-102](BR-DOC-102.md) |
| S-NB-17 | PDV troška bez prava na odbitak nije zapisan ni u jednoj koloni | 78–88, 106–116 | izvršeno, oba skupa | Neodbitni PDV 80 vidljiv samo kao razlika; `PDV_NE_ODBITI` = 0 | [BR-DOC-102](BR-DOC-102.md) |
| S-NB-18 | Podela troška: zbir se ne proverava, ostatak se gubi, promena računa se ne prenosi; u konačnom unos neta ne računa bruto ni obrnuto | `ZAGLAVLJE_TROSAK_PODELA_BIU0` 11–50 | izvršeno, oba skupa | 999,90 od 1.000; podela po starom iznosu | [BR-DOC-103](BR-DOC-103.md) |
| S-NB-19 | Podela troška: deljenje nulom uz račun 0 i prekoračenje za bruto preko 21.474.836,47 | 45, 49; domen kolone `IZNOS_SA_PDV` | izvršeno, oba skupa | Upis nije moguć | [BR-DOC-103](BR-DOC-103.md) |
| S-NB-20 | Konačni račun troška: rok i datum plaćanja se ne računaju, iako formule postoje | `ZAGLAVLJE_TROSAK_BIU0` 21–40, 222–230 | izvršeno | Datum plaćanja ostaje star u konačnom, u početnom se računa | [BR-DOC-102](BR-DOC-102.md) |
| S-NB-21 | `ERR_NE_PROKNJ_TROSAK_PODELA` ne vidi neproknjižen račun bez podele; `ERR_ROB_DOK_UL_BEZ_NABC` ne vidi praznu vrednost | 22–27; 32–37 | izvršeno, konačni | Lažan osećaj da je sve provereno | [BR-DOC-104](BR-DOC-104.md) |
| S-NB-22 | Kurs promenjen u zaglavlju, zatim izmena količine: menja se cena u valuti umesto dinarske | obračun reda, [BR-PRC-060](../line-calculation/BR-PRC-060.md) | izvršeno, oba skupa | Cena dobavljača 50 EUR postaje 49,6610 EUR; zaliha ostaje po starom kursu | [BR-DOC-108](BR-DOC-108.md) |
| S-NB-23 | `ZAGLAVLJE_INO`: neispravna podrazumevana vrednost vremena; `JCD_IZLAZ_ID` različitog tipa u dva skupa | definicija tabele | izvršeno | Prenos uvoznih podataka u konačni dokument može da ne uspe | [BR-DOC-109](BR-DOC-109.md) |
| S-NB-24 | Povraćaj dobavljaču unet jednim INSERT-om ostaje sa pozitivnom količinom i ulaznim PDV 0; kasnija izmena cene daje pozitivan PDV | `KALKULACIJA` 236–249 (menja samo pri izmeni) | izvršeno, oba skupa | Zaliha raste umesto da pada: 14 umesto 6. Isto kao S-RK-04 za kupca | [BR-DOC-107](BR-DOC-107.md) |
| S-NB-25 | Račun troška bez `DATUM_DOK_PP` ili bez tarife za taj dan: stopa 0 bez poruke | `ZAGLAVLJE_TROSAK_BIU0` 50–56 | izvršeno, oba skupa | Bruto = neto, PDV 0; izgubljen odbitak | [BR-DOC-102](BR-DOC-102.md) |
| S-NB-26 | Unos osnovice posebne stope ne umanjuje opštu; bez tarife vrste 2 koristi se opšta stopa | isto, 211–221 | izvršeno, oba skupa | Zbir osnovica 500 za račun od 400; PDV po pogrešnoj stopi | [BR-DOC-102](BR-DOC-102.md) |
| S-NB-27 | Konačna narudžbina: procenat troška ne deluje pri unosu, nego tek pri sledećoj izmeni količine | `DNEVNIK_PRIV_BIU0_ULAZ` | izvršeno | Ista narudžbina ima trošak 0 ili 33,75, zavisno od redosleda | [BR-DOC-106](BR-DOC-106.md) |

## Prvo proveriti na kopiji

1. Zbir troška na redovima naspram računa troška, po prijemu (S-NB-02, 05, 06).
2. Računi troška sa negativnim PDV ili gde neto + PDV nije bruto (S-NB-03), ili sa praznim datumom (S-NB-25).
3. Artikli sa količinom 0 i vrednošću različitom od 0 posle povraćaja (S-NB-04).
4. Redovi tipa 3 sa pozitivnom količinom (S-NB-24).
5. Redovi stranih dobavljača sa carinom 0 (S-NB-14) i dokumenti treće valute (S-NB-12).
