# Fiscal, SEF and dispatch data in the ACIS schema

What the delivered DDL holds for fiscalization, e-invoices (SEF) and eOtpremnica, and what it lacks. Task: TASK-0005-006. Read 2026-12-23.

**What a developer must not get wrong**

1. The database only stores columns. No procedure or view uses the receipt, SEF or dispatch tables, and their triggers only assign the ID. The client or a service does all sending, so the DDL cannot show the order of steps.
2. Nothing prevents two receipts for one sale: no unique key, index or foreign key on `RM_ZAGLAVLJE_VEZA_PU.ZAGLAVLJE_ID`, in MAIN or SUF.
3. There is no "outcome unknown" state. Two defaults even look like success: `RM_ZAGLAVLJE_SEF_ZAHTEV.USPESAN` is 1, and the receipt's response-read date defaults to the insert date.
4. Receipt evidence points to the SUF database, not MAIN (generator 41404 against 0). The delivered DDL has no foreign key or external call between the two.
5. SEF and eOtpremnica are only partly visible. The SEF tables in MAIN look unused, and dispatch columns refer to registers that were not delivered. Absence here is not absence in ACIS.

## How to read this

- **Evidence.** M = line in the MAIN export, S = line in the SUF export. Everything in the tables is `VERIFIED` from the DDL, with comments removed, unless another label is given. Purpose derived only from a name is `HYPOTHESIS` and marked (H).
- **Gen** is the generator value. It is an upper bound for IDs taken from that generator, not a row count (`AGENTS.md`, Numbers). All ID triggers here fill the ID only when it is NULL, so a client can insert its own ID and leave the generator at 0. Gen 0 therefore suggests, but does not prove, an unused table.
- **Written by.** "Client" means that no live procedure, view or trigger writes the table. It covers any program outside the database.
- **Limits.** The export has no sections for rights and exceptions ([U-19](../../UNKNOWN-DATA.md)). No data was seen and nothing was executed.

## Fiscalization

### Tables

| Object | Purpose | Gen | Written by | Keys and missing constraints |
|---|---|---:|---|---|
| `RM_ZAGLAVLJE_VEZA_PU` M23210, S344 | Response of the fiscal driver for a document (table comment M211613); 56 identical columns in both databases | MAIN 0 (M2211), **SUF 41404** (S187) | Client; ID trigger M125981, S475 | PK only. No FK to the header, no unique key or index on `ZAGLAVLJE_ID`, `LPFR_INVOICENUMBER` or `JEDINSTVENI_BROJ_U_SUF` |
| `RM_ZAGLAVLJE_VEZA_PDV` M23196, S330 | Tax per rate for one receipt row (H): label, category, rate, amount | 0 in both (M2208, S184) | Client; ID trigger M125971, S465 | PK only. No FK to the receipt row, even inside SUF. Holds a tax amount but no tax base |
| `RM_ZAGLAVLJE_REF_DOK` M22616 | Reference document number, date, buyer ID and optional buyer field (H), all as text | 0 (M2166) | Client; **no ID trigger** | PK only. No FK, although it has `ZAGLAVLJE_ID` and `KREIRAN_OD_ZAGLAVLJE_ID` |
| `EFISK_VRSTA_RACUNA` M12125 | Catalogue of receipt types, protocol name, label, fiscal or not | 0 (M756) | Client; ID trigger M89169 | PK only. No column or FK anywhere points to it |
| `EFISK_TIP_TRANSAKCIJE` M12113 | Catalogue of transaction types | 0 (M753) | Client; ID trigger M89159 | Same |
| `PORESKA_STOPA` M17238 | Tax label, rate, link to the SUF rate ID, `OZNAKA_ZA_POSREDNICKI_ESIR` (default 2) | 4 (M1578) | Client; ID trigger | Label is unique (M60355). FK to category M61600 |
| `PORESKA_STOPA_KATEGORIJA` M17262, `PORESKA_STOPA_GRUPA` M17251 | Tax category; group with SUF ID and start date (text) | 3, 1 (M1581, M1575) | Client; ID trigger | Category name unique (M60356). FK to group M61601 |
| `TARIFA` M25354 | Rate used in ACIS calculations; `SLOVO`, `PORESKA_STOPA_ID`, `SIFRA_KATEGORIJE_PDVA`, validity dates | 6 (M2535) | Client; ID trigger | `PORESKA_STOPA_ID` has default 0 and no FK, so the link to the fiscal label can be broken |
| `KASA` M13564 | Register: computer, serial number, `UID_BEZBEDNOSNOG_ELEMENTA`, fiscal limit | 10 (M1005) | Client; ID trigger | PK only. UID not unique. **No receipt row, tender row (`PLACANJE_RACUNA`) or document header has a `KASA_ID`**; see the next table for where it does exist |
| `WEB_STAMPA_FISKALNO` M26448 | Print queue for a web client (H). Quantities, prices, amounts and tenders are text; register, document, location and operator IDs are integers. Tender and item in one row | 0 (M2712) | Client; ID trigger M127714 | PK only. No status or result column |
| `ARTIKAL_FISKALNI_UREDJAJ` M8595 | Item codes in an older fiscal device (H) | 0 (M357) | Client; code set by trigger M63154 | PK only. Trigger takes the highest code + 1 on insert **and on every update**, so an update changes the code; two sessions can get the same one |

