# Security element: card, certificate, PIN and readout

**TASK-0005-003. Status: draft, for review.** Checked against the original documents on 2026-12-23. Technical reading, not legal advice.

What a developer must not get wrong:

1. The ERP never talks to the card. The approved L-PFR does. The ERP shows the state that the L-PFR or ESIR reports.
2. Never retry a PIN automatically. **After five wrong entries the card is locked** and must be revoked, returned and replaced.
3. At its amount limit the card stops signing until it receives a proof of readout. A restart, the PIN or an administrator cannot help.
4. **The proof of readout does not show that every receipt arrived.** In production it is currently issued after any valid request. Check the number of missing receipts in ESF separately.
5. A card belongs to one taxpayer **and one business premises**, and it expires. No PIN, PAC, PFX password or PFX file in the database, configuration, logs, screenshots or this repository.

Marks: **Z** official, **T** publisher's text, **S** vendor or other secondary source. `[n]` is the source list. `VERIFIED` = read in the original Z or T text, except where a row says otherwise. `REPORTED` = S only.

Related: [RULES.md](RULES.md), [PFR-PROTOCOL.md](PFR-PROTOCOL.md) (requests, codes, recovery), [ADR-0009](../../adr/0009-isolated-regulatory-adapters.md), [SECURITY.md](../../../SECURITY.md).

## 1. Renewal: what the owner does now

Rules:

| Rule | Source | Label |
|---|---|---|
| The certificate lasts at least 1 and at most 4 years. After expiry the element cannot be used | [2] Art. 7 | VERIFIED |
| Elements are issued for **3 years**; the notice reaches the ePorezi tax mailbox **90 days** before expiry | [6] T, reprint of the notice of 13.12.2024, read through WebFetch; not in any original read | REPORTED |
| ESF warns at each login in a "configured period", and more strongly in a "critical period". The help gives no number of days for either | [1a] | VERIFIED |
| Renewal is a request for review, **not guaranteed**: a notice follows "ако је обнављање одобрено", the element "у догледно време". No date is promised. While it is pending, do not request a new element | [1a] | VERIFIED |
| The separate route, a **new request**, may be filed "within 30 days before expiry" | [2] Art. 7, [3] p. 18, [4] | VERIFIED |
| Elements are made within 7 days of the request | [2] Art. 6, [3] p. 18 | VERIFIED |

**Dates.** The date in ESF decides. Until it is read, estimate expiry as the date of the decision on issue + 3 years (REPORTED). Seen from 2026-12-23, every three-year element issued from 2023-12-23 to 2024-03-23 expires within 90 days, so its notice should already be in the mailbox. One issued before 2023-12-23 and never renewed has probably expired; check in ESF. Example for expiry on 2027-03-23: notice 2026-12-23, 30-day point 2027-02-21, our latest swap 2027-03-16 (PROPOSED).

**Steps** ([1a], VERIFIED):

1. Log in to ePorezi with the qualified certificate, select the company, choose ESF. A login with a smart card shows only that one card.
2. Open **Administracija > Zahtev za obnovu**. The list shows JID, type, date registered, last contact and days to expiry. An empty list means that nothing is in the configured period; it is not a list of all elements.
3. For each element choose:
   - **Obnovi**: requests the replacement.
   - **Odloži**: hides it until the next period. Not possible in the critical period.
   - **Odbij**: **this element can never be renewed afterwards.** Do not use it for a till in service.
4. Click **Potvrdi**. For a card, set the new PIN, the pickup place and, if wanted, another person to collect it. For a file, set the password and PAC. A shared PIN for all cards is possible, but the help advises against it.
5. Click **Obnovi**, then **Da**. Do **not** also file a request for a new element.
6. Wait for the message in the tax mailbox, collect the card (section 4), then swap it (below).
7. **Renewal refused or no answer (PROPOSED).** Check the mailbox weekly. No approval 45 days before expiry: ask the Tax Administration in writing. Refused, or still no answer at the 30-day point: ask whether to file a new request, and file it as soon as they agree; the 30 days before expiry are the period the rulebook gives for it (Art. 7), and production takes 7 days (Art. 6). Still no answer 21 days before expiry: the owner decides on filing it without waiting. The help says not to file one while a renewal is pending: question 6. A refusal goes to the owner the same day.

**Swap (PROPOSED).** After closing time: old card fully read out and no missing receipts in ESF; new card in, PIN, status ready, JID entered in the ERP; first real receipt the next morning. Then request revocation of the old card, wait for the confirmation and return it. The L-PFR must keep sending stored data after a card change ([5] L-PFR 10, P22), but a clean swap is easier to check.

Not stated in any original read: whether the old card works in parallel until its expiry date, or is stopped earlier. For *vendor* certificates on the sandbox the old one works until it expires [1m]. Until the Tax Administration answers, collect new cards early and do not revoke the old one before the new one works.

