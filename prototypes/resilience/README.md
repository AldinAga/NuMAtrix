# Resilience checks

TASK-0010-004. Throwaway prototypes for BATCH-0010. **Not production code and not a basis for it.** Invented data, loopback only.

| File | Question | Result |
|---|---|---|
| `store_sync.py`, `test_store_sync.py` | Can a shop work alone and be reconciled without loss or double use, also when the centre is restored to an older copy or the shop's computer is replaced? | [store-sync.txt](results/store-sync.txt) |
| `mutate.py` | Do these tests notice when one of 27 rules is removed? | The same file, at the end |
| `pin_cost.py` | What does a PIN protect when the shop's store is copied? | [pin-cost.txt](results/pin-cost.txt) |
| `audit_check.py` | Who can change the audit trail unnoticed, and what does it cost? | [audit.txt](results/audit.txt) |
| `loss_window.py` | What is lost when the main database server disappears, and which damage does a restore hide? | [loss-window.txt](results/loss-window.txt) |

## Run

```bash
cd prototypes/resilience
python -m unittest test_store_sync          # standard library only, about 15 seconds
python mutate.py                            # about half a minute
pip install "psycopg[binary]" argon2-cffi
python pin_cost.py                          # about half a minute
export PGBIN=/path/to/postgresql18/bin      # the next two create their own servers in a temporary folder and delete them
python audit_check.py                       # about a minute
python loss_window.py                       # about a minute
```

`audit_check.py` and `loss_window.py` need Linux. As root they start PostgreSQL as the system user `postgres` (`PGTESTUSER` changes that). They use ports 54411, 54421 and 54422.

Measured on 2026-12-26: 4 shared processors, 15 GB memory, Python 3.13, PostgreSQL 18.7 from conda-forge, argon2-cffi 25.1.0.

## What it cannot prove

- Crashes are simulated: cut calls, immediate stops, replaced files. No real power cut, and `store_sync.py` runs with `synchronous=OFF`.
- `store_sync.py` is a model with sales, advances, use of a right, an open attempt and the transfer of a right. It has no prices, stock, taxes or real fiscal states, and one fiscal card per shop. "Looking up missing receipts" is done by the test, which knows the truth and makes no mistakes.
- In the random runs a shop and the centre may fail together, but the next disaster waits until that recovery is finished, and no fiscal attempt is open. Open attempts have only hand-written tests. The card is compared when a node starts, not before every receipt as the design asks. Two nodes active at the same time are not tested.
- The mutation check shows that the tests notice each rule somewhere, not that they cover every case of it. The output names the test and the reason; in three cases the reason is an error of the database, not a failed comparison. Not every guard has its own removal. For example, two in `sync` (before `reported`, and `not centre.waiting()`) and the one at the start of `unfreeze` are a second line behind others.
- Times and rates belong to this machine. Intervals in `loss_window.py` are seconds instead of minutes, to finish quickly.
- The PIN times for 16 cores are a calculation that assumes perfect scaling. A graphics card was not considered. The comparison with a device key is an illustration: it cannot succeed by construction.
- The audit test uses a tiny schema and an artificial pause of 5 ms per posting. The balance between the variants can differ on slow disks.
- The change log is pushed by the main server in `loss_window.py`, while the design lets the backup machine fetch it.
