# Backup and recovery of the new system

**TASK-0010-002. Status: PROPOSED.** Decision record: [ADR-0019](../adr/0019-backup-and-recovery.md). It assumes PostgreSQL 18, which is itself only recommended ([PR 8](https://github.com/AldinAga/NuMAtrix/pull/8), ADR-0005). Acceptable loss and downtime are the owner's decision ([U-16](../../UNKNOWN-DATA.md)). Database size, hardware and locations are unknown (U-11, U-12).

This document does not describe the present ACIS backups. What is known about them belongs in the private project chat, not in this repository.

## Recommendation

1. **Two servers in different rooms or buildings, plus a copy that nobody can reach over the network.** The second server follows the first within about a second.
2. **A person switches to the second server.** Automatic switching with two servers risks two active servers.
3. **A backup counts only after an automatic trial restore.** It checks the files, reaches a known mark and compares totals.
4. **After every restore the system starts in recovery mode:** nothing is sent to SEF, banks or customers until it is clear what was already sent.
5. **Shops keep their sales until the centre has them in a checked copy.** So sales in shops survive even the loss of both servers.

## Options

Loss = work that must be entered again. The measured column comes from [`loss-window.txt`](../../prototypes/resilience/results/loss-window.txt): one machine, invented rows, very short intervals. It shows the kind of behaviour, not times for this company.

| | Protection | Loss when the server is destroyed | Work resumes | Measured behaviour |
|---|---|---|---|---|
| A | Nightly copy | Up to one day | After repair and restore: hours to days | Not run |
| B | A + change log copied to another machine | Up to the copying interval, for example 5 min | After restore on a spare machine: hours | With a 5 s interval the lost rows went back 3.1 s |
| **C** | **B + second server, asynchronous, switched by a person** | **Normally about a second; if the link between them was down, everything since then** | **Minutes to an hour, after a decision** | No confirmed row lost with a working link. With the link cut 3 s earlier: 3.2 s lost |
| D | C + synchronous confirmation, automatic switching, third machine | None, while at least two servers work | Minutes, without a person | No row lost. **But with only two servers, the failure of the second one stopped every save** |

C is recommended: D needs a third machine and constant care, and its additional gain is small once the shops keep their own journals. What remains exposed in C is office work of the last seconds. If the owner accepts a loss of one day in the office, B is enough and cheaper.

Two more results decide details:

- **The old server came back and accepted sales beside the new one.** So a switch has a fixed first step: the old server is off and disconnected, and it returns only as a new, freshly copied second server.
- **PostgreSQL started normally although one file of the change log was missing, and only 1 of 3 later rows was there.** It gave no error to the person who starts it. Told to reach a named mark, it refused to start. So every restore names the mark that it must reach.

## Proposed targets

For the owner to confirm. "Loss" for shops assumes [STORE-OFFLINE.md](STORE-OFFLINE.md).

| Event | Loss, office | Loss, shop sales | Office works again | Shops |
|---|---|---|---|---|
| Central server fails | Up to 5 min, normally seconds | None | Within 1 hour in working time | Keep selling |
| Server room destroyed, second server elsewhere | Up to 5 min | None | Within 4 hours | Keep selling |
| Both servers lost or encrypted by an attacker | Up to 24 hours | None, if the shop nodes survive | 1 to 2 working days | Keep selling, up to their time limit |
| Wrong deletion by a person | Only the wrong step, corrected from a restored copy beside the live system | None | No interruption | Not affected |

These are design goals. They become promises only after a rehearsal on the real hardware.

## What is copied

| Data | How | Where |
|---|---|---|
| Central database | Full copy nightly, change log continuously, second server | Second server, backup machine, offline copy |
| Documents and PDF files | With the database copy; the database keeps the hash of each file | The same |
| Audit seals | Every few minutes ([IDENTITY-ACCESS-AUDIT.md](IDENTITY-ACCESS-AUDIT.md)) | Backup machine, daily by e-mail |
| Shop journals | Continuous upload, copy inside the shop | Centre, second computer in the shop |
| Unsent fiscal receipts | The L-PFR's own duty; readout by the vendor's method | See SECURITY-ELEMENT.md in PR 7 |
| Program versions and settings | Every released version with its configuration, without secrets | Release archive |
| Keys and passwords | Password vault, exported on paper to a safe | Never in the same place as the backups they open |

**Schedule (PROPOSED):** change log at most 5 minutes behind; full copy every night, kept 35 days; month-end copies for 13 months; year-end copies for the legal period. An offline or unchangeable copy at least weekly, better daily.

**Archive.** Old backups are not an archive: after ten years nobody may be able to open them. The year-end copy therefore also includes an export in plain text with a description of the fields.

## What the law adds

Read on 2026-12-26 in the [text on Paragraf](https://www.paragraf.rs/propisi/zakon-o-racunovodstvu-2020.html), "Sl. glasnik RS" 73/2019 and 44/2021. Accountant or lawyer confirms the interpretation and later changes.

| Rule | Source | Label |
|---|---|---|
| Documents kept electronically need protection against change and deletion **and a reserve database at another location** | Accounting Act, Art. 28 | VERIFIED |
| Journal and general ledger 10 years, subsidiary ledgers 5, source documents 5, payroll lists permanently, financial statements 20 | Art. 28 | VERIFIED |
| Books on a computer: the application program is kept too, or the data in clear text with a description of the fields | Art. 28 | VERIFIED |
| VAT records until the right to assess VAT expires; longer for buildings | VAT Act, Art. 47 | VERIFIED |
| Ability to restore availability of personal data, and regular testing of protection | Personal Data Protection Act, Art. 50 | VERIFIED |
| Report of a personal data breach to the Commissioner within 72 hours where possible, if there is a risk to people | Art. 52 | VERIFIED |

So the second location is not only a recommendation. Other laws may set longer periods (U-26).

## Protection of the backups themselves

- The backup machine **fetches** the data. The main server has no right to delete or change old copies.
- It is not in the Windows domain, has its own accounts with a second sign-in factor, and is not reachable from workstations.
- At least one copy is offline or cannot be changed before its time.
- Copies are encrypted. Two people can reach the key, and the trial restore uses the stored key, so a lost key is noticed.
- Alerts: copy older than 24 h, change log or second server more than 5 min behind, trial restore failed, disk above 80%. A daily "all in order" message also shows when the alerting itself is dead.

## Trial restore

Automatic, weekly (PROPOSED), on a machine without a way to SEF, mail or shops:

1. Check the copy (`pg_verifybackup` or the tool's own check). In the test one changed bit was reported by this check, while the server **started anyway** without it.
2. Restore and reach the named mark written each night. A server that starts is not yet proof.
3. Compare with figures stored at the time of the mark: number of documents, sum of stock, debit equal to credit, last journal number of each shop.
4. Check the audit seals.
5. Record the duration. That is the real recovery time.

Twice a year a person who did not write the procedure rehearses a full switch, including one shop.

## After a real restore: recovery mode

The database is older than the world outside. Documents marked "to be sent" may already have been sent. In the prototype a restored centre without this mode sent all three waiting invoices again.

| Step | What |
|---|---|
| 1 | Old server off and disconnected. One named person leads and writes the times down |
| 2 | Restore, reach the mark, note the last moment that is present |
| 3 | Start in recovery mode: no sending to SEF, eOtpremnica, bank or customers |
| 4 | Shops connect and send what is missing by themselves |
| 5 | For every unsent message, search at the receiver. Found: record it. **Not found: a person decides**, because an empty search in SEF proves nothing (PR 7) |
| 6 | Search SEF also for documents that the restored database does not know at all |
| 7 | Office staff get the last moment present, and enter later work again |
| 8 | Compare totals; the accountant agrees; normal work starts |

## Failures and answers

| Failure | Answer |
|---|---|
| Disk in the server | RAID and spare disk; not a backup |
| Main server | Switch to the second server |
| Building | Second server or restore at the other location |
| Wrong deletion or wrong import | Restore beside the live system to the moment before, take back only what is needed |
| Bad program update | Return to the previous version. Database changes stay compatible with one version back; a copy is made before each update |
| Attacker encrypts servers | Clean machines, offline copy, new passwords and keys. Recovery mode |
| Silent damage in a copy | Trial restore, 35 days of older copies |
| Shop node | Copy in the shop, then the centre |
| Administrator not available | Printed procedure, second trained person |

## Tools

| Tool | State on 2026-12-26 | Remark |
|---|---|---|
| PostgreSQL's own programs | Part of the product | Enough for a restore; retention and alerts must be built |
| [pgBackRest](https://pgbackrest.org/news.html) | 2.60.2 of 2026-12-21 | The author ended maintenance in April 2026; since May sponsors finance it |
| [Barman](https://www.postgresql.org/about/news/barman-3190-and-3191-released-3345/) | 3.19.1 of 2026-05-26 is the newest found | Runs on a separate machine that fetches |

`PROPOSED`: test Barman and pgBackRest on the chosen server. In both cases also rehearse a restore with PostgreSQL's own programs, so that recovery does not depend on one project.

## Limits

- The measurements used one machine, tiny data and no network between places. Recovery time for a real database was not measured here; BATCH-0004 has times for invented data on one machine.
- "Server destroyed" was simulated by an immediate stop and by not reading its folder again.
- Windows or Linux for the server is open (ADR-0005, U-11).
