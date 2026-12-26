# Handover

Rewritten at the end of each session. State: **2026-12-26, batches 0002 to 0011 combined**.

- **Combined state:** batches 0002 (part A) to 0011 are merged into one tree. Each has a report in [docs/batches](batches/).
- **Corrections still to be made:** the reports of batches 0005, 0006 and 0008 list content corrections (`VAT-2027.md`, `REGULATORY-BASELINE.md`, ADR-0009, rule cards, methodology). They need a domain validator and were not made when the batches were combined.
- **Decisions:** ADR-0011 and ADR-0013 to ADR-0021 are Proposed. Only the owner accepts them.
- **Prototype on Linux:** the user interface tests run under Wine. The NexORIS profile uses Segoe UI or Arial, so the Wine prefix needs a font registered under that name, or the process stops with an unrecoverable error.
- **Tests:** commands in [QUALITY-GATES.md](testing/QUALITY-GATES.md), results in the batch report.
- **Changed areas:** `config/`, `assets/`, `prototypes/white-label/`, `docs/{product,architecture,branding}`, root documents, eight product specialists in `.claude/agents/product/`.

## BATCH-0011, 2026-12-26
Daily reports by e-mail, built on the BATCH-0003 branch. Report: [BATCH-0011-REPORT.md](batches/BATCH-0011-REPORT.md). `tasks/BOARD.md` is generated: resolve a conflict there with `validate.py --write`, never by hand. Next step: answers to U-40 to U-43, then a look at `POSLAT_MAIL` on the database copy.

## BATCH-0012, 2026-12-26
Proposed data model, mapping of 1,303 ACIS columns, trial migration and reconciliation on an invented company. The owner decided to start blank in 2027, so the plan is an opening state on a chosen day (`docs/database/new-model/OPENING-STATE.md`), not a move of the history. Report: [BATCH-0012-REPORT.md](batches/BATCH-0012-REPORT.md). The engine tests need the MAIN export and do not run on GitHub. Next step: answers to U-47 to U-56 and a run on the isolated copy, which needs the owner's approval because the loader refuses real data on purpose.

## Unfinished
1. TASK-0003-006 is in TESTING: the owner validates it, with the accountant's word on which settings lock.
2. TASK-0003-007 is in TESTING: the pattern must be repeated on the chosen database (ADR-0005) before a security sign-off.
3. TASK-0001-101, 103 and 106 are in TESTING. The live run succeeded, but a separate reviewer must confirm it: repeat `claude -p --agent master-orchestrator` in the local clone and check the three layers and the two refusals.
4. The remaining BATCH-0003 tasks are ACCEPTED and become COMPLETED when the owner merges the pull request. CI is green, including the Windows job `user-interface`.

## Blockers and warnings
- Blockers B1 to B5 are in `PROJECT-STATUS.md`. Data that only the owner has: U-27 to U-46 in `UNKNOWN-DATA.md`.
- The VAT change of 1 January 2027 needs the vendor's written confirmation (R-01, U-08).
- The repository is public and is named `AldinAga/NuMAtrix`; the old address redirects. The product name is still NexORIS.
- Do not add the Gotham Rounded font files, company data or credentials.
- The prototype under `prototypes/` is disposable. `src/` stays closed until the owner approves the exit of Phase 2.
- Cloud project threads allow one layer of subagents and do not run the scope guard. There the main session starts every agent itself, and scope is checked by reviewer and validator.

## Next step
The administrator runs the isolated copy kit (BATCH-0007), which opens BATCH-0002 part B. The owner and a salesperson try the four steps in [SVAKODNEVNI-RAD.md](ux/SVAKODNEVNI-RAD.md) and answer U-36. Proposed after that: receipt of goods, transfer between locations and returns.