Where the register is recorded:

| Object | `KASA_ID` | Document link | Gen |
|---|---|---|---:|
| `WEB_STAMPA_FISKALNO` | M26450, NOT NULL, no FK | `ZAGLAVLJE_ID` NOT NULL (M26451), no FK | 0 (M2712) |
| `DNEVNI_IZVESTAJ`, `RM_DNEVNI_IZVESTAJ` (tender and VAT amounts) | M11041, M19955; may be empty, no FK | `ZAGLAVLJE_ID`, no FK | 883 (M741), 1424 (M2025) |
| `SMENA_DNEVNIK` (shift log) | M24655, **FK to `KASA`** (M61787) | `ZAGLAVLJE_ID` is the document that posts the takings of the shift (comment M219438), not each sale | 0 (M2391) |

A register can therefore be known for a daily report row, a queued print or a shift, but none of these rows points to a receipt row. Whether the daily report rows can be matched to single sales needs data (`UNKNOWN`).

### Column groups in `RM_ZAGLAVLJE_VEZA_PU`

| Group | Columns | Reading |
|---|---|---|
| Serbian processor response | `LPFR_*` (22 columns, M23245–23266): requested by, signed by, time, counters, receipt number, verification URL and QR, journal, messages, encrypted internal data, signature, total, tax group revision, seller and location data | Stored field by field. `LPFR_DATETIME`, `LPFR_INVOICECOUNTER` and its extension are text; `LPFR_TOTALCOUNTER` and `LPFR_TRANSACTIONTYPECOUNTER` are integers (M23257–23258) |
| General SUF | `DATUM_SUF`, `VREME_SUF`, `JEDINSTVENI_BROJ_U_SUF`, `BROJAC_SUF`, `ODGOVOR_SUF` (M23238–23243) | `ODGOVOR_SUF` can hold the raw response (H) |
| Request and result | `SADRZAJ_POSLATIH_PODATAKA`, `KOMUNIKACIONI_PROGRAM`, `POSLATI_PODACI_IMAJU_GRESKU`, `FISKALIZOVANO` (default 0) | Raw request can be stored. The driver name is kept because one user may have two drivers (comment M218866) |
| Montenegrin or older driver | `OUT_IKOF`, `OUT_JIKR`, `OUT_IBR`, `OUT_IDT`, `OUT_SENDDATETIME`, `OUT_INVNUM`, `OUT_QR`, `OUT_SADRZAJ_DATOTEKE` | See the separate section |
| Not present | Receipt type, transaction type, reference receipt, buyer ID, cashier tax ID, device, attempt number, request ID | At best inside the raw request |

### Fields elsewhere

| Need | Where | Gap |
|---|---|---|
| Payment method | `NACIN_PLACANJA` M15345 has `OZNAKA_U_POS_U`, `OPIS_U_PORESKOJ_UPRAVI`, `GOTOVINA`, `NEGOTOVINA`, `MEDJUNAROD_OZN_NACINA_PLACANJA` (gen 16, M1305) | Free text, no fixed list. No routine reads these columns |
| Tender amounts | `PLACANJE_RACUNA` M17047 (gen 36919, M1542), FK to `RM_ZAGLAVLJE` M61596 | One amount column per tender. **No instant payment column**; `INSTANT_PLACANJE` exists only in the daily report (M11087, M20001). `RM_PLACANJE_RACUNA` M21552 has gen 0 |
| Fiscal turnover | `PLACANJE_RACUNA.FISKALNO`; `FISKALNO` on item rows, for example `RM_DNEVNIK` M20055 | A change of the item flag sets `ZATVOREN` = 1 and stops the price trigger (M97648, M69177). Not tied to a receipt row |
| Buyer | `POSLOVNI_PARTNER` and `KONTAKT`: `TIP_IDENTIFIKACIJE` (M17442, M14148), `IDENTIFIKACIJA_VRSTA_ID`; catalogue `IDENTIFIKACIJA_VRSTA` M12862 with code and "optional buyer field" flag (gen 30, M873) | No FK to the catalogue |
| Cashier | `KORISNIK.OPERATER_ID_ZA_FISK_UREDJAJ`, `LOZINKA_ZA_FISKALNI_UREDJAJ` M14809–14810 | Comments say that operator 1 and password 1 are used when empty (M215097, M215104) |
| Calculation basis | `OBJEKAT.CENA_BEZ_PDV_JE_OSNOV_ZA_FISK`, `ZA_FISK_PODACI_ZBIRNO_PO_TAR`, `NAZIV_ZA_SUF` M15681–15683 | Comments tie these to the driver and to VAT differences. The effect is in the client |
| Address, PIN or PAC of the processor | No such column found | Probably in client settings or `PARAMETAR` values (H, U-02) |

## What the SUF generator suggests

`GEN_RM_ZAGLAVLJE_VEZA_PU_ID` is 41404 in SUF and 0 in MAIN, for two tables with the same columns.

