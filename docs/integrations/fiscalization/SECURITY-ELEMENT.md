# Security element: card, certificate, PIN and readout

**TASK-0005-003. Status: draft, for review.** Read 2026-12-23. Technical reading, not legal advice.

What a developer must not get wrong:

1. The ERP never talks to the card. The approved L-PFR does. The ERP shows the state that the L-PFR or ESIR reports.
2. Never retry a PIN automatically. Five wrong entries lock the card for good (vendor sources), and only a new card from the Tax Administration helps.
3. The card locks itself when its limit is reached without a confirmed readout. Only a message from the Tax Administration's system (SUF) unlocks it, not a restart, a PIN or an administrator.
4. A valid card is bound to one taxpayer **and one business premises**, and it expires. A card from another shop is not a spare.
5. No PIN, PAC, PFX password or PFX file in the database, configuration, logs, screenshots or this repository.

## How far to trust this document

- Marks: **Z** official, **T** publisher's text, **S** secondary (vendor, press, TaxCore manual for another country). `[n]` is the source list.
- Everything was read through WebFetch, which answers through a small model. `VERIFIED` means that the tool reported it from an official or publisher's text; compare with the original before coding. Facts with only an S source are `REPORTED`.
- **The official help articles [1] did not load.** Only titles and one-line descriptions came through, on production and sandbox. The PIN, PAC, APDU, readout and reader articles are therefore unread, and those subjects rest on other sources.

Related: [RULES.md](RULES.md), [PFR-PROTOCOL.md](PFR-PROTOCOL.md) (requests, status fields, retries), [ADR-0009](../../adr/0009-isolated-regulatory-adapters.md), [SECURITY.md](../../../SECURITY.md).

## 1. Terms

| Term | Meaning |
|---|---|
| Security element (BE) | Hardware or software issued by the Tax Administration. It identifies the taxpayer and signs receipts, and it holds counters. [2] Art. 2, 3 |
| Card / PIN | Smart card form of the BE, opened with a 4-digit PIN. [5] |
| PFX / password / PAC (PAK) | File form of the BE. The password installs it; the PAC is a separate code for signing through the V-PFR. [7] |
| JID (UID) | Unique identifier of one BE |
| SUF | The Tax Administration's fiscalization system |
| ESF | Its web service for taxpayers, inside ePorezi |
| Readout (iščitavanje) | Transfer of receipts from the L-PFR to SUF, over the internet or on a USB stick or memory card |

## 2. Card or file

| | Smart card | Certificate file (PFX) |
|---|---|---|
| Processor | L-PFR | V-PFR |
| Internet | Not needed to sign | Needed for every receipt |
| Secret | PIN, 4 digits [5] | Password, then PAC, in that order [7] |
| Amount limit and lock | Yes: the limit exists **only** on the card form [1] | No |
| Copying | The key is meant to stay in the card (HYPOTHESIS) | The file can be copied, so theft may go unnoticed |
| Use here (PROPOSED) | Every shop till | Web shop; fallback for a shop |

The processor pairing is VERIFIED for the PIN and PAC [7] and REPORTED for the form [13]. The rulebook also allows smart SD cards and USB tokens, but only cards and PFX files are issued now ([4], January 2025, VERIFIED).

## 3. How many

| Rule | Source | Label |
|---|---|---|
| A BE is issued for one taxpayer and one premises, and must not be used by others, in other premises or in an unsuitable device | [2] Art. 2, [4], [6] | VERIFIED |
| At least one device with its own (local) processor per premises, except for sellers trading only online | [6]; Act Art. 6, see RULES.md FR-07 | VERIFIED |
| Several elements, cards and files, can be ordered for one premises in one request | [5] | VERIFIED |
| No official maximum or number per till was found | [4], [6] | UNKNOWN |
| One element per device; a second device needs its own | [14] S | REPORTED |

**Planning number (PROPOSED):** one card per L-PFR, plus one spare card per shop, plus one PFX per shop if the chosen ESIR can switch to the V-PFR. Whether several tills may share one L-PFR and its card depends on the approved product (vendor). The current number of tills and cards is unknown (U-18).

## 4. Life cycle