## 2. Terms and forms

| Term | Meaning |
|---|---|
| Security element (BE) | Issued by the Tax Administration; identifies the taxpayer, signs receipts, holds counters. [2] Art. 2, 3 |
| JID (UID) | Unique identifier of one BE |
| SUF / ESF | The fiscalization system / its web service for taxpayers, inside ePorezi |
| Readout (iščitavanje) | Transfer of receipts from the L-PFR to SUF, over the internet or on a USB stick or SD card |
| Proof of readout | Answer of SUF that resets the unread amount on the card |
| Command | File from SUF for the L-PFR: proof of readout, new tax rates, lock |

| | Smart card | Certificate file (PFX) | Source |
|---|---|---|---|
| Processor | L-PFR | V-PFR | [1b], [4] |
| Internet | Not needed to sign | Needed for every receipt | PFR-PROTOCOL.md |
| Secrets | PIN, 4 digits | Password, 8 characters, to install; PAC, 6 characters, to issue. Letters and digits, capitals | [1c], [1d] |
| Amount limit | Yes | No | [1e] |
| Use here (PROPOSED) | Every shop till | Web shop; fallback for a shop | |

A card can also be used with the V-PFR if the ESIR supports it ([5] ESIR 5, P2), and to issue receipts in the browser on ESF [1f]. The rulebook allows SD cards and USB tokens too, but only cards and files are issued now ([3] p. 16).

## 3. How many

| Rule | Source |
|---|---|
| Issued for one taxpayer and one premises; not to be used by others, elsewhere or in an unsuitable device | [2] Art. 2, [3] p. 16, [1g] |
| Several elements per premises are allowed. "At most one per fiscal device" is needed | [1b], [4] |
| One card for each L-PFR; one file for each ESIR that works with the V-PFR | [1b] |
| None can be ordered for premises registered as the taxpayer's **seat** | [1b] |
| At least one L-PFR per sales premises, even if the V-PFR is also used. Only online-only sellers are exempt | [4], RULES.md FR-07 |
| **If a device fails, its card goes into the spare device** ("неопходно") | [4] other 11 |

All VERIFIED. So "one element per premises" is wrong: each element has one premises, but a premises may have many elements.

**Planning number (PROPOSED):** one card per L-PFR, counting a spare L-PFR in each shop as a device with its own card, plus one PFX per ESIR that can switch to the V-PFR. The spare card matters because moving a card does not help when the card itself is dead. The FAQ speaks only of moving the broken device's element; that a spare may work with its own card is our reading (HYPOTHESIS, question 9). Current numbers are unknown (U-18).

## 4. Life cycle

| Step | Rule | Source |
|---|---|---|
| Before ordering | The premises must be registered (PGJO), otherwise ESF is not available | [7] |
| Order | ESF: Administracija > Zahtev za izdavanje bezbednosnog elementa. Premises, card and/or file, number, card size (full or SIM), secrets, branch, collector. Ask the L-PFR vendor for the size first | [1b], [7] |
| Approval | Automatic, but an officer checks some requests | [4] |
| Notices | Tax mailbox: approved, then ready. For several cards in one request, only when **all** are ready | [1b] |
| **Collection of a card** | "Vaš poreznik" counter of the competent branch; large taxpayers at their own centre (CVPO). The person named in the request, with the photo document entered there. **Anyone else needs a written authorisation from the company and an ID document.** A receipt is handed over | [3] p. 17-18, [4], [7] |
| Delivery of a file | PDF in the tax mailbox within 24 to 48 hours with **JID, password, PAC and link together** | [1b] |
| Download | One-time link, active 7 days. If expired or used up, request a new link in ESF | [1h] |
| First use | A new L-PFR needs initialization commands. On a working L-PFR the new card can be used at once | [1i], [1b] |
| Change of premises name | The name is stored in the element; it needs a new element | [4] |
| Change of address | New PGJO, after 24 hours order the new element; after collecting it, delete the old PGJO and revoke the old element | [4] |
| **Deregistering premises or company** | **All its elements are revoked automatically** and its open requests are refused | [1g], [1j] |
| Theft, damage, destruction | Report on the portal **within 3 days** of the event for deactivation; the text does not count from discovery. The FAQ gives the same answer for loss | [2] Art. 8, [4] |
| Revocation | ESF, premises details, list of JIDs, "Zahtevaj opoziv". An officer approves or refuses; answer in the tax mailbox | [1j] |
| Seizure | If the company's PIB is temporarily withdrawn, the Tax Administration takes the element by decision; no appeal | Act Art. 13(2)-(3) [9] |
| Return | After confirmed revocation, at **any** branch: damaged, PIN forgotten, blocked, expired, wrong size, premises closed. The counter can read out what has not reached SUF | [3] p. 19, 29 |

All VERIFIED. Three consequences:

- **Revocation is not immediate.** The lock command reaches the card only when its L-PFR is online [1j]. A stolen card and till may go on signing offline, so the ERP bans the JID itself.
- **Never delete the PGJO of a working shop to "correct" it.** Its cards die with it.
- In February 2023 a business association reported revocations unknown to the owners ([8] T). Treat "revoked" as a state that can appear at any time.

A receipt issued without a BE is not a fiscal receipt ([2] Art. 2). Not using the proper BE, or sending data after more than five days, costs the company 300,000 RSD and the responsible person 50,000 RSD (Act Art. 16 [9] T).

## 5. PIN and PAC

| Rule | Source | Label |
|---|---|---|
| Card PIN: four digits, chosen in the request or generated at random there | [1b], [1c] | VERIFIED |
| **At most 5 attempts, then the card is locked.** Stated for the ESF login with the card | [1k] | VERIFIED |
| The same 5 in the L-PFR, and one common count on the card | [1k] says the *card* is locked; four vendors say 5 [10] | REPORTED |
| Recovery from a locked card: revocation, return, new card. No PUK, unlocking or PIN change is described in the help, FAQ, guide or [5] | [1j], [3] p. 19 | VERIFIED; that none exists is HYPOTHESIS |
| Whether a correct PIN resets the count | The same originals are silent. Until question 7 is answered, count every wrong PIN since the card was registered in the ERP and alert the manager each time (PROPOSED) | UNKNOWN |
| The PIN is needed again after the card is removed, and after an L-PFR restart. Some ESIRs ask for each receipt | [1c]; [5] L-PFR 18, P4; [11] TEST2 | VERIFIED |
| **The L-PFR must not store the PIN** anywhere except working memory | [5] L-PFR 18, P4 | VERIFIED |
| The Tax Administration's own ESIR app forgets PIN and PAC after 15 minutes | [12] | VERIFIED for that app |
| PAC can be changed in ESF ("Promeni PAK"); active within an hour | [1h] | VERIFIED |
| Attempts allowed for the PAC or PFX password | The same originals are silent | UNKNOWN |

Older guide v1.21 calls the eight-character file code a "PIN" [7]; the current help separates password (8) and PAC (6). Use the help.

Rules for our software and people (PROPOSED):

- The PIN goes into the window of the L-PFR or ESIR. The ERP has no PIN field. If a chosen ESIR interface forces the ERP to pass a PIN: masked field, four digits checked before sending, one send per key press, cleared straight after, never in logs, dumps or an outbox. This needs the security validator's approval.
- After the **second** wrong entry, stop and call the shop manager. Our count is only a lower bound: entries in the ESF login or other programs probably count as well.
- Never test a PIN "to see if it works".
- The PDF with password, PAC and link lies in the tax mailbox, where everyone with access can read it. Change the PAC after installing.

## 6. Limit and readout

| Subject | Rule | Source | Label |
|---|---|---|---|
| Limit | Largest total amount of receipts that the card signs without readout. Cards only | [1e] | VERIFIED |
| Amount | Set by the Tax Administration when the card is personalised; may differ by type of business and risk. **No figure is published** | [1e] | Rule VERIFIED, figure UNKNOWN |
| What counts | "Sale amounts" accumulate as the unread amount | [1e] | VERIFIED |
| Refunds, advances, copies, training | The originals are silent. Vendors say that sales **plus** refunds count [13] | | REPORTED |
| At the limit | The receipt that crosses it **is signed**; the next one is refused until the proof arrives | [11] pp. 5-7 | VERIFIED |
| Reset | The proof sets the unread amount to zero. The test manual allows about 5 minutes online; the L-PFR may ask at most every 5 minutes | [1e], [11], [5] L-PFR 15, P5 | VERIFIED |
| Warning at 75% (code 1400) | | [13] S | REPORTED |
| Legal deadline offline | Send as soon as the connection returns, at latest **5 days after each receipt was issued** | Act Art. 8 [9], [3] p. 29 | VERIFIED |
| Until sent | Data stays in the L-PFR; packages may be deleted only when the proof allows it | [5] L-PFR 10, P18 | VERIFIED |

