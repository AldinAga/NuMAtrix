# Brojevi upisani u kod: parametri, vrste i tipovi dokumenata

Zadatak TASK-0002-008. Izvor je izvoz strukture baze MAIN. Broj, rutina i ime promenljive su `VERIFIED`; dejstvo je `HYPOTHESIS` jer sadržaj tabela `PARAMETAR`, `VRSTA_DOKUMENTA` i `TIP_DOKUMENTA` nemamo ([U-02](../../UNKNOWN-DATA.md)).

## Rezultat

| Grupa | Ranije | Sada | Rutina |
|---|---:|---:|---:|
| parametri | 94 | **94**, potvrđeno | 128 |
| vrste dokumenata (`VRSTA_DOKUMENTA_ID`) | 49 | **68**, ispravljeno | 72 |
| tipovi dokumenata (`TIP_DOKUMENTA`) | nije brojano | **57** | 111 |

- Raniji broj 49 nije mogao da se ponovi. Novi broj obuhvata i vrednosti koje se porede preko promenljivih, u listama i pod navodnicima.
- Svako čitanje tabele `PARAMETAR` ima broj upisan u kod. `PARAMETAR_OBJEKAT` se nigde ne čita po takvom broju, pa ga verovatno koristi samo klijent ili se ne koristi.
- Parametri 276 i 474 postoje samo u komentarima, pa nisu u spisku.
- Promena reda u ovim tabelama menja obračun bez ijedne izmene koda. Zato su izvoz i njegov datum preduslov za svaku proveru na kopiji.

## Ponavljanje

```bash
python tools/metadata/hard_coded_ids.py MAIN.sql --csv data/catalog/hard_coded_ids.csv
```

Potpun spisak, jedan red po broju i rutini, sa imenima promenljivih, je u [hard_coded_ids.csv](../../data/catalog/hard_coded_ids.csv). Tabele ispod navode najviše tri rutine.

## Parametri

Dejstvo je pročitano iz imena promenljive, iz grananja koje sledi ili iz pravila na koje upućuje red. Uz „1“ važi opisano ponašanje, osim gde piše da je vrednost broj.

