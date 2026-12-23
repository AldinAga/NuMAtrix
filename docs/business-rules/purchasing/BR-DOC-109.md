# BR-DOC-109: Carinska stopa i uvozni podaci

- **Proces / tip dokumenta:** `P_PRONADJI_ID_CARINSKE_STOPE`, `P_NADJI_CARINSKU_STOPU`, `ARTIKAL_CARINSKA_STOPA`, `ZAGLAVLJE_INO`, `INO_*`
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
Obračun carine na redu je u [BR-PRC-064](../line-calculation/BR-PRC-064.md). Ovde je izbor stope i ostali uvozni podaci. Kartica ne tvrdi šta je carinski propis.

1. Carina se računa **samo za stranog dobavljača** (`STRANI` = 1, BR-PRC-064). Kod domaćeg je 0 i uz važeću stopu, iako se ID stope upiše na red. (izvršeno)
2. Pri unosu reda traži se veza artikla sa carinskom stopom na dan dokumenta, zatim ta stopa na isti dan. **Obe** moraju da važe. Inače je ID stope 0. (izvršeno)
3. Bez veze ili sa isteklom stopom carina je 0, bez poruke. (izvršeno)
4. Ako artikal ima dve veze koje se preklapaju po datumu, procedura prijavljuje grešku i **red dokumenta ne može da se unese**, za svaki tip dokumenta. Kod PDV tarife isti slučaj uzima poslednji zapis. (izvršeno za prijem; ostali tipovi pročitano)
5. ID stope se čuva na redu. Pri svakom obračunu se stopa ponovo čita po datumu dokumenta. Promena datuma ne menja red, ali sledeća izmena količine može da obriše carinu. (izvršeno, oba skupa)
6. Zbirna stopa je zbir tri stope. (pročitano) Režim uvoza i carinski postupak na vezi artikla ne utiču na izbor. (pročitano)
7. Račun troška sa oznakom `CARINSKI_TROSAK` nema vezu sa `CARINSKI_TROSAK` na redu. Komentar u bazi navodi da razlika može postojati i da se knjiži posebno; baza je ne računa. (pročitano)
8. `ARTIKAL_CARINSKI_KOD`: isti kod može imati samo jedan artikal u celoj bazi. (izvršeno)
9. `ZAGLAVLJE_INO`, `INO_JCD_LISTA`, `SPEDITER_USLUGA` i ostale `INO_*` tabele su samo evidencija: osim dodele ID-ja nijedna rutina ih ne čita. `CARINSKI_KURS` ne utiče na carinsku osnovicu. (pročitano)
10. U `ZAGLAVLJE_INO` i parnjaku podrazumevana vrednost kolone `VREME_PRELASKA_GRANICE` nije ispravno vreme, pa upis bez te kolone ne uspeva. `JCD_IZLAZ_ID` je u početnom broj, a u konačnom datum. (izvršeno)

## Zaokruživanje
Kao u BR-PRC-064.

## Parametri
491 (BR-PRC-064).

## Primer
Stopa C1 = 10 % važi do 30. juna, C2 = 5 % od 1. jula. Artikal je vezan za C1 bez krajnjeg datuma.

| Slučaj | Stopa | Rezultat |
|---|---|---|
| prijem 10. marta, 58.600 | C1 | carina 5.860 |
| nov red 1. avgusta | 0 | carina 0 |
| martovski red, datum pomeren na 1. avgust | C1 upisana | carina i dalje 5.860 |
| zatim količina 10 → 20 | C1 istekla | carina **0**, umesto 11.720 |
| uz C1 dodata i veza sa C2 od 1. marta | – | greška, red se ne unosi |

## Dokazi
`P_PRONADJI_ID_CARINSKE_STOPE` 26–39; `P_NADJI_CARINSKU_STOPU` 21–48; `DNEVNIK_BI` 13–17; `P_PRONADJI_ID_TARIFE` (poređenje); ključ `UNQ1_ARTIKAL_CARINSKI_KOD`; domeni `ZAGLAVLJE_INO`. Primeri E8, E9, E18.

## Test na kopiji
Naći artikle sa preklopljenim vezama. Naći redove stranih dobavljača sa carinom 0 kojima je stopa istekla. Proveriti da li se `ZAGLAVLJE_INO` uopšte puni.
