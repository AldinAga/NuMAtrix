# BR-DOC-100: Zavisni trošak dokumenta se u bazi ne raspoređuje na redove

- **Proces / tip dokumenta:** `ZAGLAVLJE_TROSAK`, `ZAGLAVLJE_TROSAK_PODELA`, `DNEVNIK` i `RM_` parnjaci
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Račun prevoza, špedicije ili carine upisuje se u `ZAGLAVLJE_TROSAK` i vezan je za robni dokument preko `ZAGLAVLJE_ID`. (pročitano)
2. **Nijedan triger, procedura ni pogled ne prenosi taj iznos u redove robe.** Posle unosa troška kolone `VRED_ZAVISNIH_TROSKOVA`, `NAB_VRED_BEZ_P`, `NAB_CENA_BEZ_P` i prosek zalihe ostaju isti. (izvršeno, oba skupa)
3. Isto važi i kada se popune `ROBNI_DOKUMENT_ID` i `ZAGLAVLJE_TROSAK_PODELA` sa 100 %. (izvršeno, oba skupa)
4. Trošak po redu zato mora da upiše neko izvan baze: klijent ili korisnik, u `VRED_ZAVISNIH_TROSKOVA` ili `PROC_ZAVISNIH_TROSKOVA` svakog reda. Šta se dalje dešava: [BR-DOC-101](BR-DOC-101.md). (zaključak)
5. Osnova raspodele (vrednost, količina, težina ili zapremina) **nije u bazi**. Kolone za težinu i zapreminu postoje na redu i u `ARTIKAL_PAKOVANJA`, ali ih nijedan obračun ne čita za ovu svrhu. `ZAVISNI_TROSAK_VRSTA` ima tekstualnu kolonu `FORMULA`, koju nijedna rutina ne čita; možda je čita klijent. (pročitano; uloga klijenta: pretpostavka)
6. Red robe nema kolonu koja pokazuje iz kog računa troška potiče iznos. Kada se račun troška obriše, iznosi na redovima ostaju. (izvršeno)
7. `ZBIRNI_TROSAK_DNEVNIK` ima artikal i iznos zbirnog troška, ali je nijedna rutina ni pogled ne koristi. (pročitano)

## Zaokruživanje
Baza ne raspoređuje, pa nema ni pravila ko dobija ostatak od zaokruživanja.

## Parametri
Nema. Nijedan parametar u bazi ne bira način raspodele.

## Primer
Prijem: red 1 je 10 × 100 = 1.000, red 2 je 5 × 600 = 3.000. Račun prevoza je 400 bez PDV.

| Trenutak | Red 1: trošak / nabavna vrednost | Red 2 | Prosek 1 / 2 |
|---|---|---|---|
| pre računa prevoza | 0 / 1.000 | 0 / 3.000 | 100 / 600 |
| posle računa, veze i podele 100 % | **0 / 1.000** | **0 / 3.000** | 100 / 600 |

Račun je u sistemu 400, a zaliha je i dalje 4.000, umesto 4.400.

## Dokazi
Pretraga svih tela procedura, trigera i pogleda: u iste redove i u tabelu troška gleda samo `P_IZRACUNAJ_PROC_ZAV_TR` (BR-DOC-104), a kolone troška na redu dodeljuju samo trigeri redova. `ZAGLAVLJE_TROSAK_BIU0` i `ZAGLAVLJE_TROSAK_PODELA_BIU0` menjaju samo sopstveni red. Primeri E1 i E14.

## Test na kopiji
Uz snimanje SQL prometa uneti prijem sa dva reda i račun prevoza kroz klijent. Zabeležiti naredbe koje menjaju `VRED_ZAVISNIH_TROSKOVA` i `PROC_ZAVISNIH_TROSKOVA`. Ponoviti za svaku vrstu zavisnog troška i pročitati sadržaj kolone `FORMULA`.
