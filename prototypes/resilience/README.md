# Resilience checks

TASK-0010-004. Throwaway prototypes for BATCH-0010. **Not production code and not a basis for it.** Invented data, loopback only.

| File | Question | Result |
|---|---|---|
| `store_sync.py`, `test_store_sync.py` | Can a shop work alone and be reconciled without loss or double use, also when the centre is restored to an older copy? | [store-sync.txt](results/store-sync.txt) |
| `pin_cost.py` | What does a PIN protect when the shop's store is copied? | [pin-cost.txt](results/pin-cost.txt) |
| `audit_check.py` | Who can change the audit trail unnoticed, and what does a hash chain cost? | [audit.txt](results/audit.txt) |
| `loss_window.py` | What is lost when the main server disappears, and which damage does a restore hide? | [loss-window.txt](results/loss-window.txt) |

## Run

```bash
cd prototypes/resilience
python -m unittest test_store_sync          # standard library only, a few seconds
pip install "psycopg[binary]" argon2-cffi
python pin_cost.py                          # about half a minute
export PGBIN=/path/to/postgresql18/bin      # both create their own servers in a temporary folder and delete them
python audit_check.py                       # under a minute
python loss_window.py                       # under a minute
```

`audit_check.py` and `loss_window.py` need Linux. As root they start PostgreSQL as the system user `postgres` (`PGTESTUSER` changes that). They use ports 54411, 54421 and 54422.

Measured on 2026-12-26: 4 shared processors, 15 GB memory, Python 3.13, PostgreSQL 18.7 from conda-forge, SQLite of Python, argon2-cffi 25.1.0.

## What it cannot prove

- Crashes are simulated: cut calls, immediate stops, replaced files. No real power cut, and `store_sync.py` runs with `synchronous=OFF`.
- `store_sync.py` is a model with sales, advances, use of a right and its transfer. It has no prices, stock, taxes, fiscal states or second copy inside the shop.
- A shop **and** the centre restored to old copies at the same moment were not tested.
- Times and rates belong to this machine. Intervals in `loss_window.py` are seconds instead of minutes, to finish quickly.
- The PIN times for 16 cores are a calculation that assumes perfect scaling. A graphics card was not considered.
- The audit test uses a tiny schema and an artificial pause of 5 ms per posting.
