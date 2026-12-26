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

## BATCH-0015, 2026-12-26
Recipients of the daily reports come from one list, `prototypes/white-label/NexORIS.Core/ReportRecipients.cs`. The sender reads it; the settings screen (BATCH-0017) binds to the same file. Report: [BATCH-0015-REPORT.md](batches/BATCH-0015-REPORT.md). What is missing before real data is listed at the end of [DELIVERY.md](integrations/daily-reports/DELIVERY.md).

## BATCH-0017, 2026-12-26
The owner's answers on discounts, delivery, permissions and report recipients are in the prototype. Built on BATCH-0015 (`ReportRecipients.cs`). Report: [BATCH-0017-REPORT.md](batches/BATCH-0017-REPORT.md). A page that not everybody may see needs an entry in `Shell.Needs`; a document with purchase prices or salaries needs one in `Shell.Confidential`. Next step: a try with a salesperson, then U-36 and U-80.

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