- Something advanced or set the SUF generator, and nothing advanced the MAIN one. The simplest reading is that the client writes receipt responses to SUF and that the MAIN table is a copy of the structure which this installation does not use. `HYPOTHESIS`
- It does **not** say that 41,404 receipts exist. Rolled-back and deleted rows consume values, rows may be failed attempts, copies, proforma or training receipts, and the value could have been set by hand.
- Do not compare it with MAIN counters as if they covered the same period. If MAIN is replaced each year and SUF is not ([U-07](../../UNKNOWN-DATA.md)), then `ZAGLAVLJE_ID` in SUF can point to different documents in different years. The SUF row has no year or company column to tell them apart, only dates. `HYPOTHESIS`; queries S1 and S5 settle it. This matters for migration.
- `GEN_RM_ZAGLAVLJE_VEZA_PDV_ID` is 0 in SUF too. The tax per rate is then probably only inside the raw response or journal. `HYPOTHESIS`, query S1.
- SUF has no document table and no foreign keys, so it cannot check that a receipt belongs to an existing sale. `VERIFIED`

## SEF

Every table has an ID trigger that uses its generator, except where stated. All generators are 0. None has a unique key besides the PK.

| Object | Purpose | Keys and gaps |
|---|---|---|
| `RM_ZAGLAVLJE_VEZA_SEF` M23269 | Outgoing document and its response. Two sets of fields: an intermediary's (`ELECTRONICID`, `STATUSID`; comments M218873–218906 name "MeR") and SEF's own (`SEF_INVOICEID`, `SEF_SALESINVOICEID`, `SEF_STATUS`, `SEF_CIR*`, `SEF_ZAHTEV_ID`) | FK to `RM_ZAGLAVLJE` M61769. Raw request and response present. Only the current status |
| `RM_ZAGLAVLJE_EFAKTURA` M22287 | Same SEF fields with raw request and `ODGOVOR` | **No FK.** Overlaps the previous table; which one is in use is unknown |
| `RM_ZAGLAVLJE_SEF_ZAHTEV` M22701 | Request ID, success flag, attempt count, year, note | FK M61764. Request ID not unique. **`USPESAN` defaults to 1** |
| `RM_ZAGLAVLJE_SEF_VAT` M22630, `_IST` M22692 | Individual VAT record with raw request and response; version history | History has FK M61763; the main table has no FK to the document |
| `RM_ZAGLAVLJE_SEF_ZBVAT` M22714, `_IST` M22788 | Summary VAT record; version history | Main table has **no ID trigger** and its generator is unused. History has **no PK and no FK** |
| `SEF_DOKUMENT` M24023 | Local copy of incoming (0) and outgoing (1) documents (comment M219311): XML, PDF, totals, status, `OBRADJEN` | No unique key on `SEF_ID`, `SALESINVOICEID` or `PURCHASEINVOICEID`: the same document can be loaded twice. **No link to an ACIS document.** Amounts are `DOUBLE PRECISION` |
| `SEF_DOKUMENT_ISTORIJA` M24122, `SEF_DOKUMENT_AKCIJA` M24072 | Request, response, status and time per call; user action: `AKCIJA` is free text without a comment (M24076), so its values are unknown | FK with **cascade delete** M61776, M61773: deleting the document deletes its evidence |
| `SEF_DOKUMENT_DETALJI` M24085, `_POREZ` M24132, `_DODATAK` M24115, `_VEZANI_DOK` M24143 | Lines with tax category and exemption reason, taxes, attachments, linked advance documents | Cascade delete M61774–61778 |
| `SEF_POJEDIN_EVIDENCIJA` M24226, `SEF_ZBIRNA_EVID` M24317, `SEF_POJED_EVID_REF_DOK` M24219, `_IST` M24296, M24446 | Individual and summary VAT records downloaded or prepared (H) | No FK between main and history tables. `GEN_SEF_ZBIRNA_EVIDENCIJA_ID` unused |
| `SEF_OBAVESTENJE_OPP` M24173, `_IST` M24207 | Notices about VAT amounts, sender, recipient, related invoice (H) | No FK to history or document |
| `SEF_PP` M24306 | SEF partners: PIB, `JBKJS`, name, address | PIB not unique. **No link to `POSLOVNI_PARTNER`** |
| `SEF_KORISNIK` M24160 | Local users with rights to confirm, cancel and storno (`POTVRDITI`, `OTKAZATI`, `STORNIRATI`), **all three default to 1** (M24164–24166). There is no separate right to reject | See credentials |

### Fields elsewhere

