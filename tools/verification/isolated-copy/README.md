# Isolated copy kit

Everything that the administrator needs to restore existing MAIN and SUF backups on a machine without a network and to answer tasks 0002-010 to 0002-013 and 0002-015. The guide for the administrator is [UPUTSTVO.txt](UPUTSTVO.txt) (Serbian).

| Stage | Module | Task | Leaves the machine |
|---|---|---|---|
| `sema` | `schema_check.py` | 0002-010 | Names and differences of database objects |
| `podesavanja` | `settings_export.py` | 0002-011 | 19 configuration tables, unlisted texts replaced by their length |
| `tabele` | `usage.py` | 0002-012 | Rows, last month with a new row |
| `kontrole` | `error_checks.py` | 0002-012 | Counts from 69 `ERR_*` views and 23 corrected queries |
| `zalihe` | `stock.py` | 0002-013 | Differences under pseudonyms, shares of turnover |
| `brzina` | `benchmark.py` | 0002-015 | Times and plans of B-01, B-03, B-04, B-06 |

## Safety

- `guard.py` refuses a machine with a network address or with a listener on port 3050, a network path, and a file that is not a gbak backup.
- `kit.py` runs only on a database that it restored itself: random marker inside the file, `MON$READ_ONLY = 1`, a plain file in the kit's folder.
- `engine.py` starts Firebird embedded. Its configuration has no network provider and refuses files outside `baze`.
- The measurements that write use a second file, deleted afterwards.
- `privacy.py` scans the results and blocks the archive when something looks like personal data or a secret. It cannot recognise a person's name in a free text, so the guide asks for a look at `podesavanja`.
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
