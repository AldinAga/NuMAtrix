# BR-INV-008: Ko i kada preračunava stanje

| Polje | Sadržaj |
|---|---|
| Proces | Poziv `P_AZURIRAJ_TRENUTNO_STANJE` |
| Status | HYPOTHESIS |
| Odluka | nije doneta |

## Pravilo

1. **Nijedan aktivni triger ne poziva proceduru.** Pozivi u `RM_DNEVNIK_AD0` i `RM_DNEVNIK_BD0` su pod komentarom. Komentar navodi da su ažuriranja 11. 1. 2013. prebačena „u kod". Izmena stavke direktno u bazi zato ne menja stanje.
2. Jedini pozivalac u bazi je `P_AZURIRAJ_SVE_ART_PO_OBJ`. Za objekte sa `VRSTA_OBJEKTA_ID < 6` ili `= 16` preračunava svaki artikal koji ima stavku, prvo `RM_`, pa konačni skup. Ni nju baza ne poziva.
3. Redovni poziv je verovatno u klijentu (HYPOTHESIS: izvedeno iz toga što pozivaoca u bazi nema i iz komentara iz 2013). Trenutak poziva (unos, zatvaranje ili knjiženje) iz baze se ne vidi.
4. `RM_DOKUMENT = 1` čita i piše samo `RM_` tabele. Svaka druga vrednost radi samo sa konačnim. Dva stanja su nezavisna i ne sabiraju se.
5. Potpuni preračun ne uzima u obzir prethodno stanje reda, pa se može ponoviti. Artikal kome su obrisane sve stavke ne obrađuje se kroz `P_AZURIRAJ_SVE_ART_PO_OBJ`: stari red ostaje.
6. Novi red nastaje samo ako su ulaz, izlaz ili poslednja prodajna cena sa porezom različiti od nule. Konačni skup poredi vrednosti zaokružene na 2 decimale i traži prodajnu cenu veću od nule.

## Zaključavanje

Pre upisa procedura menja jedan red u `AZURIRANJE_TABELA`: `ID = 1` za `RM_`, `ID = 2` za konačni skup. Red je zajednički za **sve** objekte i artikle i ostaje zaključan do kraja transakcije. Zbirovi se računaju pre zaključavanja.

Test sa dve istovremene transakcije (`READ COMMITTED REC_VERSION` i čekanje): druga čeka, pa posle potvrde prve dobija grešku `update conflicts with concurrent update`, i kada je artikal drugi. Izgubljeno ažuriranje u tom režimu nije nastalo. Ako klijent proguta grešku, stanje ostaje zastarelo.

Ako u redu trajno ostane 1 ili NULL, petlja nema izlaz.

## Jedinstvenost

`(RM_)TRENUTNO_STANJE` ima samo primarni ključ `ID`. Izvoz nema jedinstveno ograničenje za par objekat i artikal. Strane ključeve prema artiklu i objektu ima samo `TRENUTNO_STANJE`, a `RM_TRENUTNO_STANJE` nema nijedan dodatni indeks. Preračun upisuje iste vrednosti u sve duple redove, pa bi prost zbir tabele udvostručio zalihu.

## Dokazi

- `RM_DNEVNIK_AD0`, `RM_DNEVNIK_BD0`: originalni izvoz, blokovi pod komentarom.
- `P_AZURIRAJ_SVE_ART_PO_OBJ`: 6–32.
- `P_AZURIRAJ_TRENUTNO_STANJE`: izbor skupa 107, zaključavanje 566–635 i 789–816, uslov novog reda 640 i 1341.

## Primer

Red sa količinom 10 ručno postoji dva puta. Posle preračuna oba reda imaju količinu 10. Zbir tabele je 20, a zbir stavki 10.

## Test na kopiji

Trace unosa, izmene, brisanja i zatvaranja jedne stavke. Upit za duple parove objekat i artikal. Provera nivoa izolacije koji klijent koristi.
