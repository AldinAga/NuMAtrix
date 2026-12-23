# Mock PFR and throwaway reference client

TASK-0005-007. Prototype for [PFR-PROTOCOL.md](../../docs/integrations/fiscalization/PFR-PROTOCOL.md), sections 4, 7, 9, 11, 12 and 13. **Not production code and not a basis for it.** Python 3 standard library only.

```
python -m unittest discover -s prototypes/mock-pfr
```

67 tests, about 30 seconds. The seeds are fixed, so a failure repeats.

| File | Content |
|---|---|
| `mock_pfr.py` | HTTP server on 127.0.0.1 and a free port. Its `ledger` is what the card really signed and serves as the truth for the tests |
| `pfr_client.py` | State machine with a SQLite store, recovery, manager's decisions, printing, daily check |
| `wire.py` | Loopback guard, exact decimal JSON |
| `support.py` | Test rig: kills and reopens the client, plays an honest manager, compares the ERP with the ledger |
| `test_power_loss.py` | P-1 to P-10, advance closing |
| `test_failures.py` | F-rows, card and PIN states, codes of section 7, transport rules |
| `test_matrix_and_random.py` | All combinations of settings and faults, random sequences, clients broken on purpose |

## What it proves

- With a **sound product** (its journal and codes tell the truth), the state machine gives exactly one signature per operation in every tested combination. It never sends a `RequestId` twice, so all three answers to a repeated one are harmless.
- With a **hostile product** (signs after the settling time, returns a rejection for a signed receipt, loses the journal, counter proof wrongly switched on) a second signature **can happen**. The extra number is then reported at the next status read, the next receipt or the daily check.
- Nothing is lost: every operation is shown as open until its receipt is stored.
- The tests notice defects: five broken clients (blind resend, empty lookup taken as proof, timeout taken as "not sent", hidden unknown state, ignored gaps) are part of the suite and must fail.

## What it cannot prove

- That the real PFR behaves like this. The mock is **our reading** of documents that are partly `REPORTED`; the official protocol pages were not readable.
- Anything about a real card, reader, driver, V-PFR, printer, time limits or approval.
- Durability against a real power cut. A crash is an exception at a named point; the matrix runs with a non-durable store. Only `test_power_loss.py` uses the durable setting.
- That a real manager decides correctly. The test manager reads the L-PFR journal without mistakes.
- That a second signature is noticed when `lastInvoiceNumber` is missing **and** no later receipt is issued on that element.

## Not covered

F-04 (V-PFR), F-07 and F-13 only in part, daily checks 4 to 6, `environment-parameters` contents, 48 hours offline, copies, training and proforma.

## Readings chosen where the specification is silent

- `lastInvoiceNumber` may be a bare number or `requested-signed-number`; both are accepted.
- The receipt type is compared through invented `MOCK-` lines in the journal, because section 6 lists no field for it.
- An unsent intent can be `CANCELLED`. A cancelled final receipt of an advance closing stays owed.
- If the counter moved by more than one during an attempt, it goes to `HUMAN_REVIEW`, not to `SIGNED_NOT_RECOVERED`.
- `CHECK_REJECT` becomes `UNKNOWN` after a restart, like `SENDING`.

## Safety

Server and client refuse everything except a literal loopback address, and names such as `localhost` too. No official address appears in the code. All JIDs, signatures and links are labelled dummies (`MOCK-SIGNATURE-NOT-VALID-…`, `mock.invalid`). Never point the client at a real PFR.
