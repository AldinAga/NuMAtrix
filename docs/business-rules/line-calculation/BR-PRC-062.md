# BR-PRC-062: Rabat dobavljača

- **Proces / tip dokumenta:** `KALKULACIJA`; izmena `PROC_RAB*`, `VRED_RAB*`
- **Status:** HYPOTHESIS (pročitano iz tela rutine; primer je pokrenut na izolovanoj test bazi, nije meren na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake: `R4(x)` / `R2(x)` = zaokruživanje na 4 / 2 decimale, polovina od nule (i za negativne brojeve); `q` = količina; `st` = zbirna stopa PDV u procentima; `C` = cena, `V` = vrednost, `BP` = bez PDV, `SP` = sa PDV. Decimalni znak je tačka. Trigeri se navode bez prefiksa `DNEVNIK_BIU0_`; važi i za `RM_` blizanca osim odstupanja iz BR-DOC-007.

## Pravilo
Procenti u iznose: kao BR-PRC-052, ali peti rabat ispravno oduzima četvrti. Osnovica je `FAK_VRED_BEZ_P`, a za dobavljača van PDV-a `FAK_VRED_SA_P`.

Iznosi u procente: samo prvi iznos od petog ka prvom. Ponašanje po koloni:

| Uneto (ostali rabati 0) | Rezultat |
|---|---|
| `VRED_RAB1` | radi: `PROC_RAB1` = R2(r1 × 100 / O) |
| `VRED_RAB2` | unos se vraća na staru vrednost, i uz „na bruto” |
| `VRED_RAB3`, `4`, `5` | iznos umanjuje nabavnu vrednost, ali je procenat 0 i neto cena se ne menja |
| `VRED_RAB3`, `4`, `5` uz „na bruto” | procenat = R2(iznos × 100 / O), i isti procenat se upiše i u `PROC_RAB1` |

Ako je `PROC_RAB1` <> 0, unos `VRED_RAB2`–`5` se odbacuje: iznos se ponovo računa iz procenta, i uz „na bruto”.

Procenat za rabate 3–5 se iz iznosa računa samo uz oznaku „na bruto”.

Pri unosu `PROC_RAB*` iznosi rabata se računaju iz stare `FAK_VRED_BEZ_P`, a kolona se zatim ponovo upisuje kao cena × q. Ako je vrednost bila uneta, te dve se razlikuju u poslednjim decimalama. Od unete vrednosti zato zavisi poslednja decimala iznosa rabata, zavisnog troška i nabavne vrednosti. To važi samo za dobavljača u sistemu PDV. Za dobavljača van PDV-a osnovica je ponovo izračunata `FAK_VRED_SA_P` = R4(cena × q), pa ove razlike nema. Primer: q = 6000, vrednost 1000, rabat 50 % daje 500.0000 u sistemu PDV, a 500.1000 van njega.

Ako je `PROC_RAB1` = 0, a neki od rabata 2–5 nije, prva sledeća izmena količine, cene ili vrednosti upisuje ukupni procenat u `PROC_RAB1` (BR-PRC-061).

## Zaokruživanje
Iznosi R4, procenti R2.

## Parametri
Nema parametara.

## Primer
q = 10, fakturna 100, O = 1000.

- `PROC_RAB1` = 10, `PROC_RAB2` = 5: iznosi 100.0000 i 45.0000, `NAB_VRED_BEZ_P` = 855.0000.
- Zatim `VRED_RAB1` = 50: `PROC_RAB1` = 5.00, `PROC_RAB2` ostaje 5.00, `VRED_RAB1` = 0.0000, `VRED_RAB2` = 50.0000, `NAB_VRED_BEZ_P` = 950.0000.
- Zatim `ULAZ` = 11: rabati 55.0000 i 52.2500, `NAB_VRED_BEZ_P` = 992.7500 (11 × 95 = 1045.0000).

Uz „na bruto”, fakturna 100, bez drugih rabata: `VRED_RAB3` = 50 daje `PROC_RAB3` = 5.00 i `PROC_RAB1` = 5.00, neto cena 95.0000, `NAB_VRED_BEZ_P` = 950.0000. Zatim `ULAZ` = 11: neto cena 90.0000, `NAB_VRED_BEZ_P` = 990.0000 (treba 1045.0000).

Stara osnovica: q = 7, unos `FAK_VRED_BEZ_P` = 1000 (cena 142.8571). Zatim `PROC_RAB1` = 50: `VRED_RAB1` = 500.0000 (iz 1000), `FAK_VRED_BEZ_P` = 999.9997, `NAB_VRED_BEZ_P` = 499.9997. Iz nove vrednosti rabat bi bio 499.9999.

## Dokazi
`P_IZRAC_RAB_OD_DOB` 48–168; `KALKULACIJA` 669–684, 713–796. Brojevi linija su iz tela bez komentara.

## Test na kopiji
Na kopiji tražiti ulazne redove gde je zbir rabata različit od `FAK_VRED_BEZ_P` − `FAK_V_BEZRAB_BEZP`.

## Sumnja na grešku u postojećem kodu
1. Unos iznosa rabata 2 se tiho odbacuje.
2. Iznosi rabata 3–5 daju nabavnu vrednost koja se ne slaže sa neto fakturnom.
3. Unos iznosa rabata 1 na redu sa dva procenta ostavlja oba procenta, pa sledeća izmena pogrešno smanji nabavnu vrednost.
4. Drugi rabat od 10 % bez prvog se posle dve izmene količine obračuna dvaput: `NAB_VRED_BEZ_P` 810.0000 umesto 900.0000 (primer u BR-PRC-061).
5. Iznos rabata 3–5 „na bruto” upisuje isti procenat i u `PROC_RAB1`. Prva sledeća izmena obračuna rabat dvaput: 990.0000 umesto 1045.0000.
6. Rabat 1 u iznosu jednakom celoj vrednosti prekida rad greškom deljenja nulom (linija 167; potvrđeno na test bazi).
