# Sign-in, permissions and audit trail

**TASK-0010-001. Status: PROPOSED.** Decision records: [ADR-0017](../adr/0017-identity-and-access.md), [ADR-0018](../adr/0018-audit-trail.md). Builds on the requirements in [SECURITY.md](../../SECURITY.md). Real job roles, limits and Windows versions are unknown (U-17 and the [questions](PITANJA-BATCH-0010.md)).

## Recommendation

1. **Personal accounts in the ERP itself**, checked by the central backend. No shared accounts, no separate identity server for now.
2. **Permission = action + place + limit.** Example: "approve a discount, shop 3, up to 10%". Roles are only named sets of permissions that the company can change.
3. **A short PIN only on a registered till**, and its check value is bound to a key that cannot be copied from that shop's computer. Without this a PIN protects nothing after a theft.
4. **Every business change writes its audit row in the same transaction.** The application's database account cannot change or delete audit rows.
5. **Audit rows are sealed in blocks every few minutes, and the seals go to another place.** Linking every row to the previous one was rejected: it cut the number of postings to about one seventh.

## Sign-in options

| | Option | For | Against | Judgement |
|---|---|---|---|---|
| **A** | **Accounts in the ERP** | Works in shops without a domain and without the centre; same for every customer of the product | We carry the responsibility for password storage and recovery | **Start here** |
| B | Windows sign-in (Active Directory) | One password, central blocking | Unknown whether there is a domain; tills often share one Windows user | Later, as an additional method for offices |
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
- No forced periodic change (PROPOSED); change after suspicion.
- Storage: Argon2id, at least 19 MiB, 2 passes, plus a key kept outside the database. Argon2id for .NET needs an external library (HYPOTHESIS, check before building); PBKDF2 with 600,000 rounds is the fallback.
- PIN: 5 wrong attempts, then the password is required. NIST allows at most 10. Wrong attempts are counted in the shop node, not in the till program.
- A new or forgotten password is set through a one-time code from the manager or administrator, who never learns the password.
- ACIS passwords are not migrated. Every user gets a new account.

### Why the PIN needs a key in the hardware

Measured in [`pin-cost.txt`](../../prototypes/resilience/results/pin-cost.txt) with Argon2id at the OWASP minimum, 22 ms per attempt on this machine. Somebody who has copied the database of a shop could try:

| | One processor core | 16 cores (calculated) |
|---|---|---|
| All 4-digit PINs | 3.7 minutes | 14 seconds |
| All 6-digit PINs | 6.1 hours | 23 minutes |

A slower hash (155 ms) moves this only to 2.7 hours for six digits on 16 cores. So the check value is additionally computed with a key in the TPM chip of the node. A copied file is then useless without that computer. If a computer has no TPM, Windows can bind the key to the service account; binding it to the whole computer is not enough, because [any user of that computer can then decrypt it](https://learn.microsoft.com/windows/win32/api/dpapi/nf-dpapi-cryptprotectdata). A stolen **running** node still needs disk encryption and blocking of its key at the centre.

### Without the centre

The node keeps check values only for users of its shop. It accepts them up to the limit in [STORE-OFFLINE.md](STORE-OFFLINE.md), proposed 72 hours. **A user blocked at the centre can continue in a shop without a link until then.** The manager can block a user locally at once.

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

`HYPOTHESIS`: typical for this kind of company, not taken from NUMANOVIĆ. The owner names the real ones.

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

The system refuses when both steps are done by the same person, or asks for an approval. In a small shop the second person may be missing; then the step is allowed only if the owner agrees in advance, and it goes to a daily list.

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

Each row: time from the server, user, approving user, workplace, premises, action, document, old and new value, reason, program version, and for shop events the journal number. **Never** passwords, PIN, PAC, keys, or full identity document numbers. People and customers appear by ID, so that a later deletion of personal data does not need to change the trail.

Posted documents are never changed or deleted, only cancelled by a new document. The Accounting Act requires software that supports internal control and prevents deletion of posted changes (Art. 8), and books kept as an unchangeable record with the order of entry visible (Art. 13). VERIFIED, [text](https://www.paragraf.rs/propisi/zakon-o-racunovodstvu-2020.html) read on 2026-12-26.

### What was tested

[`audit.txt`](../../prototypes/resilience/results/audit.txt), PostgreSQL 18.7, invented data.

| Attempt | Result |
|---|---|
| Application account changes, deletes or empties the audit, changes a posted document, or switches the protection off | Refused, all seven attempts |
| Database administrator changes or deletes one sealed row | Noticed by the seal |
| Administrator deletes the last block with its seal, or recalculates all seals | **Not noticed inside the database.** Noticed by the copy of the seals in another place |
| Administrator deletes a row that is not sealed yet | **Not noticed** |
| Row written early, committed after the seal | A simple sealer raised a false alarm. A sealer that waits for open transactions did not |

| Speed, 8 postings at once | Postings per second |
|---|---|
| Without audit | 1,211 |
| Audit row in the same transaction | 1,099 |
| Each row linked to the previous one | 152 |

The absolute numbers belong to this machine and an artificial posting. The cause is general: linked rows force all postings to wait in one line.

**Consequences:** seal every 5 minutes, only finished transactions. Send each seal to the backup machine, and once a day by e-mail to the owner and one more person. What remains is a window of a few minutes for a person with full database rights; their sessions are therefore logged on another machine. Sealing does not show a false entry made through the program by an authorised user. For that there are approvals and reviews.

The sealer uses transaction numbers of the server. After moving the data into a **new** server by export and import they start again, so the old series is closed and a new one begins.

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
