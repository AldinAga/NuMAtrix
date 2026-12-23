# Verification with a Firebird engine

## `engine_check.py`: exported DDL, no data

Creates an **empty** database from the DDL export in a temporary directory, lets Firebird 3 compile every object, and compares the engine's own dependency list with `data/catalog/dependencies.csv`. It never opens an existing database.

```bash
python tools/verification/engine_check.py --main MAIN.sql
```

Two adjustments are made to the temporary script: descriptions (`COMMENT ON`) are skipped, and local names over 31 characters are shortened because Firebird 3.0 rejects them.

## `rdb_inventory.sql`: restored copy

Read-only queries for the live metadata of a **restored, isolated copy**. Never run them on production.

```bash
isql -user <read-only user> -input rdb_inventory.sql -output rdb_inventory.txt <isolated-db>
```

The script was tested on 23 December 2026 against empty databases built from the exports, on Firebird 3.0.11. It has not run on a restored copy yet (U-01). Compare the first block with `data/catalog/summary.json`.

## `numbering_check.py`: document numbering, invented rows

Loads the numbering procedure from the export into a new empty database and prints the numbers it assigns, including two transactions open at the same time. Results: [document-numbering.md](../../docs/database/document-numbering.md).

```bash
pip install fdb
python tools/verification/numbering_check.py --main MAIN.sql
```

## `duplicate_numbers.sql`: restored copy

Read-only list of repeated document numbers in both sets. Tested on invented rows only; never run it on production.
