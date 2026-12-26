# BR-DOC-103: Podela računa troška po mestima troška

- **Proces / tip dokumenta:** `ZAGLAVLJE_TROSAK_PODELA`, `TROSAK_PODELA_SABLON*`
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Podela razvrstava **račun troška** po vrsti troška, kontu, profitnom centru, mestu troška, projektu i dokumentu. Nije raspodela na redove robe (BR-DOC-100). (pročitano)
2. Kada je `RACUN_SA_PDV` u redu podele 0, triger prepisuje neto i bruto iz računa. Ako ih račun ima u oba para kolona, važi par za partnera van PDV-a. (izvršeno prepisivanje; prioritet pročitano)
3. Pri unosu se iznos ne računa ni kada je procenat poslat. Računa tek izmena. (izvršeno)
4. Izmena procenta: iznosi = neto i bruto × procenat / 100. Izmena neto iznosa: procenat = iznos × 100 / neto računa; bruto se u konačnom **ne menja**, a u početnom računa ([rm-twins](../../database/rm-twins.md)). Izmena bruto iznosa: procenat = iznos × 100 / bruto računa; neto se u konačnom **ne menja**, a u početnom računa. (izvršeno)
5. Zbir procenata i iznosa se ne proverava: može biti manji ili veći od 100 %. (izvršeno)
6. Prepisani neto i bruto se ne osvežavaju kada se račun promeni; podela i dalje računa iz starog iznosa. (izvršeno)
7. Račun sa iznosom 0: unos iznosa podele prekida upis zbog deljenja nulom. (izvršeno)
8. `IZNOS_SA_PDV` je u podeli i u šablonu deklarisan domenom za procenat, sa 2 decimale. Iznos od 24.000.000 prekida upis. Granica je 21.474.836,47. (izvršeno za 24.000.000; granica: zaključak iz tipa)
9. Šablon podele ima iste kolone, ali ga nijedna rutina ne primenjuje. Pretpostavka: to radi klijent. (pročitano)

## Zaokruživanje
Konačni: neto iznos 4 decimale, bruto 2 (tip kolone). Početni: sve na 2 decimale. Ostatak se ne dodeljuje nijednom redu.

## Parametri
Nema.

## Primer
Račun 1.000 / 1.200. Tri reda po 33,33 %: neto 3 × 333,30 = **999,90**, bruto 3 × 399,96 = **1.199,88**. Nedostaje 0,10 i 0,12.

Unos neto iznosa 250: konačni daje 25 % i bruto **0**; početni 25 % i bruto 300.

Unos bruto iznosa 300: konačni daje 25 % i neto **0**; početni 25 % i neto 250.

Račun zatim promenjen na 2.000 / 2.400, podela 50 %: 500 / 600 umesto 1.000 / 1.200.

## Dokazi
`ZAGLAVLJE_TROSAK_PODELA_BIU0` 11–33 (prepis), 35–50 (račun; bruto 47–50); početni 38–52 (bruto 48–52). Primer E5.

## Test na kopiji
Po računu troška uporediti zbir podele sa računom i izbrojati odstupanja veća od 0,05. Izbrojati podele sa neto iznosom i bruto 0, i obrnuto.
