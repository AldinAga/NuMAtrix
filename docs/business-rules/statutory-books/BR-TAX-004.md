# BR-TAX-004: KIR: avansni račun i storno avansa

- **Proces / tip dokumenta:** tip 63; `P_STORNIRAJ_PDV_U_KIR`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
**Upis avansa** (`P_UPIS_U_KIR`, tip 63):
1. Naknada bez PDV i sa PDV upisuje se u celini.
2. Osnovice su 0, osim ako je 228 = 1. PDV ostaje.
3. Tip 63 se u kodu i u promenljivoj vodi kao avansni račun; opis tipova u bazi ga ne navodi.

**Storno avansa** nije jedna od deset procedura, ali piše u istu tabelu. Pročitan je samo deo za konačni dokument:
1. Uzimaju se redovi sa naknadom većom od 0.
2. Upisuje se red sa negativnim PDV i naknadom 0; osnovica je po pravilu 0.
3. Red nema vezu sa računom kojim je avans iskorišćen.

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

U prvom slučaju PDV od 200 (20 % na 1.000) stoji bez osnovice u koloni.

## Dokazi
`P_UPIS_U_KIR` 221–229; početni deo ima suprotno napisan uslov (`= 0` umesto `<> 1`), sa istim rezultatom za 0 i 1. `P_STORNIRAJ_PDV_U_KIR` 1–400 (335–371 sumnja S-13).

## Test na kopiji
Pratiti jedan avans od uplate do konačnog računa: redovi KIR, storno i zbir PDV koji treba da bude jednak PDV konačnog računa.
