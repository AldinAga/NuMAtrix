# BR-PRC-064: Carina i troškovi za osnovicu PDV-a

- **Proces / tip dokumenta:** `KALKULACIJA`, `KALKULACIJA_DVA`; strani dobavljač
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
F = `FAK_VRED_BEZ_P` − r1 − r2 − r3; cs = zbirna carinska stopa.

| Uneto | Obračun |
|---|---|
| količina, cena, rabat | osnovica = R2(neto fakturna vrednost); carina = R4(osnovica × cs / 100). Ručno uneta osnovica se briše. Ako se ona pri tome promenila, sledi i red `CARINSKA_OSNOVICA` |
| `CARINSKA_OSNOVICA` | carina = R4(osnovica × cs / 100); `PROC_CARINSKOG_TROSKA` = R2(R4((osnovica − F) × 100 / F)) |
| `PROC_CARINSKOG_TROSKA` (samo ako 491 <> 1) | osnovica = F + R4(F × T); T = procenat / 100 odsečeno na 2 decimale; carina iz osnovice. Za procenat 0: osnovica = F + stari `CARINSKI_TROSAK` |
| `CARINSKI_TROSAK` (bez obzira na 491) | osnovica = F + carina × 100 / cs; procenat kao gore. Za cs = 0: osnovica = F + carina. Za carinu ≤ 0: osnovica = F + carina, procenat 0 |
| `PROC_TROSKA_ZA_OBRACUN_PDV_A` | iznos = R4((osnovica + carina) × T), T odsečeno na 2 decimale |
| `IZNOS_TROSKA_ZA_OBRACUN_PDV_A` | procenat = R2(R4(iznos × 100 / (osnovica + carina))) |

Nabavna vrednost dobija: zavisni trošak + carina + iznos troška za PDV. Uz 491 = 1 dodaje se i osnovica − neto fakturna vrednost, ako je osnovica veća. Osnovica ulaznog PDV-a = osnovica + carina + iznos troška.

**Uslov za PDV (tip 1, firma u PDV):** ulazni PDV se računa samo ako je strani dobavljač u ACIS-u označen i sa `U_PDVU` = 1. Bez te oznake osnovica, carina i nabavna vrednost su iste, a `PLACENI_PDV1` je 0 (izvršeno, oba skupa, slučaj LIN-029 i isti unos sa `U_PDVU` = 0). Kod ulaza iz magacina (tip 5) oznaka dobavljača se ne gleda i PDV se računa (izvršeno: 220 i uz `U_PDVU` = 0). Da li firma tako označava strane dobavljače nije poznato.

## Zaokruživanje
Osnovica R2 u `KALKULACIJA` (promenljiva na 2 decimale), R4 u `KALKULACIJA_DVA`. Izračunati procenat se zaokružuje dvaput: prvo na 4 decimale (promenljiva), pa na 2 (kolona). Procenat / 100 se odseca na 2 decimale jer je kolona `NUMERIC(5,2)`.

## Parametri
491 = 1: uneti `PROC_CARINSKOG_TROSKA` se upisuje bez obračuna, a razlika osnovice ulazi u nabavnu vrednost. Unos `CARINSKI_TROSAK` i `CARINSKA_OSNOVICA` radi isto za svaku vrednost 491. Vrednosti parametara u firmi: UNKNOWN (nisu u DDL-u).

## Primer
q = 10, fakturna 100, cs = 10, st = 20, 491 = 0, dobavljač strani i `U_PDVU` = 1.

- Početno: osnovica 1000.0000, carina 100.0000, PDV 220.0000, `NAB_VRED_BEZ_P` 1100.0000.
- `PROC_CARINSKOG_TROSKA` = 5: osnovica 1050.0000, carina 105.0000, PDV 231.0000, nabavna 1105.0000. Zatim `PROC_CARINSKOG_TROSKA` = 0: osnovica 1000 + 105 = 1105.0000, carina 110.5000, PDV 243.1000, nabavna 1110.5000 (treba 1000, 100, 220 i 1100).
- `PROC_CARINSKOG_TROSKA` = 2.5: T = 0.02, osnovica 1020.0000 (treba 1025.0000), carina 102.0000, PDV 224.4000, nabavna 1102.0000.
- `CARINSKA_OSNOVICA` = 1100: carina 110.0000; nabavna 1110.0000 (491 = 0) ili 1210.0000 (491 = 1); PDV 242.0000.

- `CARINSKI_TROSAK` = 150: osnovica 1000 + 1500 = 2500.0000, procenat 150.00, PDV 530.0000 i za 491 = 0 i za 491 = 1. Nabavna 1150.0000 (491 = 0) ili 2650.0000 (491 = 1).
- Dvostruko zaokruživanje: `IZNOS_TROSKA_ZA_OBRACUN_PDV_A` = 39.2145 na 1100: 3.564954… → 3.5650 → 3.57 (jednim zaokruživanjem 3.56). `CARINSKA_OSNOVICA` = 1035.6495: 3.56495 → 3.57.

## Dokazi
`KALKULACIJA` 926–998; `KALKULACIJA_DVA` 365–563. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji uneti 2.5 % i 0.5 %. Zatim po bazi proveriti (osnovica − F) / F prema upisanom procentu.

## Sumnja na grešku u postojećem kodu
1. Decimale procenta se gube: 2.5 % radi kao 2 %, 0.5 % kao 0 %. Menja osnovicu, carinu, ulazni PDV i nabavnu vrednost.
2. `KALKULACIJA_DVA` 540 koristi izlaznu tarifu za ulazni PDV, a `KALKULACIJA` 984 ulaznu.
3. Izmena količine briše ručno unetu osnovicu bez upozorenja.
4. `KALKULACIJA` 988–992 poredi staru osnovicu sa starom neto vrednošću i ne gleda 491. Višak ostaje samo ako je nova osnovica jednaka staroj; inače grana `CARINSKA_OSNOVICA` u `KALKULACIJA_DVA` ponovo izračuna nabavnu. Na redu sa osnovicom 1100, neto 1000 i iznosom troška 30 promena `ULAZ` = 11 daje `NAB_VRED_BEZ_P` = 1340.0000 umesto 1100 + 110 + 30 = 1240.0000 (osnovica je i dalje 1100). `ULAZ` = 12 menja osnovicu na 1200 i daje ispravnih 1350.0000.
5. Samo u `DNEVNIK`: unos osnovice kad je F = 0 deli nulom (418–420).
6. Vraćanje procenta na 0 ne poništava uvećanje, nego u osnovicu ugradi staru carinu (`KALKULACIJA_DVA` 384–390). Važi samo uz 491 <> 1.
7. Unos `CARINSKI_TROSAK` uz cs > 0: carina × 100 / cs je već cela osnovica, a na nju se dodaje i F (`KALKULACIJA_DVA` 446–450). Carina 150 uz stopu 10 % daje osnovicu 2500.0000 umesto 1500.0000, a PDV 530.0000 umesto 330.0000.