| Need | Where | Gap |
|---|---|---|
| Company settings | `OSNOVNI_PODACI` M16840–16848, same in SUF S294–302: `E_RACUN_*` (user, password, software ID), `E_FAKTURA_APIKLJUC`, `E_FAKTURA_URL`, `E_FAKTURA_CIRILICA`, `ACISSEF_ADRESA`, `ACISSEF_PORT` | The URL **defaults to the demo system**. The address and port suggest a separate AcisSEF service (H, U-05) |
| Whether to send | `RM_ZAGLAVLJE.NE_TREBA_POSLATI_U_SEF`, `TREBA_POJEDINACNA_EVIDENCIJA`, `TREBA_ZBIRNA_EVIDENCIJA` M22228–22230; VAT record flags per document type in `VRSTA_DOKUMENTA` M26239–26240 and per type and location in `VRSTA_DOKUMENTA_OBJEKAT` M26337–26338; cost documents M23085 | Default 0 means that an unmarked document is not excluded. No routine reads the header flags |
| Creating a document from SEF | `KORISTI_SE_KREIRANJE_IZ_SEFA` in `VRSTA_DOKUMENTA` M26238 and `VRSTA_DOKUMENTA_OBJEKAT` M26336 | The name suggests incoming use, not sending (H). No comment, no routine reads it |
| References | `RM_ZAGLAVLJE.EFAKTURE_*` M22221–22226: contract, order, framework agreement, object code, routing, delivery location | Text |
| Document type and unit codes | `VRSTA_DOKUMENTA.MEDJUNARODNA_OZNAKA_DOKUMENTA` M26236, `JEDINICA_MERE.MEDJUNARODNA_OZN_JEDINICE_MERE` M13384, `DRZAVA.SIFRA_DRZAVE` M12089 | Free text, content unknown |
| VAT category and exemption | `TARIFA.SIFRA_KATEGORIJE_PDVA` M25372; `NAPOMENE_PDV.EFKATURE_RAZLOG_ID` M15375 (gen 132, M1311); same column in `ZAKONI_PDV` M27314 (gen 0); reason ID on header M22218 and lines M20134; `RM_ZAGLAVLJE_PDV_OSLOB` M22509 allows several VAT notes per document (`ZAGLAVLJE_ID`, `NAPOMENA_PDV_ID`; gen 0, M2148; ID trigger M125274) | No FK; `RM_ZAGLAVLJE_PDV_OSLOB` has a PK only. Two catalogues for the same reason codes |
| Buyer | `POSLOVNI_PARTNER`: `PIB` (unique, M60358), `MATICNI_BROJ`, `GLN_OSNOVNI`, `LOKALNI_KOD`; `PP_OBJEKAT.GLN` M17608; `KONTAKT.GLN_OSNOVNI` M14154 | **No JBKJS and no "is a SEF user" flag.** Two partners cannot carry the same PIB, which matters if public bodies share one (H) |
| Own GLN | `OSNOVNI_PODACI.GLN_OSNOVNI` M16849 (also SUF S303) for the company, `OBJEKAT.GLN_OSNOVNI` M15688 for a location | Text, default empty. No routine reads them |
| Central invoice register | `RM_ZAGLAVLJE.NE_TREBA_U_CRF` M22219 | No routine reads it |

## eOtpremnica

| Object | Purpose | Gen | Gaps |
|---|---|---:|---|
| `RM_ZAGLAVLJE_OTPREMNICA` M22457 | Shipment weight, volume, packages; start and end; dispatch and delivery address, GLN, courier; dangerous and excise goods flags; third-party goods | 0 (M2145) | PK only, no FK. **No external ID, status, request or response** |
| `RM_ZAGLAVLJE_POSILJKA` M22518 | Transport leg (`FAZA_BROJ`): carrier, vehicle plate, loading and unloading place, driver with contact and ID document | 0 (M2151) | PK only, no FK |
| `RM_ZAGLAVLJE_POSILJKA_IZMENA` M22538 | Change to a shipment: `SEO_DOKUMENT_ID`, `RM_ZAGLAVLJE_SEO_ZAHTEV`, `DOCUMENTID`, receipt note flag, `OBRADJEN` | 0 (M2154) | No FK. **No table with SEO in its name exists in either export.** The dispatch register is probably in another database or a newer version (H) |
| `NACIN_ISPORUKE` M15334 | `EOTPREMNICE_OZNAKA`, `EOTPREMNICE_NAZIV`, both default to the text 0 | 7 (M1302) | No routine reads the two columns |
| `VOZAC` M26068 | Driver with contact and ID document | 10 (M2661) | PK only |
| `RM_ZAGLAVLJE.VOZAC_ID`, `VOZIO_ID` M22186–22187 | Driver on the document header itself | — | No FK on the header. A second place for the driver besides `RM_ZAGLAVLJE_POSILJKA.VOZAC_ID` |
| `ARTIKAL_OPASNA_MATERIJA` M9828, `OPASNA_MATERIJA*` M16644–16688 | Dangerous goods catalogue | 0 | Not relevant for furniture unless coatings are shipped (H) |

Dispatch and delivery GLN are text on `RM_ZAGLAVLJE_OTPREMNICA` (M22503, M22505). The master values are in `OBJEKAT`, `OSNOVNI_PODACI`, `POSLOVNI_PARTNER`, `PP_OBJEKAT` and `KONTAKT` (see SEF, fields elsewhere).

This extends `REGULATORY-BASELINE.md`, which names only the first and the fourth object. The first three are written only by the client; their triggers only assign the ID (M125264, M125284, M125294).

## Credentials in ordinary text columns

