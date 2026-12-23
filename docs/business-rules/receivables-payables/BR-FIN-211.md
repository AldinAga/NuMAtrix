# BR-FIN-211: Zabrana, kreditni limit, opomene, IOS i izvod banke

- **Proces / objekti:** `PP_ZABRANA`, `KREDIT_LIMIT`, `IOS_PARAMETAR`, `USLOVI_PLACANJA`, `BANKA_RACUN`, `E_BANK_SISTEM`
- **Status:** HYPOTHESIS (nije mereno na kopiji)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. **Zabrana rada sa partnerom** ima period i oznake kupac i dobavljač. Nijedan dokument ni nalog je ne proverava. [izvršeno, oba skupa]
2. **Kreditni limit** postoji na partneru i na kontaktu. Čitaju ga samo pogledi. Prekoračenje se ne sprečava. [izvršeno]
3. Zabrana se šalje u zapis za sinhronizaciju samo pri unosu. Izmena i brisanje se ne šalju, pa druga baza može da zadrži staru zabranu. [prvo izvršeno; posledica zaključak]
4. **Opomene:** u bazi nema tabele, polja ni rutine za opomene ili nivo opomene. [pročitano]
5. **IOS:** tabelu `IOS_PARAMETAR` sa brojčanim vrednostima ne čita nijedan objekat. Na partneru i kontaktu postoje i oznake `IOS_ULAZ_NE_TREBA` i `IOS_IZLAZ_NE_TREBA`; komentar na partneru kaže da se pri izradi ulaznog, odnosno izlaznog dokumenta IOS ne izračunava. Prikazuju ih samo pogledi. [pročitano] Obračun nije u bazi; izvod otvorenih stavki pravi klijent (pretpostavka).
6. **Izvod banke:** nema tabele za uvoz, ni pravila za prepoznavanje uplate. Nalog ima banku i broj izvoda (`IZVOD_BANKE`), a red naloga banku i `NALOG_BANKE`. `BANKA_RACUN` čuva konta za proviziju, pazar i gotovinsku uplatu; koristi ih samo klijent (pretpostavka). Komentar tabele `KASA_CITAC_KARTICA` navodi da se po čitaču kartica prepoznaje objekat pri knjiženju izvoda; rutina za to ne postoji u bazi. [pročitano]
7. `USLOVI_PLACANJA` je tekst za štampu po banci, ne uslov obračuna. [pročitano]

## Zaokruživanje
Nije primenljivo.

## Parametri
Sadržaj `IOS_PARAMETAR` nije poznat.

## Primer
Partner sa limitom 1.000 i zabranom za celu 2026. godinu. Dokument od 10. 5. i red naloga od 1.000.000: prihvaćeni bez poruke.

## Dokazi
Pretraga svih tela: `PP_ZABRANA` samo u svojim trigerima (`PP_ZABRANA_AI0`, samo unos), `KREDIT_LIMIT` samo u pogledima (`VW_PP_*`, `VW_KONTAKT_*`, `VW_IZDVAJANJA_*`), `IOS_PARAMETAR` i `USLOVI_PLACANJA` nigde. Podešavanje štampe `SPREMI_IOS_NA_DAN_RADA` postoji.

## Test na kopiji
Prebrojati zabrane i limite. Ako postoje, u klijentu probati dokument za zabranjenog partnera i zabeležiti poruku.
