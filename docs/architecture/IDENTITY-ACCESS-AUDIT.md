# Sign-in, permissions and audit trail

**TASK-0010-001. Status: accepted by the owner on 2026-12-26**, except details marked `PROPOSED`. Decision records: [ADR-0017](../adr/0017-identity-and-access.md), [ADR-0018](../adr/0018-audit-trail.md). Builds on the requirements in [SECURITY.md](../../SECURITY.md). Windows versions are unknown (U-17). Real job roles, limits, a Windows domain and TPM chips are unknown too; they are asked in the [questions](PITANJA-BATCH-0010.md) and proposed for `UNKNOWN-DATA.md`.

## Recommendation

1. **Personal accounts in the ERP itself**, checked by the central backend. No shared accounts, no separate identity server for now.
2. **Permission = action + place + limit.** Example: "approve a discount, shop 3, up to 10%". Roles are only named sets of permissions that the company can change.
3. **A short PIN only on a registered till**, and its check value is bound to a key in the hardware of that shop's computer, or to a weaker substitute where there is none. Without this a PIN protects nothing after a theft.
4. **Every business change writes its audit row in the same transaction.** The application's database account can only add rows, cannot choose their time, and cannot post a document without one. In the test any audit row for that document in the same transaction was enough; the real schema must ask for the action `post`.
5. **Audit rows are sealed in blocks every few minutes, and the seals go to a place that the database administrator cannot reach.** Without the second half the first one is worth little.

## Sign-in options

| | Option | For | Against | Judgement |
|---|---|---|---|---|
| **A** | **Accounts in the ERP** | Works in shops without a domain and without the centre; same for every customer of the product | We carry the responsibility for password storage and recovery | **Start here** |
| B | Windows sign-in (Active Directory) | One password, central blocking | Unknown whether there is a domain; a till used by several people would need a change of Windows user | Later, as an additional method for offices |
| C | Separate identity server or cloud service | Ready second factor and policies | Another critical server, or dependence on internet | Not justified for one company |

The account is separate from the method of proof, so B or C can be added without changing permissions.

## How people sign in

| Place | Method | Notes |
|---|---|---|
| Office, warehouse | Password | Second factor for the roles in the next row |
| Administrator, payroll, payments, permission changes, any access from outside | Password + second factor (code app or security key) | Every time from outside; otherwise once a day |
| Till | First sign-in of the day with password; then fast change of user with a 6-digit PIN | Only on a registered computer. The screen locks after a few minutes, the open sale stays |
| Service, for example the worker or a shop node | Its own key | No person can sign in with it |

Rules, from [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b/authenticators) and [OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html); they are good practice, not Serbian law:

- Password at least 15 characters when it is the only proof, 8 with a second factor. A phrase is fine. Known leaked passwords are refused.
- No forced periodic change; change after suspicion.
- Storage: Argon2id, at least 19 MiB, 2 passes, plus a key kept outside the database. Argon2id for .NET needs an external library (HYPOTHESIS, check before building); PBKDF2-HMAC-SHA256 with 600,000 rounds is the fallback.
- PIN: 5 wrong attempts, then the password is required (PROPOSED). Wrong attempts are counted in the shop node, not in the till program. **This PIN is a deliberate exception from NIST**, which would treat a PIN checked by a server as a too short password. It is accepted for the speed at a till, with these limits: registered computer only, after a password sign-in of the same day, few attempts, retail permissions only, never for administration, payroll or payments.
- A new or forgotten password is set through a one-time code from the manager or administrator, who never learns the password. The code itself could be misused by the person who gives it. So each issue is recorded and reported to the user by another way, and the issuer cannot approve steps of that user until the user has confirmed to a third person.
- ACIS passwords are not migrated. Every user gets a new account.

### Why the PIN needs a key in the hardware

Measured in [`pin-cost.txt`](../../prototypes/resilience/results/pin-cost.txt) with Argon2id at the OWASP minimum, 28 ms per attempt on this machine. Somebody who has copied the database of a shop could try:

| | One processor core | 16 cores (calculated) |
|---|---|---|
| All 4-digit PINs | 4.7 minutes | 17 seconds |
| All 6-digit PINs | 7.8 hours | 29 minutes |