| Column | Note |
|---|---|
| `OSNOVNI_PODACI.E_RACUN_PASWORD`, `E_FAKTURA_APIKLJUC` | In MAIN (M16841, M16843) **and** SUF (S295, S297) |
| `RM_ZAGLAVLJE_VEZA_SEF.USERNAME`, `PASSWORD` M23293–23294 | **Per document**, so old values can remain after a change |
| `RM_ZAGLAVLJE_SEF_VAT` M22654–22655, `RM_ZAGLAVLJE_SEF_ZBVAT` M22738–22739: `USERNAME`, `LOZINKA` | Per record |
| `SEF_DOKUMENT.APIKEY` M24052, `SEF_POJEDIN_EVIDENCIJA.APIKEY` M24258, `SEF_ZBIRNA_EVID.APIKEY` M24362 | Per record |
| `SEF_KORISNIK.LOZINKA` M24163 | Default 0000 |
| `KORISNIK.LOZINKA_ZA_FISKALNI_UREDJAJ` M14810, `OBJEKAT.ACIS_API_LOZINKA` M15702 | |

The columns are plain `VARCHAR`; whether the client encrypts the values cannot be seen. Treat every copy of either database as containing live SEF access. Do not migrate these columns; replace the key at cutover.

## Which steps the schema can represent

### Fiscal receipt

| Step | Possible? | Evidence and limit |
|---|---|---|
| Request stored before sending | Partly | A row with the raw request and `FISKALIZOVANO` = 0 can exist first. No field separates "not sent" from "sent" |
| Raw response archived | Yes | `ODGOVOR_SUF`, `LPFR_JOURNAL`, signature. Rows can be changed or deleted; no trigger protects them |
| Idempotency key | No | No request ID column |
| Unknown outcome | No | Only two flags. `DATUM_CITANJA_ODZIVA` and `VREME_CITANJA_ODZIVA` default to now (M23222–23223), so a filled value does not prove that a response was read |
| One receipt per sale | Not enforced | No unique key. Several rows per document may be legitimate (copy, refund), but the type is not a column |
| Refund to original | Partly | `RM_ZAGLAVLJE_REF_DOK` can hold number and date as text; header `ZAGLAVLJE_ID` and `RM_ZAGLAVLJE_VEZA` (FK, gen 1) link documents, not receipts |
| Advance to final | Partly | `PLACANJE_RACUNA.ZAGLAVLJE_ID_UPLACENI_AVANS` M17071 (no FK) and `RM_ZAGL_VEZA_KON_AVANS` M22086 (FK, gen 0) link documents, not receipt numbers |
| Copy, proforma, training | Catalogue only | `EFISK_VRSTA_RACUNA` is not connected to receipts |
| Register that issued it | Not on the receipt | No `KASA_ID` on the receipt, tender or header; print queue, daily report and shift log have one, without a link to the receipt row. On the receipt only `LPFR_REQUESTEDBY` and `LPFR_SIGNEDBY` text, which may match `KASA.UID_BEZBEDNOSNOG_ELEMENTA` (H) |
| Document unchanged after the receipt | Not enforced | No trigger reads the receipt table. Deleting a header (M124955) does not check or remove its receipt row |

### SEF invoice

| Step | Possible? | Evidence and limit |
|---|---|---|
| Request stored before sending | Yes, order unknown | `RM_ZAGLAVLJE_SEF_ZAHTEV`, raw request columns |
| Raw response archived | Yes | Two overlapping tables, plus `SEF_DOKUMENT.ARHIVA_XML` |
| Idempotency key | Yes, not protected | `SEF_ZAHTEV_ID` is not unique. It is text in three tables. In `RM_ZAGLAVLJE_SEF_VAT` and `RM_ZAGLAVLJE_SEF_ZBVAT` it is an integer (M22689, M22785), perhaps the row ID in `RM_ZAGLAVLJE_SEF_ZAHTEV` (H); no FK shows it |
| Unknown outcome | No | Success flag only, with default 1 |
| Status history | For `SEF_DOKUMENT` and VAT records, not for the outgoing response | `SEF_DOKUMENT_ISTORIJA`; status with change date in `RM_ZAGLAVLJE_SEF_VAT_IST` M22697, `SEF_OBAVESTENJE_OPP_IST` M24212 and `SEF_POJEDIN_EVIDENCIJA_IST` M24301. The summary record histories (M22788, M24446) hold version and change date but no status. `RM_ZAGLAVLJE_VEZA_SEF` and `RM_ZAGLAVLJE_EFAKTURA` keep the last status |
| Credit note, cancellation | Partly | Comments for cancel and storno; linked documents through `SEF_DOKUMENT_VEZANI_DOK` by text ID |
| Advance to final | Yes | `SEF_DOKUMENT_VEZANI_DOK`, `RM_ZAGL_VEZA_KON_AVANS`; see the defect below |
| Fiscal receipt to e-invoice | **Indirect only** | Both tables carry `ZAGLAVLJE_ID`. With receipts in SUF, the join crosses databases. No column stores the receipt number on the invoice |

