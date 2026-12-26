# ADR-0017: Personal accounts in the ERP, permissions with place and limit

- Status: Proposed
- Date: 2026-12-26
- Decider: owner

## Context
The new system needs personal accounts and roles by function and premises (`SECURITY.md`). Whether the company has a Windows domain is `UNKNOWN`. Shops must be able to sign in without the centre (ADR-0020). Trying all six-digit PINs against a copied store took a calculated 23 minutes on 16 cores (measured cost per attempt).

## Decision
1. Accounts live in the ERP and are checked by the backend, or by the shop node for users of that shop. The account is separate from the method of proof, so Windows sign-in can be added.
2. A permission is an action with a place and a limit. Roles are editable sets of permissions. The default is refusal.
3. Password for all. A second factor for administration, payroll, payments, permission changes and every access from outside.
4. A PIN of six digits only on registered tills, after a password sign-in, with a check value bound to a hardware key.
5. Risky steps need a second person. An approval is bound to the exact content.
6. The application's database account owns nothing. Emergency and support access is named, limited in time and recorded.

## Consequences
- Works in a shop without a domain and without the centre.
- We are responsible for password storage and recovery.
- A user blocked at the centre can work in a disconnected shop until the time limit.
- Small shops may have no second person; the owner must accept that exception.

## Alternatives
Windows sign-in only; a separate identity server or cloud service; shared accounts per till. See `docs/architecture/IDENTITY-ACCESS-AUDIT.md`.

## Validation
The owner's list of real roles and limits; TPM or a tested substitute on the shop computers; independent security test before the pilot.