Graphics cards were not considered and may be faster. A slower hash (165 ms) moves this only to 2.9 hours for six digits on 16 cores. So **every** check value in the node, for passwords as well as PINs, is additionally computed with a key in the TPM chip of the node. A copied file is then useless without that computer. The node gets its own check values, not those of the centre, so stolen check values cannot be tried at the centre. A password that somebody learned in another way still works there, which is why sensitive roles need a second factor. If a computer has no TPM, Windows can bind the key to the service account, which helps after the theft of a disk only if the disk is encrypted; binding it to the whole computer is not enough, because [any user of that computer can then decrypt it](https://learn.microsoft.com/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata). What remains: a person with administrator rights on the **running** node can act as its service account, let the chip test guesses and go around the limit of 5 attempts. This cannot be prevented, only made harder: the disk is encrypted, shop staff have no administrator rights, and after a theft the centre blocks the node and all users of that shop change password and PIN.

### Without the centre

The node keeps check values only for users of its shop. New sales are possible up to the limit in [STORE-OFFLINE.md](STORE-OFFLINE.md), 24 hours. Owed work may be finished later, and the owner can extend the time. **A user blocked at the centre can continue in a shop without a link for as long as the shop is without it.** The manager can block a user locally at once, and after the 24 hours finishing work needs a manager.

**The spare computer has its own key and its own check values**, prepared while it is connected: the check values of the failed node are useless on it. A user gets them at the first sign-in after the spare was set up or the password was changed. Without this nobody could sign in on the spare; the takeover rehearsal must check it. Changed passwords and blocked users reach the spare too, and at a takeover it shows how old its list of users is.

## Permissions

| Part | Examples |
|---|---|
| Action | `sale.create`, `refund.approve`, `price.change`, `document.cancel`, `payroll.read`, `user.manage` |
| Place | One premises, a group, the company |
| Limit | Discount %, refund amount, how many days back, own documents only |

- The backend or the shop node checks every call. A hidden button is not protection.
- No permission means refused. There is no "all rights" role in daily use.
- Blocking a user takes effect at once at the centre: sessions are kept on the server.
- Seeing purchase prices, margins, payroll and personal data are separate permissions.
- Exports to a file and mass printing are separate permissions and are recorded.

### Starting roles

`HYPOTHESIS`: typical for this kind of company, not taken from NUMANOVIĆ. The owner accepted this list as a starting point on 2026-12-26; the real jobs are checked with the staff.

| Role | May | May not |
|---|---|---|
| Cashier, salesperson | Sale, order, advance, small discount | Approve own refund or larger discount, see purchase prices |
| Shop manager | Refund, larger discount, cash count, block a user of the shop | Change prices, work of another shop |
| Warehouse worker | Receipt, issue, count | See values, approve own difference |
| Purchasing | Orders, supplier prices | Pay a supplier |
| Wholesale | Quotes, invoices, within credit limit | Raise the limit |
| Price manager | Price lists, promotions | Sell |
| Accountant | Posting, books, SEF, period closing | Manage users |
| Payroll | Payroll and staff data | Other finance |
| Director | See everything except payroll details if so decided, approve | Technical administration |
| Administrator | Users, devices, settings | Business documents, payroll contents |

### Two people for risky steps

The system refuses when both steps are done by the same person, or asks for an approval. In a small shop the second person may be missing; then the step is allowed up to an amount, and it goes to a daily list for the owner (accepted on 2026-12-26; the amount is open).

| Step 1 | Step 2 |
|---|---|
| Enter a stocktaking difference | Approve it |
| Change a supplier's bank account | Pay that supplier |
| Refund in cash above the limit | Approve |
| Give a permission | Confirm, for administrator, payroll and payment permissions |
| Open a closed period | Approve |
| Decide an unclear fiscal receipt | Review in the daily check (PR 7, section 12) |

An approval is bound to the exact content, once. If the amount changes afterwards, it no longer applies. The manager approves with their own PIN or from their own workplace; they never tell it to the cashier.

### Exceptional access

- **Emergency account:** two, passwords in sealed envelopes in different places. Every use raises an alert.
- **Outside support:** named person, time limit, approval by the company, recorded. No permanent access.
- **Database administrator:** a separate person's account, not used for daily work. The application uses an account that owns nothing; changes of structure use another one.

## Audit trail

| Kind | What | When written |
|---|---|---|
| Business | Create, change, post, cancel, approve, print a copy; old and new value; reason where required | Same transaction as the change |
| Security | Sign-in, refusal, wrong PIN, permission and device changes, emergency account | Separately, so that it survives when the business step is rolled back |
| Reading | Payroll, personal documents, exports. Not ordinary screens | On opening |
| Direct database access | Session of a person with administrator rights | Server log, sent to the backup machine |

Each row: time from the server, user, approving user, workplace, premises, action, document, old and new value, reason, program version, and for shop events the journal number. **Never** passwords, PIN, PAC, keys, or full identity document numbers. People and customers appear by ID. An ID is still personal data, and old and new values can contain a name, address or bank account. Personal values are therefore kept in a separate, erasable record. The sealed row keeps a reference and a digest of the value with a random addition that is stored in the erasable record: a changed value is noticed, and after erasure the seal still holds. Each erasure is itself an audit row with the name of the person who approved it. **Bank accounts of companies stay in the trail in full**, because a changed account is the most expensive fraud. What must be erased and what must be kept is a question for the lawyer.

Posted documents are never changed or deleted, only cancelled by a new document. The Accounting Act requires software that supports internal control and prevents deletion of posted changes (Art. 8), and books kept as an unchangeable record with the order of entry visible (Art. 13). VERIFIED, [text](https://www.paragraf.rs/propisi/zakon-o-racunovodstvu-2020.html) read on 2026-12-26.

### What was tested

[`audit.txt`](../../prototypes/resilience/results/audit.txt), PostgreSQL 18.7, invented data.

| Attempt | Result |
|---|---|
| Application account changes, deletes, empties or reads the audit; changes or deletes a posted document; switches protection off; posts without an audit row; sets the time or transaction of an audit row | Refused, all ten attempts |
| Application account writes **another person's name** into a new row | **Possible.** The database trusts the backend to say who acted |
| Administrator changes, deletes or rearranges a sealed row, or moves the border of a seal to insert an invented row | Noticed by the seals |
| Administrator deletes the last block with its seal, or recalculates all seals | **Not noticed inside the database.** Noticed by the copy of the seals in another place |
| Administrator deletes a row that is not sealed yet | **Not noticed** |
| Row written early, committed after the seal | A simple sealer raised a false alarm and left a row unsealed. A sealer that waits for open transactions did not |
| One forgotten open transaction | Blocks sealing: finished rows stay unsealed |

**Why blocks and not a chain over every row.** In the test both had about the same speed, if the link to the previous row is written as the last step (1,085 postings per second, against 1,111 without the link). With the link written early in the transaction the speed fell to 153, because all postings wait in one line. A chain protects against an administrator no better: it can be recalculated just like seals, so the copy outside is needed anyway. Blocks do not put a common lock into every posting, where one badly ordered step would slow the whole company. This is a preference, not a proof.

**Rules that follow:**

- Seal every 5 minutes, also when there is nothing to seal. A missing seal is then an alarm, not a quiet period. The **backup machine** raises it, because whoever stops the sealer can also stop an alarm beside it.
- A time limit for open transactions, and an alarm when unsealed rows are older than 10 minutes.
- A seal contains the mark of its series, its number, borders, number of rows, the digest and the previous seal, and all of it is stored outside. The copy goes to the backup machine at once, and once a day by e-mail to the owner and one more person.
- **The administrator of the database is not the administrator of the backup machine.** If one person has both, only the daily e-mail remains, and the unprotected time is a day instead of minutes. A small company may have to accept this; then it should be known.
- After a restore, an unplanned switch to the second server, or a move to a new server, numbers can repeat and the last seals may differ for an honest reason. A new series then begins before the first new entry. Its first seal contains the last valid seal of the old one. Somebody other than the database administrator compares the old series with the copy outside and signs the note. This restart was not tested.
- Rows with different keeping periods have separate tables and separate series of seals. Only whole expired blocks are deleted, their seals stay, and the deletion is recorded. Otherwise honest cleaning would look like tampering.

**What seals do not show:** a false entry made through the program by an authorised user, or by a backend that has been taken over. For that there are approvals, reviews and the protection of the server itself.

### Events from a shop without a link

Events of 24 hours, or more if extended, lie on a computer in the shop. The number and hash in the journal show damage and gaps, but **a person with administrator rights on that computer can rewrite the journal and recalculate it** before the upload. Independent evidence is the second copy in the shop, if another person controls it, and above all the receipt numbers of the fiscal card, which must match without gaps. Therefore the node sends its last hash to the centre with every contact, and events without a receipt, such as a cancelled draft, a cash difference or a manager's approval, are marked as "made without a link" for later review.

### Keeping and reading

| Subject | Proposal |
|---|---|
| Business trail | As long as the document it describes: at least 10 years for the general ledger (Art. 28), payroll lists permanently |
| Security and reading trail | 12 months, then deleted. No legal period was found in the texts read; lawyer |
| Who reads | Owner and internal control. An administrator sees the security trail, not payroll values |
| Staff | Must know what is recorded and why. Lawyer prepares the notice |

## Law on information security

The Information Security Act ("Sl. glasnik RS" 91/2025) lists the covered activities in Art. 5 and 6. The parts read name production of machines, electrical equipment, vehicles, food and others, but not furniture or its trade. A ministry may add single companies, and a government decree sets the criteria. **HYPOTHESIS: NUMANOVIĆ is not covered.** Lawyer confirms, also for other customers of the product.

## Not covered

Physical security, workstation protection, mail, the present state of ACIS, and a penetration test of the finished product. Concrete findings about the company's systems do not belong in this public repository.
