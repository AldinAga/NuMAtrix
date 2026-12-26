# Handover

Rewritten at the end of each session. State: **2026-12-26, end of BATCH-0009**.

- **Last batch:** BATCH-0009, prototype screens for daily work, on top of BATCH-0003. Report: [BATCH-0009-REPORT.md](batches/BATCH-0009-REPORT.md). Batches 0002 and 0004 to 0007 are in open pull requests; 0008 and 0010 run in parallel threads and touch the same registry files.
- **Before it:** BATCH-0003, product rebranding and white-label foundation, delivered as a pull request. Report: [BATCH-0003-REPORT.md](batches/BATCH-0003-REPORT.md).
- **In parallel:** BATCH-0002 part A (inventory analysis) runs in its own thread and branch. Read `tasks/BATCH-0002` there before touching its files.
- **Decisions:** ADR-0011 to ADR-0016 are Proposed. Only the owner accepts them.
- **Prototype on Linux:** the user interface tests run under Wine. The NexORIS profile uses Segoe UI or Arial, so the Wine prefix needs a font registered under that name, or the process stops with an unrecoverable error.
- **Tests:** commands in [QUALITY-GATES.md](testing/QUALITY-GATES.md), results in the batch report.
- **Changed areas:** `config/`, `assets/`, `prototypes/white-label/`, `docs/{product,architecture,branding}`, root documents, eight product specialists in `.claude/agents/product/`.

## BATCH-0011, 2026-12-26
Daily reports by e-mail, built on the BATCH-0003 branch. Report: [BATCH-0011-REPORT.md](batches/BATCH-0011-REPORT.md). Batches 0008 to 0010 run in parallel and touch the same registers; merge conflicts there are resolved by keeping both rows, and `tasks/BOARD.md` is generated with `validate.py --write`. Next step: answers to U-40 to U-43, then a look at `POSLAT_MAIL` on the database copy.

## Unfinished
1. TASK-0003-006 is in TESTING: the owner validates it, with the accountant's word on which settings lock.
2. TASK-0003-007 is in TESTING: the pattern must be repeated on the chosen database (ADR-0005) before a security sign-off.
3. TASK-0001-101, 103 and 106 are in TESTING. The live run succeeded, but a separate reviewer must confirm it: repeat `claude -p --agent master-orchestrator` in the local clone and check the three layers and the two refusals.
4. The remaining BATCH-0003 tasks are ACCEPTED and become COMPLETED when the owner merges the pull request. CI is green, including the Windows job `user-interface`.

## Blockers and warnings
- Blockers B1 to B5 are in `PROJECT-STATUS.md`. Data that only the owner has: U-27 to U-36 in `UNKNOWN-DATA.md`.
- The VAT change of 1 January 2027 needs the vendor's written confirmation (R-01, U-08).
- The repository is public and is named `AldinAga/NuMAtrix`; the old address redirects. The product name is still NexORIS.
- Do not add the Gotham Rounded font files, company data or credentials.
- The prototype under `prototypes/` is disposable. `src/` stays closed until the owner approves the exit of Phase 2.
- Cloud project threads allow one layer of subagents and do not run the scope guard. There the main session starts every agent itself, and scope is checked by reviewer and validator.

## Next step
Merge BATCH-0003, then BATCH-0009. The owner and a salesperson try the four steps in [SVAKODNEVNI-RAD.md](ux/SVAKODNEVNI-RAD.md) and answer U-36. Proposed after that: receipt of goods, transfer between locations and returns.
