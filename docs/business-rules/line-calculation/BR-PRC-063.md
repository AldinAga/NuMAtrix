# BR-PRC-063: Zavisni troškovi nabavke

- **Proces / tip dokumenta:** `KALKULACIJA`, `KALKULACIJA_DVA`; `PROC_ZAVISNIH_TROSKOVA`, `VRED_ZAVISNIH_TROSKOVA`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
1. Unos procenta: iznos = R4((`FAK_VRED_BEZ_P` − r1 − r2 − r3) × T), T = procenat / 100 odsečeno na 4 decimale.
2. Unos iznosa: procenat = R4(iznos × 100 / (`FAK_VRED_BEZ_P` − r1 − r2 − r3)).
3. Izmena u `KALKULACIJA` prvo računa novi iznos iz starog procenta p' = R2(procenat):

| Izmena | Iznos |
|---|---|
| količina, pakovanje, fakturna cena ili vrednost, `PROC_RAB*`, tarifa, cena u valuti | R4(`FAK_VRED_BEZ_P` × p' / 100), bez odbijanja rabata |
| `VRED_RAB1`–`5` | R4((`FAK_VRED_BEZ_P` − iznosi svih rabata prosleđeni rutini) × p' / 100); za `VRED_RAB1` to su svi novi iznosi |
| dinarska neto cena ili vrednost (`FAK_C_BEZRAB_*`, `FAK_V_BEZRAB_*`) | 0 |

4. Zatim, ako se iznos promenio, `KALKULACIJA_DVA` po tački 2 računa novi procenat. Izuzetak: ako se u istoj naredbi promenila i `CARINSKA_OSNOVICA` (strani dobavljač), izvršava se grana carine, a procenat ostaje stari.
5. Trošak ulazi u nabavnu vrednost (BR-PRC-065). Rabati 4 i 5 se ne odbijaju u tačkama 1 i 2.

Za dobavljača van PDV-a u tački 3 stoji `FAK_VRED_SA_P`. Pri unosu `PROC_RAB*` za dobavljača u sistemu PDV koristi se stara `FAK_VRED_BEZ_P`, pre nego što se kolona ponovo upiše kao cena × q (BR-PRC-062). Za dobavljača van PDV-a osnovica je ponovo izračunata `FAK_VRED_SA_P` = R4(cena × q), pa ove razlike nema.

## Zaokruživanje
Iznos R4; procenat 4 decimale u koloni, ali 2 decimale kad ulazi u `P_IZRAC_RAB_OD_DOB`.

## Parametri
Nema parametara.

## Primer
q = 10, fakturna 100, rabat 10 %, `PROC_ZAVISNIH_TROSKOVA` = 5.

| Korak | Trošak | Procenat posle | `NAB_VRED_BEZ_P` |
|---|---|---|---|
| unos 5 % | 45.0000 | 5.0000 | 945.0000 |
| `ULAZ` = 10.0001 | 50.0005 | 5.5556 | 950.0095 |
| `ULAZ` = 10 | 55.6000 | 6.1778 | 955.6000 |
| `ULAZ` = 10.0001 | 61.8006 | 6.8667 | 961.8096 |

Treći red: 1000 × 5.56 / 100 = 55.6000; 55.6 × 100 / 900 = 6.1778.

Isti polazni red (45.0000; 5.0000; 945.0000), druge izmene:

| Izmena | Trošak | Procenat posle | `NAB_VRED_BEZ_P` |
|---|---|---|---|
| `VRED_RAB1` = 101 | 44.9500 | 5.0000 | 943.9500 |
| zatim `VRED_RAB1` = 100 | 45.0000 | 5.0000 | 945.0000 |
| `FAK_C_BEZRAB_BEZP` = 80 | 0.0000 | 0.0000 | 800.0000 |

Samo rabat 4 = 10 % i trošak 5 % = 50.0000: `ULAZ` = 11 daje 55.0000 i procenat 5.0000, bez rasta.

Strani dobavljač, cs = 10, rabat 10 %, trošak 5 % (45.0000): `ULAZ` = 11 daje 55.0000, `ULAZ` = 10 daje 50.0000. Procenat ostaje 5.0000: jedan skok, bez daljeg rasta. Ali `FAK_CENA_BEZ_P` = 100.0001 uz q = 10 ne menja osnovicu na 2 decimale (900.00), pa procenat postaje 5.5556.

## Dokazi
`KALKULACIJA_DVA` 160–165, 260–282; `P_IZRAC_RAB_OD_DOB` 11, 169–171, 297–299; `KALKULACIJA` 555, 633, 678, 720–767, 853–923. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji: red sa rabatom i zavisnim troškom, tri puta izmeniti količinu tamo i nazad. Zatim po celoj bazi uporediti zbir troškova stavki sa troškom iz zaglavlja.

## Sumnja na grešku u postojećem kodu
1. Zavisni trošak raste oko 1 / (1 − rabat) puta pri svakoj izmeni za koju važe svi uslovi: procenat troška <> 0; bar jedan od rabata 1–3 <> 0; menja se kolona iz prvog reda tabele u tački 3; iznos troška se pri tome promeni; `CARINSKA_OSNOVICA` se u istoj naredbi ne promeni. Povećava nabavnu vrednost i vrednost zalihe, smanjuje maržu. Uz promenu osnovice postoji samo prvi skok. Bez rabata 1–3 odstupanje je samo zaokruživanje procenta na 2 decimale (3.3330 → 3.33).
2. Unos dinarske neto fakturne cene ili vrednosti briše zavisni trošak: 0.0000 umesto 5 % od 800 = 40. Kod domaćeg dobavljača briše i procenat, pa se trošak ne vraća. Unos iste cene u valuti ga ne briše. Umanjuje nabavnu vrednost.