**Suspected defect: gross advances without decimals.** In `RM_ZAGL_VEZA_KON_AVANS` and its final twin `ZAGL_VEZA_KON_AVANS`, the gross amount `IZNOS_VEZANOG_DOK_SA_PDV_OM` has the integer ID domain (M22091, M26517, domain M39), while net and VAT have four decimals (domain M49). Both triggers (M126021, M129097) have the same body, are active and are not commented out. `VERIFIED` from the text:

- **Net changed:** gross = net + VAT is assigned to the integer column, then VAT = gross − net is taken from that column (M126114–126116). The rounding difference therefore moves into the VAT.
- **Split:** the same step puts all net and all VAT into the higher rate (M126117–126118). The lower rate is filled only by a later change of the higher-rate base.
- **Gross changed:** the value is already an integer when net and VAT are derived from it.
- **When it runs:** only on an update that changes a compared amount, and only if `ZAGLAVLJE_ID` > 0. On insert every comparison is with a NULL old value, so nothing is calculated; the gross is still stored as an integer.

Calculated example, higher rate 20%: a change of net to 100.50 should give gross 120.60 and VAT 20.10. The trigger would store gross 121 and VAT 20.50, which is 0.40 too much. `HYPOTHESIS`: this was calculated, not executed, and both generators are 0 (M2220, M2775), so the tables may be unused. A run on a disposable Firebird and query M4 settle it.

## Serbian and Montenegrin fields

| Group | Fields | Basis |
|---|---|---|
| Serbian | `LPFR_*`, `*_SUF`, `PORESKA_STOPA*` with SUF IDs, `EFISK_*`, `OZNAKA_ZA_POSREDNICKI_ESIR`, `NAZIV_ZA_SUF` | Names; the match with the official protocol belongs to the fiscalization specification `HYPOTHESIS` |
| Montenegrin | `OZNAKA_ZA_NEPLACANJE_PDVA` in `PLACANJE_RACUNA`, `RM_PLACANJE_RACUNA` | The comment names Montenegro (M215847, M217875) `VERIFIED` |
| Montenegrin | `OUT_IKOF`, `OUT_JIKR` | Task statement `REPORTED`; the column comments (M218860, M218863) only expand the abbreviations |
| Probably Montenegrin | `OPERATER_ID_DODELJEN_OD_PU`, `KORISNIK.ID_DODELJEN_OD_STRANE_PU`; ID types TIN, ID, PASS, VAT, TAX, SOC (comment M216016); tenders `KARTICA_BIZNIS`, `VAUCER_JEDNOKRATNI`, `NARUCENO`, `FAKTORING` | `HYPOTHESIS`; settled by the data and by Art Computer |
| Unclear | `OUT_IBR`, `OUT_IDT`, `OUT_SENDDATETIME`, `OUT_INVNUM` | Another driver's output file; the ACIS author also notes uncertainty (M218852, M218856) |

Do not map the Montenegrin group into the Serbian adapter. If those columns are filled in SUF, ask why before migration (U-22).

## Gaps against a safe integration

The need column follows ADR-0009 (`Proposed`). The last column is `PROPOSED`.

| Need | Fiscal | SEF | Dispatch | New system |
|---|---|---|---|---|
| Stable request ID, stored first | Missing | Present, not unique | Reference to a missing table | Unique ID, saved in the same transaction as the document |
| Raw request and response | Present, changeable | Present, changeable, cascade delete | Missing | Append-only archive |
| Status history with "unknown" | Missing | `SEF_DOKUMENT`, individual VAT records and VAT notices; not the outgoing response; no "unknown" state | Missing | Explicit states and one row per transition |
| One receipt per sale | Missing | Same for the invoice | Missing | Unique on sale, receipt type and transaction type; copies and refunds as separate rows |
| Receipt to original, advance, invoice | By document, not by number | By document or text ID | — | Foreign key to the earlier receipt, plus its official number |
| Register and location | Missing on the receipt; register only in the print queue, daily report and shift log | — | — | Mandatory foreign key |
| Credentials | Text | Text, copied per record | Unknown | Protected store outside the business tables |
| Partner data | ID type without FK | No JBKJS or SEF flag | GLN present | Partner fields with date checked |

## Questions that need data or the client

| # | Question | Who | Settled by |
|---|---|---|---|
| Q1 | Are receipts written only to SUF, and does SUF cover more than one year? | Administrator | S1, S2 |
| Q2 | Are there documents with several rows, and are they retries, copies or duplicates? | Accountant | S3, S4 |
| Q3 | Does a row exist before the response arrives, and what remains after a timeout? | Art Computer | S2, then an observed test in the official sandbox |
| Q4 | Which column holds the full request, and are type, payment, buyer and reference receipt in it? | Art Computer | S2, then two redacted samples |
| Q5 | Does `ZAGLAVLJE_ID` in SUF refer to `RM_ZAGLAVLJE` or `ZAGLAVLJE`, and are IDs reused after a year change? | Administrator, Art Computer | S5, M6 |
| Q6 | Where are the SEF and SEO databases, and which program sends? ([U-05, U-06](../../UNKNOWN-DATA.md)) | Administrator | File list; M1 |
| Q7 | Which of the two SEF response tables is used, and is an intermediary still used? | Art Computer | M1 on the SEF copy |
| Q8 | Is a new row or the old `SEF_ZAHTEV_ID` used on retry? | Art Computer | Rows with more than one attempt |
| Q9 | How are advances closed: by payment link, by `RM_ZAGL_VEZA_KON_AVANS`, or by hand? | Accountant | M4 |
| Q10 | How is an instant payment recorded on a sale? | Accountant, shop | M2, M4 |
| Q11 | How does a corporate purchase in a shop connect the receipt to the e-invoice? | Accountant | Client observation |
| Q12 | Are credentials encrypted, and are they repeated per record? | Administrator | M5; the values must never be exported |
| Q13 | Are any Montenegrin columns filled? | Owner | S2 |

