# BR-FIN-004: Zbirovi dokumenta koji ulaze u knjige

- **Proces / tip dokumenta:** sve knjige
- **Status:** HYPOTHESIS (pročitano iz tela procedure; primer izvršen na izolovanoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake su u [README](README.md#oznake). Dokazi navode liniju tela bez komentara.

## Pravilo
1. Knjige ne računaju PDV. One sabiraju već obračunate vrednosti stavki ([obračun stavke](../line-calculation/README.md)).
2. Tabelu stavki određuje `VRSTA_DOKUMENTA.TABELA_VRSTA_ID`: 3 = `DNEVNIK`, 4 = `DNEVNIK_PRIV`, 5 = `DNEVNIK_PLAN`, 13 = `DNEVNIK_PONUDA`, 15 = `DNEVNIK_FIN`, 8 = stavke dokumenata povezanih kroz `ZAGLAVLJE_VEZA`, 9 = nema stavki. Za `RM_` važe parnjaci.
3. Roba i usluge: usluga je artikal sa `ARTIKAL_VRSTA_ID` = 9. KIR, KID, KEPU i trgovačka vode robu i usluge u odvojenim redovima. KPR i KPD ih sabiraju u jedan red.
4. Izlazna strana po stopi: osnovica = Σ `PROD_V_BEZRAB_BEZP`, PDV = Σ (`OBRACUNATI_PDV1` + `2` + `3`), za stavke čija tarifa ima `VRSTA_TARIFE` 1 (opšta), 2 (posebna) ili 0 (nulta).
5. Ulazna strana po stopi: osnovica = Σ `FAK_V_BEZRAB_BEZP`, PDV = Σ (`PLACENI_PDV1` + `2` + `3`).
6. Poljoprivredni PDV na ulazu = Σ `PLACENI_PDV_POLJOP`. Ako je 0, i poljoprivredna osnovica je 0. Ako nije, osnovica = Σ `FAK_V_BEZRAB_BEZP` **svih** stavki, i onih bez poljoprivrednog PDV (S-16).
7. Kolone treće stope (`OSNOVICA_STOPA3`, `PDV_STOPA3`) nijedan zbir ne puni; uvek su 0.
8. Naziv „sa rabatom“ u promenljivama znači **posle odbijenog rabata**.

## Zaokruživanje
Zbir vrednosti sa 4 decimale. Prazan zbir postaje 0.

## Parametri
Nema.

## Primer
Dve stavke robe: 1.000 bez PDV, rabat 100, stopa 20 %; i 500 bez PDV, stopa 10 %.
Osnovica opšta 900, PDV 180. Osnovica posebna 500, PDV 50. Ukupno bez PDV 1.400, sa PDV 1.630.

Izlaz 1.000 bez PDV, 20 %, na vrsti dokumenta sa `TABELA_VRSTA_ID` = 4: ukupno 1.000 / 1.200, ali su osnovica i PDV u KIR **0** (S-14 u [SUMNJE](SUMNJE.md)).

## Dokazi
`P_IZRACUNAJ_UK_VREDNOSTI_DOK`, `P_IZRACUNAJ_UK_VRED_DOK_USL`, `P_IZRACUNAJ_UK_ROBA_I_USL_DOK`; `P_IZRAC_VRED_POSEB_S_NAPLACEN_D` 12–39 i parnjaci za opštu i nultu stopu; `P_IZRAC_VRED_OPSTA_STOPA_DOK`, `P_IZRAC_VRED_POSEBNA_STOPA_DOK`, `P_IZRAC_VRED_POLJ_STOPA_DOK` 133 (osnovica 0 kada je PDV 0). Tabela 4: uslov na `RM_DOKUMENT` u liniji 37 zbirova za izlaz, odnosno 33–35 za ulaz. Oba primera su izvršena.

## Test na kopiji
Za mesec na kopiji uporediti zbir stavki po stopi sa redom u KIR i KPR. Posebno izlistati vrste dokumenata sa `TABELA_VRSTA_ID` različitim od 3 koje imaju red u knjizi.
