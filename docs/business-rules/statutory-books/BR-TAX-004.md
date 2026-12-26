# BR-TAX-004: KIR: avansni račun i storno avansa

- **Proces / tip dokumenta:** tip 63; `P_STORNIRAJ_PDV_U_KIR`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
**Upis avansa** (`P_UPIS_U_KIR`, tip 63):
1. Naknada bez PDV i sa PDV upisuje se u celini.
2. Osnovice opšte i posebne stope su 0, osim ako je 228 = 1. PDV ostaje. Osnovica nulte stope se ne poništava: ostaje u `OSLOB_PROMETA_SA_PRAVOM_NA_ODB`, kao i ceo promet oslobođenog kupca.
3. Tip 63 je avansni račun izlazni po komentaru u trigeru `DNEVNIK_FIN_BIU0_RACUN`; opis kolone tipa u bazi ga ne navodi.

**Storno avansa** nije jedna od deset procedura, ali piše u istu tabelu. Redosled za robu:

1. `INP_BRISI_RED` = 0 ili 3 upisuje storno. Svaka druga vrednost **briše** redove dokumenta koji imaju negativnu osnovicu ili PDV; za robu van regiona 3 i kada to nisu storno redovi. Kod **usluga se storno ne briše**: brisanje se izvršava samo ako postoji red usluga sa naknadom 0, a storno usluge ima negativnu naknadu (S-36).
2. Red KIR sa naknadom većom od 0 služi samo kao uslov. Uz 3 i vezani dokument gleda se red vezanog dokumenta. Kada takvog reda nema: za robu van regiona 3 rezervna grana ipak računa i upisuje storno, a za region 3 (134 = 1) i za usluge se storno ne upisuje (osim uz `PDV_SE_MOZE_ODBITI` = 1, što je samo pročitano).
3. Iznosi se **ne uzimaju iz reda KIR**. Računaju se ponovo iz stavki dokumenta za koji je procedura pozvana. Ako su stavke u međuvremenu promenjene, storno nije jednak upisanom avansu.
4. Region 3 uz 134 = 1: naknada 0, osnovica i PDV negativni, `OSLOB_PROMETA_SA_PRAVOM_NA_ODB` = −osnovica, a uz 425 = 1 +osnovica. Broje se samo redovi sa naknadom 0, pa se storno uredno dodaje uz originalni red.
5. Svi ostali:
   - 386 = 0 i 543 = 0: naknada 0, osnovica 0, PDV negativan;
   - 543 = 1, ili 386 = 1 u maloprodajnom objektu: osnovica i PDV negativni. Naknada je **negativna pri unosu, a pozitivna pri izmeni** (S-41);
   - broje se **svi** redovi robe, i originalni, a menja se samo red sa naknadom 0. Ako je original već u KIR, prvi storno se **nikada ne unosi** (S-13).
6. Usluge (`P_STORNIRAJ_PDV_U_KIR_USLUGA`): broje se samo redovi sa naknadom 0, pa se storno dodaje i uz original. Ali se upisuje negativna naknada, pa ga sledeći poziv ne prepoznaje i dodaje **još jedan** (S-36).
7. Konačni i početni dokument imaju dve razlike u rezervnoj grani. Konačni upisuje i prazan red robe kada robe nema, a početni ne. Konačni posebno obrađuje vezani dokument vrste 233, a početni vrste 234, uz oslobođenog kupca (samo pročitano).
8. Red nema vezu sa računom kojim je avans iskorišćen. Kada se procedura pozove za konačni račun, PDV storna je PDV konačnog računa, a ne avansa (S-37).

Ponovni upis dokumenta posle storna prepisuje i storno red (BR-FIN-003, S-04).

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
228. Storno: 134, 386, 425, 543.

## Primer
Avans 1.000 bez PDV, 20 %:

