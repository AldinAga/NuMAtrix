# Handover

Rewritten at the end of each session. State: **2026-12-26, batches 0002 to 0017 combined**.

- **Combined state:** batches 0002 (part A) to 0017 are merged into one tree. Each has a report in [docs/batches](batches/).
- **Corrections:** the content corrections listed in the reports of batches 0005, 0006 and 0008 are applied in BATCH-0014.
- **Decisions:** ADR-0017 to ADR-0020 were accepted by the owner on 2026-12-26; their tests on real hardware are still to be done. ADR-0011, ADR-0013 to ADR-0016, ADR-0021 to ADR-0024 and ADR-0026 are Proposed. Only the owner accepts them.
- **Prototype, open after joining 0016 and 0017:** travel orders are approved under the fixed name "Direktor (demo)" and do not ask for a permission yet; the page is open to every person of the demo.
- **Prototype on Linux:** the user interface tests run under Wine. The NexORIS profile uses Segoe UI or Arial, so the Wine prefix needs a font registered under that name, or the process stops with an unrecoverable error.
- **Tests:** commands in [QUALITY-GATES.md](testing/QUALITY-GATES.md), results in the batch report.
- **Changed areas:** `config/`, `assets/`, `prototypes/white-label/`, `docs/{product,architecture,branding}`, root documents, eight product specialists in `.claude/agents/product/`.

## BATCH-0011, 2026-12-26
Daily reports by e-mail, built on the BATCH-0003 branch. Report: [BATCH-0011-REPORT.md](batches/BATCH-0011-REPORT.md). `tasks/BOARD.md` is generated: resolve a conflict there with `validate.py --write`, never by hand. Next step: answers to U-40 to U-43, then a look at `POSLAT_MAIL` on the database copy.

## BATCH-0012, 2026-12-26
Proposed data model, mapping of 1,303 ACIS columns, trial migration and reconciliation on an invented company. The owner decided to start blank in 2027, so the plan is an opening state on a chosen day (`docs/database/new-model/OPENING-STATE.md`), not a move of the history. Report: [BATCH-0012-REPORT.md](batches/BATCH-0012-REPORT.md). The engine tests need the MAIN export and do not run on GitHub. Next step: answers to U-47 to U-56 and a run on the isolated copy, which needs the owner's approval because the loader refuses real data on purpose.

## BATCH-0013, 2026-12-26
Web shop connection, built on the combined branch. Report: [BATCH-0013-REPORT.md](batches/BATCH-0013-REPORT.md). No adapter exists; `prototypes/mock-shop` is throwaway. Next step: the site stays a catalogue (owner, 2026-12-26), so only prices and availability; codes match ACIS and prices will change only in the ERP (owner); still open are questions 2, 4 and 6 in [PITANJA.md](integrations/web-shop/PITANJA.md), then a read-only comparison of codes and prices on a copy of the site.

## BATCH-0014, 2026-12-26
Corrections to regulatory documents and six rule cards, each checked in the official text or by running the entry on an empty database. Report: [BATCH-0014-REPORT.md](batches/BATCH-0014-REPORT.md). No reading of the law was chosen where the text leaves doubt: see U-70 to U-72. Batches 0012 and 0013 run in parallel in other pull requests. The owner answered on 2026-12-26: no purchases from farmers (Q-23, U-70 closed); the vendor confirmed the 2027 VAT regime in writing, text not seen (U-08); the statutory payroll calculation will be bought, piecework and hours stay in Numatrix. Next step: the accountant answers Q-16.

## BATCH-0015, 2026-12-26
Recipients of the daily reports come from one list, `prototypes/white-label/NexORIS.Core/ReportRecipients.cs`. The sender reads it; the settings screen (BATCH-0017) binds to the same file. Report: [BATCH-0015-REPORT.md](batches/BATCH-0015-REPORT.md). What is missing before real data is listed at the end of [DELIVERY.md](integrations/daily-reports/DELIVERY.md).

## BATCH-0016, 2026-12-26
Travel orders for people and vehicles in the white-label prototype. Report: [BATCH-0016-REPORT.md](batches/BATCH-0016-REPORT.md). The three travel papers are now filled in from the demo orders. Next step: answers to U-75.

## BATCH-0017, 2026-12-26
The owner's answers on discounts, delivery, permissions and report recipients are in the prototype. Built on BATCH-0015 (`ReportRecipients.cs`). Report: [BATCH-0017-REPORT.md](batches/BATCH-0017-REPORT.md). A page that not everybody may see needs an entry in `Shell.Needs`; a document with purchase prices or salaries needs one in `Shell.Confidential`. Next step: a try with a salesperson, then U-36 and U-80.

## Unfinished
1. TASK-0003-006 is in TESTING: the owner validates it, with the accountant's word on which settings lock.
2. TASK-0003-007 is in TESTING: the pattern must be repeated on the chosen database (ADR-0005) before a security sign-off.
3. TASK-0001-101, 103 and 106 are in TESTING. The live run succeeded, but a separate reviewer must confirm it: repeat `claude -p --agent master-orchestrator` in the local clone and check the three layers and the two refusals.
4. The remaining BATCH-0003 tasks are ACCEPTED and become COMPLETED when the owner merges the pull request. CI is green, including the Windows job `user-interface`.

## Blockers and warnings
- Blockers B1 to B5 are in `PROJECT-STATUS.md`. Data that only the owner has: U-27 to U-80 in `UNKNOWN-DATA.md`.
- The vendor confirmed the VAT change of 1 January 2027 in writing, according to the owner. Asked for the version, the owner said "latest", read as the latest ACIS version. The owner also confirms that it is installed. Whether it sends the collective record and input VAT to SEF is open (R-01, U-08).
- The repository is public and is named `AldinAga/NuMAtrix`; the old address redirects. The product name is still NexORIS.
- Do not add the Gotham Rounded font files, company data or credentials.
- The prototype under `prototypes/` is disposable. `src/` stays closed until the owner approves the exit of Phase 2.
- Cloud project threads allow one layer of subagents and do not run the scope guard. There the main session starts every agent itself, and scope is checked by reviewer and validator.

## Next step
The administrator runs the isolated copy kit (BATCH-0007), which opens BATCH-0002 part B. The owner and a salesperson try the four steps in [SVAKODNEVNI-RAD.md](ux/SVAKODNEVNI-RAD.md) and answer U-36. Proposed after that: receipt of goods, transfer between locations and returns.