| ID | Dejstvo | Rutina | Primeri |
|---:|---|---:|---|
| 22 | količina za cenu u maloprodajnom izlazu računa se na komad | 5 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `P_AZURIRAJ_TRENUTNO_STANJE` i još 2 |
| 55 | amortizacija osnovnog sredstva po mesecu umesto po danu (komentar u kodu) | 2 | `DNEVNIK_UPOTREBA_BIU0_OS`, `RM_DNEVNIK_UPOTREBA_BIU0_OS` |
| 69 | evidencija ambalaže uz red dokumenta (BR-DOC-008) | 3 | `DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_BD0`, `RM_DNEVNIK_BIU0_CENA_TARIFA` |
| 79 | preračun u drugu valutu deljenjem kursom | 29 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 26 |
| 108 | broj: 0–5 bira način dodele šifre artikla, 9 isključuje; 1 je vrsta artikla, 2 kategorija | 2 | `ARTIKAL_AU0`, `P_DODELI_SIFRU_ARTIKLU` |
| 116 | u početnim knjiženjima važi cena iz konačnih | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 119 | traži se marža na ulazu (BR-PRC-017) | 12 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_AIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA` i još 9 |
| 121 | čita se, a ne koristi se | 3 | `FIN_NALOG_DNEVNIK_BIU0`, `RM_FIN_NALOG_DNEVNIK_AIU0`, `RM_ZAGLAVLJE_AIU0` |
| 122 | uključeni uslovi za akcije; zaustavlja celu pretragu akcija | 46 | `P_NADJI_CENU_IZLAZ_FIRMA`, `P_NADJI_CENU_IZLAZ_INT_OBJ`, `P_NADJI_CENU_IZLAZ_KONTAKT` i još 43 |
| 123 | uslovi akcije na nivou zaglavlja dokumenta (BR-PRC-020) | 8 | `DNEVNIK_FIN_AIU0_CENA_TARIFA`, `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA` i još 5 |
| 124 | traži se marža na izlazu (BR-PRC-017) | 6 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 3 |
| 125 | traži se rok plaćanja na izlazu, u planu, ponudi i porudžbini | 6 | `DNEVNIK_FIN_AIU0_CENA_TARIFA`, `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA` i još 3 |
| 126 | traži se rok plaćanja na izlazu; u delu trigera na ulazu (vidi rm-twins.md) | 12 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_AIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA` i još 9 |
| 127 | traži se rok plaćanja na ulazu (BR-PRC-019) | 6 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 3 |
| 134 | za kupce iz regiona 3 knjiži se PDV | 5 | `P_STORNIRAJ_PDV_U_KIR`, `P_STORNIRAJ_PDV_U_KIRRMDOK`, `P_STORNIRAJ_PDV_U_KIR_USLUGA` i još 2 |
| 136 | čita se tek posle uslova, bez efekta | 1 | `RM_ZAGLAVLJE_AIU0` |
| 144 | KEPU u konačnim dobija isti redni broj kao u početnim | 1 | `KEPU_AI0` |
| 145 | nalog u konačnim dobija isti broj kao u početnim | 1 | `RM_FIN_NALOG_AIU0` |
| 146 | PDV nivelacije u maloprodaji računa se na razliku bez PDV | 5 | `DNEVNIK_BIU0_NIVELACIJA`, `DNEVNIK_BIU0_POPIS`, `RM_DNEVNIK_BIU0_NIVELACIJA` i još 2 |
| 158 | promena partnera ili njegovog objekta menja liniju | 2 | `RM_ZAGLAVLJE_AIU0`, `ZAGLAVLJE_AIU0` |
| 159 | za interne objekte ne važe uslovi „cela firma“ | 5 | `P_NADJI_CENU_IZLAZ`, `P_NADJI_CENU_ULAZ`, `P_NADJI_C_IZL_ZA_IZNOS` i još 2 |
| 160 | nabavna cena se upisuje pri ulazu | 12 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_AIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA` i još 9 |
| 161 | prosečna cena se upisuje pri ulazu | 12 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_AIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA` i još 9 |
| 170 | uslovi po pojedinačnom artiklu imaju prednost | 5 | `P_NADJI_CENU_IZLAZ`, `P_NADJI_CENU_ULAZ`, `P_NADJI_C_IZL_ZA_IZNOS` i još 2 |
| 171 | poseban cenovnik za svaki način plaćanja | 3 | `P_IZRAC_CENU_ZA_IZLAZ`, `P_IZRAC_CENU_ZA_ULAZ`, `P_NADJI_CENU_PO_CENOVNIKU` |
| 172 | poseban cenovnik za gotovinsko plaćanje | 3 | `P_IZRAC_CENU_ZA_IZLAZ`, `P_IZRAC_CENU_ZA_ULAZ`, `P_NADJI_CENU_PO_CENOVNIKU` |
| 178 | za strane partnere upisuje se osnovica u knjige | 6 | `P_UPIS_U_KID`, `P_UPIS_U_KID_USLUGA`, `P_UPIS_U_KIR` i još 3 |
| 186 | cenovnici se vode po objektu partnera | 2 | `P_IZRAC_CENU_ZA_IZLAZ`, `P_NADJI_CENU_PO_CENOVNIKU` |
| 204 | pri ulaznoj porudžbini ili ponudi čita se količina na stanju | 2 | `RM_DNEVNIK_PONUDA_AIU0_CENA_TAR`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` |
| 205 | pri izlaznoj porudžbini ili ponudi čita se količina na stanju | 2 | `RM_DNEVNIK_PONUDA_AIU0_CENA_TAR`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` |
| 207 | broj decimala za paket | 5 | `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_POPIS`, `RM_DNEVNIK_BIU0_KALKULACIJA` i još 2 |
| 208 | broj decimala za paletu | 5 | `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_POPIS`, `RM_DNEVNIK_BIU0_KALKULACIJA` i još 2 |
| 209 | broj decimala za komada u paketu | 5 | `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_POPIS`, `RM_DNEVNIK_BIU0_KALKULACIJA` i još 2 |
| 210 | traži se način plaćanja na izlazu (BR-PRC-018) | 2 | `RM_ZAGLAVLJE_AIU0`, `ZAGLAVLJE_AIU0` |
| 211 | traži se način plaćanja na ulazu (BR-PRC-018) | 2 | `RM_ZAGLAVLJE_AIU0`, `ZAGLAVLJE_AIU0` |
| 214 | narudžbina izlaza ne traži cenu | 3 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `RM_DNEVNIK_PONUDA_AIU0_CENA_TAR`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` |
| 215 | narudžbina ulaza ne traži cenu | 3 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `RM_DNEVNIK_PONUDA_AIU0_CENA_TAR`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` |
| 217 | računa se zapremina artikla iz dimenzija | 1 | `ARTIKAL_DIMENZIJE_BIU0` |
| 218 | rabat u maloprodaji ide na cenu bez PDV (BR-PRC-056) | 6 | `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA`, `RM_DNEVNIK_BIU0_RACUN` i još 3 |
| 219 | koristi se poseban kurs partnera | 1 | `P_PRONADJI_KURS` |
| 220 | čita se, a grana koju čuva je prazna | 2 | `FIN_NALOG_DNEVNIK_BIU0`, `RM_FIN_NALOG_DNEVNIK_BIU0` |
| 223 | KEPU i trgovačka knjiga po neto vrednosti, posle rabata | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 224 | čita se, a ne koristi se | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 225 | uz 227: iznos ide u uplatu umesto u razduženje, osim za kupca iz 226 | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 226 | broj: ID kupca čiji se maloprodajni dokument knjiži u razduženje, a ne u uplatu (uz 225 i 227) | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 227 | uplatu puni finansijski nalog | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 228 | avansni račun u KIR upisuje i osnovicu | 2 | `P_UPIS_U_KIR`, `P_UPIS_U_KIR_USLUGA` |
| 229 | avansni račun u KPR upisuje i osnovicu | 1 | `P_UPIS_U_KPR` |
| 234 | otpis se knjiži u zaduženje; u procedurama za usluge bez efekta | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 237 | u trgovačku knjigu ne idu usluge | 1 | `P_UPIS_U_TRGOVACKU_KNJIGU` |
| 240 | otpis se knjiži kao storno ulaza (u knjigama samo uz 234 = 1); u procedurama za usluge bez efekta | 8 | `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA`, `P_UPIS_U_KEPU` i još 5 |
| 244 | dobavljač van PDV-a: u KPR se upisuje osnovica | 1 | `P_UPIS_U_KPR` |
| 246 | poljoprivredniku se ne knjiži PDV | 1 | `P_UPIS_U_KPR` |
| 251 | interni izlaz se upisuje u zaduženje; u procedurama za usluge bez efekta | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 253 | cena gotovog proizvoda po konačnim normativima | 1 | `P_IZRAC_CENU_GOTOVOG_PROIZVODA` |
| 254 | uslovi izlaza važe i za interne dokumente (BR-PRC-006) | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 259 | postoje akcije po količini (BR-PRC-012) | 4 | `DNEVNIK_BIU0_RACUN`, `P_NADJI_C_IZL_ZA_KOLICINU`, `RM_DNEVNIK_BIU0_RACUN` i još 1 |
| 260 | postoje akcije po iznosu (BR-PRC-013) | 6 | `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA`, `RM_DNEVNIK_BIU0_RACUN` i još 3 |
| 264 | cena predajnice po normativu | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 266 | veleprodajna marža iz matičnih podataka | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 267 | maloprodajna marža iz matičnih podataka | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 285 | početni broj dokumenta po objektu (document-numbering.md) | 2 | `P_DODELI_BROJ_DOKUMENTA`, `P_DODELI_BR_FIN_NALOGA` |
| 307 | broj decimala zaduženja kontakta | 1 | `KONTAKT_ZADUZENJE_OBRACUN_BIU0` |
| 318 | cena rada iz kategorije radnika | 1 | `RM_RADNIK_OPERACIJA_DNEV_AIU0` |
| 325 | planske cene su nabavne u izlaznom dokumentu | 5 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 2 |
| 343 | KPR/KIR: kolona oslobođenih nabavki za dobavljača van PDV-a | 2 | `P_UPIS_U_KIR`, `P_UPIS_U_KPR` |
| 357 | za strane partnere računa se carinska osnovica | 1 | `P_UPIS_U_KPR` |
| 367 | komisioni dokument se upisuje u knjigu | 1 | `P_UPIS_U_KPR` |
| 374 | u popis se upisuje prosečna fakturna cena | 3 | `DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` |
| 375 | u popis se upisuje poslednja nabavna cena | 3 | `DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` |
| 384 | povraćaj u prodaji knjiži se u zaduženje | 4 | `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE`, `P_UPIS_U_TRGOVACKU_KNJIGU` i još 1 |
| 386 | maloprodajni avans: stornira se osnovica | 3 | `P_STORNIRAJ_PDV_U_KIR`, `P_STORNIRAJ_PDV_U_KIRRMDOK`, `P_STORNIRAJ_PDV_U_KIR_USLUGA` |
| 404 | kursna korekcija cene | 2 | `DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` |
| 420 | povraćaj dobavljaču: deo u KIR, deo u KPR | 1 | `P_UPIS_U_KPR` |
| 421 | povraćaj kupca: osnovica i PDV prelaze iz KIR u KPR | 1 | `P_UPIS_U_KIR` |
| 425 | oslobođeni promet pri stornu avansa upisuje se pozitivno; PDV ostaje negativan | 3 | `P_STORNIRAJ_PDV_U_KIR`, `P_STORNIRAJ_PDV_U_KIRRMDOK`, `P_STORNIRAJ_PDV_U_KIR_USLUGA` |
| 472 | strani partner: upisuje se ukupan promet sa PDV | 2 | `P_UPIS_U_KID`, `P_UPIS_U_KIR` |
| 486 | elektronska dopuna: u KIR je rabat osnovica | 2 | `P_UPIS_U_KIR`, `P_UPIS_U_KIR_USLUGA` |
| 491 | koriste se carinske stope | 2 | `DNEVNIK_BIU0_KALKULACIJA_DVA`, `RM_DNEVNIK_BIU0_KALKULACIJA_DVA` |
| 500 | interni povraćaj ulaza: ulazna cena je poslednja nabavna | 2 | `DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` |
| 501 | isključuje obračun PDV-a na razliku po napomeni (turistička agencija, polovna dobra i slično) | 2 | `P_UPIS_U_KIR`, `P_UPIS_U_KIR_USLUGA` |
| 520 | akcija „svi artikli“ ima najmanji prioritet | 1 | `P_NADJI_CENU_IZLAZ` |
| 523 | poreska amortizacija po mesecu umesto po danu | 1 | `RM_DNEVNIK_UPOTR_PRIV_BIU0_OS` |
| 525 | amortizacija uzima u obzir oba datuma | 3 | `DNEVNIK_UPOTREBA_BIU0_OS`, `RM_DNEVNIK_UPOTREBA_BIU0_OS`, `RM_DNEVNIK_UPOTR_PRIV_BIU0_OS` |
| 534 | naručeni ulaz se ažurira u objektu | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 535 | interna narudžbina je izlazna količina | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 543 | storno PDV-a avansa upisuje osnovicu | 3 | `P_STORNIRAJ_PDV_U_KIR`, `P_STORNIRAJ_PDV_U_KIRRMDOK`, `P_STORNIRAJ_PDV_U_KIR_USLUGA` |
| 544 | u internom dokumentu važe cene za partnera | 1 | `P_NADJI_CENU_IZLAZ` |
| 565 | broj decimala cene sa PDV | 2 | `P_IZRAC_PRODV_UFAK`, `P_IZRAC_PROD_VR_BEZ_RABAT` |
| 566 | broj decimala vrednosti sa PDV | 2 | `P_IZRAC_PRODV_UFAK`, `P_IZRAC_PROD_VR_BEZ_RABAT` |
| 568 | bruto vrednost se računa pa cena | 2 | `P_IZRAC_PRODV_UFAK`, `P_IZRAC_PROD_VR_BEZ_RABAT` |
| 569 | neto vrednost se računa pa cena | 2 | `P_IZRAC_PRODV_UFAK`, `P_IZRAC_PROD_VR_BEZ_RABAT` |
| 610 | barkod dokumenta pravi se odmah | 1 | `RM_ZAGLAVLJE_BARKOD_BU0` |
| 728 | računaju se iznosi za uvoz u trošku | 1 | `RM_ZAGLAVLJE_TROSAK_BIU0` |

