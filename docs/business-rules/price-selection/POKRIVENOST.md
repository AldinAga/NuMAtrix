# Pokrivenost: 64 procedure `P_NADJI_*`

Mapirano: 59. Van obima, sa razlogom: 5. Broj linija je iz tela bez komentara. „Pozivalac“ su samo procedure i okidači u DDL-u; pozivi iz klijenta se ne vide.

Kratice nosilaca: PP = poslovni partner, PPG = grupa partnera, INT = interni objekat. „Glavna“ procedura određuje redosled nivoa.

| # | Procedura | Linija | Porodica | Nosilac | Pozivalac | Status | Kartica | Napomena |
|---|---|---|---|---|---|---|---|---|
| 1 | `P_NADJI_CARINSKU_STOPU` | 61 | Van obima | — | 9 rutina | van obima | — | Carinska stopa za nabavku; ne bira cenu, rabat ni maržu. |
| 2 | `P_NADJI_CENU_IZLAZ` | 1001 | Izlazna cena | glavna | `P_IZRAC_CENU_ZA_IZLAZ` | mapirano | [002](BR-PRC-002.md), [003](BR-PRC-003.md), [004](BR-PRC-004.md), [005](BR-PRC-005.md), [006](BR-PRC-006.md), [007](BR-PRC-007.md), [011](BR-PRC-011.md) | uslov „nađeno“ (D-10) |
| 3 | `P_NADJI_CENU_IZLAZ_FIRMA` | 774 | Izlazna cena | firma | `P_NADJI_CENU_IZLAZ` | mapirano | [002](BR-PRC-002.md), [003](BR-PRC-003.md), [004](BR-PRC-004.md), [005](BR-PRC-005.md), [006](BR-PRC-006.md), [010](BR-PRC-010.md) | bez ID nosioca; oznaka „Ak.Us.“ i za opštu akciju |
| 4 | `P_NADJI_CENU_IZLAZ_INT_OBJ` | 769 | Izlazna cena | INT | `P_NADJI_CENU_IZLAZ` | mapirano | [002](BR-PRC-002.md), [003](BR-PRC-003.md), [004](BR-PRC-004.md), [005](BR-PRC-005.md), [006](BR-PRC-006.md), [010](BR-PRC-010.md) |  |
| 5 | `P_NADJI_CENU_IZLAZ_KONTAKT` | 772 | Izlazna cena | kontakt | `P_NADJI_CENU_IZLAZ` | mapirano | [002](BR-PRC-002.md), [003](BR-PRC-003.md), [004](BR-PRC-004.md), [005](BR-PRC-005.md), [006](BR-PRC-006.md), [010](BR-PRC-010.md) | rabat 5 = 5 (D-01) |
| 6 | `P_NADJI_CENU_IZLAZ_KO_GRUPA` | 791 | Izlazna cena | grupa kontakta | `P_NADJI_CENU_IZLAZ` | mapirano | [002](BR-PRC-002.md), [003](BR-PRC-003.md), [004](BR-PRC-004.md), [005](BR-PRC-005.md), [006](BR-PRC-006.md), [010](BR-PRC-010.md) |  |
| 7 | `P_NADJI_CENU_IZLAZ_PP` | 772 | Izlazna cena | PP | `P_NADJI_CENU_IZLAZ` | mapirano | [002](BR-PRC-002.md), [003](BR-PRC-003.md), [004](BR-PRC-004.md), [005](BR-PRC-005.md), [006](BR-PRC-006.md), [010](BR-PRC-010.md) | reprezentativni list; rabat 5 = 5 (D-01) |
| 8 | `P_NADJI_CENU_IZLAZ_PP_GRUPA` | 791 | Izlazna cena | PPG | `P_NADJI_CENU_IZLAZ` | mapirano | [002](BR-PRC-002.md), [003](BR-PRC-003.md), [004](BR-PRC-004.md), [005](BR-PRC-005.md), [006](BR-PRC-006.md), [010](BR-PRC-010.md) |  |
| 9 | `P_NADJI_CENU_PO_CENOVNIKU` | 733 | Cenovnik | glavna | `KONTAKT_ZADUZENJE_OBRACUN_BIU0` | mapirano | [022](BR-PRC-022.md) | bez kursa (D-25) |
| 10 | `P_NADJI_CENU_ULAZ` | 232 | Ulazna cena | glavna | `P_IZRAC_CENU_ZA_ULAZ` | mapirano | [016](BR-PRC-016.md) |  |
| 11 | `P_NADJI_CENU_ULAZ_FIRMA` | 1103 | Ulazna cena | firma | `P_NADJI_CENU_ULAZ` | mapirano | [016](BR-PRC-016.md) |  |
| 12 | `P_NADJI_CENU_ULAZ_INT_OBJ` | 1147 | Ulazna cena | INT | `P_NADJI_CENU_ULAZ` | mapirano | [016](BR-PRC-016.md) |  |
| 13 | `P_NADJI_CENU_ULAZ_PP` | 1146 | Ulazna cena | PP | `P_NADJI_CENU_ULAZ` | mapirano | [016](BR-PRC-016.md) |  |
| 14 | `P_NADJI_CENU_ULAZ_PP_GRUPA` | 47 | Ulazna cena | PPG | `P_NADJI_CENU_ULAZ` | mapirano | [016](BR-PRC-016.md) | prazno telo (D-15) |
| 15 | `P_NADJI_C_IZL_FIRMA_ZA_IZN` | 805 | Prag iznosa | firma | `P_NADJI_C_IZL_ZA_IZNOS` | mapirano | [013](BR-PRC-013.md) | sabira redove dokumenta |
| 16 | `P_NADJI_C_IZL_FIRMA_ZA_KOL` | 806 | Prag količine | firma | `P_NADJI_C_IZL_ZA_KOLICINU` | mapirano | [012](BR-PRC-012.md) | sabira redove dokumenta |
| 17 | `P_NADJI_C_IZL_INT_OBJ_ZA_IZN` | 674 | Prag iznosa | INT | `P_NADJI_C_IZL_ZA_IZNOS` | mapirano | [013](BR-PRC-013.md) | pogrešan kraj akcije (D-06) |
| 18 | `P_NADJI_C_IZL_INT_OBJ_ZA_KOL` | 674 | Prag količine | INT | `P_NADJI_C_IZL_ZA_KOLICINU` | mapirano | [012](BR-PRC-012.md) |  |
| 19 | `P_NADJI_C_IZL_PP_GRUPA_ZA_IZN` | 696 | Prag iznosa | PPG | `P_NADJI_C_IZL_ZA_IZNOS` | mapirano | [013](BR-PRC-013.md) |  |
| 20 | `P_NADJI_C_IZL_PP_GRUPA_ZA_KOL` | 696 | Prag količine | PPG | `P_NADJI_C_IZL_ZA_KOLICINU` | mapirano | [012](BR-PRC-012.md) |  |
| 21 | `P_NADJI_C_IZL_PP_ZA_IZN` | 676 | Prag iznosa | PP | `P_NADJI_C_IZL_ZA_IZNOS` | mapirano | [013](BR-PRC-013.md) |  |
| 22 | `P_NADJI_C_IZL_PP_ZA_KOL` | 676 | Prag količine | PP | `P_NADJI_C_IZL_ZA_KOLICINU` | mapirano | [012](BR-PRC-012.md) |  |
| 23 | `P_NADJI_C_IZL_ZA_IZNOS` | 662 | Prag iznosa | glavna | 6 rutina | mapirano | [013](BR-PRC-013.md) | ne proverava parametar ni tip |
| 24 | `P_NADJI_C_IZL_ZA_KOLICINU` | 687 | Prag količine | glavna | 3 rutina | mapirano | [012](BR-PRC-012.md) |  |
| 25 | `P_NADJI_DOK_IZLAZ` | 840 | Uslovi dokumenta | glavna | 2 rutina | mapirano | [020](BR-PRC-020.md) | poslednji nivo briše prethodne (D-24) |
| 26 | `P_NADJI_DOK_IZLAZ_FIRMA` | 726 | Uslovi dokumenta | firma | `P_NADJI_DOK_IZLAZ` | mapirano | [020](BR-PRC-020.md) |  |
| 27 | `P_NADJI_DOK_IZLAZ_OBJ` | 729 | Uslovi dokumenta | INT | `P_NADJI_DOK_IZLAZ` | mapirano | [020](BR-PRC-020.md) |  |
| 28 | `P_NADJI_DOK_IZLAZ_PP` | 729 | Uslovi dokumenta | PP | `P_NADJI_DOK_IZLAZ` | mapirano | [020](BR-PRC-020.md) |  |
| 29 | `P_NADJI_DOK_IZLAZ_PP_GRUPA` | 737 | Uslovi dokumenta | PPG | `P_NADJI_DOK_IZLAZ` | mapirano | [020](BR-PRC-020.md) |  |
| 30 | `P_NADJI_DOK_ULAZ` | 677 | Uslovi dokumenta | glavna | 2 rutina | mapirano | [020](BR-PRC-020.md) |  |
| 31 | `P_NADJI_GRUPU_AMORTIZACIJE` | 141 | Van obima | — | 2 rutina | van obima | — | Stopa amortizacije osnovnih sredstava. |
| 32 | `P_NADJI_GRUPU_PORESKE_AMORT` | 72 | Van obima | — | 2 rutina | van obima | — | Stopa poreske amortizacije. |
| 33 | `P_NADJI_GRUPU_REVALORIZACIJE` | 45 | Van obima | — | 4 rutina | van obima | — | Stopa revalorizacije. |
| 34 | `P_NADJI_ID_VRSTE_DOKUMENTA` | 12 | Van obima | — | nema | van obima | — | Traži ID vrste dokumenta po nazivu. Nema pozivaoca. |
| 35 | `P_NADJI_MARZU_IZLAZ` | 127 | Marža | glavna | `P_IZRAC_MARZU_ZA_IZLAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 36 | `P_NADJI_MARZU_IZLAZ_FIRMA` | 319 | Marža | firma | `P_NADJI_MARZU_IZLAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 37 | `P_NADJI_MARZU_IZLAZ_INT_OBJ` | 332 | Marža | INT | `P_NADJI_MARZU_IZLAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 38 | `P_NADJI_MARZU_IZLAZ_PP` | 340 | Marža | PP | `P_NADJI_MARZU_IZLAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 39 | `P_NADJI_MARZU_IZLAZ_PP_GRUPA` | 999 | Marža | PPG | nema | mapirano | [017](BR-PRC-017.md) | nema pozivaoca (D-19); nema završno vraćanje reda |
| 40 | `P_NADJI_MARZU_ULAZ` | 147 | Marža | glavna | `P_IZRAC_MARZU_ZA_ULAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 41 | `P_NADJI_MARZU_ULAZ_FIRMA` | 320 | Marža | firma | `P_NADJI_MARZU_ULAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 42 | `P_NADJI_MARZU_ULAZ_INT_OBJ` | 336 | Marža | INT | `P_NADJI_MARZU_ULAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 43 | `P_NADJI_MARZU_ULAZ_PP` | 332 | Marža | PP | `P_NADJI_MARZU_ULAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 44 | `P_NADJI_MARZU_ULAZ_PP_GRUPA` | 1001 | Marža | PPG | `P_NADJI_MARZU_ULAZ` | mapirano | [017](BR-PRC-017.md) |  |
| 45 | `P_NADJI_NACPL_IZLAZ` | 121 | Način plaćanja | glavna | `P_IZRAC_NACPL_ZA_IZLAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 46 | `P_NADJI_NACPL_IZLAZ_FIRMA` | 872 | Način plaćanja | firma | `P_NADJI_NACPL_IZLAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 47 | `P_NADJI_NACPL_IZLAZ_INT_OBJ` | 917 | Način plaćanja | INT | `P_NADJI_NACPL_IZLAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 48 | `P_NADJI_NACPL_IZLAZ_PP` | 917 | Način plaćanja | PP | `P_NADJI_NACPL_IZLAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 49 | `P_NADJI_NACPL_IZLAZ_PP_GRUPA` | 947 | Način plaćanja | PPG | nema | mapirano | [018](BR-PRC-018.md) | nema pozivaoca (D-19) |
| 50 | `P_NADJI_NACPL_ULAZ` | 141 | Način plaćanja | glavna | `P_IZRAC_NACPL_ZA_ULAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 51 | `P_NADJI_NACPL_ULAZ_FIRMA` | 872 | Način plaćanja | firma | `P_NADJI_NACPL_ULAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 52 | `P_NADJI_NACPL_ULAZ_INT_OBJ` | 917 | Način plaćanja | INT | `P_NADJI_NACPL_ULAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 53 | `P_NADJI_NACPL_ULAZ_PP` | 917 | Način plaćanja | PP | `P_NADJI_NACPL_ULAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 54 | `P_NADJI_NACPL_ULAZ_PP_GRUPA` | 947 | Način plaćanja | PPG | `P_NADJI_NACPL_ULAZ` | mapirano | [018](BR-PRC-018.md) |  |
| 55 | `P_NADJI_ROK_IZLAZ` | 146 | Rok plaćanja | glavna | `P_IZRAC_ROK_ZA_IZLAZ` | mapirano | [019](BR-PRC-019.md) |  |
| 56 | `P_NADJI_ROK_IZLAZ_FIRMA` | 872 | Rok plaćanja | firma | `P_NADJI_ROK_IZLAZ` | mapirano | [019](BR-PRC-019.md) |  |
| 57 | `P_NADJI_ROK_IZLAZ_INT_OBJ` | 917 | Rok plaćanja | INT | `P_NADJI_ROK_IZLAZ` | mapirano | [019](BR-PRC-019.md) |  |
| 58 | `P_NADJI_ROK_IZLAZ_PP` | 917 | Rok plaćanja | PP | `P_NADJI_ROK_IZLAZ` | mapirano | [019](BR-PRC-019.md) |  |
| 59 | `P_NADJI_ROK_IZLAZ_PP_GRUPA` | 947 | Rok plaćanja | PPG | `P_NADJI_ROK_IZLAZ` | mapirano | [019](BR-PRC-019.md) |  |
| 60 | `P_NADJI_ROK_ULAZ` | 141 | Rok plaćanja | glavna | `P_IZRAC_ROK_ZA_ULAZ` | mapirano | [019](BR-PRC-019.md) | zamenjeni izlazi (D-22) |
| 61 | `P_NADJI_ROK_ULAZ_FIRMA` | 809 | Rok plaćanja | firma | `P_NADJI_ROK_ULAZ` | mapirano | [019](BR-PRC-019.md) | bez uslova 1 u opštoj grani; nema vrstu 5 |
| 62 | `P_NADJI_ROK_ULAZ_INT_OBJ` | 925 | Rok plaćanja | INT | `P_NADJI_ROK_ULAZ` | mapirano | [019](BR-PRC-019.md) |  |
| 63 | `P_NADJI_ROK_ULAZ_PP` | 925 | Rok plaćanja | PP | `P_NADJI_ROK_ULAZ` | mapirano | [019](BR-PRC-019.md) |  |
| 64 | `P_NADJI_ROK_ULAZ_PP_GRUPA` | 955 | Rok plaćanja | PPG | `P_NADJI_ROK_ULAZ` | mapirano | [019](BR-PRC-019.md) |  |

