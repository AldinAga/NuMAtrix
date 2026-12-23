# ADR-0009: Fiscalization and e-documents behind isolated adapters with an outbox

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
SEF, eOtpremnica and fiscal rules changed several times in 2026. The SEF technical instruction requires a caller-supplied `requestId`, and a repeated call with the same ID returns the original response, so retries are safe only if that ID is stored before sending.

## Decision
- Each authority has its own adapter with versioned mapping. The domain does not know external field names.
- Outgoing messages are stored in an outbox in the same transaction as the document, with a stable idempotency key.
- Raw requests and responses are archived unchanged. Status is reconciled daily.
- Fiscal receipt issuing is a synchronous state machine at the point of sale, because the customer waits for the receipt. An unknown outcome is resolved by querying the processor, never by blindly issuing again.

## Consequences
- A regulatory change touches one adapter.
- An operator needs a screen for stuck messages.

## Alternatives
Direct calls from the document screen: simpler, but a timeout leaves an unknown legal state.

## Validation
Fault injection in the official demo environments: disconnect before send, after send and before the response is stored.