## Read-only queries

**Only for the isolated copy ([U-01](../../UNKNOWN-DATA.md)), never production.** They return counts, IDs, dates and catalogue text, not names, tax numbers or keys. **Two return business data per document:** S4 lists receipt numbers and S5 lists receipt amounts with dates. Keep those two results on the isolated machine and never put them in this public repository; only the counts and the outcome of the comparison may leave it. Start each session with `SET TRANSACTION READ ONLY;`. Names were checked against the DDL; the queries were not run because no Firebird was available.

SUF database:

```sql
-- S1: real rows, period, tax breakdown
SELECT COUNT(*), MIN(ID), MAX(ID), MIN(DATUM_RADA), MAX(DATUM_RADA), COUNT(DISTINCT ZAGLAVLJE_ID)
FROM RM_ZAGLAVLJE_VEZA_PU;
SELECT COUNT(*) FROM RM_ZAGLAVLJE_VEZA_PDV;

-- S2: outcome by year and driver, with filled columns
SELECT EXTRACT(YEAR FROM DATUM_RADA) AS GODINA, KOMUNIKACIONI_PROGRAM, FISKALIZOVANO, POSLATI_PODACI_IMAJU_GRESKU,
       COUNT(*) AS REDOVA,
       SUM(CASE WHEN LPFR_INVOICENUMBER <> '' THEN 1 ELSE 0 END) AS IMA_BROJ,
       SUM(CASE WHEN OCTET_LENGTH(SADRZAJ_POSLATIH_PODATAKA) > 0 THEN 1 ELSE 0 END) AS IMA_ZAHTEV,
       SUM(CASE WHEN OCTET_LENGTH(ODGOVOR_SUF) > 0 THEN 1 ELSE 0 END) AS IMA_ODGOVOR,
       SUM(CASE WHEN OUT_IKOF <> '' OR OUT_JIKR <> '' THEN 1 ELSE 0 END) AS IMA_IKOF_JIKR
FROM RM_ZAGLAVLJE_VEZA_PU
GROUP BY 1, 2, 3, 4 ORDER BY 1, 2;

-- S3: several rows for one document
SELECT ZAGLAVLJE_ID, COUNT(*) AS REDOVA, SUM(FISKALIZOVANO) AS FISKALIZOVANIH,
       COUNT(DISTINCT LPFR_INVOICENUMBER) AS RAZLICITIH_BROJEVA, MIN(DATUM_RADA), MAX(DATUM_RADA)
FROM RM_ZAGLAVLJE_VEZA_PU GROUP BY ZAGLAVLJE_ID HAVING COUNT(*) > 1;

-- S4: the same receipt number stored twice (returns receipt numbers)
SELECT LPFR_INVOICENUMBER, COUNT(*) FROM RM_ZAGLAVLJE_VEZA_PU
WHERE LPFR_INVOICENUMBER <> '' GROUP BY LPFR_INVOICENUMBER HAVING COUNT(*) > 1;

-- S5: compare with M6 outside the databases (returns receipt amounts)
SELECT ZAGLAVLJE_ID, DATUM_RADA, LPFR_TOTALAMOUNT FROM RM_ZAGLAVLJE_VEZA_PU ORDER BY ZAGLAVLJE_ID;
```

MAIN database (M1 also in the SEF database when found):

