# BR-FIN-210: Kamata i kasa skonto

- **Proces / objekti:** `DNEVNIK_KAMATA`, `KAMATA_STOPA`, `KAMATA_METODA`, `KAMATA_VRSTA`, `DNEVNIK_CASSASCONTO*`, `DNEVNIK_CASSA_UPLATA`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Baza **ne računa kamatu**. Stopa, metoda, broj dana, konformni koeficijent i iznos samo se čuvaju. [izvršeno]
2. Postoji mesto za dve metode obračuna: proporcionalnu preko godišnje, mesečne i dnevne stope i broja dana u godini, i konformnu preko koeficijenta. Koja se koristi određuje klijent. [zaključak iz kolona]
3. Dve stope iste vrste sa istim periodom su dozvoljene. [izvršeno]
4. Nema veze kamate sa redom naloga, pa se iz baze ne vidi na koju je stavku obračunata; postoji samo veza na dokument. [pročitano]
5. Kasa skonto: plan procenata i rokova po dokumentu i tabela uplata sa vezom na red naloga. Tabele imaju samo triger za ID; popust i uslov roka ne računa baza. [pročitano]

## Zaokruživanje
Nema obračuna. Stope i koeficijenti imaju 8 decimala, iznosi 4. Zaokruživanje iznosa kamate nije poznato.

## Parametri
Nema. Metode i stope su podaci u šifarnicima.

## Primer
Osnovica 100.000, stopa 12, period 1. 1 – 1. 2, 31 dan: upisano, a iznos i pozitivna kamata ostaju **0**. Za poređenje, prost račun sa 365 dana dao bi 100.000 × 12 % × 31 / 365 = 1.019,18 (samo ilustracija, ne pravilo sistema).

## Dokazi
`DNEVNIK_KAMATA` i `RM_DNEVNIK_KAMATA` imaju samo triger za ID. `VW_KAMATA_STOPA` prikazuje kolone bez računa. Razlika skupova: podrazumevana vrednost kamatne stope, konformnog koeficijenta i konformne stope (NULL u konačnom, 0 u početnom); iznosi su 0 u oba skupa. [izvršeno] Podešavanje štampe `SPREMI_OBRACUN_KAMATA` ukazuje da obračun postoji u klijentu.

## Test na kopiji
Naći jedan obračun kamate, prepisati stope i broj dana i ponoviti račun obema metodama. Ako nema redova, tražiti od korisnika štampani primer.