Advances and closing receipts for furniture are large, so the limit may be reached sooner than net turnover suggests (HYPOTHESIS; compare with one card's status).

**Three official descriptions of the proof.** The general article says that it confirms that *all* receipts of the element are stored [1l]. The article on current strategies says that in Serbian production it is issued after **every valid request**, without that condition [1n]. The guide of February 2026 says that a transfer is successful when ESF has verified it, made basic checks and generated the proof, and that the duty to keep the data in the device then ends ([3] p. 30). For the state of the card, follow the second. A released card is therefore no evidence for the 5-day duty, and a package may be deleted although SUF lacks it (HYPOTHESIS). As our own precaution, keep the data until "Broj neprispelih računa" in ESF shows none missing (PROPOSED). What the proof means legally if a receipt is missing: Tax Administration, lawyer (question 10). Check that number per element in ESF; it can be exported as JSON or XML [1g].

**Over the internet** the L-PFR reads out by itself, oldest package first, one file per receipt.

**Local readout** has seven steps, not only an upload ([1o], VERIFIED):

1. Insert a USB stick or SD card into the L-PFR; it copies the packages.
2. ESF > Lokalno iščitavanje > **Otpremi račune**: select the `.json` files. Compressed files are not accepted.
3. **Preuzmi komande**: enter the JID, check the premises, take "Neizvršene komande".
4. Save them on the stick **in the folder named by the JID** of that element: `{JID}\{JID}.commands`. The L-PFR reads them from there ([5] L-PFR 13, P6 and 14, P5; [11] p. 10).
5. Insert the stick into the **same** L-PFR. The card is released only here.
6. The L-PFR writes a result file to the stick.
7. **Otpremi status komandi**: upload that file.

Without internet, the tax office does steps 2 to 4 and 7 from the stick. A login with the card itself is enough for these ESF pages [1k]. Folder: `{JID}`; packages: `{JID}-{JID}-{number}.json`, in v1.17 inside its subfolder `Audit`; commands: `{JID}.commands` and result: `{JID}.results`, both directly in `{JID}`. The audit file is `{JID}.arp` in the 2021 test manual [11], but `ARP.bin` in a subfolder `Audit` in the newer instruction v1.17 ([5] L-PFR 14, P2, P3), so do not hard-code names. Nobody edits, renames or deletes the files. Use a stick kept only for this.

**48-hour clock rule.** The L-PFR must correct its clock from an NTP server at least once every 48 hours, and may drift at most 3 minutes a year. A software L-PFR must provide a documented alternative control, for example that no receipt is dated before the previous one ([5] L-PFR 11, VERIFIED). The text does **not** say that signing stops after 48 hours; one product does so (PFR-PROTOCOL.md section 2, REPORTED). Plan for a stop after two days offline until the vendor denies it.

## 7. Who does what

| Work | Owner |
|---|---|
| Card commands (APDU), reader, PIN check, signing, counters, limit, packages, proof, clock | **L-PFR vendor** |
| Sending the request, showing the L-PFR state, PIN window | **ESIR vendor** (or our ESIR, if one is ever approved) |
| Element register, expiry and limit warnings, missing receipts, tasks, audit log, blocking a sale without a receipt | **ERP** |
| Ordering, renewal, revocation, collection | Authorised person in ePorezi |

No ERP component may open the reader (PROPOSED): two programs on one card can disturb signing. The help points to a "Secure Element Reader" on GitHub without describing it [1p]; that page could not be read. Until checked, only an administrator uses it, outside opening hours and with the L-PFR stopped. ESF login with a card uses the same reader and PIN, so do it on an office computer, not at a working till.

**Readers:** no official compatibility list was found. An integrated or external reader is acceptable ([5] L-PFR 8, P3). One vendor asks for a PC/SC USB reader, another advises a direct USB port instead of a hub [10]. The list follows from the chosen L-PFR.

## 8. States

Codes 0100, 1300, 1500 and 2100 are in the official test manual [11]; the others come from vendors [13]. The list is in PFR-PROTOCOL.md section 7. "Block" means that no sale can be completed on that till. Reactions and messages are PROPOSED.

Rules for all states:

- Keep the cart; never store a sale as completed without a receipt.
- **If a request was sent and the reply is missing, PFR-PROTOCOL.md section 9 applies before anything else: never issue that sale again, on this till, another till, a spare card or the V-PFR. An empty lookup proves nothing.** Repairing the card does not settle the open sale.
- "Other till" means a working till in the same premises, for *other* sales.

| ID | State (code) | Operator message | Automatic reaction | Recovery | Who |
|---|---|---|---|---|---|
| C-01 | Ready (0100) | Kartica je spremna. | None | None | |
| C-02 | Reader missing or not responding (2220) | Čitač kartice ne radi. Proverite USB kabl. | Block; check state again, without PIN. Open request: C-04 | Plug in directly, replace the reader | Cashier, administrator |
| C-03 | No card (1300) | Kartica nije u čitaču. Ubacite karticu ove prodavnice. | Block. Open request: C-04 | Insert the card, enter the PIN | Cashier |
| C-04 | Card removed during signing | Kartica je izvađena. Ne izdajte ovaj račun ponovo. Pozovite poslovođu. | Block; sale becomes `UNKNOWN` | Insert the **same** card, PIN, then recovery of PFR-PROTOCOL.md section 9. Found: save and print it. Not found: **do not repeat**; compare the counter, otherwise the manager decides (`HUMAN_REVIEW`). A new attempt only after `NOT_SIGNED` | Manager |
| C-05 | PIN needed (1500) | Unesite PIN u prozoru fiskalnog programa. | Block; wait | Enter the PIN | Authorised person |
| C-06 | Wrong PIN, first (2100) | PIN nije ispravan. Ne pogađajte. Proverite PIN pre novog unosa. | No retry; log the event, not the value; alert the manager | Check the PIN in the sealed record | Cashier |
| C-07 | Wrong PIN, second | PIN je dva puta pogrešan. Unos je zaustavljen. Pozovite poslovođu. | Stop; alert the manager | The PIN holder enters it once. If unsure, do not try; go to C-09 | Manager |
| C-08 | Card locked by PIN (2110) | Kartica je zaključana. Koristite rezervnu karticu. | Block; urgent task | Spare card or other till; revoke in ESF, wait for confirmation, return, order a new one | Manager, authorised person |
| C-09 | PIN forgotten | PIN nije poznat. Ne pokušavajte. Koristite rezervnu karticu. | Block | As C-08 | Authorised person |
| C-10 | Expiry approaching | Kartica ističe za {n} dana. | Warnings from section 9 | Section 1 | Authorised person |
| C-11 | Expired (2809 or vendor code) | Kartica je istekla. Ova kasa ne može da izdaje račune. | Block | Spare card or other till; new request; send stored data; revoke, return | Authorised person |
| C-12 | 75% of the limit (1400) | Potrebno je iščitavanje. Proverite internet vezu. | Sale continues; alert | Restore internet or do a local readout | Manager, administrator |
| C-13 | Locked by the limit (2210) | Kartica je dostigla limit. Potrebno je iščitavanje. PIN i restart ne pomažu. | Block | Online: wait about 5 minutes for the proof. Offline: local readout, at least to step 5 | Administrator |
| C-14 | Offline with unsent receipts | Neposlati računi: {n}. Rok za najstariji: {datum i vreme}. | Sale continues; alerts from section 9 | Restore internet or do a local readout before the deadline | Administrator |
| C-15 | Readout uploaded, commands not returned | Iščitavanje nije završeno. Vratite USB na istu kasu. | Task stays open | Steps 3 to 7 of the local readout | Manager |
| C-16 | L-PFR storage nearly full (1100) | Memorija za iščitavanje je skoro puna. | Alert | Readout; vendor if it stays | Administrator |
| C-17 | Card of another shop or company | Ova kartica ne pripada ovoj prodavnici. | Block if the JID differs from the register | Insert the right card; investigate how it was moved | Manager |
| C-18 | Revoked or seized | Kartica je opozvana. Koristite rezervnu karticu. | Block; urgent alert | Check the tax mailbox, ESF and the PGJO of the premises; ask the Tax Administration; order a new one. **PIB temporarily withdrawn** (Act 13(2)-(3)): treat every element of the company as unusable, spares too; inform owner and lawyer at once | Authorised person |
| C-19 | Lost or stolen | Prijavite nestanak odmah. Rok je 3 dana. | Ban the JID in the ERP; start the deadline from the event, or from the last time the card was seen | Revoke in ESF, spare card, police report if stolen, watch ESF for receipts of that JID, order a new one | Manager, authorised person |
| C-20 | Damaged or unreadable | Kartica se ne može pročitati. Koristite rezervnu karticu. | Block; after C-02 is ruled out | Report within 3 days, revoke, return, order a new one | Authorised person |
| C-21 | Not configured, or protocol mismatch (2400, 2230) | Fiskalni program nije podešen. Pozovite podršku. | Block | Initialization commands, vendor support | Administrator, vendor |
| C-22 | Unknown code (e.g. 1999) | Nepoznata greška kartice: {kod}. Pozovite podršku. | Block; never guess that it is ready | Check contact, reader and clock, then the vendor | Administrator |
| C-23 | Clock not checked for a long time, or wrong | Vreme na fiskalnom uređaju nije provereno. Povežite internet. | Alerts from section 9; block if the time is wrong | Restore internet; the L-PFR corrects its clock. Never set it back by hand | Administrator |
| C-24 | Card released, but receipts missing in ESF | Poreska uprava nema {n} računa. Ne brišite podatke sa kase. | Alert; sale continues | Check again after sending; then local readout; then vendor and Tax Administration | Administrator, accountant |

Certificate file (V-PFR):

| ID | State | Operator message | Automatic reaction | Recovery | Who |
|---|---|---|---|---|---|
| F-01 | Wrong password or PAC | PAK ili lozinka nije ispravna. | No retry | Check the secret store. PAC lost: change it in ESF, active within about an hour [1h]. The help also lists a forgotten PAC as a reason to revoke [1j]; try the change first (PROPOSED). Password lost: revoke, order again | Administrator |
| F-02 | No internet or V-PFR unreachable | Virtuelni procesor nije dostupan. | Nothing sent: wait, or shop uses the L-PFR. Request sent: C-04 rule | Restore the connection, then PFR-PROTOCOL.md section 9 | Administrator |
| F-03 | Download link expired or used | Link za sertifikat je istekao. | Task | Request a new link in ESF, premises details | Authorised person |
| F-04 | File, password or PAC exposed | Sertifikat je ugrožen. Izdavanje je zaustavljeno. | Disable the V-PFR route | Only the PAC exposed: change it, wait until the new one is active (about an hour). File or password: revoke in ESF now, order a new one, review receipts for that JID in ESF | Authorised person |
| F-05 | Expiring or expired | Sertifikat ističe za {n} dana. / Sertifikat je istekao. | As C-10 and C-11 | Section 1, install, delete the old file | Administrator |

The FAQ names the V-PFR as an additional way to keep a shop working when a device fails, provided that the premises has at least one L-PFR [4]. It needs a PFX for that premises, prepared in advance, and an ESIR approved for both. It does not say whether a broken L-PFR, or one without a usable card, is enough. **Selling on the V-PFR alone is a legal risk:** Act 6(4) requires a working device with its own processor in each premises, and Art. 15(1)4 fines its absence with 300,000 to 2,000,000 RSD [9]. Prefer the spare L-PFR until question 9 is answered.

## 9. Warning thresholds (PROPOSED)

| Subject | Notice | Warning | Critical |
|---|---|---|---|
| Certificate expiry | 90 days, same as the reported official notice | 60 days if renewal is not requested; 45 days if it is not approved; 30 days if the new element is not collected | 14 days, then daily. Swap at least 7 days before expiry |
| Card limit used | 50% | 75% | 90% |
| Oldest unsent receipt | 4 hours | 24 hours (ESF lists the element as silent) | 72 hours: start a local readout. The legal limit is 5 days |
| Last clock check of the L-PFR | 12 hours | 24 hours | 40 hours. The rule is 48 hours |
| Receipts missing in ESF while online | | Any, next morning | Older than 72 hours |
| No spare card in a shop | | Immediately | Together with any other card warning |

Expiry warnings go to the office and the authorised person as well as the till, because a cashier cannot renew a card. Prefer the date read by the L-PFR; otherwise enter it from ESF.

## 10. What the ERP stores

| Store | Never store |
|---|---|
| JID, form, premises, till or L-PFR, status, valid from/to, custodian, place of the spare, order, collection, activation, revocation and return dates | PIN, PAC, PFX password, PFX file, the PDF from the tax mailbox, any part or hash of the PIN |
| Last state code and time, last readout, last clock check, unsent count, count missing in ESF, percentage of the limit | Photo or scan of a PIN record |
| Who changed the register and when (append-only) | The one-time download link |

A hash of a four-digit PIN is no protection: there are only 10,000 values. A renewed element is a new row, never written over the old JID, because old receipts refer to it.

**Legacy schema (VERIFIED from the DDL export):** `KASA.UID_BEZBEDNOSNOG_ELEMENTA` keeps one identifier per till as text, without expiry, state or history. `KORISNIK` has a plain text column for a fiscal device password; its comment describes a fallback value. That fits an operator login on the device better than a card PIN (HYPOTHESIS; Art Computer can settle it). Whether it is used, or ever held a card PIN, is **UNKNOWN**. No column clearly named for a PIN, PAC or PFX was found by a name search; the client may keep them elsewhere. Do not migrate this column. Check on the isolated copy only whether it is filled, without showing values.

## 11. Custody (PROPOSED)

| Object | Kept | Access | Replacement for storing it in the database |
|---|---|---|---|
| Card in use | In the reader at the till; reader in a locked housing or the till locked after hours | Shift staff | Not applicable |
| Spare card | Sealed and numbered, in the shop's safe | Manager; opening is recorded | Not applicable |
| PIN | Sealed envelope in a **different** place from the card, plus one entry in the company password vault | Named PIN holders per shop, at least two | Person enters it into the L-PFR |
| PFX file | Windows certificate store of the V-PFR machine, private key not exportable. The help installs it for "Local Machine" [1h], so restrict the key to the service account. Cleanup below | Service account only | Certificate store, not a file share, e-mail or table |
| PFX password | Password vault; needed only during installation | Two administrators | Not needed at run time |
| PAC | Attended till: the person enters it. Unattended web shop: a secret store that releases it only to the service account and logs each read | Service account, two administrators | Central vault or Windows DPAPI. The product is chosen by ADR |
| Local readout stick | With the manager | Manager, administrator | |
| ePorezi access for ESF | Personal authorisation and qualified certificate for each person | At least two authorised people | No shared login |

- **PFX import.** Download on the machine that will issue receipts; the link works once. After the import and one successful check of the certificate, delete the zip and the `.p12`, also from Downloads, the recycle bin and any USB stick. The help allows sending the file by e-mail or USB [1h]; never use e-mail. The help says nothing about cleanup.
- On staff departure: withdraw the ePorezi authorisation and collect cards on the same day. No PIN change is described, so the company decides whether to replace the card.
- Because the L-PFR may not store the PIN, **each till needs a PIN holder after every restart or power cut**. Plan shifts accordingly, and refuse a product that offers to remember it.
- If a PIN, PAC or file appears in chat, e-mail, a ticket or Git, act first, clean up afterwards. PIN, PFX file or PFX password: revoke. PAC alone: change it; the new one is active within about an hour, so issue nothing with that certificate until then.

## 12. Test and production

- Test elements come from the separate **sandbox** ("Razvojno okruženje"). Registration is free and open to anyone with correct company data; the Tax Administration approves it. The e-mail then brings a main PFX certificate with JID, password and PAC [1m]. (VERIFIED)
- **Test cards** are ordered on the sandbox by the registered vendor as additional certificates, with PIN, size and pickup branch, and collected at a branch [1q]. (VERIFIED) Validity, quantity and limit of a test card: UNKNOWN.
- Who may register: one article says only vendors of fiscal devices [1m], the glossary says also taxpayers [1r]. The owner decides whether to register; nothing has been submitted.
- The sandbox login needs its RCA and ICA certificates in the Local Machine store, RCA as a trusted root [1s]. Install them **only on test machines**, never on a till or production server: a trusted root vouches for anything it signs (PROPOSED).
- Production cards, PFX files and PINs never enter a test, not even training receipts (AGENTS.md, rule 7).
- Automated tests use a simulator that returns the codes of section 8. Locking a card on purpose is allowed only there, or on a test card with the vendor's written consent.
- Keep a list of permitted test JIDs. The test build refuses every other JID, and the production build refuses every test JID.

| Minimum test | Expected |
|---|---|
| Every row of section 8, simulated | Right message, block or continue as stated, task created |
| 1,000 state checks without a card | No PIN command sent |
| Wrong PIN twice | Third entry not possible without the manager |
| Card removed before and after signing, reply lost, lookup empty | No second receipt for one sale |
| Receipt that crosses the limit | Signed and stored; the next is blocked until the proof |
| Proof received, receipt missing in ESF | C-24 raised, 5-day clock keeps running |
| Expiry at 90, 60, 45, 30, 14, 0 days; clock at 24, 40, 48 hours; offline at 4, 24, 72 hours and 5 days | Right level, once per threshold, correct across a daylight-saving change |
| Search of logs, dumps, database and settings for the test PIN and PAC | No match |

## 13. Open questions

| # | Question | Who |
|---|---|---|
| 1 | Which elements are in **Zahtev za obnovu** and in the tax mailbox notices? List all JIDs with premises, form and issue date | Owner or authorised person, **now** |
| 2 | Approved ESIR and L-PFR in use, versions, tills, cards, spares (U-18) | Owner |
| 3 | Who knows the PINs, and where are they kept today? Do not send the values | Owner, administrator |
| 4 | Who can log in to ePorezi for the company, and is that person's qualified certificate valid? | Owner, accountant |
| 5 | After renewal, until when does the old card work? May both be in use for a few days? | Tax Administration |
| 6 | How long are the "configured" and "critical" periods? May a new request be filed earlier than 30 days before expiry, and while an unanswered renewal is pending? | Tax Administration |
| 7 | Does a correct PIN reset the count? Is there a PIN change or PUK? Attempts for PAC and password? | Tax Administration |
| 8 | Limit of our cards, what counts (refunds, advances), and can it be raised for expensive goods? | Tax Administration, L-PFR vendor |
| 9 | May a shop sell on the V-PFR while its only L-PFR or card is down? May a spare L-PFR work with its own card, instead of the broken device's card? | Tax Administration, lawyer |
| 10 | Does the simplified proof strategy still apply, and may the L-PFR then delete receipts that SUF lacks? Does the proof end our duty to keep them ([3] p. 30)? | Tax Administration, L-PFR vendor, lawyer |
| 11 | The 3 days run from the event ([2] Art. 8, "od nastanka"). What applies if a theft or loss is found later? What follows a seizure under Act 13(2)? | Lawyer |
| 12 | Does the product stop without a clock check, and does it report expiry, percentage of the limit, unsent count, last clock check and remaining PIN attempts? | L-PFR vendor |
| 13 | Does ACIS or its fiscal program store a PIN or PAC, and is the fiscal device password column in `KORISNIK` used? | Art Computer, administrator |

## 14. Not checked

- The official guide "Uputstvo za obnovu bezbednosnih elemenata" [14]: the page shows only its title, no file link. The renewal steps come from the current help instead; the 3 years and 90 days rest on publishers' copies of the notice (REPORTED).
- The Government decree on automatic suspension and reuse of the element (Act Art. 6): no readable text was found. It may add rules on the limit.
- Five help articles are listed but were empty when downloaded: JID, L-PFR, "What is a security element", "What is a PFX certificate", and one of the two on card and PIN problems. The other one describes the sandbox only.
- The reader tool's GitHub page (rate limit on both tries).
- Screens in the guide [7] and help were read as text, not compared with today's ESF. The help is the sandbox copy, version 3.6.13.0; ESF itself was not opened.
- No card, reader, L-PFR, portal or sandbox was used.

## 15. Sources

Read 2026-12-23. Z unless marked.

1. [Official help](https://tap.sandbox.suf.purs.gov.rs/Help), version 3.6.13.0. Articles, by number in `/Help/view/`: a) 1393988046 Zahtev za obnovu; b) 1172941471 Zahtevanje dodatnih bezbednosnih elemenata; c) 75437184 PIN pametne kartice; d) 618077019 Lozinka PFX sertifikata, PAK; e) 1461537751 Limit bezbednosnog elementa; f) 1003916733 Izdavanje računa putem ESF; g) 1172941471 Detalji o poslovnom prostoru, 1373490027 Detalji o bezbednosnom elementu; h) 729920758 Preuzimanje i instaliranje digitalnih sertifikata; i) 139989042 Otpremi račune, Preuzmi komande, Otpremi status komandi; j) 1172941471 Zahtev za opoziv; k) 2103711393 Prijavljivanje na ESF; l) 1387002025 Dokaz iščitavanja; m) 1823707607 Registracija za Razvojno okruženje; n) 1499757383 Trenutno važeće nestandardne strategije; o) 1387002025 Lokalno iščitavanje, with i); p) 158067203 Čitač bezbednosnog elementa; q) 952709572 Zahtevanje dodatnih sertifikata; r) 598783764 Razvojno okruženje, Iščitavanje, Paket za iščitavanje; s) 909118154 Instaliranje RCA i ICA sertifikata
2. [Rulebook on the security element, Official Gazette 31/2021 and 96/2021](https://www.paragraf.rs/propisi/pravilnik-o-uslovima-i-proceduri-izdavanja-i-nacinu-koriscenja-bezbednosnog-elementa.html) (T, consolidated). [First version, 31/2021](https://www.mfin.gov.rs//upload/media/ZdcYXo_60ec28deb6205.pdf) (Z)
3. "Obaveze obveznika fiskalizacije", February 2026, pp. 15-20 and 28-30, file under `purs.gov.rs/upload/media/2026/2/2/760611/`
4. [Tax Administration FAQ](https://www.purs.gov.rs/eFiskalizacija/odgovori_najcesca_pitanja.html), sections on the security element, premises and device failure
5. [Technical instruction for ESIR and L-PFR, v1.17 of 9.8.2024](https://www.purs.gov.rs/upload/media/2025/2/4/414144/Tehnickouputstvo-ESIRiliL-PFR.pdf). "L-PFR 10, P22" = table L-PFR, chapter 10, item P22
6. [Tax Administration notice of 13.12.2024, reprinted](https://www.paragraf.rs/dnevne-vesti/161224/161224-vest4.html) (T); same content at [Pravni portal](https://www.pravniportal.com/?p=41198) (S)
7. [Guide: request for a security element, v1.21](https://purs.gov.rs/upload/media/2025/2/4/374550/Uputstvo-Prijavazaizradubezbednosnogelementa-v121.pdf)
8. [Report on revocations, 3.2.2023](https://www.paragraf.rs/dnevne-vesti/030223/030223-vest6.html) (T), from the first draft, not read again
9. [Act on Fiscalization, 153/2020, 96/2021, 138/2022 and 80/2026](https://www.paragraf.rs/propisi/zakon-o-fiskalizaciji-republike-srbije.html) (T, consolidated)
10. Vendors (S), from the first draft: [Kibernetika](https://docs.kibernetika.co.rs/kibernetika_uputstva/efiskalizacija_napomene_greske/), [LogiLL](https://logill.com/lpfr/uputstvo/instalacija), [Calculus](https://esir.calculus-portal.rs/esf.html), StoreBuddy as in 13
11. Technical instruction for manual testing of L-PFR products, v1.0 of 12.2.2021, purs.gov.rs, `RucnoTestiranjeLPFR-a_v10.pdf`
12. Manual of the app "ESIR Poreska uprava RS", 2025, purs.gov.rs
13. [StoreBuddy L-PFR manual 1.0.20](https://dvsoftware.rs/downloads/storebuddy-lpfr/StoreBuddyLPFR_1.0.20_UserManual.pdf) and [TaxCore instructions for E-SDC developers, v2.6](https://www.link247.com.au/LinkCustomerSupport/Framework/AttachmentView.aspx?AttachmentID=390594D0-4548-4D84-BF8B-0A7F1F3ECF00) (S, same platform, not written for Serbia), from the first draft
14. [Renewal guide, title page only](https://www.purs.gov.rs/eFiskalizacija/korisnicka_uputstva/10377/uputstvo-za-obnovu-bezbednosnih-elemenata.html)