## Vrste dokumenata

Naziv vrste ne postoji u kodu. „Gde deluje“ je oblast rutine koja broj koristi, a u zagradi je broj rutina. Parovi početne i konačne vrste su u [rm-twins.md](rm-twins.md).

| ID | Gde deluje | Rutina | Primeri |
|---:|---|---:|---|
| 1 | obračun ulaza (1) | 1 | `DNEVNIK_BIU0_KALKULACIJA` |
| 2 | obračun izlaza (1) | 1 | `DNEVNIK_PRIV_BIU0_IZLAZ` |
| 4 | izbor cene i uslova (1), obračun izlaza (1) | 2 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_PRIV_BIU0_IZLAZ` |
| 6 | obračun ulaza (1) | 1 | `DNEVNIK_BIU0_KALKULACIJA` |
| 7 | obračun izlaza (2), izbor cene i uslova (1) | 3 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` |
| 9 | izbor cene i uslova (1) | 1 | `DNEVNIK_BIU0_CENA_TARIFA` |
| 10 | izbor cene i uslova (1) | 1 | `DNEVNIK_BIU0_CENA_TARIFA` |
| 13 | izbor cene i uslova (1) | 1 | `DNEVNIK_BIU0_CENA_TARIFA` |
| 17 | obračun ulaza (2), naručene količine (1) | 3 | `P_AZURIRAJ_NARUCENE_KOLICINE`, `RM_DNEVNIK_BIU0_KALKULACIJA`, `RM_DNEVNIK_PRIV_BIU0_ULAZ` |
| 18 | obračun izlaza (4) | 4 | `DNEVNIK_FIN_BIU0_RACUN`, `DNEVNIK_PLAN_BIU0_PRODAJA`, `RM_DNEVNIK_FIN_BIU0_RACUN` i još 1 |
| 28 | izbor cene i uslova (4) | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 29 | obračun ulaza (2) | 2 | `RM_DNEVNIK_BIU0_KALKULACIJA`, `RM_DNEVNIK_PRIV_BIU0_ULAZ` |
| 30 | obračun izlaza (6), izbor cene i uslova (4) | 10 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU0_RACUN`, `DNEVNIK_FIN_BIU1_CENA_TARIFA` i još 7 |
| 32 | izbor cene i uslova (4), obračun izlaza (2) | 6 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 3 |
| 33 | izbor cene i uslova (4), obračun izlaza (2) | 6 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 3 |
| 35 | izbor cene i uslova (4) | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 45 | izbor cene i uslova (1) | 1 | `DNEVNIK_BIU0_CENA_TARIFA` |
| 46 | izbor cene i uslova (4) | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 48 | naručene količine (1) | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 55 | osnovna sredstva i sitan inventar (9) | 9 | `DNEVNIK_UPOTREBA_BIU0_OS`, `DNEVNIK_UPOTREBA_BIU0_POPIS`, `DNEVNIK_UPOTREBA_BIU0_SI` i još 6 |
| 57 | naručene količine (1) | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 58 | izbor cene i uslova (4), obračun ulaza (2), nivelacija (1) | 7 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 4 |
| 59 | izbor cene i uslova (4), obračun ulaza (2), nivelacija (1) | 7 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 4 |
| 71 | osnovna sredstva i sitan inventar (3) | 3 | `DNEVNIK_UPOTREBA_BIU0_OS`, `P_IZRAC_VRED_SI_PO_SBR`, `RM_DNEVNIK_UPOTREBA_BIU0_OS` |
| 76 | osnovna sredstva i sitan inventar (1) | 1 | `DNEVNIK_UPOTREBA_BIU0_SI` |
| 77 | osnovna sredstva i sitan inventar (4) | 4 | `DNEVNIK_UPOTREBA_BIU0_OS`, `P_IZRAC_VRED_SI_PO_SBR`, `RM_DNEVNIK_UPOTREBA_BIU0_OS` i još 1 |
| 84 | osnovna sredstva i sitan inventar (1) | 1 | `DNEVNIK_UPOTREBA_BIU0_SI` |
| 85 | osnovna sredstva i sitan inventar (6) | 6 | `DNEVNIK_UPOTREBA_BIU0_OS`, `DNEVNIK_UPOTREBA_PRIV_BIU0_OS`, `P_IZRAC_VRED_SI_PO_SBR` i još 3 |
| 182 | finansijski nalog (1) | 1 | `P_DODELI_BR_FIN_NALOGA` |
| 183 | finansijski nalog (3) | 3 | `FIN_NALOG_BU3`, `P_DODELI_BR_FIN_NALOGA`, `RM_FIN_NALOG_BU3` |
| 198 | obračun ulaza (2), izbor cene i uslova (1) | 3 | `RM_DNEVNIK_BIU0_CENA_TARIFA`, `RM_DNEVNIK_BIU0_KALKULACIJA`, `RM_DNEVNIK_PRIV_BIU0_ULAZ` |
| 199 | izbor cene i uslova (1), obračun ulaza (1) | 2 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA` |
| 206 | pregled ili kontrola (1) | 1 | `IZV_O_KNJIZENJU` |
| 207 | pregled ili kontrola (1) | 1 | `RM_IZV_O_KNJIZENJU` |
| 218 | osnovna sredstva i sitan inventar (9) | 9 | `DNEVNIK_UPOTREBA_BIU0_OS`, `DNEVNIK_UPOTREBA_BIU0_POPIS`, `DNEVNIK_UPOTREBA_BIU0_SI` i još 6 |
| 226 | naručene količine (1) | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 228 | naručene količine (1) | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 233 | obračun izlaza (3), izbor cene i uslova (1), naručene količine (1), zakonske knjige (1) | 6 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 3 |
| 234 | obračun izlaza (6), pregled ili kontrola (5), izbor cene i uslova (4), naručene količine (1), zakonske knjige (1) | 17 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU0_RACUN`, `DNEVNIK_FIN_BIU1_CENA_TARIFA` i još 14 |
| 236 | pregled ili kontrola (1) | 1 | `RM_TROSAK` |
| 237 | pregled ili kontrola (1) | 1 | `TROSAK` |
| 239 | osnovna sredstva i sitan inventar (4) | 4 | `DNEVNIK_UPOTREBA_BIU0_POPIS`, `DNEVNIK_UPOT_PRIV_BIU0_POPIS`, `RM_DNEVNIK_UPOTREBA_BIU0_POPIS` i još 1 |
| 243 | osnovna sredstva i sitan inventar (4) | 4 | `DNEVNIK_UPOTREBA_BIU0_POPIS`, `DNEVNIK_UPOT_PRIV_BIU0_POPIS`, `RM_DNEVNIK_UPOTREBA_BIU0_POPIS` i još 1 |
| 254 | izbor cene i uslova (4) | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 255 | izbor cene i uslova (1) | 1 | `DNEVNIK_BIU0_CENA_TARIFA` |
| 262 | osnovna sredstva i sitan inventar (2) | 2 | `DNEVNIK_UPOTREBA_BIU0_OS`, `RM_DNEVNIK_UPOTREBA_BIU0_OS` |
| 280 | osnovna sredstva i sitan inventar (3) | 3 | `DNEVNIK_UPOTREBA_BIU0_OS`, `P_IZRAC_VRED_SI_PO_SBR`, `RM_DNEVNIK_UPOTREBA_BIU0_OS` |
| 308 | izbor cene i uslova (4), obračun izlaza (2) | 6 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 3 |
| 309 | obračun izlaza (2), izbor cene i uslova (1) | 3 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` |
| 378 | obračun izlaza (4) | 4 | `DNEVNIK_PONUDA_BIU0_IZLAZ`, `RM_DNEVNIK_PONUDA_BIU0_IZLAZ`, `RM_DNEVNIK_PRIV_BIU0_IZLAZ` i još 1 |
| 379 | obračun izlaza (2) | 2 | `DNEVNIK_PONUDA_BIU0_IZLAZ`, `RM_DNEVNIK_PONUDA_BIU0_IZLAZ` |
| 394 | pregled ili kontrola (2) | 2 | `ERR_ROB_DOK_BEZ_NABC`, `ERR_ROB_DOK_BEZ_NABC_RM` |
| 418 | naručene količine (1) | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 610 | obračun izlaza (2) | 2 | `RM_DNEVNIK_PRIV_BIU0_IZLAZ`, `RM_DNEVNIK_PRIV_BIU0_IZLAZ_DVA` |
| 711 | izbor cene i uslova (4) | 4 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_FIN_BIU1_CENA_TARIFA`, `RM_DNEVNIK_BIU0_CENA_TARIFA` i još 1 |
| 729 | osnovna sredstva i sitan inventar (1) | 1 | `P_IZRAC_VRED_SI_PO_SBR` |
| 743 | izbor cene i uslova (1) | 1 | `DNEVNIK_BIU0_CENA_TARIFA` |
| 768 | pregled ili kontrola (3), ostalo (1) | 4 | `PREUREDI_KURS_KOMPENZACIJE`, `RM_KOMPENZACIJA`, `VW_CESIJA` i još 1 |
| 769 | pregled ili kontrola (1), ostalo (1) | 2 | `KOMPENZACIJA`, `PREUREDI_KURS_KOMPENZACIJE` |
| 770 | obračun izlaza (1) | 1 | `DNEVNIK_PRIV_BIU0_IZLAZ` |
| 774 | naručene količine (1) | 1 | `P_AZURIRAJ_NARUCENE_KOLICINE` |
| 791 | pregled ili kontrola (1) | 1 | `VW_RESURS_NEFAKTURISANO` |
| 793 | zakonske knjige (2) | 2 | `P_UPIS_U_KIR`, `P_UPIS_U_KIR_USLUGA` |
| 794 | zakonske knjige (2) | 2 | `P_UPIS_U_KIR`, `P_UPIS_U_KIR_USLUGA` |
| 795 | zakonske knjige (5) | 5 | `P_STORNIRAJ_PDV_U_KIR`, `P_STORNIRAJ_PDV_U_KIRRMDOK`, `P_STORNIRAJ_PDV_U_KIR_USLUGA` i još 2 |
| 796 | zakonske knjige (5) | 5 | `P_STORNIRAJ_PDV_U_KIR`, `P_STORNIRAJ_PDV_U_KIRRMDOK`, `P_STORNIRAJ_PDV_U_KIR_USLUGA` i još 2 |
| 875 | stanje i prosečna cena (1) | 1 | `P_AZURIRAJ_TRENUTNO_STANJE` |
| 882 | obračun izlaza (5), akcije (5) | 10 | `RM_AKCIJA_IZLAZ_AU0`, `RM_AKCIJA_MARZA_IZLAZ_AU0`, `RM_AKCIJA_MARZA_ULAZ_AIU0` i još 7 |

## Tipovi dokumenata

Tip je grublja podela: jedna vrsta ima jedan tip. Po njemu trigeri biraju obračun ulaza, izlaza, nivelacije ili popisa.

| ID | Gde deluje | Rutina | Primeri |
|---:|---|---:|---|
| 1 | izbor cene i uslova (12), obračun ulaza (6), pregled ili kontrola (5), zbir dokumenta (4), zakonske knjige (4), stanje i prosečna cena (3), ostalo (2), akcije (1) | 37 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 34 |
| 2 | izbor cene i uslova (13), obračun izlaza (6), zakonske knjige (4), pregled ili kontrola (1), ostalo (1) | 25 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 22 |
| 3 | izbor cene i uslova (6), obračun ulaza (6), zakonske knjige (5), obračun izlaza (4), osnovna sredstva i sitan inventar (4), zbir dokumenta (4), pregled ili kontrola (3), stanje i prosečna cena (1), akcije (1), ostalo (1) | 35 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 32 |
| 4 | izbor cene i uslova (13), obračun izlaza (6), zakonske knjige (5), obračun ulaza (4), osnovna sredstva i sitan inventar (4), pregled ili kontrola (1), ostalo (1) | 34 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 31 |
| 5 | izbor cene i uslova (25), osnovna sredstva i sitan inventar (10), obračun ulaza (6), pregled ili kontrola (6), zbir dokumenta (4), zakonske knjige (4), stanje i prosečna cena (3), ostalo (2), akcije (1) | 61 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 58 |
| 6 | izbor cene i uslova (23), osnovna sredstva i sitan inventar (10), obračun izlaza (6), zakonske knjige (4), pregled ili kontrola (2), ostalo (1) | 46 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 43 |
| 7 | izbor cene i uslova (6), zbir dokumenta (4), obračun ulaza (3), naručene količine (1), ostalo (1), pregled ili kontrola (1) | 16 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_AIU0_CENA_TARIFA` i još 13 |
| 8 | izbor cene i uslova (6), obračun izlaza (3), pregled ili kontrola (2), naručene količine (1), ostalo (1) | 13 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_AIU0_CENA_TARIFA` i još 10 |
| 9 | popis (2) | 2 | `DNEVNIK_PRIV_BIU0_POPIS`, `RM_DNEVNIK_PRIV_BIU0_POPIS` |
| 10 | izbor cene i uslova (12), osnovna sredstva i sitan inventar (11), zakonske knjige (4), pregled ili kontrola (3), stanje i prosečna cena (3), zbir dokumenta (3), popis (2), ostalo (2) | 40 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_POPIS`, `DNEVNIK_FIN_AIU0_CENA_TARIFA` i još 37 |
| 11 | izbor cene i uslova (13), obračun izlaza (4), zakonske knjige (4), osnovna sredstva i sitan inventar (2), pregled ili kontrola (1), ostalo (1) | 25 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 22 |
| 12 | izbor cene i uslova (6), obračun izlaza (3), pregled ili kontrola (1) | 10 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_AIU0_CENA_TARIFA` i još 7 |
| 13 | izbor cene i uslova (5), obračun ulaza (2), pregled ili kontrola (1) | 8 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PLAN_BIU0_NABAVKA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA` i još 5 |
| 14 | izbor cene i uslova (5), obračun izlaza (2), pregled ili kontrola (1) | 8 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PLAN_BIU0_PRODAJA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA` i još 5 |
| 15 | izbor cene i uslova (12), zakonske knjige (4), nivelacija (3), zbir dokumenta (3), pregled ili kontrola (2), stanje i prosečna cena (2), ostalo (1) | 27 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_NIVELACIJA`, `DNEVNIK_FIN_AIU0_CENA_TARIFA` i još 24 |
| 16 | osnovna sredstva i sitan inventar (11) | 11 | `DNEVNIK_UPOTREBA_BIU0_OS`, `DNEVNIK_UPOTREBA_PRIV_BIU0_OS`, `P_IZRAC_UK_VRED_DOK_UPOTREBA` i još 8 |
| 17 | osnovna sredstva i sitan inventar (11) | 11 | `DNEVNIK_UPOTREBA_BIU0_OS`, `DNEVNIK_UPOTREBA_PRIV_BIU0_OS`, `P_IZRAC_UK_VRED_DOK_UPOTREBA` i još 8 |
| 18 | osnovna sredstva i sitan inventar (11) | 11 | `DNEVNIK_UPOTREBA_BIU0_OS`, `DNEVNIK_UPOTREBA_PRIV_BIU0_OS`, `P_IZRAC_UK_VRED_DOK_UPOTREBA` i još 8 |
| 19 | osnovna sredstva i sitan inventar (11) | 11 | `DNEVNIK_UPOTREBA_BIU0_OS`, `DNEVNIK_UPOTREBA_PRIV_BIU0_OS`, `P_IZRAC_UK_VRED_DOK_UPOTREBA` i još 8 |
| 20 | obračun izlaza (3), izbor cene i uslova (2) | 5 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_BIU0_IZLAZ`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` i još 2 |
| 23 | obračun ulaza (6), zakonske knjige (5), obračun izlaza (4), zbir dokumenta (3), pregled ili kontrola (1), ostalo (1) | 20 | `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA`, `DNEVNIK_BIU0_RACUN` i još 17 |
| 24 | obračun izlaza (6), zakonske knjige (5), obračun ulaza (4), pregled ili kontrola (1), ostalo (1) | 17 | `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA`, `DNEVNIK_BIU0_RACUN` i još 14 |
| 25 | zakonske knjige (4), zbir dokumenta (3), pregled ili kontrola (1), ostalo (1) | 9 | `P_IZRACUNAJ_UK_ROBA_I_USL_DOK`, `P_IZRACUNAJ_UK_VREDNOSTI_DOK`, `P_IZRACUNAJ_UK_VRED_DOK_USL` i još 6 |
| 26 | obračun izlaza (5), zakonske knjige (4), izbor cene i uslova (2), pregled ili kontrola (1), ostalo (1) | 13 | `DNEVNIK_FIN_BIU0_RACUN`, `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_BIU0_IZLAZ` i još 10 |
| 27 | izbor cene i uslova (25), obračun ulaza (4), zakonske knjige (4), zbir dokumenta (3), akcije (1), pregled ili kontrola (1), ostalo (1) | 39 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 36 |
| 28 | izbor cene i uslova (23), obračun izlaza (4), zakonske knjige (4), pregled ili kontrola (1), ostalo (1) | 33 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 30 |
| 29 | izbor cene i uslova (5), zbir dokumenta (3), obračun ulaza (2), pregled ili kontrola (1) | 11 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_BIU0_ULAZ` i još 8 |
| 30 | izbor cene i uslova (5), obračun izlaza (2), pregled ili kontrola (1) | 8 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_BIU0_IZLAZ` i još 5 |
| 31 | obračun izlaza (3), pregled ili kontrola (3), izbor cene i uslova (2) | 8 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_BIU0_IZLAZ`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` i još 5 |
| 32 | pregled ili kontrola (1) | 1 | `VW_SERIJA_I_DATUM_ISTEKA` |
| 33 | izbor cene i uslova (6), zbir dokumenta (3), popis (2) | 11 | `DNEVNIK_PLAN_AIU0_CENA_TARIFA`, `DNEVNIK_PONUDA_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_AIU0_CENA_TARIFA` i još 8 |
| 34 | obračun izlaza (3), izbor cene i uslova (2), pregled ili kontrola (1) | 6 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_BIU0_IZLAZ`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF` i još 3 |
| 35 | izbor cene i uslova (13), obračun ulaza (3), naručene količine (1), pregled ili kontrola (1) | 18 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_BIU0_ULAZ`, `P_AZURIRAJ_NARUCENE_KOLICINE` i još 15 |
| 36 | izbor cene i uslova (25), osnovna sredstva i sitan inventar (10), obračun ulaza (6), obračun izlaza (4), zakonske knjige (4), zbir dokumenta (3), pregled ili kontrola (2), akcije (1), ostalo (1) | 56 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 53 |
| 37 | izbor cene i uslova (23), osnovna sredstva i sitan inventar (10), obračun ulaza (4), obračun izlaza (4), zakonske knjige (4), pregled ili kontrola (2), ostalo (1) | 48 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 45 |
| 40 | zakonske knjige (4), obračun izlaza (2) | 6 | `DNEVNIK_FIN_BIU0_RACUN`, `P_UPIS_U_KEPU`, `P_UPIS_U_KEPU_USLUGE` i još 3 |
| 43 | izbor cene i uslova (2), obračun izlaza (2) | 4 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF`, `RM_DNEVNIK_PRIV_BIU0_IZLAZ` i još 1 |
| 44 | ostalo (3) | 3 | `P_IZRACUNAJ_ZARADE_PRIMANJA_UK`, `P_IZRACUNAJ_ZARADE_UKUPNO`, `P_IZRAC_ZARADE_PO_RADNIKU` |
| 45 | osnovna sredstva i sitan inventar (2) | 2 | `DNEVNIK_UPOTREBA_PRIV_BIU0_OS`, `RM_DNEVNIK_UPOTR_PRIV_BIU0_OS` |
| 47 | obračun ulaza (3), izbor cene i uslova (2) | 5 | `DNEVNIK_PRIV_AIU0_CENA_TARIFA`, `DNEVNIK_PRIV_BIU0_ULAZ`, `RM_DNEVNIK_PRIV_BI0_ULAZ_DVA` i još 2 |
| 48 | izbor cene i uslova (13), obračun izlaza (4), zakonske knjige (4), pregled ili kontrola (1), ostalo (1) | 23 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 20 |
| 49 | izbor cene i uslova (11), obračun izlaza (4) | 15 | `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA`, `P_NADJI_CENU_IZLAZ` i još 12 |
| 51 | izbor cene i uslova (11) | 11 | `P_NADJI_CENU_IZLAZ`, `P_NADJI_CENU_ULAZ`, `P_NADJI_C_IZL_ZA_IZNOS` i još 8 |
| 52 | izbor cene i uslova (11) | 11 | `P_NADJI_CENU_IZLAZ`, `P_NADJI_CENU_ULAZ`, `P_NADJI_C_IZL_ZA_IZNOS` i još 8 |
| 53 | izbor cene i uslova (11) | 11 | `P_NADJI_CENU_IZLAZ`, `P_NADJI_CENU_ULAZ`, `P_NADJI_C_IZL_ZA_IZNOS` i još 8 |
| 55 | izbor cene i uslova (8), zakonske knjige (6), obračun izlaza (4), pregled ili kontrola (3), obračun ulaza (2), akcije (1), ostalo (1) | 25 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 22 |
| 56 | izbor cene i uslova (9), obračun izlaza (6), obračun ulaza (4), zakonske knjige (4), stanje i prosečna cena (1), pregled ili kontrola (1), ostalo (1) | 26 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 23 |
| 57 | izbor cene i uslova (19), obračun izlaza (4), pregled ili kontrola (4), zakonske knjige (4), osnovna sredstva i sitan inventar (2), obračun ulaza (2), akcije (1), ostalo (1) | 37 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 34 |
| 58 | izbor cene i uslova (21), obračun izlaza (6), obračun ulaza (4), zakonske knjige (4), osnovna sredstva i sitan inventar (2), pregled ili kontrola (2), stanje i prosečna cena (1), ostalo (1) | 41 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 38 |
| 60 | obračun izlaza (1) | 1 | `RM_DNEVNIK_PRIV_BIU0_IZLAZ` |
| 62 | obračun ulaza (6), izbor cene i uslova (4), akcije (1), zakonske knjige (1) | 12 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_KALKULACIJA`, `DNEVNIK_BIU0_KALKULACIJA_DVA` i još 9 |
| 63 | obračun izlaza (6), izbor cene i uslova (5), zakonske knjige (2) | 13 | `DNEVNIK_BIU0_CENA_TARIFA`, `DNEVNIK_BIU0_RACUN`, `DNEVNIK_BIU0_RACUN_DVA` i još 10 |
| 64 | ostalo (1) | 1 | `P_AZURIRAJ_REZERVISANE_KOLICINE` |
| 65 | ostalo (1) | 1 | `P_AZURIRAJ_REZERVISANE_KOLICINE` |
| 70 | zakonske knjige (4), zbir dokumenta (3), obračun ulaza (2) | 9 | `DNEVNIK_FIN_BIU0_RACUN_ULAZ`, `P_IZRACUNAJ_UK_ROBA_I_USL_DOK`, `P_IZRACUNAJ_UK_VREDNOSTI_DOK` i još 6 |
| 77 | obračun izlaza (2), izbor cene i uslova (1) | 3 | `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF`, `RM_DNEVNIK_PRIV_BIU0_IZLAZ`, `RM_DNEVNIK_PRIV_BIU0_IZLAZ_DVA` |
| 78 | obračun ulaza (2), izbor cene i uslova (1) | 3 | `RM_DNEVNIK_PRIV_BI0_ULAZ_DVA`, `RM_DNEVNIK_PRIV_BIU0_CENA_TARIF`, `RM_DNEVNIK_PRIV_BIU0_ULAZ` |

## Zahtev za izvoz

Za administratora, sa vraćene izolovane kopije, nikad sa produkcije. Format: CSV, UTF-8, sa zaglavljem, i datum kopije.

| Tabela | Kolone | Redovi |
|---|---|---|
| `PARAMETAR` | `ID`, `PROGRAMSKI_MODUL_ID`, `NAZIV`, `VREDNOST`, `NUM_VREDNOST`, `KAR_VREDNOST`, `DEF_LOG_VREDNOST`, `DEF_NUM_VREDNOST`, `DEF_KAR_VREDNSOT`, `VARIJABLA_U_KODU`, `NE_KORISTI_SE` | svi; 94 iz spiska su obavezna |
| `PARAMETAR_OBJEKAT` | `PARAMETAR_ID`, `OBJEKAT_ID`, `VREDNOST`, `NUM_VREDNOST`, `KAR_VREDNOST` | svi |
| `VRSTA_DOKUMENTA` | sve kolone | svi |
| `TIP_DOKUMENTA` | `ID`, `NAZIV`, `NAPOMENA`, `FIN_NALOG_GRUPA_ID`, `NE_KORISTI_SE` | svi |
| `VRSTA_DOKUMENTA_POC_KON` | `POC_VRSTA_DOKUMENTA_ID`, `KON_DOKUMENT_VRSTA_ID`, `NAPOMENA`, `NE_KORISTI_SE` | svi |

`DEF_KAR_VREDNSOT` je tako napisano u bazi. `KAR_VREDNOST` može da sadrži putanje, adrese ili lozinke: administrator je pregleda pre predaje, a izvoz se ne stavlja u repozitorijum ([SECURITY.md](../../SECURITY.md)).

## Ograničenja

- Obuhvaćeni su procedure, trigeri i pogledi baze MAIN. Klijentski program ima svoje brojeve koji se ovde ne vide.
- Broj se nalazi po imenu promenljive ili kolone. Vrednost koja se prvo upiše u promenljivu drugog imena može da nedostaje.
- Nula nije brojana, jer je kod koristi kao „nije zadato“.
- Vrednosti upisane u naredbama `INSERT` alat ne traži; nezavisna pretraga ih nije našla.
- Vrsta 394 je i podrazumevana vrednost kolone `VRSTA_DOKUMENTA_ID_PRVO_ZAD` u tabelama `OBJEKAT` i `KONTAKT_ZADUZENJE`.
- Dejstvo je nezavisno provereno za oko 60 od 94 parametra, uglavnom na prvom mestu upotrebe.
- Vrsta se poredi i kao tekst na nekoliko mesta; to ne menja spisak.
