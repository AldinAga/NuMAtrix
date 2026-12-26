# BR-FIN-111: Veza dokumenta i finansijskog naloga

- **Proces / tip dokumenta:** dokument koji se knjiži, oba skupa
- **Status:** HYPOTHESIS (nije mereno na kopiji, nije snimljeno kroz klijent)
- **Propis:** nije proveravan
- **Odluka:** nema

Oznake dokaza su u [README](README.md#oznake).

## Pravilo
Veza postoji na dva mesta i baza ih ne usklađuje:

| Mesto | Podatak | Ko upisuje |
|---|---|---|
| Dokument | `PROKNJIZEN`, `NALOG_ID` na `ZAGLAVLJE` / `RM_ZAGLAVLJE` | `nije u bazi`; `pretpostavka`: klijent |
| Stavka naloga | `ZAGLAVLJE_ID` | `nije u bazi`; `pretpostavka`: klijent |

- Stranih ključeva nema. Stavka može pokazivati na dokument koji ne postoji. (`izvršeno`)
- Brisanje proknjiženog dokumenta prolazi, a **stavke naloga ostaju**. (`izvršeno`, oba skupa) Triger dokumenta briše samo redove KEPU i trgovačke knjige koji nisu iz naloga ([BR-FIN-003](../statutory-books/BR-FIN-003.md)).
- Brisanje stavki naloga ne menja `PROKNJIZEN` na dokumentu. (`pročitano`)
- Kontrole: pogledi `ERR_PROKNJ*` i `ERR_NEPOZNAT_NALOG*`, sa ograničenjima N1, N12 i N13 u [err-views](../../database/err-views.md). Kontrola stavke čiji je dokument obrisan ne postoji (M7 na istom mestu).

**Da li se dokument knjiži:** `VRSTA_DOKUMENTA.KNJIZITI_U_FIN_NALOG`. U bazi ga čitaju samo kontrolni pogledi. (`pročitano`)

**U koju grupu naloga:** pet mogućih izvora, bez redosleda u bazi (`pročitano`):

| Izvor | Kolona |
|---|---|
| Vrsta dokumenta | `FIN_NALOG_GRUPA_ID`, za gotovinu `FIN_NALOG_GRUPA_ID_GOT` |
| Vrsta dokumenta za objekat | iste kolone u `VRSTA_DOKUMENTA_OBJEKAT` |
| Tip dokumenta za objekat | `FIN_NAL_GRUPA_TIP_OBJ` (generator 0, verovatno se ne koristi) |
| Tip dokumenta | `TIP_DOKUMENTA.FIN_NALOG_GRUPA_ID` |
| Objekat | `GRUPA_NALOGA_ULAZ` (podrazumevano 3), `GRUPA_NALOGA_IZLAZ` (podrazumevano 4) |

Koliko naloga nastaje po danu, objektu ili dokumentu `nije u bazi`.

## Zaokruživanje
Nema.

## Parametri
145 za zaglavlje naloga: [BR-FIN-101](BR-FIN-101.md).

## Primer
Dokument sa `PROKNJIZEN` = 1 ima dve stavke naloga, 10 duguje i 10 potražuje. Posle brisanja dokumenta stavke su i dalje u nalogu, a nalog je u ravnoteži, pa ga nijedna provera ravnoteže ne prikazuje. (`izvršeno`)

## Dokazi
`ZAGLAVLJE_BD0` 5–18, `RM_ZAGLAVLJE_BD0`; `ERR_NEPOZNAT_NALOG_U_ZAGL` 16–33; tabele iz pravila.

## Test na kopiji
Prebrojati, za oba skupa: `PROKNJIZEN` = 1 bez stavki; stavke bez dokumenta; dokument čije su stavke u drugom nalogu od `NALOG_ID`; proknjižene dokumente čiji zbir stavki nije u ravnoteži. Za svaku vrstu dokumenta utvrditi stvarnu grupu naloga i uporediti je sa pet izvora.
