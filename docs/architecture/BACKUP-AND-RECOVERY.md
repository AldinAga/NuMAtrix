# Backup and recovery of the new system

**TASK-0010-002. Status: accepted by the owner on 2026-12-26**, except details marked `PROPOSED`. Decision record: [ADR-0019](../adr/0019-backup-and-recovery.md). It assumes PostgreSQL 18, which is itself only recommended ([PR 8](https://github.com/AldinAga/NuMAtrix/pull/8), ADR-0005). Acceptable loss and downtime are the owner's decision ([U-16](../../UNKNOWN-DATA.md)). Database size, hardware and locations are unknown (U-11, U-12).

This document does not describe the present ACIS backups. What is known about them belongs in the private project chat, not in this repository.

## Recommendation

1. **A second server and a backup machine at another location, plus a daily copy that nobody can change over the network.** The second server normally follows the first within about a second.
2. **A person switches to the second server.** Automatic switching with two servers risks two active servers.
3. **A backup counts only after an automatic trial restore.** It checks the files, reaches a known mark and compares totals.
4. **After every restore, and after every unplanned switch to the second server, the system starts in recovery mode:** nothing is sent to SEF, banks or customers until it is clear what was already sent.
5. **Shops keep their sales until every copy that may be restored contains them** ([STORE-OFFLINE.md](STORE-OFFLINE.md)). So sales in shops survive even the loss of both servers.

## Options

Loss = work that must be entered again. The measured column comes from [`loss-window.txt`](../../prototypes/resilience/results/loss-window.txt): one machine, invented rows, very short intervals. It shows the kind of behaviour, not times for this company.

| | Protection | Loss when the server is destroyed | Work resumes | Measured behaviour |
|---|---|---|---|---|
| A | Nightly copy | Up to one day | After repair and restore: hours to days | Not run |
| B | A + change log copied to another machine | Up to the copying interval, for example 5 min | After restore on a spare machine: hours | With an interval of 5 s the lost rows went back 2.1 s. The limit is the interval |
| **C** | **B + second server, asynchronous, switched by a person** | **Normally about a second. If the second server was cut off: up to the copying interval of the log. If the whole other location was cut off: everything since then** | **Minutes to an hour, after a decision** | No confirmed row lost with a working link. With the link cut 3 s earlier: 3.2 s lost |
| D | C + synchronous confirmation, automatic switching, third machine | None, while at least two servers work | Minutes, without a person | No row lost. **But with only two servers, the failure of the second one stopped every save** |

C is recommended: D needs a third machine and constant care, and its additional gain is small once the shops keep their own journals. What remains exposed in C is office work of the last seconds. If the owner accepts a loss of one day in the office, B is enough and cheaper.

Two more results decide details:

- **The old server came back and accepted sales beside the new one.** So a switch has a fixed first step: the old server is off and disconnected, and it returns only as a new, freshly copied second server.
- **PostgreSQL started normally although one file of the change log was missing, and only 1 of 3 later rows was there.** Told to reach a named mark, it refused to start. So a restore needs an outside yardstick, described under "How a restore is judged".

## Proposed targets

Loss and downtime for a failed central server were accepted by the owner on 2026-12-26 ([questions](PITANJA-BATCH-0010.md)); the other rows are proposals. "Loss" for shops assumes [STORE-OFFLINE.md](STORE-OFFLINE.md).

| Event | Loss, office | Loss, shop sales | Office works again |
|---|---|---|---|
| Central server fails | Normally seconds, at most 5 min, **if the link to the other location was working**; otherwise since the link failed | None | Entry of lost work within 1 hour in working time; normal work after the check of totals, the same day |
| Main location destroyed | The same | None | Within 4 hours; longer if the VPN hub was there and has no substitute |
| Both servers lost, backup machine survives | At most 5 min, with the same condition | None | 1 to 2 working days |
| Both servers and backup machine lost or encrypted | Up to 24 hours, if that day's unchangeable copy succeeded | None, if the shop nodes survive | 1 to 2 working days |
| Wrong deletion by a person | Only the wrong step, taken back from a restored copy beside the live system | None | No interruption |

Shops keep selling during all of this, but not without end: the limit is 24 hours (owner's decision, 2026-12-26). A repair of one or two working days, longer over a weekend, needs one or more extensions by the owner. Nobody else may give them (owner's decision, the same day): if the owner cannot be reached, the shops stop new sales after 24 hours.

"Entry of lost work" is step 8 of the recovery mode below, "normal work" step 10. A second log copy on a separate device at the main location would cover a dead server during a failed link; it is cheap and recommended (PROPOSED).

These are design goals. They become promises only after a rehearsal on the real hardware.

## What is copied

| Data | How | Where |
|---|---|---|
| Central database | Full copy nightly, change log continuously, second server | Second server and backup machine at the other location, unchangeable copy |
| Documents and PDF files | With the database copy; the database keeps the hash of each file | The same |
| Audit seals | Every few minutes ([IDENTITY-ACCESS-AUDIT.md](IDENTITY-ACCESS-AUDIT.md)) | Backup machine, daily by e-mail |
| Shop journals | Continuous upload, copy inside the shop | Centre, second computer in the shop |
| Unsent fiscal receipts | The L-PFR's own duty; readout by the vendor's method | See SECURITY-ELEMENT.md in PR 7 |
| Program versions and settings | Every released version with its configuration, without secrets | Release archive |
| Keys and passwords | Password vault, exported on paper to a safe | Never in the same place as the backups they open |

**Schedule (PROPOSED):** change log at most 5 minutes behind; full copy every night, kept 35 days; month-end copies for 13 months; year-end copies for the legal period. One unchangeable or offline copy **every day**, because the 24-hour target rests on it, also kept 35 days.

**Archive.** Old backups are not an archive: after ten years nobody may be able to open them. The year-end copy therefore also includes an export in plain text with a description of the fields.

## What the law adds

Read on 2026-12-26 in the [text on Paragraf](https://www.paragraf.rs/propisi/zakon-o-racunovodstvu-2020.html), "Sl. glasnik RS" 73/2019 and 44/2021. Accountant or lawyer confirms the interpretation and later changes.

| Rule | Source | Label |
|---|---|---|
| Documents kept electronically need protection against change and deletion **and a reserve database at another location** | Accounting Act, Art. 28 | VERIFIED |
| Journal and general ledger 10 years, subsidiary ledgers 5, source documents 5, payroll lists permanently, financial statements 20 | Art. 28 | VERIFIED |
| Books on a computer: the application program is kept too. Only when its function cannot be ensured for technical reasons, the data in clear text with a description of the fields | Art. 28 | VERIFIED |
| Periods run from the last day of the business year; for subsidiary ledgers from their closing | Art. 28 | VERIFIED |
| VAT records until the right to assess VAT expires; longer for buildings | VAT Act, Art. 47 | VERIFIED |
| Ability to restore availability of personal data, and regular testing of protection | Personal Data Protection Act, Art. 50 | VERIFIED |
| Report of a personal data breach to the Commissioner within 72 hours where possible, if there is a risk to people | Art. 52 | VERIFIED |

So the second location is not only a recommendation. Other laws may set longer periods (U-26).

## Protection of the backups themselves

- The backup machine **fetches** the data, for the log with `pg_receivewal` or Barman. The main server has no right to delete or change old copies. This way was not tested; the prototype pushed the log from the main server.
- **If the backup machine or the second server is unreachable, the main server keeps its log and its disk can fill up, which stops all work** ([documentation](https://www.postgresql.org/docs/18/warm-standby.html)). So the kept log has a limit (`max_slot_wal_keep_size`) and an early alert; after the limit is passed, the second server is built again. **If it was the backup machine that fell behind, its log now has a hole that nothing fills:** a new full copy is taken at once, and until it is finished only the state before the hole can be restored.
- It is not in the Windows domain, has its own accounts with a second sign-in factor, and is not reachable from workstations.
- At least one copy is offline or cannot be changed before its time.
- Copies are encrypted. Two people can reach the key, and the trial restore uses the stored key, so a lost key is noticed.
- Alerts: copy older than 24 h, change log or second server more than 5 min behind, trial restore failed, disk above 80%. A daily "all in order" message also shows when the alerting itself is dead.

## How a restore is judged

A server that starts proves nothing: it started with a missing log file and with a damaged data file. Three yardsticks are therefore kept **outside** the database, on the backup machine:

- a mark and a row with the time, written every 5 minutes (`pg_create_restore_point` and a small table);
- the name of the last log file received;
- nightly totals that belong exactly to a mark: number of documents, sum of stock, debit and credit, last journal number of each shop. Writes to these tables are held for a moment while the totals are computed and the mark is set, and the totals are stored outside. Without the hold, a document saved in between makes a good copy look wrong (reproduced in review); the hold itself was not tested.

| | Trial restore | Real restore |
|---|---|---|
| Replay to | The nightly mark, because the totals belong to it | The **end** of the log, not a mark, so that no work is thrown away. The unfinished last file must be included (`pg_receivewal` keeps it as `.partial`, and an ordinary restore command does not take it; to be rehearsed) |
| Before it | Check the full copy | Check the full copy, and that no log file is missing in the sequence and that the last one is the last one received |
| After it | Totals equal those stored | The newest time row is not older than the last one known outside. The position where replay ended equals the last position received. This proves that nothing **received** is missing. It does not prove that nothing was lost: work since the last row or during a failed link does not show |

**Trial restore**, automatic, weekly (PROPOSED), on a machine without a way to SEF, mail or shops:

1. Check the full copy with `pg_verifybackup` or the check of the tool. One changed bit was reported by it, while the server started anyway. It covers the full copy, not the log collected later.
2. Restore, reach the mark, compare the totals.
3. **Read everything once**, for example with `pg_dump`. In the test the damage showed only when the damaged table was read.
4. Check the audit seals.
5. Record the duration. That is the real recovery time.

Twice a year a person who did not write the procedure rehearses a full switch, including one shop.

## Recovery mode

Needed after a restore **and after a switch to the second server**, unless the switch was planned: the old server was stopped cleanly and the second one had reached the same position in the log. The database is older than the world outside: messages marked "to be sent" may have left, and numbers it considers free may be in use.

| Step | What |
|---|---|
| 1 | Old server off and disconnected. One named person leads and writes the times down |
| 2 | Restore or switch; note the last moment that is present |
| 3 | Withdraw all copies newer than the restored one; they are kept as evidence, never restored. Start in recovery mode, with a new series of audit seals. Nothing goes to SEF, eOtpremnica, bank or customers, **and nothing to the shops**: old prices, or users and nodes that were blocked meanwhile, must not come back |
| 4 | Shops send what is missing by themselves. No right moves between shops until all have reported |
| 5 | Look outside for what the database does not know: documents and answers in SEF and eOtpremnica, bank statements, sent mail |
| 6 | Every unsent message is searched at the receiver. Found: record it. **Not found: a person decides**, because an empty search in SEF proves nothing (PR 7) |
| 7 | **Office documents continue in a new number series**, or above the highest number found outside. Request IDs are new and never derived from document numbers |
| 8 | Only now does the office enter its lost work again |
| 9 | Review blocked users, node keys and prices, then open the way to the shops |
| 10 | Compare totals; somebody other than the database administrator compares the old audit seals with the copy outside and signs the note; the accountant agrees; normal work starts |
| 11 | Build the protection again: new full copy, new second server, log arriving at the backup machine. Until then one more failure means a restore |

## Failures and answers

| Failure | Answer |
|---|---|
| Disk in the server | RAID and spare disk; not a backup |
| Main server | Switch to the second server |
| Building | Second server at the other location; network access of shops must not depend on the lost building |
| Wrong deletion or wrong import | Restore beside the live system to the moment before, take back only what is needed |
| Bad program update | Return to the previous version. Database changes stay compatible with one version back; a copy is made before each update |
| Attacker encrypts servers | Clean machines, offline copy, new passwords and keys. Recovery mode |
| Silent damage in a copy | Trial restore, 35 days of older copies; shops keep events longer than that |
| Backup machine or its link fails | Work continues; alert; limit on the log kept by the main server. If the limit was passed: new full copy at once |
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
- "Server destroyed" was simulated by an immediate stop and by not reading its folder again. The operating system kept running, so a power failure may lose more than the test shows. The "cut link" was a stopped second server. The blocked save in the synchronous case was one save.
- Windows or Linux for the server is open (ADR-0005, U-11).
