# Sumnje na greške: povraćaj i servis

Nijedna nije ispravljena. Status svih: HYPOTHESIS. „Izvršeno“ znači: dobijeno stvarnim trigerima na praznoj bazi sa izmišljenim podacima. Ponašanje je utvrđeno, namera nije. Klijent može da spreči svaki od ovih slučajeva.

Sve što se odnosi na povraćaj (S-RK-01 do 07) isto je u konačnom i početnom skupu.

| ID | Nalaz | Dokaz | Provera | Moguća posledica | Kartica |
|---|---|---|---|---|---|
| S-RK-01 | Povraćaj uzima današnju prodajnu i današnju prosečnu nabavnu cenu, iako je veza sa računom upisana | `P_IZRAC_CENU_ZA_IZLAZ` 537–565, 1018–1052; `DNEVNIK_BIU0_CENA_TARIFA` 725–748 | izvršeno | Kupcu se priznaje 156 umesto 120; pogrešni PDV, razlika u ceni i vrednost zalihe | [BR-DOC-202](BR-DOC-202.md) |
| S-RK-02 | Rabat sa računa se ne prenosi na povraćaj | isto | izvršeno | Vraća se 120 za robu plaćenu 108 | [BR-DOC-202](BR-DOC-202.md) |
| S-RK-03 | Nema provere količine, kupca, artikla ni datuma prema računu | `DNEVNIK_BIU0_RACUN`; nema stranog ključa na `ZAGLAVLJE_ID` | izvršeno | Vraćeno 50 od 3 prodata; otvoren put za zloupotrebu | [BR-DOC-200](BR-DOC-200.md), [BR-DOC-201](BR-DOC-201.md) |
| S-RK-04 | Red povraćaja unet odmah sa pozitivnom količinom ostaje pozitivan. PDV je 0 do prve izmene cene ili rabata, a tada pozitivan. I red sa ispravnim minusom unet odmah ima PDV 0. Pozitivan red se ne vidi u pogledu vraćenih stavki | `DNEVNIK_BIU0_RACUN` 149–151, 229–238 | izvršeno | Zaliha pada umesto da raste (6 → 4 umesto 8), a PDV je 0 ili +36 umesto −36. Pogađa uvoz i unos jednim INSERT-om | [BR-DOC-201](BR-DOC-201.md) |
| S-RK-05 | `IZ_PROSLE_GODINE` = 1 isključuje promenu znaka. Prema komentaru kolone to izgleda namerno. Sumnja je uža: podrazumevana vrednost je 0, a komentar traži „da“; pozitivan `IZLAZ` uz 1 umanjuje zalihu; prazna vrednost deluje kao 1 | isto; komentar kolone | izvršeno | Pogrešan smer zalihe, prihoda i PDV-a, ako se količina unosi sa plusom | [BR-DOC-201](BR-DOC-201.md) |
| S-RK-06 | Količina u `ULAZ` na povraćaju ulazi u zalihu, a vrednosti i PDV su 0 | `DNEVNIK_BIU0_RACUN` 374, 519 | izvršeno | Roba vraćena bez umanjenja prihoda i PDV-a | [BR-DOC-201](BR-DOC-201.md) |
| S-RK-07 | Prodaja se može obrisati iako povraćaj pokazuje na nju kroz `ZAGLAVLJE_ID` | nema stranog ključa | izvršeno | Izgubljen trag prodaje | [BR-DOC-200](BR-DOC-200.md) |
| S-RK-08 | Servisne tabele: nema veze sa dokumentom; početni prijem nema ni primarni ključ | `RM_ZAGLAVLJE_SERVIS_PRIJEM` | izvršeno | Dupli i odvojeni prijemi. Verovatno bez efekta danas, jer su brojači 0 | [BR-DOC-204](BR-DOC-204.md) |
| S-RK-09 | Nov servisni nalog ima završetak, izdavanje i kontrolu na dan unosa, a prijem istek garancije 31.12.2009. | podrazumevane vrednosti kolona | izvršeno | Rokovi izgledaju ispunjeno; garancija izgleda isteklo | [BR-DOC-205](BR-DOC-205.md) |
| S-RK-10 | Serijski broj na povraćaju se ne proverava; na dokumentu ima 25, a u šifarniku 50 znakova; dupli unos se briše bez poruke | `ARTIKAL_SERIJSKI_BROJ_BRIS_DUPL`; `DNEVNIK_S_BR` | izvršeno | Primljena tuđa roba; stanje broja koji nije prodat | [BR-DOC-206](BR-DOC-206.md) |
| S-RK-11 | Referentni dokument postoji samo u početnom skupu, uglavnom kao tekst; numerički ID izvora je bez stranog ključa, a tabela bez trigera za ID iako brojač postoji | `RM_ZAGLAVLJE_REF_DOK` | izvršeno | Neispravan datum ili broj originala prolazi | [BR-DOC-200](BR-DOC-200.md) |

Srodno, već zapisano: pakovanja menjaju znak povraćaja ([BR-DOC-006](../line-calculation/BR-DOC-006.md)); S-01, S-24, S-25 i S-49 o povraćaju u knjigama ([statutory-books](../statutory-books/SUMNJE.md)).

Van oblasti, za bezbednost: `KORISNIK_WEB_SERVIS` ima kolonu za lozinku kao običan tekst od 20 znakova (pročitano). To nije servis za popravke. Brojač je 0.
