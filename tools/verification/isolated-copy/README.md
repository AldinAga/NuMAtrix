# Isolated copy kit

Everything that the administrator needs to restore existing MAIN and SUF backups on a machine without a network and to answer tasks 0002-010 to 0002-013 and 0002-015. The guide for the administrator is [UPUTSTVO.txt](UPUTSTVO.txt) (Serbian).

| Stage | Module | Task | Leaves the machine |
|---|---|---|---|
| `sema` | `schema_check.py` | 0002-010 | Names and differences of database objects |
| `podesavanja` | `settings_export.py` | 0002-011 | 19 configuration tables; notes, descriptions, secrets and own account names closed |
| `tabele` | `usage.py` | 0002-012 | Rows, last month with a new row |
| `kontrole` | `error_checks.py` | 0002-012 | Counts from 69 `ERR_*` views and 24 corrected queries |
| `zalihe` | `stock.py` | 0002-013 | Differences under pseudonyms, prices and values only as percentages |
| `brzina` | `benchmark.py` | 0002-015 | Times and plans of B-01, B-03, B-04, B-06 |

## Safety

- `guard.py` refuses a machine with a network address, a Firebird server process or a listener on port 3050, a network path, and a file that is not a gbak backup.
- `kit.py` runs only on a database that it restored itself: random marker inside the file, `MON$READ_ONLY = 1`, a plain file in the kit's folder.
- `engine.py` starts Firebird embedded. Its configuration has no network provider and refuses files outside `baze`.
- A lock file stops a second window. Every query has a time limit, so a stage can fail but not hang.
- The measurements that write use a second file, deleted afterwards.
- `privacy.py` scans the results and blocks the archive when something looks like personal data or a secret. It cannot recognise a person's name or a bare password, so free texts stay closed and the guide asks for a look at the names in `podesavanja`. Names of database objects that are not in the exports leave as pseudonyms, and so do columns of the configuration tables that the exports do not have, without their values.
- When old data do not fit, `kit.py` repeats the restore with `-fix_fss_data`, `-fix_fss_metadata`, `-n` or `-i` and records it in the results. After `-i` it activates every index that the data allow, also one that was inactive in production. Results of different copies never mix.
- No switch turns a check off.

Results never go into this public repository. The owner adds the archive to the private project conversation or keeps it outside the clone.

## Commands

```
python -m unittest discover -s tools/verification/isolated-copy/tests
python tools/verification/isolated-copy/build_kit.py --output FOLDER
python tools/verification/isolated-copy/tests/rehearsal.py --main MAIN.sql --suf SUF.sql
python tools/verification/isolated-copy/make_expected.py --main MAIN.sql --suf SUF.sql
```

The tests need Firebird 3 programs: the package `firebird3.0-server` on Linux, or a folder in `NXR_TEST_FIREBIRD`. The last two commands need the DDL exports, which are not in the repository, and `rehearsal.py` also needs `tools/verification/engine_check.py`.

`expected/` holds object names, counts and one-way hashes. It holds no legacy source.

Memory: 1 to 2 GB per million rows of the stock balance table. When it runs out, only that stage fails.