| Step | Rule | Source |
|---|---|---|
| Before ordering | The premises must be registered (PGJO), otherwise ESF is not available for it | [5] Z |
| Order | In ePorezi/ESF: "Zahtev za izdavanje bezbednosnog elementa". Choose the premises, card and/or file, number, card size (bank card or SIM) and the person who will collect | [5] Z |
| Production | Within 7 days | [3] Art. 6 T, [4] Z |
| Delivery | Card: collected at a Tax Administration branch. File: electronic download | [5] Z |
| PFX download | One-time link, active for 7 days | [7] copy of the Tax Administration app manual, 2022 |
| Start | Register the card on the L-PFR, which must first download its initialization commands | [15] S |
| Validity | The certificate lasts 1 to 4 years; elements are issued for **3 years**. After expiry the BE cannot be used | [3] Art. 7 T; 3 years: [8] T |
| Renewal | Notice in the ePorezi tax mailbox 90 days before expiry. "Obnovi" or "Obnovi sve" in ESF; no new request | [8] T |
| New request | For an additional device, a new premises or a faulty element. The rulebook gives the period "30 days before expiry" for a new request | [8] T, [3] Art. 7 T |
| Revocation | Requested in ESF: PIN or PAC forgotten, card blocked, lost or stolen, PFX exposed, misuse by an employee, premises closed | [6] T, [9] T |
| Theft, damage, destruction | Tell the Tax Administration electronically **within 3 days** so that it can deactivate the BE | [3] Art. 8 T, [4] Z |
| Return | Damaged, blocked, expired, forgotten PIN, wrong card size or closed premises: request deactivation in ESF, wait for confirmation in the tax mailbox, then return the card at any branch | [4] Z |
| Unsent receipts on return | The counter may read out the data that has not reached SUF | [4] Z |

All VERIFIED except the start step (REPORTED). Three points to handle with care:

- **Loss.** Art. 8 as read names theft, damage and destruction. Treat plain loss the same way: report at once (PROPOSED).
- **Timing.** The 90-day notice and the 30-day period belong to two routes, renewal and new request. Use renewal. If it is missed, 7 days of production plus collection leave little of the 30 days.
- **Unannounced revocation.** In February 2023 a business association reported elements revoked without the owner's knowledge [9]. The cause was not established. The ERP must therefore treat "revoked" as a state that can appear at any time.

A receipt issued without a BE is not a fiscal receipt [4]. Not using the proper BE, or sending data late, carries a fine of 300,000 RSD for the company and 50,000 RSD for the responsible person (Act Art. 16, [10] S text; the lawyer confirms it against the current Act).

## 5. PIN and PAC

| Rule | Source | Label |
|---|---|---|
| Card PIN is four digits | [5] | VERIFIED |
| Too many wrong entries block the card; it must then be returned and replaced | [4], [6] | VERIFIED |
| The number is **5** | Four vendor manuals agree: [11] [12] [15] [16] S. The official pages read say only "too many" | REPORTED |
| No PUK or unblocking route was found. The description of one official help article mentions a PUK, but its body did not load | [1] | UNKNOWN |
| The Tax Administration's own ESIR app asks again for the PIN or PAC after 15 minutes | [7] | VERIFIED for that app only |
| Whether the PIN can be changed, and whether a correct PIN resets the count | | UNKNOWN |
| Attempts allowed for the PAC or PFX password | | UNKNOWN |

The ordering guide [5] says "the chosen PIN code is a four-digit number", so whoever fills in the request may choose and know it. One vendor says that the PIN comes in a sealed envelope [12]. The administrator should check which applies. The same guide gives the certificate an eight-character code; whether that is the password or the PAC is not clear.

Rules for our software (PROPOSED):

- The PIN goes into the window of the L-PFR or ESIR. The ERP has no PIN field.
- If a chosen ESIR interface forces the ERP to pass a PIN: masked field, four digits checked before sending, one send per key press, cleared from memory straight after, never in logs, crash dumps or an outbox. This exception needs the security validator's approval.
- After the **second** wrong entry, stop and call the shop manager. Our count is only a lower bound, because entries made in other programs, such as the ESF login or the reader tool, probably count as well.
- Never test a PIN "to see if it works".

