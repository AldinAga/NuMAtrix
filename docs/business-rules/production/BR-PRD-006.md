# BR-PRD-006: Red normativa: energija, rad, ostali trošak, marža i ukupno

- **Proces / tip dokumenta:** kalkulacija na redu normativa
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
1. `OSNOV_ZA_KALKULACIJU` bira osnovicu V: planska, prodajna, stvarna ili nabavna vrednost bez poreza. Drugi tekst: ništa se ne računa [pročitano].
2. Za energiju, rad i ostali trošak iznos se računa iz procenta kao **V + V × procenat / 100**. Osnovica je već u iznosu [izvršeno]. Ako procenat nije veći od 0, iznos postaje 0.
3. Kada korisnik unese iznos, procenat = (iznos − V) × 100 / V. Ako je V = 0, upis pada sa greškom deljenja nulom [izvršeno]. Isto tako, promena osnova na osnovicu 0 prekida upis kada red ima rad ili ostali trošak, a oni nisu jednaki, i bez unosa iznosa [izvršeno]. Unet iznos energije često ne traje: ako nije veći od V, procenat nije veći od 0, pa iznos postaje 0 pri prvoj sledećoj izmeni bilo kog polja [izvršeno]. Za rad i ostali trošak vidi [BR-PRD-007](BR-PRD-007.md), tačke 3 i 6.
4. Ukupno bez poreza = V + V × marža / 100 + energija + ostali trošak + rad. Ukupno sa porezom dodaje porez materijala. Pošto svaki iznos već sadrži V, **V se broji više puta** [izvršeno].
5. Izuzeci [izvršeno]:
   - planska osnovica bez marže: rad se **ne dodaje**;
   - nabavna osnovica: iznos energije izračunat iz procenta uvek postaje 0;
   - prodajna osnovica: nema marže.
6. Ukupno je po **jednom redu**. Zbir za proizvod u bazi ne postoji i nijedna rutina baze ne čita ove iznose [pročitano].

## Zaokruživanje
Iznosi 4 decimale, procenat 2 decimale.

## Parametri
Nema.

## Primer
V = 100, porez 20 %.

| Osnov | Unos | Iznosi | Ukupno bez poreza | Očekivano |
|---|---|---|---:|---:|
| planska | energija 10 % | energija 110 | **210** | 110 |
| planska | energija, iznos 15 | energija 15, procenat −85; posle sledeće izmene energija **0** | 115, zatim **100** | 115 |
| planska | rad 20 % | rad 120 | **100** | 120 |
| planska | rad 20 %, marža 1 % | rad 120 | **221** | 121 |
| stvarna | energija 10 %, rad 20 % | 110 i 120 | **330** | 130 |
| nabavna (V = 110) | energija 10 % | energija 0 | **110** | 121 |
| prodajna (V = 130) | energija 10 % | energija 143 | **273** | 143 |

„Očekivano“ je zaključak: procenat kao dodatak na osnovicu.

## Dokazi
`ARTIKAL_NORMATIV_PROIZV_BIU0` 170–235 (planska; 230 bez rada), 236–290 (prodajna), 291–356 (stvarna), 357–421 (nabavna; 372 briše energiju). Isto u ostale četiri tabele.

## Test na kopiji
Prebrojati redove sa popunjenim procentima ili iznosima. Ako ih nema, ovo pravilo se predlaže za ukidanje. Ako ih ima, pitati ko koristi `UKUPNI_IZNOS_*`.
