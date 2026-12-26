# ADR-0009: Fiscalization and e-documents behind isolated adapters with an outbox

- Status: Proposed
- Date: 2026-12-23, amended before a decision 2026-12-26 (TASK-0014-003)
- Decider: owner

## Context
SEF, eOtpremnica and fiscal rules changed several times in 2026. For **invoice uploads**, the SEF technical instruction requires a caller-supplied `requestId`, and a repeated call with the same ID returns the original response. Storing that ID before sending is necessary but not sufficient: its lifetime is not published, the VAT record, cancel and storno operations have no such ID, and no official text says what eOtpremnica or a fiscal processor does with a repeated request ([specifications](../integrations/PITANJA-ZA-POTVRDU.md)).

## Decision
- Each authority has its own adapter with versioned mapping. The domain does not know external field names.
- Outgoing SEF and eOtpremnica messages are stored in an outbox in the same transaction as the document, with a stable idempotency key where the authority offers one.
- After an unclear outcome the adapter waits, then searches or reads the state at the authority. An empty search is **not** proof that the document does not exist. If the search fails or is incomplete, the adapter waits and does not send. It may repeat only under the safeguard that the specification names for that operation:
  - SEF invoice upload: the same bytes with the same stored `requestId`.
  - eOtpremnica: the same bytes, `requestId` and document number. The document number is the safeguard, because the effect of a repeated `requestId` is `UNKNOWN`. An event only if the state still allows it.
  - SEF cancel, storno or acceptance: only if the state read is unchanged and still allows it.
  - SEF VAT record: the same record number after a new search. An individual record has no safeguard at the authority, so a duplicate is found only by the daily reconciliation.
- After a refused repeat the adapter searches again and adopts our own document if it is found. A refusal that the search does not explain, or an expired age limit, goes to a person.
- Raw requests and responses are archived unchanged. Status is reconciled daily.
- A fiscal receipt does not go through the outbox. Issuing is a synchronous state machine at the point of sale, because the customer waits for the receipt. The same request is never sent twice: an unknown outcome is resolved by querying the processor and otherwise by a person. A new attempt with a new `RequestId` is allowed only after it is established that the previous one was not signed.

## Consequences
- A regulatory change touches one adapter.
- An operator needs a screen for stuck messages.

## Alternatives
Direct calls from the document screen: simpler, but a timeout leaves an unknown legal state.

## Validation
Fault injection in the official demo environments, never in production: disconnect before send, after send and before the response is stored; repeated `requestId`; search directly after a lost answer. Local tests against a simulated authority exist ([BATCH-0005](../batches/BATCH-0005-REPORT.md)); the demo environments have not been used.
