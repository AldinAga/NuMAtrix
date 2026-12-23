# BR-FIN-010: Trgovačka knjiga, roba

- **Proces / tip dokumenta:** `P_UPIS_U_TRGOVACKU_KNJIGU`; `KNJIGA_TRGOVACKA` i `KNJIGA_TRGOVACKA_RM`
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
Poređenje skriptom pokazuje istu logiku kao KEPU za robu (BR-FIN-005 do BR-FIN-008), uz ove razlike:

1. Tip 40 sa napomenom zaglavlja `STORNIRANJE PDV-A`: zaduženje = −obračunati PDV. KEPU za robu to pravilo nema i upisuje +B.
2. Parametar 237 = 1: usluge se ne knjiže u trgovačku knjigu.
3. Redni broj u knjizi se ne puni (BR-FIN-002).

Isti dokument može imati red i u KEPU i u trgovačkoj knjizi. U bazi nema izbora između njih; pretpostavka: odlučuje klijent.

## Zaokruživanje
Iznosi ostaju na 4 decimale (`DN_IZNOS`). Nema zaokruživanja na 2 decimale ni na nivou dokumenta.

## Parametri
Kao KEPU, i 237.

## Primer
| Slučaj | Trgovačka knjiga | KEPU |
|---|---|---|
| ulaz, prodajna vrednost 1.500 bez PDV, 20 % | zaduženje 1.800 | zaduženje 1.800 |
| izlaz 1.000, rabat 100, 20 %, 223 = 1 | razduženje 1.080 | razduženje 1.080 |
| tip 40, 1.000, 20 %, `STORNIRANJE PDV-A` | zaduženje −200 | zaduženje +1.200 |

## Dokazi
`P_UPIS_U_TRGOVACKU_KNJIGU` konačni 207–659, početni 661–1111; 283–287 (tip 40), 648–658 (237 i poziv usluga).

## Test na kopiji
Utvrditi koju od dve knjige firma koristi po objektu. Za objekat koji ima obe uporediti zbirove istog meseca.
