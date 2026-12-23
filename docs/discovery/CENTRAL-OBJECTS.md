# Centralni objekti baze

Izvor: `data/catalog/tables.csv` i `routines.csv`. "Rutine" su procedure, trigeri i pogledi koji čitaju ili pišu tabelu. "Generator" je gornja granica dodijeljenih ID-jeva.

## Tabele

| Tabela | Uloga (po nazivu i kodu) | Kolone | Ulazni FK | Rutine | Generator |
|---|---|---:|---:|---:|---:|
| `RM_ZAGLAVLJE` | Zaglavlja početnih dokumenata | 127 | 27 | 237 | 128.828 |
| `ZAGLAVLJE` | Zaglavlja konačnih dokumenata | 127 | 22 | 195 | 37.639 |
| `ARTIKAL` | Matični podaci artikala | 136 | 60 | 132 | 13.063 |
| `VRSTA_DOKUMENTA` | Definiše ponašanje dokumenta | 79 | 9 | 172 | 962 |
| `OBJEKAT` | Magacini, prodavnice i njihova pravila | 153 | 48 | 97 | 29 |
| `PARAMETAR` | Globalni prekidači ponašanja | 14 | 0 | 128 | 742 |
| `POSLOVNI_PARTNER` | Kupci i dobavljači | 101 | 10 | 93 | 9.583 |
| `RM_DNEVNIK` | Stavke početnih dokumenata | 128 | 0 | 57 | 252.901 |
| `DNEVNIK` | Stavke konačnih dokumenata | 128 | 0 | 40 | 193.710 |
| `RADNIK` | Radnici | 91 | 42 | 9 | 742 |
| `TARIFA` | Poreske tarife | 19 | 11 | 39 | 6 |
| `RM_TRENUTNO_STANJE` | Zbirno stanje i cijene, početno | 69 | 0 | 31 | 68.422 |
| `TRENUTNO_STANJE` | Zbirno stanje i cijene, konačno | 69 | 0 | 16 | 1.023.001 |

`TRENUTNO_STANJE` je izvedena tabela: `P_AZURIRAJ_TRENUTNO_STANJE` ponovo sabira sve stavke artikla u objektu. Za finansije su centralne `FIN_NALOG`, `FIN_NALOG_DNEVNIK` i njihovi `RM_` parnjaci, `KONTO`, `KIR`, `KPR`, `KEPU` i trgovačka knjiga.

## Procedure

| Procedura | Šta radi | Linija | Pozivalaca u bazi |
|---|---|---:|---:|
| `P_UPISI_IZMENU_ZA_SINHR` | Bilježi izmjenu za sinhronizaciju lokacija | 37 | 189 |
| `P_PRONADJI_ID_VRSTE_DOKUMENTA` | Vrsta i tip dokumenta za stavku | 35 | 48 |
| `PROCPRONADJITARIFU` | Poreske stope za stavku | 64 | 49 |
| `P_AZURIRAJ_TRENUTNO_STANJE` | Preračun stanja i prosječnih cijena | 1.592 | 1 |
| `P_IZRAC_CENU_ZA_IZLAZ` | Izbor izlazne cijene, akcija i rabata | 1.220 | 12 |
| `P_IZRAC_CENU_ZA_ULAZ` | Izbor ulazne cijene | 684 | 12 |
| `P_UPIS_U_KPR`, `P_UPIS_U_KIR` | Knjige primljenih i izdatih računa | 1.359 i 1.163 | 0 |
| `P_UPIS_U_KEPU`, `P_UPIS_U_TRGOVACKU_KNJIGU` | KEPU i trgovačka knjiga | 1.092 i 1.129 | 0 |
| `P_DODELI_BROJ_DOKUMENTA` | Numeracija dokumenata | 592 | 4 |

Porodica `P_NADJI_*` (cijena, marža, rok, način plaćanja, dokument) ima 64 procedure; većina ima vrlo sličnu strukturu za partnera, grupu, interni objekat i firmu. To je jedan algoritam prioriteta napisan mnogo puta i dobar kandidat za jednu jasnu specifikaciju.

## Trigeri

Od 1.271 trigera, 904 samo dodjeljuju ID. Najvažniji su nad stavkama dokumenta, isti skup za `DNEVNIK` i `RM_DNEVNIK`:

| Redoslijed | Triger | Procedura dostupnih kroz pozive |
|---:|---|---:|
| 0 | `*_BI`: tarifa i carinska stopa | 2 |
| 1 | `*_BIU0_CENA_TARIFA`: izbor cijene, marže, roka | 46 |
| 2, 3 | `*_BIU0_RACUN`, `*_RACUN_DVA`: izlazni dokumenti | 21 i 15 |
| 4, 5 | `*_BIU0_KALKULACIJA`, `*_KALKULACIJA_DVA`: ulazni dokumenti | 13 i 10 |
| 6 | `*_BIU0_POPIS` | 9 |
| 7 | `*_BIU0_NIVELACIJA` | 9 |

Tri osobine koje novi sistem mora razumjeti, a ne prepisati:

- **Smjer obračuna zavisi od posljednje promijenjene kolone.** Triger poredi staru i novu vrijednost redom, i zadnje poklapanje pobjeđuje. Zato isti račun može dati drugačije zadnje decimale.
- **`ISKLJUCI_SVE_TRIGERE = 1` preskače obračun.** Potrebno je utvrditi ko i kada postavlja to polje.
- **Parovi nisu potpuno isti.** `RM_DNEVNIK_BIU0_RACUN` obrađuje i tipove dokumenta 56 i 58, a `DNEVNIK_BIU0_RACUN` ne.

## Pogledi

Od 499 pogleda, 372 su `VW_*` (prikazi za ekrane), 93 `ERR_*` (kontrole grešaka), a ostali uglavnom izvještaji. Nijedan pogled ne čita drugi pogled. Najveći su `VW_ARTIKAL_PREGLED`, `VW_RM_CENOVNIK_PRIV_DNEV` i `VW_ARTIKAL_SVI_PODACI`, a zakonski najvažniji `IZV_KIR` i `RM_IZV_KIR`.
