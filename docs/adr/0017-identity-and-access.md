# ADR-0017: Personal accounts in the ERP, permissions with place and limit

- Status: Accepted
- Date: 2026-12-26
- Decider: owner (approved 2026-12-26; buying equipment and going live are separate decisions)

## Context
The new system needs personal accounts and roles by function and premises (`SECURITY.md`). Whether the company has a Windows domain is `UNKNOWN`. Shops must be able to sign in without the centre (ADR-0020). Trying all six-digit PINs against a copied store would take about half an hour on 16 cores (calculated from the measured cost of one attempt).

## Decision
1. Accounts live in the ERP and are checked by the backend, or by the shop node for users of that shop. The account is separate from the method of proof, so Windows sign-in can be added.
2. A permission is an action with a place and a limit. Roles are editable sets of permissions. The default is refusal.
3. Password for all. A second factor for administration, payroll, payments, permission changes and every access from outside.
4. A PIN of six digits only on registered tills, after a password sign-in, for retail work only. This is a deliberate exception from NIST SP 800-63B-4. All check values in a shop node are bound to a hardware key, or a weaker substitute without TPM, and differ from those of the centre. The spare computer has its own, prepared in advance.
5. Risky steps need a second person. An approval is bound to the exact content.
6. The application's database account owns nothing. Emergency and support access is named, limited in time and recorded.

## Consequences
- Works in a shop without a domain and without the centre.
- We are responsible for password storage and recovery.
- An administrator of a running shop node can still test guesses through the hardware key.
- A user blocked at the centre can work in a shop for as long as it is disconnected, within the limits of ADR-0020.
- Small shops may have no second person; the owner must accept that exception.

## Alternatives
Windows sign-in only; a separate identity server or cloud service; shared accounts per till. See `docs/architecture/IDENTITY-ACCESS-AUDIT.md`.

## Validation
The owner's list of real roles and limits; TPM or a tested substitute on the shop computers; independent security test before the pilot.

## Later answers by the owner
2026-12-26, after acceptance; they narrow the decision and replace the last consequence above:
- No exception for a shop with one person. Nobody in a shop approves a refund or discount alone; the request goes to the director or a deputy.
- Only the owner switches permissions, per user, as a package or one by one.
