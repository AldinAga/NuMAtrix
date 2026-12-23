# Mock SEF and eOtpremnica with failure tests

TASK-0005-008. Throwaway prototype: Python standard library (run on 3.13, Linux), invented data, loopback only.
It is not an adapter and must not become one (ADR-0001, ADR-0009).

```
python -m unittest discover -s prototypes/mock-sef
```

| File | Content |
|---|---|
| `mock_server.py` | The authority. Every behaviour is marked `DOC` or `ASSUMED`; unknowns are in `SWITCHES` |
| `reference_client.py` | SQLite outbox, search before repeat, status sync, dispatch notes |
| `support.py` | Simulated crashes, `BlindClient` (broken on purpose), and the final checks |
| `test_sef.py`, `test_eotpremnica.py`, `test_random.py` | Named cases, and 60 random sequences with fixed seeds |

## What it shows
Within the mock, for every fault and crash point and every listed switch combination:

- One document gives one invoice, one active VAT record or one dispatch note; otherwise it ends in
  MANUAL, REFUSED, REJECTED or DISPUTED with an alert.
- A repeat uses the stored `requestId` and bytes. If SEF forgets the ID, the search still protects;
  if the search is blind, the ID still protects. If both fail at once, nothing does.
- Cancel and storno have no `requestId`: the client reads the state, then repeats if still allowed.
- Lost, repeated, reordered or forged callbacks change nothing that polling would not find.
- A deemed rejection of a dispatch note moves no stock.
- The checks work: `BlindClient` repeats under a new ID without searching and is caught.

## What it cannot show
- **How the real systems behave.** The mock is our reading of draft documents, parts of which were
  never read. A green run is no evidence about SEF or eOtpremnica; the demo environments must decide.
- Real UBL, field names, error codes, page sizes, limits. Documents here are tiny invented XML.
- Real power loss, disk failure, or two servers. A crash is an exception, and time is a virtual clock.
- Summer time. Dates use a fixed UTC+1.
- Callbacks over HTTP. They are handed to the client directly.
- Not built: Draft invoices, incoming invoices, credit notes, VAT corrections, dispatch events, paper
  notes, receipt advice, day feeds of eOtpremnica.

## Known limits of the design
- A request that the authority processes after the waiting time (`settle`, invented: 300 s) can double
  a VAT record, because that operation has no `requestId`. The client can only report it afterwards
  (`reconcile`). There is a test for exactly this.
- A worker that freezes between the lease check and the send can still send late. For invoices the
  `requestId` covers this; for VAT records nothing does, except reconciliation.
- The search reads every invoice of the period, because no search by number was found.
- Times (waiting, lease, 24 hours before a person decides) are placeholders, not recommendations.

## Safety
Mock and client accept only a literal loopback address, plain HTTP, no user part in the URL, no proxy
and no redirect. Names are refused, also `localhost`, so every official host is refused without a list.
