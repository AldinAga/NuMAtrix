# Mock SEF and eOtpremnica with failure tests

TASK-0005-008, aligned with the specifications of TASK-0005-004 and TASK-0005-005 after the originals were read. Throwaway prototype: Python standard library (run on 3.13, Linux), invented data, loopback only.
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

**The limit of the whole approach:** a repeat is protected by the `requestId` memory of SEF and by the search. If SEF has
forgotten the ID *and* the search does not show the first invoice, nothing prevents a second one. Only `reconcile` finds it.

## What it shows
Within the mock, for the named faults and crash points. The invoice tests run them with the 16 combinations of four
switches (ID memory, its scope, duplicate numbers, search delay), the dispatch note tests with 12 or 24 combinations of
theirs. The other switches are set in single tests and mixed at random in 60 fixed sequences. Not every combination runs.

- One document gives one invoice, one active VAT record or one dispatch note; otherwise it ends in
  MANUAL, REFUSED, REJECTED or DISPUTED with an alert.
- A repeat uses the stored `requestId` and bytes. If SEF forgets the ID, the search still protects;
  if the search is blind, the ID still protects.
- REFUSED, which allows a new `requestId`, needs a known validation code and no earlier unclear attempt. Any other
  4xx is unclear, also 401 and 429. A refused repeat that the search cannot explain goes to a person.
- One unreadable invoice does not stop the others, and a storno is not repeated for ever:
  a day after the request it goes to a person, also if it could never be sent, except while SEF keeps answering 429.
- Cancel and storno have no `requestId`: the client reads the state, then repeats if still allowed.
- Lost, repeated, reordered or forged callbacks change nothing that polling would not find.
- A 401 on `subscribe` does not stop invoices; a send error after three hours in Sending raises an alert.
- A dispatch note is REJECTED, which allows a new one, only if every submission has its own failed result.
  Otherwise it is MANUAL, because an earlier attempt may still succeed.
- An automatic receipt advice, or a cancellation that the system or a person in the portal made, raises an
  alert and moves no stock.
- For a dispatch note every sent XML is kept; the one that succeeded is the valid content.
- The checks work: `BlindClient` repeats under a new ID without searching and is caught.

## What it cannot show
- **How the real systems behave.** `DOC` means that an official text says so, not that anyone saw it.
  A green run is no evidence about SEF or eOtpremnica; the demo environments must decide.
- Real UBL, the form of error answers, HTTP codes, limits. Documents are tiny invented XML, pages hold 2 rows.
- Real power loss, disk failure, or two servers. A crash is an exception, and time is a virtual clock.
- Summer time. Dates use a fixed UTC+1.
- Callbacks over HTTP. They are handed to the client directly.
- Not built, SEF: Draft invoices, incoming invoices, credit notes, advances, fiscal receipt references, individual
  and input VAT records, preliminary return, quarters.
- Not built, eOtpremnica: operations O3 (partner check) and O6 to O10 (receipt advice, events, validator, webhook,
  hologram), customer and carrier feeds, a buyer's own receipt advice with partial or rejected quantities, the 30 day
  rejection of a receipt advice, seizure, dispatch events and times, paper notes. F6 is tested without the paper note.

## Known limits of the design
- A first request that SEF processes late cannot double a **collective** VAT record: SEF allows one per
  period. Individual records have neither this check nor a `requestId`; there only reconciliation helps.
- A worker that freezes between the lease check and the send can still send late. `requestId` covers
  invoices, the period check covers collective records.
- No search by number exists, so the search opens the UBL of every invoice in the period, each once.
- Times (waiting, lease, 24 hours before a person decides) are placeholders, not recommendations.

## Safety
Mock and client accept only a literal loopback address, plain HTTP, no user part in the URL, no proxy
and no redirect. Names are refused, also `localhost`, so every official host is refused without a list.