```sql
-- M1: which tables are used at all
SELECT 'VEZA_PU' AS T, COUNT(*) AS N FROM RM_ZAGLAVLJE_VEZA_PU
UNION ALL SELECT 'REF_DOK', COUNT(*) FROM RM_ZAGLAVLJE_REF_DOK
UNION ALL SELECT 'VEZA_SEF', COUNT(*) FROM RM_ZAGLAVLJE_VEZA_SEF
UNION ALL SELECT 'EFAKTURA', COUNT(*) FROM RM_ZAGLAVLJE_EFAKTURA
UNION ALL SELECT 'SEF_ZAHTEV', COUNT(*) FROM RM_ZAGLAVLJE_SEF_ZAHTEV
UNION ALL SELECT 'SEF_DOKUMENT', COUNT(*) FROM SEF_DOKUMENT
UNION ALL SELECT 'OTPREMNICA', COUNT(*) FROM RM_ZAGLAVLJE_OTPREMNICA
UNION ALL SELECT 'POSILJKA', COUNT(*) FROM RM_ZAGLAVLJE_POSILJKA
UNION ALL SELECT 'POSILJKA_IZMENA', COUNT(*) FROM RM_ZAGLAVLJE_POSILJKA_IZMENA
UNION ALL SELECT 'WEB_STAMPA', COUNT(*) FROM WEB_STAMPA_FISKALNO
UNION ALL SELECT 'PDV_OSLOB', COUNT(*) FROM RM_ZAGLAVLJE_PDV_OSLOB
UNION ALL SELECT 'SEF_VAT', COUNT(*) FROM RM_ZAGLAVLJE_SEF_VAT
UNION ALL SELECT 'SEF_VAT_IST', COUNT(*) FROM RM_ZAGLAVLJE_SEF_VAT_IST
UNION ALL SELECT 'SEF_ZBVAT', COUNT(*) FROM RM_ZAGLAVLJE_SEF_ZBVAT
UNION ALL SELECT 'SEF_ZBVAT_IST', COUNT(*) FROM RM_ZAGLAVLJE_SEF_ZBVAT_IST
UNION ALL SELECT 'SEF_POJEDINACNA', COUNT(*) FROM SEF_POJEDIN_EVIDENCIJA
UNION ALL SELECT 'SEF_ZBIRNA', COUNT(*) FROM SEF_ZBIRNA_EVID
UNION ALL SELECT 'SEF_OBAVESTENJE', COUNT(*) FROM SEF_OBAVESTENJE_OPP;

-- M2: catalogues and mappings
SELECT ID, NAZIV_PO_PROTOKOLU, OZNAKA_VRSTE_RACUNA, RACUN_JE_FISKALNI FROM EFISK_VRSTA_RACUNA;
SELECT ID, NAZIV_PO_PROTOKOLU, OZNAKA_TIPA_TRANSAKCIJE FROM EFISK_TIP_TRANSAKCIJE;
SELECT ID, NAZIV, OZNAKA_U_POS_U, OPIS_U_PORESKOJ_UPRAVI, GOTOVINA, NEGOTOVINA,
       MEDJUNAROD_OZN_NACINA_PLACANJA FROM NACIN_PLACANJA;
SELECT ID, NAZIV, EOTPREMNICE_OZNAKA, EOTPREMNICE_NAZIV FROM NACIN_ISPORUKE;

-- M3: tariff without a valid fiscal label
SELECT T.ID, T.SLOVO, T.STOPA1, T.OD_DATUMA, T.DO_DATUMA, T.SIFRA_KATEGORIJE_PDVA, P.OZNAKA, P.STOPA
FROM TARIFA T LEFT JOIN PORESKA_STOPA P ON P.ID = T.PORESKA_STOPA_ID;

-- M4: tenders and advance links in use
SELECT SUM(CASE WHEN GOTOVINA <> 0 THEN 1 ELSE 0 END) AS GOTOVINA,
       SUM(CASE WHEN KARTICA <> 0 THEN 1 ELSE 0 END) AS KARTICA,
       SUM(CASE WHEN VIRMAN <> 0 THEN 1 ELSE 0 END) AS VIRMAN,
       SUM(CASE WHEN UPLACENI_AVANS <> 0 THEN 1 ELSE 0 END) AS AVANS,
       SUM(CASE WHEN ZAGLAVLJE_ID_UPLACENI_AVANS > 0 THEN 1 ELSE 0 END) AS VEZA_AVANSA,
       SUM(CASE WHEN OSTALO_NEGOTOVINA <> 0 THEN 1 ELSE 0 END) AS OSTALO_NEGOTOVINA
FROM PLACANJE_RACUNA;
SELECT COUNT(*) FROM RM_ZAGL_VEZA_KON_AVANS;
SELECT COUNT(*) FROM ZAGL_VEZA_KON_AVANS;

-- M5: are credentials present (never select the values); is a demo address set
SELECT ID, CASE WHEN E_FAKTURA_APIKLJUC <> '' THEN 1 ELSE 0 END AS IMA_KLJUC,
       CASE WHEN E_RACUN_PASWORD <> '' THEN 1 ELSE 0 END AS IMA_LOZINKU,
       CASE WHEN E_FAKTURA_URL CONTAINING 'demo' THEN 1 ELSE 0 END AS DEMO_ADRESA
FROM OSNOVNI_PODACI;

-- M6: counterpart of S5; repeat with ZAGLAVLJE
SELECT ID, VRSTA_DOKUMENTA_ID, DATUM_DOKUMENTA, STORNO FROM RM_ZAGLAVLJE ORDER BY ID;
```

## Not checked

- Table contents, client programs, the SEF and SEO databases, and the real state of the unused-looking tables.
- Conformance of the `LPFR_*` and `SEF_*` names with the official specifications; that belongs to the other BATCH-0005 documents.
- Whether the PDV 2027 changes need new columns; see `docs/compliance/VAT-2027.md` on its branch.

## Sources

1. MAIN DDL export, UTF-8 copy, 221,560 lines, outside Git.
2. SUF DDL export, UTF-8 copy, outside Git. Its connection header was not printed or copied.
3. `data/catalog/tables.csv` and `routines.csv` in this repository.
4. [ADR-0009](../adr/0009-isolated-regulatory-adapters.md) and [REGULATORY-BASELINE.md](../compliance/REGULATORY-BASELINE.md).
