# BR-DOC-204: Servisna evidencija: prijem, nalog, izdatnica

- **Proces / tip dokumenta:** servis; vrsta dokumenta nije poznata
- **Status:** HYPOTHESIS (kod pročitan; primer izvršen na praznoj Firebird 3 bazi sa izmišljenim podacima; nije mereno na kopiji)
- **Propis:** nije proveravan; pitanja su u [PITANJA](../PITANJA-BATCH-0006.md)
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake). Brojevi linija su iz tela bez komentara.

## Pravilo
1. Evidencija ima tri dela. Komentar tabele kaže da su osnovni podaci u standardnom zaglavlju, a detalji u `DNEVNIK_PRIV`.

   | Deo | Konačni | Početni | Šta može da zapiše |
   |---|---|---|---|
   | Prijem | `ZAGLAVLJE_SERVIS_PRIJEM` | `RM_ZAGLAVLJE_SERVIS_PRIJEM` | opis u pet polja, primljen pribor, fiskalni račun da/ne, garancija da/ne, ko je primio |
   | Radni nalog | **ne postoji** | `RM_ZAGLAVLJE_SERVIS_R_NALOG` | početak, planirani i stvarni završetak, sati, putovanje, opis usluge, primedbe naručioca i izvođača, dodatni trošak |
   | Izdatnica | `ZAGLAVLJE_SERVIS_IZDATNICA` | `RM_ZAGLAVLJE_SERVIS_IZDATNICA` | ispravan, data zamena, neispravan, ko je izdao; u početnom i ko je preuzeo |

2. Od dva prijema samo početni ima: vezu na serijski broj, model, datum isteka garancije, kod defekta, tuđi artikal, oznaku „dobra volja“ i završnu kontrolu. Konačni ih nema, pa bi se pri prenosu izgubili (pročitano; prenos nije nađen u bazi). Kod defekta, garanciju, „dobru volju“ i završnu kontrolu ima i servisni nalog. Nalog ima i vezu na prijem (`PRIJEM_ID`) i na zadatak (`RADNI_ZADATAK_ID`) (pročitano).
3. Polja su za računarsku opremu (kablovi, toner, drajveri) i vozila (kilometri, gorivo, servisna knjižica). Nameštaj, dimenzije, oštećenje po komadu, mesto kvara i dolazak kod kupca kao termin nemaju svoje polje (pročitano).
4. Prijem i nalog nemaju polje za izvorni račun. Može se koristiti samo zaglavlje (BR-DOC-200) ili oznaka da fiskalni račun postoji, bez broja.
5. Baza ne proverava ništa osim ID-a (izvršeno):
   - prijem bez postojećeg dokumenta prolazi;
   - više prijema za isti dokument prolazi;
   - u početnom prijemu prolazi i isti ID dva puta, jer nema primarnog ključa; u konačnom se odbija;
   - izdatnica može istovremeno biti „ispravan“ i „neispravan“ i pokazivati na prijem kog nema;
   - brisanje zaglavlja prolazi, a prijem i nalog ostaju bez dokumenta.
6. Slike i datoteke mogu da se vežu za dokument kroz `ZAGLAVLJE_SLIKA` (pročitano).
7. **Upotreba.** Brojači svih pet servisnih tabela u isporučenom izvozu su 0. Preko njih, dakle, nije dodeljen nijedan broj. HYPOTHESIS: servisni modul se u ovoj bazi ne koristi. To ne dokazuje da firma reklamacije ne vodi drugde, na primer na papiru, kroz obične dokumente ili u drugoj bazi.

## Zaokruživanje
Iznosi dodatnih troškova su na 4 decimale. Nema obračuna.

## Parametri
Nema. Nijedna procedura, pogled ni drugi triger ne čita servisne tabele.

## Primer
Prijem za izmišljeni dokument bez dodatnih podataka dobija: garancija 0, fiskalni račun 0, serijski broj 0, istek garancije **31.12.2009**, opis prazan. Zatim su prihvaćena još dva prijema za isti dokument, od kojih jedan sa istim ID-em. Posle brisanja zaglavlja ostaju 3 prijema i 1 nalog.

## Dokazi
Pet tabela i njihovi trigeri `*_BI`; brojači `GEN_ZAGLAVLJE_SERVIS_PRIJEM_ID`, `GEN_RM_ZAG_SERV_PRIJEM_ID`, `GEN_RM_ZAGL_SERVIS_R_NALOG_ID`, `GEN_ZAG_SERV_IZDA_ID`, `GEN_RM_ZAG_SERV_IZDAT_ID` = 0 u izvozu.

## Test na kopiji
Prebrojati redove u pet tabela. Ako nisu prazne, naći vrste dokumenata na koje pokazuju i otvoriti jedan primer u klijentu.
