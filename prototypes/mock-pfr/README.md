# Mock PFR and throwaway reference client

TASK-0005-007. Prototype for [PFR-PROTOCOL.md](../../docs/integrations/fiscalization/PFR-PROTOCOL.md), sections 4 to 13. **Not production code and not a basis for it.** Python 3 standard library only.

```
python -m unittest discover -s prototypes/mock-pfr
```

106 tests, about 15 seconds. The seeds are fixed, so a failure repeats.

| File | Content |
|---|---|
| `mock_pfr.py` | HTTP server on 127.0.0.1 and a free port. Its `ledger` is what the card really signed and serves as the truth for the tests |
| `pfr_client.py` | Checks before sending, state machine with one SQLite store per shop, recovery, manager's decisions, import, printing, daily check |
| `wire.py` | Loopback guard, exact decimal JSON |
| `support.py` | Test rig: kills and reopens the client, plays an honest manager, compares the ledger with the ERP **and with the documents that the test ordered** |
| `test_power_loss.py` | P-1 to P-10, advance closing, payment change after the Advance-Refund |
| `test_failures.py` | F-rows, card and PIN states, codes of section 7, transport rules, last number, payments, rates by reference time, matching of a receipt, late found receipts, daily check across tills and L-PFRs |
| `test_matrix_and_random.py` | Every fault with every lookup setting, every "not found" form with an always empty lookup, every crash moment, random sequences, clients broken on purpose |

## What it proves

- With a **sound product** (its journal and codes tell the truth), the state machine gives exactly one signature per operation in every tested combination. It never sends a `RequestId` twice. For that reason the `repeat` setting has no effect in the matrix and random tests; one test sends repeats directly to show what the three products do.
- With a **hostile product** (signs after the settling time, returns a rejection for a signed receipt, loses the journal, counter proof wrongly switched on) a second signature **can happen**. The extra number is then reported at the next status read, the next receipt or the daily check, and the late receipt can be attached to its sale before a new attempt.
- Nothing is lost: every operation is shown as open until its receipt is stored.
- The tests notice defects: five broken clients (blind resend, empty lookup taken as proof, timeout taken as "not sent", hidden unknown state, ignored gaps) are part of the suite and must fail.

## What it cannot prove

- That the same sale typed again under a new key is found. The daily check compares type, total, items and buyer; other items or a longer delay escape it.
- That the real PFR behaves like this. The mock is **our reading**: response fields, paths and some codes come from the official test instruction of 2021, status fields and limits from vendors. The official protocol pages are withdrawn.
- Anything about a real card, reader, driver, V-PFR, printer, time limits or approval.
- Durability against a real power cut. A crash is an exception at a named point; the matrix runs with a non-durable store. Only `test_power_loss.py` uses the durable setting.
- That a real manager decides correctly. The test manager reads the L-PFR journal without mistakes.
- That a person can match a receipt to a sale. No field of a receipt carries our key; the test rig tells the mock the owner of each `RequestId`, and the test manager sees it.

## Not covered

F-04 (V-PFR), F-07 and F-13 only in part, daily checks 4 to 6, `environment-parameters` contents, 48 hours offline, copies and training, field limits and `totalAmount` = quantity x price, dropping a closing whose Advance-Refund was cancelled, one Advance-Refund used by two final receipts, `decide_exists` with a dead device (it needs a readable last number), whether a spare L-PFR shows the number of the card.

## Choices of the prototype

- `lastInvoiceNumber` is read as `UID-UID-n`; as a bare number only with `bare_number=True`. Missing means that nothing is sent. Empty or 0 counts as 0 only on a card registered with start 0, and never during recovery.
- The receipt type is checked by the two letters in `invoiceCounterExtension` (Serbian marks), the reference by its line in the journal.
- `invoiceNumber` carries a dummy ESIR number, never the operation key.
- Payments follow section 5: the amount due is lowered only by an Advance-Refund read from the store. A fully prepaid sale, and a refund or copy of a sale after an advance, are refused as open questions.
- A sale that refers to a receipt from before a rate change is refused.

## Safety

Server and client refuse everything except a literal loopback address, and names such as `localhost` too. No official address appears in the code. All JIDs, signatures and links are labelled dummies (`MOCK-SIGNATURE-NOT-VALID-…`, `mock.invalid`). Never point the client at a real PFR.
