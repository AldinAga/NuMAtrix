# BR-PRD-002: Koji redovi normativa ulaze u cenu

- **Proces / tip dokumenta:** obračun cene po normativu
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. Uzimaju se svi redovi `ARTIKAL_NORMATIV_PROIZVODNJA` za artikal, osim usluga [izvršeno]:

   | Oznaka reda | Ulazi u cenu |
   |---|---|
   | `USLUGA` = 0 | da |
   | `USLUGA` = 1 ili NULL | ne |
   | `POMOCNI_MATERIJAL` = 1, `OSNOVNI_MATERIJAL` = 0 | da |
   | `DO_DATUMA` je prošao | **da**; period se ne proverava |
   | objekat prazan ili 0 | ne |
   | materijal nema ulaz u objektu sa reda | red daje 0 |

2. Isti trojac objekat, materijal i količina broji se **samo jednom**, jer se redovi biraju bez ponavljanja [izvršeno]. Isti materijal sa drugom količinom se sabira.
3. Kalo, rastur i otpad nemaju svoje polje na normativu. `KOLICINA_PROCENAT_ZA_OSNOVNU_JM` se ne koristi u obračunu [izvršeno]. Zaključak: otpad mora već biti u količini.
4. `ISPORUCUJE_SE_UZ_GOTOV_PROIZVOD`, `ARTIKAL_NAD_ID` i `BROJ_REVIZIJE_NORMATIVA` procedura ne čita [pročitano].
5. Negativna količina umanjuje cenu [izvršeno].

## Zaokruživanje
Količina se svodi na 4 decimale pre množenja: 0,00004 postaje 0, a 0,00005 postaje 0,0001. Posle svakog reda zbir se zaokružuje na 4 decimale, pa se razlike sabiraju.

## Parametri
Nema.

## Primer
| Normativ | Očekivano ručno | Procedura |
|---|---:|---:|
| 2 × A (100), 2 × A (100), 3 × B (50) | 550 | **350** |
| 2 × A, 1 × A, 3 × B | 450 | 450 |
| 0,00004 × materijal od 1.000.000 | 40 | **0** |
| 0,00005 × materijal od 1.000.000 | 50 | **100** |
| 0,33333333 × materijal od 3 | 1,0000 | 0,9999 |
| dva materijala, 0,0001 × 0,5 svaki | 0,0001 | 0,0002 |

## Dokazi
`P_IZRAC_CENU_GOTOVOG_PROIZVODA` 18 (4 decimale), 45–50 (izbor, bez ponavljanja, usluga), 59 (objekat). Tabela: `KOLICINA` je na 8 decimala.

## Test na kopiji
Prebrojati u `ARTIKAL_NORMATIV_PROIZVODNJA`: iste trojke po artiklu, redove sa isteklim periodom, `USLUGA` NULL, prazan objekat i količine manje od 0,0001 ili sa više od 4 decimale.