| 228 | Bez PDV | Sa PDV | Osnovica | PDV |
|---|---|---|---|---|
| 0 | 1.000 | 1.200 | 0 | 200 |
| 1 | 1.000 | 1.200 | 1.000 | 200 |

Avans 2.000 po 20 % i 100 po nultoj stopi, 228 = 0: 2.100 / 2.500, osnovica 0, PDV 400, oslobođeno 100.

U prvom slučaju tabele PDV od 200 (20 % na 1.000) stoji bez osnovice u koloni.

Storno istog avansa (228 = 0), stanje KIR posle poziva sa `INP_BRISI_RED` = 0. Rezultati u tabeli su isti za konačni i početni dokument:

| Slučaj | Redovi u KIR (naknada bez / sa, osnovica, PDV) | Zbir PDV |
|---|---|---|
| avans upisan, pa storno | samo original 1.000 / 1.200, 0, 200 | **200** |
| storno bez originala | 0 / 0, 0, −200 | −200 |
| storno bez originala, pa upis avansa | samo 1.000 / 1.200, 0, 200 | **200** |
| region 3, 134 = 1, avans pa storno | original i 0 / 0, −1.000, −200 | 0 |
| isto, pa ponovni upis avansa | dva reda 1.000 / 1.200, 0, 200 | **400** |
| region 3, stavke posle upisa smanjene na 800 | original i 0 / 0, −800, −160 | 40 |
| 543 = 1 ili 386 = 1, bez originala | −1.000 / −1.200, −1.000, −200 | −200 |
| storno uz 543 = 0, pa ponovo uz 543 = 1 | **1.000 / 1.200**, −1.000, −200 | −200 |
| usluga: avans pa storno | original i −1.000 / −1.200, 0, −200 | 0 |
| usluga: avans pa dva storna | original i dva reda −1.000 / −1.200, 0, −200 | **−200** |

Usluga 2.000 bez PDV: avans, storno, pa poziv sa `INP_BRISI_RED` = 1. Oba reda ostaju: 2.000 / 2.400 sa PDV 400 i −2.000 / −2.400 sa PDV −400. Isto je uz 543 = 1 i za region 3 uz 134 = 1. Za robu iz regiona 3 isti poziv briše storno i ostaje samo original.

Avans 1.000 i konačni račun 2.000 vezan za njega, `INP_BRISI_RED` = 3: ako račun još nije u KIR, storno je **−400**, a avans ima PDV 200. Naknadni upis računa prepisuje taj red na 2.000 / 2.400 sa PDV 400. Ako je račun već u KIR, storno se ne unosi.

Povraćaj −1.000 (PDV −200) u KIR, poziv sa `INP_BRISI_RED` = 1: red povraćaja je obrisan i KIR nema nijedan red (S-38).

## Dokazi
`P_UPIS_U_KIR` 221–229; početni deo ima suprotno napisan uslov (`= 0` umesto `<> 1`), sa istim rezultatom za 0 i 1. `P_STORNIRAJ_PDV_U_KIR`: 145–166 i 242–275 (uslov), 168–180 i 290–301 (ponovni obračun), 190–232 (region 3), 303–333 (386, 543), 335–378 (brojanje, izmena, unos), 357–364 (brisanje), 382–686 (rezervne grane), 694–696 (početni i usluge). `P_STORNIRAJ_PDV_U_KIR_USLUGA` 240–290 i 412–460 (brisanje 268–275 i 440–446, samo unutar grane brojača redova sa naknadom 0). `P_STORNIRAJ_PDV_U_KIRRMDOK` je upoređen skriptom; razlike su u tački 7 (linija 381). Svi redovi tabela su izvršeni.

## Test na kopiji
Pratiti jedan avans od uplate do konačnog računa. Zapisati redove KIR posle svakog koraka i uporediti zbir PDV sa PDV konačnog računa. Razliku zabeležiti; šta je ispravno potvrđuje računovođa. Zatim prebrojati avanse bez storno reda i usluge sa više storno redova.
