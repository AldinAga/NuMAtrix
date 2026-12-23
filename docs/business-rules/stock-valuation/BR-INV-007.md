# BR-INV-007: Naknadna izmena ulaza i preračun izlaza

| Polje | Sadržaj |
|---|---|
| Proces | Promena cene na starom ulaznom dokumentu |
| Status | HYPOTHESIS |
| Odluka | nije doneta. Potrebna je odluka računovođe: da li se ranije razduženje ispravlja |

## Pravilo: šta se dešava samo od sebe

1. Triger menja samo stavku koja se menja. Nijedan triger ne menja druge stavke, ni količine i cene u zbirnoj tabeli.
2. Kada neko pozove potpuni preračun, novi ulaz ulazi u saldo, a stari izlazi ostaju po staroj ceni.
3. Cela razlika pada na preostalu količinu. Ako je količina nula, ostaje skrivena i prelazi na sledeći ulaz (BR-INV-003).
4. Nabavna vrednost prodate robe i razlika u ceni na starim izlazima se ne menjaju.
5. Poslednja cena se menja samo ako je izmenjen dokument poslednji po BR-INV-004.

## Pravilo: poseban preračun izlaza

`P_AZUR_NAB_C_ART_PO_OBJ` prolazi sve stavke objekata sa `VRSTA_OBJEKTA_ID < 6`, po artiklu, datumu i vremenu rada. Za svaku poziva `P_AZURIRAJ_TREN_STANJE_U_DOK`. Baza ga ne poziva; pozivalac može biti samo klijent ili administrator. Komentari kolona u `VRSTA_DOKUMENTA` pominju ažuriranje nabavnih i fakturnih cena u dokumentu i parametar 474 koji ga pokreće pri izradi konačnog dokumenta. Da li tada radi baš ova procedura nije poznato.

Za jednu stavku, ako tip dokumenta **nije** 1, 3, 5 ili 10:

| # | Uslov nad stavkama pre nje | Nova nabavna i fakturna, bez poreza |
|---:|---|---|
| 1 | Stanje > 0 i oba salda > 0 | saldo / stanje |
| 2 | Stanje ≠ 0, a uslov 1 nije ispunjen | cena poslednjeg ranijeg ulaza tipa 1, 5 ili 10; ako ga nema, **NULL** |
| 3 | Stanje = 0 i ukupan ulaz > 0 | prosek ranijih ulaza |
| 4 | Ostalo | cena poslednjeg ranijeg ulaza tipa 1, 5 ili 10; ako ga nema, **NULL** |

„Pre nje" su stavke sa ranijim datumom i stavke istog datuma sa manjim `ID`, bez stavki istog dokumenta. „Poslednji raniji ulaz" u granama 2 i 4 ima strože uslove: zbir `DATUM_DOKUMENTA + VREME_RADA` mora biti strogo manji od onog na tekućoj stavci, a dokumenti sa tekstom `IZLAZNA NIVELACIJA` u napomeni se preskaču. Redosled je samo po datumu dokumenta, pa izbor između više ulaza istog dana nije određen.

U grani 3 konačni skup dodatno traži da su oba zbira ulaza veća od 0.

Za tipove koje obrađuje `*_BIU0_RACUN`, promena nabavne cene bez poreza ponovo računa nabavnu vrednost, cenu sa porezom i razliku u ceni. Posle toga treba ponoviti potpuni preračun zbirne tabele.

## Zaokruživanje

Kao u BR-INV-002: saldo na 2, cena na 4 decimale.

## Dokazi

- `P_AZURIRAJ_TREN_STANJE_U_DOK`: tipovi 52, skup stavki 71–88, grane 95–223 (`RM_`), konačni od 227; poslednji raniji ulaz 113–147 i 177–211, konačni 296–330 i 361–395.
- `P_AZUR_NAB_C_ART_PO_OBJ`: 9–34.
- `RM_DNEVNIK_BIU0_RACUN`: 164, 542–577.

## Primer A: ostatak na stanju

| Korak | Količina | Prosek |
|---|---:|---:|
| Ulaz 10 × 100, izlaz 6 × 100 | 4 | 100,0000 |
| Ulaz ispravljen na 130, potpuni preračun | 4 | (1300 - 600) / 4 = **175,0000** |
| Preračun izlaza: 6 × 130, pa potpuni preračun | 4 | (1300 - 780) / 4 = 130,0000 |

Bez preračuna izlaza zaliha vredi 700 umesto 520. Razlika od 180 = 6 × 30 nije ušla u trošak prodate robe.

## Primer B: roba već prodata

| Korak | Količina | Prosek |
|---|---:|---:|
| Ulaz 10 × 100, izlaz 10 × 100, ulaz ispravljen na 130 | 0 | 130,0000 |
| Novi ulaz 10 × 130 | 10 | (1300 - 1000 + 1300) / 10 = **160,0000** |

## Poznate granice preračuna izlaza

| Slučaj | Rezultat testa |
|---|---|
| Objekat u komadima, `N = 12`: ulaz 10 × 120, izlaz 5 komada po 10, sledeći izlaz | upisuje 230,0000 umesto približno 10 po komadu; procedura ne deli sa `N` |
| Ulaz tipa 27 po 200, posle ulaza 10 × 100 | njegova cena postaje 100. Tipovi 15, 27, 36 i 62, a u konačnom skupu i 56 i 58, u trigeru cene su ulazi (linija 151), a ovde nisu izuzeti |
| Izlaz pre prvog ulaza | cena postaje NULL; posle ulaza 10 × 100 i izlaza 5 prosek je 200 |

## Test na kopiji

Primer A i B uneti kroz klijent uz trace. Zabeležiti koje procedure klijent poziva posle izmene, da li menja stare izlaze i da li menja nalog glavne knjige.
