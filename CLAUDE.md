# CLAUDE.md

Rules for Claude working in this repository. `AGENTS.md` holds the rules shared by all agents; read it first.

## Context
- ERP modernization for a Serbian furniture manufacturer, wholesaler and retailer. Financial and fiscal correctness beats speed.
- Current phase and blockers: `PROJECT-STATUS.md`. Do not start work belonging to a later phase in `ROADMAP.md`.

## Working with the owner
- Write to the owner in Bosnian, Latin script. Code, identifiers, commits and ADRs are in English.
- Lead with the result. Ask only for what blocks the work, and link the matching `UNKNOWN-DATA.md` entry.

## Before you claim something about the legacy system
1. Look it up in `data/catalog`, then read the actual body in the DDL export.
2. Strip comments before drawing conclusions. ACIS contains large blocks of disabled code: `RM_DNEVNIK_AD0`, for example, looks as if it updates stock, but that code has been commented out since 2013.
3. Tag the statement with an evidence label from `AGENTS.md`.
4. Absence from the DDL is not absence from the system: the legacy client executes logic that the DDL does not show.

## Commands
- Tests: `python -m unittest discover -s tools/metadata/tests`
- Rebuild and verify the catalogue: see `README.md`