## Kako su tela upoređena

1. Imena tabela, promenljivih i smera (ulaz/izlaz) svedena su na isti oblik.
2. Tela su grupisana skriptom po sličnosti nizova tokena.
3. Za svaku grupu pročitan je jedan predstavnik, a za ostale svaka preostala razlika.

| Grupa | Predstavnik | Stvarne razlike u grupi |
|---|---|---|
| `CENU_IZLAZ_*` | `P_NADJI_CENU_IZLAZ_PP` | nosilac, oznake, stalni rabat 5 |
| `C_IZL_*` | `P_NADJI_C_IZL_PP_ZA_KOL` | nosilac, količina ili iznos, zbir kod firme, kraj akcije kod INT po iznosu |
| `CENU_ULAZ_*` | `P_NADJI_CENU_ULAZ_PP` | nosilac, oznake; PPG je prazan |
| `MARZU_*` | `P_NADJI_MARZU_IZLAZ_PP` | nosilac, oznake, planske cene na ulazu |
| `NACPL_*` | `P_NADJI_NACPL_IZLAZ_PP` | samo nosilac |
| `ROK_*` | `P_NADJI_ROK_IZLAZ_PP` | nosilac; ulaz vraća 0 umesto NULL; firma na ulazu nema vrstu 5 ni uslov 1 |
| `DOK_IZLAZ_*` | `P_NADJI_DOK_IZLAZ_PP` | samo nosilac |
