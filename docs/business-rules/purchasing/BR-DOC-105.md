# BR-DOC-105: Narudžbina, prijem i otvorena količina

- **Proces / tip dokumenta:** `DNEVNIK_PRIV` tip 7 (ulazna narudžbina), `P_AZURIRAJ_NARUCENE_KOLICINE`
- **Status:** HYPOTHESIS (oznaka dokaza stoji uz svaku tvrdnju; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Linije su iz tela bez komentara.

## Pravilo
1. Veza prijema i narudžbine je samo na nivou zaglavlja: `ZAGLAVLJE_ID` prijema ili red u `ZAGLAVLJE_VEZA`. Red prijema nema kolonu za red narudžbine. (pročitano)
2. Kolone `NARUCENA_KOL`, `ISPORUCENA_KOL` i `VRACENA_KOL` postoje, ali ih nijedan triger ne puni; na redu narudžbine su 0. (izvršeno za unos narudžbine, ostalo pročitano)
3. Naručeno po artiklu i objektu = zbir `ULAZ` redova narudžbina koje **nisu obrađene**. Isporučena količina se ne oduzima. (izvršeno)
4. Početni skup izbacuje **celu** narudžbinu čim je na nju preko `ZAGLAVLJE_ID` vezan dokument vrste 17, 48, 57, 226, 228, 234, 418 ili 774 u istom objektu, bez obzira na primljenu količinu. Za ostale vrste narudžbina ostaje puna. (izvršeno za 17 i za vrstu van spiska) Zatvara je i **storniran** prijem i prijem bez stavki. (izvršeno)
5. Konačni skup gleda samo vezu iz **početnog** zaglavlja vrste 233, pa konačan prijem ne zatvara konačnu narudžbinu, a tuđi početni dokument sa istim brojem može. (izvršeno; mehanizam je u [rm-twins, R-09](../../database/rm-twins.md))
6. Red u `ZAGLAVLJE_VEZA` nema uticaja na naručeno. (izvršeno)
7. `OBRADJEN` prazan isključuje narudžbinu isto kao 1. Napomena koja sadrži `Fisk` takođe. (izvršeno)
8. `OBRADJEN` ne postavlja nijedna rutina baze; pretpostavka: klijent. Preračun naručenog baza sama ne pokreće. (pročitano)
9. Cena i trošak se u bazi ne prenose iz narudžbine u prijem. Pretpostavka: prepisuje ih klijent. (pročitano)
10. Interni nalozi (tip 35) i parametri 534 i 535 su obrađeni u R-09.

## Zaokruživanje
Nema.

## Parametri
534, 535 (samo tip 35).

## Primer
Narudžbina 100 komada, prijem 40.

| Stanje | Početni: naručeno | Konačni: naručeno |
|---|---:|---:|
| samo narudžbina | 100 | 100 |
| prijem 40, vrsta van spiska | 100 | 100 |
| prijem 40, vrsta 17 | **0** | 100 |
| storniran prijem vrste 17, bez stavki | **0** | – |
| očekivana otvorena količina | 60 | 60 |
| `OBRADJEN` = 1 ili prazno | 0 | 0 |

Nijedno stanje ne daje 60.

## Dokazi
`P_AZURIRAJ_NARUCENE_KOLICINE` 27–48 i 156–170; upis 134–151 i 228–246; `P_AZURIRAJ_SVE_NAR_PO_OBJ`. Primer E6.

## Test na kopiji
Naći narudžbine sa delimičnim prijemom i uporediti `NARUCENO_ULAZ` sa stvarno otvorenom količinom. Popisati vrste dokumenata iz spiska.