## 6. Limit and readout

The limit is the largest total amount that a card may sign without readout [1]. When it is exceeded without confirmation from SUF, the card locks by itself, independently of other components, and only a message from SUF unlocks it ([17], June 2021, VERIFIED).

| Item | Value | Label |
|---|---|---|
| Limit amount | Set by the Tax Administration. Not published in the pages read | UNKNOWN |
| What counts | Sales **plus** refunds, so refunds do not lower it ([16], [18] S) | REPORTED |
| Warning 1400 | At 75% of the limit ([16], [18] S) | REPORTED |
| Deadline without internet | Send as soon as the connection returns, at latest **5 days after each receipt was issued** (Act Art. 8 [10]; [4]) | VERIFIED |
| Until sent | Data stays in the device's internal memory [4], [10] | VERIFIED |

Advances and their closing receipts for furniture are large amounts, and both sides count. The limit may therefore be reached sooner than the net turnover suggests (HYPOTHESIS; check it against the card's status in one shop).

**Over the internet** the L-PFR reads out by itself. The user does nothing; the ERP only watches the time of the last success.

**Local readout** is started by the taxpayer or an inspector [17]. The file and folder details come from vendor manuals [12] [16] [19]:

1. Insert a USB stick or memory card into the L-PFR computer. Some products start at once, others need a button.
2. The L-PFR writes encrypted packages into a folder named after the JID, plus a `{JID}.arp` file.
3. Upload the packages to the Tax Administration's portal from a computer with internet.
4. Take the response (proof of readout) back to the **same** L-PFR on the stick. Without this step the receipts are uploaded but the card is not released.

Nobody edits, renames or deletes the files. Keep the L-PFR's data until the proof has been processed. Use a labelled stick that serves only this purpose. The exact portal steps are unread; the vendor and the administrator must write the shop instruction and rehearse it.

## 7. Who does what

| Work | Owner |
|---|---|
| APDU commands, reader (PC/SC), PIN check, signing, counters, limit, readout packages, proof | **L-PFR vendor** |
| Sending the receipt request, showing the L-PFR state, PIN window | **ESIR vendor** (or our ESIR, if the owner ever decides to have one approved) |
| Element register, expiry and limit warnings, tasks, audit log, blocking a sale without a receipt | **ERP** |
| Ordering, renewal, revocation, collection | Authorised person in ePorezi |

APDU is the low-level command language of smart cards. We do not implement it, and no ERP component may open the reader (PROPOSED): two programs on one card can disturb signing. The Tax Administration's help also points to a card reader tool on GitHub [20]. Its page could not be opened, so its functions are unconfirmed. Until checked, use it only by an administrator, outside opening hours and with the L-PFR stopped.

**Reader compatibility:** no official list was found. One vendor asks for a PC/SC USB reader [12]; another advises a direct USB port instead of a hub or extension cable [11]. The list follows from the chosen L-PFR.

## 8. States

Codes 1xxx and 2xxx come from the TaxCore developer manual v2.6 [18] and a Serbian L-PFR manual [16]; the binding list is in PFR-PROTOCOL.md. "Block" means that no sale can be completed on that till. All reactions and messages are PROPOSED.

Rules for all states: keep the cart; never store a sale as completed without a receipt; **after an unclear result, ask the L-PFR about the last receipt before issuing again**. "Other till" means a working till in the same premises.

| ID | State (code) | Operator message | Automatic reaction | Recovery | Who |
|---|---|---|---|---|---|
| C-01 | Ready (0100) | Kartica je spremna. | None | None | |
| C-02 | Reader missing or not responding (2220) | Čitač kartice ne radi. Proverite USB kabl. | Block; check state again, without PIN | Plug in directly, replace the reader | Cashier, administrator |
| C-03 | No card (1300) | Kartica nije u čitaču. Ubacite karticu ove prodavnice. | Block | Insert the card, enter the PIN | Cashier |
| C-04 | Card removed during signing | Kartica je izvađena. Ne izdajte račun ponovo dok se ne proveri poslednji. | Block; query the last receipt | Insert the card, PIN, then finish or repeat according to the query | Manager |
| C-05 | PIN needed (1500) | Unesite PIN u prozoru fiskalnog programa. | Block; wait | Enter the PIN | Authorised person |
| C-06 | Wrong PIN, first (2100) | PIN nije ispravan. Ne pogađajte. Proverite PIN pre novog unosa. | No retry; count and log the event, not the value | Check the PIN in the sealed record | Cashier |
| C-07 | Wrong PIN, second | PIN je dva puta pogrešan. Unos je zaustavljen. Pozovite poslovođu. | Stop; alert the manager | The PIN holder enters it once. If unsure, do not try; go to C-09 | Manager |
| C-08 | Card locked by PIN (2110) | Kartica je trajno zaključana. Koristite rezervnu karticu. | Block; urgent task | Spare card or other till; revoke in ESF, return, order a new one | Manager, authorised person |
| C-09 | PIN forgotten | PIN nije poznat. Ne pokušavajte. Koristite rezervnu karticu. | Block | As C-08 | Authorised person |
| C-10 | Expiry approaching | Kartica ističe za {n} dana. | Warnings from section 9 | "Obnovi" in ESF, collect, swap | Authorised person |
| C-11 | Expired (vendor code, e.g. 2950) | Kartica je istekla. Ova kasa ne može da izdaje račune. | Block | Spare card or other till; new element; hand unsent data to the counter on return | Authorised person |
| C-12 | 75% of the limit (1400) | Potrebno je iščitavanje. Proverite internet vezu. | Sale continues; alert | Restore internet or do a local readout | Manager, administrator |
| C-13 | Locked by the limit (2210) | Kartica je dostigla limit. Potrebno je iščitavanje. PIN i restart ne pomažu. | Block | Readout over the internet, or all four local steps | Administrator |
| C-14 | Offline with unsent receipts | Neposlati računi: {n}. Rok za najstariji: {datum i vreme}. | Sale continues; alerts from section 9 | Restore internet or do a local readout before the deadline | Administrator |
| C-15 | Readout uploaded, proof not returned | Iščitavanje nije završeno. Vratite USB na istu kasu. | Task stays open | Step 4 of the local readout | Manager |
| C-16 | L-PFR storage nearly full (1100) | Memorija za iščitavanje je skoro puna. | Alert | Readout; vendor if it stays | Administrator |
| C-17 | Card of another shop or company | Ova kartica ne pripada ovoj prodavnici. | Block if the JID differs from the register | Insert the right card; investigate how it was moved | Manager |
| C-18 | Revoked | Kartica je opozvana. Koristite rezervnu karticu. | Block; urgent alert | Check the tax mailbox and ESF, ask the Tax Administration, order a new one | Authorised person |
| C-19 | Lost or stolen | Prijavite nestanak odmah. Rok je 3 dana. | Mark the JID as banned in the ERP; start the deadline | Revoke in ESF, spare card, police report if stolen, order a new one | Manager, authorised person |
| C-20 | Damaged or unreadable | Kartica se ne može pročitati. Koristite rezervnu karticu. | Block; after C-02 is ruled out | Report within 3 days, deactivate, return, order a new one | Authorised person |
| C-21 | Not configured, or protocol mismatch (2400, 2230) | Fiskalni program nije podešen. Pozovite podršku. | Block | Initialization commands, vendor support | Administrator, vendor |
| C-22 | Unknown code (e.g. 1999) | Nepoznata greška kartice: {kod}. Pozovite podršku. | Block; never guess that it is ready | Check contact and reader, then the vendor. One vendor links 1999 to more than 5 wrong PINs [11] | Administrator |

Certificate file (V-PFR):

| ID | State | Operator message | Automatic reaction | Recovery | Who |
|---|---|---|---|---|---|
| F-01 | Wrong password or PAC | PAK ili lozinka nije ispravna. | No retry | Check the secret store; if lost, revoke and order again | Administrator |
| F-02 | No internet or V-PFR unreachable | Virtuelni procesor nije dostupan. | Shop: use the L-PFR. Web: hold the receipt and alert | Restore the connection; query before repeating | Administrator |
| F-03 | Download link expired | Link za sertifikat je istekao. | Task | Contact the Tax Administration; the renewal route is unread | Authorised person |
| F-04 | File, password or PAC exposed | Sertifikat je ugrožen. Izdavanje je zaustavljeno. | Disable the V-PFR route | Revoke in ESF now, order a new one, review receipts for that JID in ESF | Authorised person |
| F-05 | Expiring or expired | Sertifikat ističe za {n} dana. / Sertifikat je istekao. | As C-10 and C-11 | "Obnovi", install, delete the old file | Administrator |

Switching a shop to the V-PFR when its card fails is attractive but unconfirmed. It needs a PFX for that premises and an ESIR approved for both processors. The shop must still have a working L-PFR (section 3), so this is a bridge and not a replacement.

## 9. Warning thresholds (PROPOSED)

| Subject | Notice | Warning | Critical |
|---|---|---|---|
| Certificate expiry | 90 days, same as the official notice | 60 days if renewal is not requested; 30 days if the new element is not collected | 14 days, then daily. Swap at least 7 days before expiry |
| Card limit used | 50% | 75% (official code 1400) | 90% |
| Oldest unsent receipt | 4 hours | 24 hours | 72 hours: start a local readout. The legal limit is 5 days |
| No spare card in a shop | | Immediately | Together with any other card warning |

Expiry warnings go to the office and the authorised person as well as the till, because a cashier cannot renew a card. Use the date read by the L-PFR; a manually entered date is only a fallback. Swap the card only after everything signed with the old one has been read out and confirmed.

## 10. What the ERP stores

| Store | Never store |
|---|---|
| JID, form, premises, till or L-PFR, status, valid from/to, custodian, place of the spare, order, collection, activation, revocation and return dates | PIN, PAC, PFX password, PFX file, any part or hash of the PIN |
| Last state code and time, last successful readout, unsent count, percentage of the limit | Photo or scan of the envelope |
| Who changed the register and when (append-only) | The one-time download link |

A hash of a four-digit PIN is not protection: there are only 10,000 values. A renewed element should be entered as a new row, never over the old JID, because old receipts refer to it.

**Legacy schema (VERIFIED from the DDL export):** `KASA.UID_BEZBEDNOSNOG_ELEMENTA` keeps one identifier per till as text, without expiry, state or history. `KORISNIK.LOZINKA_ZA_FISKALNI_UREDJAJ` is a plain 20-character text column for a fiscal device password; its comment names a trivial one-digit default when it is empty. That fits an operator login on the device better than a four-digit card PIN (HYPOTHESIS; Art Computer can settle it). Whether it is used, and whether a card PIN was ever put there, is **UNKNOWN**. No column clearly named for a PIN, PAC or PFX was found by a name search; the client may keep them elsewhere. Do not migrate this password column. Check on the isolated copy only whether it is filled, without showing values.

## 11. Custody (PROPOSED)

| Object | Kept | Access | Replacement for storing it in the database |
|---|---|---|---|
| Card in use | In the reader at the till; reader inside a locked housing or the till locked after hours | Shift staff | Not applicable |
| Spare card | Sealed and numbered, in the shop's safe | Manager; opening is recorded | Not applicable |
| PIN | Sealed envelope in a **different** place from the card, plus one entry in the company password vault | Named PIN holders per shop, at least two | Person enters it into the L-PFR; no storage |
| PFX file | Windows certificate store of the V-PFR machine, private key marked non-exportable. One encrypted copy offline, or none if a new one can be ordered in time | Service account only | Certificate store, not a file share, e-mail or table |
| PFX password | Password vault; needed only during installation | Two administrators | Not needed at run time |
| PAC | Attended till: the person enters it. Unattended web shop: a secret store that releases it only to the service account and logs each read | Service account, two administrators | Central vault or Windows DPAPI under the service account. The product is chosen by ADR |
| Local readout stick | With the manager | Manager, administrator | |
| ePorezi access for ESF | Personal authorisation for each person | At least two authorised people | No shared login |

- On staff departure: withdraw the ePorezi authorisation and collect cards on the same day. If the PIN cannot be changed (section 5), the company must decide whether to replace the card.
- Whether an L-PFR may store the PIN for start without a person is a question for the vendor. Default: no. One vendor states that its product never stores it [12].
- If a PIN, PAC or file appears in chat, e-mail, a ticket or Git, treat the element as exposed: revoke it first, clean up afterwards.

## 12. Test and production

- The sandbox help has a separate development environment and registration for vendors [1]. The articles did not load, so how test cards are ordered, who may get them and their validity are **UNKNOWN**. The TaxCore manual [18] says that test certificates should also allow a test with an expired certificate.
- Production cards, PFX files and PINs never enter a test, not even training receipts (AGENTS.md, rule 7).
- Automated tests use a simulator that returns the codes of section 8. No reader and no card are needed. PIN values in tests are generated by the test.
- Locking a card on purpose is allowed only in the simulator, or on an official test card with the vendor's written consent.
- Keep a list of permitted test JIDs. The test build refuses every other JID, and the production build refuses every test JID.

Minimum tests:

| Test | Expected |
|---|---|
| Every row of section 8, simulated | Right message, block or continue as stated, task created |
| 1,000 state checks without a card | No PIN command sent |
| Wrong PIN twice | Third entry not possible without the manager |
| Card removed before and after signing, reply lost | No second receipt for one sale |
| Expiry at 90, 60, 30, 14, 0 days; offline at 4, 24, 72 hours and 5 days | Right level, once per threshold, correct across a daylight-saving change |
| Search of logs, dumps, database and settings for the test PIN and PAC | No match |

## 13. Open questions

| # | Question | Who |
|---|---|---|
| 1 | List of all elements with premises, form and **expiry date** (ESF shows it). Is any due within 90 days? | Owner or authorised person, now |
| 2 | Approved ESIR and L-PFR in use, versions, tills, cards, spares (U-18) | Owner |
| 3 | Who knows the PINs, and where are they kept today? Do not send the values | Owner, administrator |
| 4 | Who has ePorezi authority to order, renew and revoke? | Owner, accountant |
| 5 | Attempts for PIN, PAC and password; does a PUK or PIN change exist? | Tax Administration |
| 6 | Current card limit, how it is set, and whether it can be raised for expensive goods | Tax Administration, L-PFR vendor |
| 7 | Can a spare card lie unused, and how is it activated on an L-PFR that had another card? | Tax Administration, L-PFR vendor |
| 8 | May a shop continue on the V-PFR while its only card is being replaced? | Tax Administration, lawyer |
| 9 | May tills in one shop share one L-PFR and one card? | L-PFR vendor, Tax Administration |
| 10 | Does Art. 8 cover loss, and when do the 3 days start if it is found later? | Lawyer |
| 11 | Can the old card and the renewed one overlap, and when does the old one stop? | Tax Administration |
| 12 | Does the L-PFR report expiry, percentage of the limit, unsent count and remaining PIN attempts to the ESIR? | L-PFR vendor |
| 13 | Does ACIS or its fiscal program store a PIN or PAC, and is `LOZINKA_ZA_FISKALNI_UREDJAJ` used? | Art Computer, administrator |

## 14. Not checked

- Bodies of all help articles [1]: PIN, PAC, PFX password, JID, reader tool, readout, proof, non-standard proof strategies, problems with card or PIN. A person can open them in a browser; do this first.
- The official renewal guide (PDF) and the current Technical Guide and test instructions on purs.gov.rs: no file link was visible. The Technical Guide used here is from June 2021.
- The reader tool's GitHub page (repeatedly rate-limited), and the last part of the TaxCore manual with the APDU error codes.
- Whether the rulebook changed after 96/2021. The publisher's copy lists 31/2021 and 96/2021 and was stored on 2026-10-18.
- The Act's current consolidated text. The copy [10] lists changes only up to 138/22. The change in 80/2026, read separately, concerns Art. 12 (bans) and does not mention security elements [21].
- No card, reader, L-PFR, portal or sandbox was used.

## 15. Sources

All read 2026-12-23. "Copy" is the date of the stored copy, where the tool gave one.

1. [Tax Administration help](https://tap.suf.purs.gov.rs/Help/view), version 3.6.13.0 (Z), menus and descriptions only: [limit](https://tap.suf.purs.gov.rs/Help/view/1461537751/Лимит-безбедносног-елемента/sr-Cyrl-RS), [card and PIN problems](https://tap.suf.purs.gov.rs/Help/view/240392466/Проблеми-са-паметном-картицом,-ПИН%2Dом-или-сертификатом/sr-Cyrl-RS) (copy 2026-12-21), [sandbox help](https://tap.sandbox.suf.purs.gov.rs/Help)
2. [Rulebook on the security element, Official Gazette 31/2021](https://www.mfin.gov.rs//upload/media/ZdcYXo_60ec28deb6205.pdf) (Z), original text
3. [The same rulebook, consolidated 31/2021 and 96/2021](https://www.paragraf.rs/propisi/pravilnik-o-uslovima-i-proceduri-izdavanja-i-nacinu-koriscenja-bezbednosnog-elementa.html) (T). Copy 2026-10-18
4. [Duties of fiscalization taxpayers, January 2025](https://purs.gov.rs/upload/media/2025/3/7/759121/Obaveze_obveznika_fiskalizacije_jan.pdf) (Z). Copy 2026-12-23
5. [Guide: request for a security element, v1.21 by file name](https://purs.gov.rs/upload/media/2025/2/4/374550/Uputstvo-Prijavazaizradubezbednosnogelementa-v121.pdf) (Z). Copy 2026-12-23
6. [Tax Administration FAQ of 28.10.2022, reprinted](https://www.paragraf.rs/dnevne-vesti/041122/041122-vest6.html) (T)
7. [Manual of the Tax Administration's ESIR app](https://www.neobilten.com/wp-content/uploads/2022/01/ESIR-Poreska-uprava-RS.pdf) (official text on a publisher's site, January 2022 by path, so T). Copy 2026-12-22. A newer version is said to exist
8. [Tax Administration notice of 13.12.2024 on validity and renewal, reprinted](https://www.paragraf.rs/dnevne-vesti/161224/161224-vest4.html) (T)
9. [Report on revocations, 3.2.2023](https://www.paragraf.rs/dnevne-vesti/030223/030223-vest6.html) (T)
10. [Act on Fiscalization, unofficial copy, 153/20 and 138/22](https://aipravo.rs/zakon/zakon-o-fiskalizaciji) (S). Copy 2026-12-23
11. [Kibernetika, fiscalization errors](https://docs.kibernetika.co.rs/kibernetika_uputstva/efiskalizacija_napomene_greske/) (S)
12. [LogiLL L-PFR manual](https://logill.com/lpfr/uputstvo/instalacija) (S)
13. [ePreduzetnik, L-PFR and V-PFR](https://epreduzetnik.rs/lpfr-i-vpfr/) (S)
14. [ePreduzetnik, security element](https://epreduzetnik.rs/bezbednosni-element/) (S)
15. [Calculus ESIR, ESF guide](https://esir.calculus-portal.rs/esf.html) (S). Copy 2026-12-23
16. [StoreBuddy L-PFR manual 1.0.20](https://dvsoftware.rs/downloads/storebuddy-lpfr/StoreBuddyLPFR_1.0.20_UserManual.pdf) (S)
17. [Technical Guide, June 2021](https://purs.gov.rs/sw4i/download/files/box/_id_28455/Tehnicki%20vodic.pdf) (Z), possibly superseded
18. [TaxCore instructions for E-SDC developers, v2.6](https://www.link247.com.au/LinkCustomerSupport/Framework/AttachmentView.aspx?AttachmentID=390594D0-4548-4D84-BF8B-0A7F1F3ECF00) (S), same platform, not written for Serbia
19. [Shollex, local readout](https://www.shollex.com/docs/sh-esdc-korisnicka-dokumentacija/osnovni-opis-mogucnosti-rada-i-zabranjenih-funkcija/lokalno-iscitavanje/) (S)
20. [Secure Element Reader](https://github.com/Data-Tech-International/Secure-Element-Reader), search result only, page not read
21. [Change of the Act, 80/2026](https://www.paragraf.rs/izmene_i_dopune/31082026-zakon-o-izmeni-i-dopuni-zakona-o-fiskalizaciji.html) (T). Copy 2026-12-23
