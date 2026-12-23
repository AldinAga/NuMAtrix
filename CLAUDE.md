# CLAUDE.md

Rules for Claude working in this repository. The rules shared by all agents are imported here:

@AGENTS.md

## Context
- ERP modernization for a Serbian furniture manufacturer, wholesaler and retailer. Financial and fiscal correctness beats speed.
- Current phase and blockers: `PROJECT-STATUS.md`. Do not start work belonging to a later phase in `ROADMAP.md`.

## Session protocol
The main session acts as Master Orchestrator: follow `.claude/agents/master-orchestrator.md`, or start with `claude --agent master-orchestrator`. Subagents skip this section and work from their task file.

- **Start:** read `PROJECT-STATUS.md`, `docs/HANDOVER.md` and `tasks/BOARD.md`; run `python tools/governance/validate.py`; continue from the last verified state.
- **End:** update task files with results and evidence, run `validate.py --write`, and rewrite `docs/HANDOVER.md` (done, tests, changed areas, decisions, open points, next step).

## Working with the owner
- Write to the owner in Serbian, Latin script. Older documents in Bosnian stay as they are until they are revised. Code, identifiers, commits and ADRs are in English.
- Lead with the result. Ask only for what blocks the work, and link the matching `UNKNOWN-DATA.md` entry.

## Before you claim something about the legacy system
1. Look it up in `data/catalog`, then read the actual body in the DDL export.
2. Strip comments before drawing conclusions. ACIS contains large blocks of disabled code: `RM_DNEVNIK_AD0`, for example, looks as if it updates stock, but that code has been commented out since 2013.
3. Tag the statement with an evidence label from `AGENTS.md`.
4. Absence from the DDL is not absence from the system: the legacy client executes logic that the DDL does not show.

## Commands
- Tests: `python -m unittest discover -s tools/metadata/tests` and `python -m unittest discover -s tools/governance/tests`
- Agents, registry and tasks: `python tools/governance/validate.py [--write]`
- Rebuild and verify the catalogue: see `README.md`
