# Handover

Rewritten at the end of each session. State: **2026-12-23, end of BATCH-0001-AGENT-BOOTSTRAP**.

- **Last completed batch:** BATCH-0001 (discovery bootstrap), awaiting the owner's review. BATCH-0001-AGENT-BOOTSTRAP is delivered as a pull request.
- **Decisions:** ADR-0011 is Proposed. No other architecture decision changed.
- **Tests:** results are in the [batch report](batches/BATCH-0001-AGENT-BOOTSTRAP-REPORT.md).

## Unfinished
1. TASK-0001-101, 103 and 106 are in TESTING. In a local clone, run `claude` once and accept the trust question, then start `claude --agent master-orchestrator` and check three things: a director starts a specialist, an edit outside a scope is refused, and a `src/` file is refused. Record the result as evidence.
2. TASK-0001-108 is in TESTING: GitHub did not start CI because of a billing problem on the account. After the owner resolves it, re-run the checks on the pull request.
3. BATCH-0002 waits for the owner's approval. Part A needs nothing else; part B also needs the isolated copy (U-01).

## Blockers and warnings
- Blockers B1 to B4 in `PROJECT-STATUS.md` are unchanged.
- The VAT change of 1 January 2027 needs the vendor's written confirmation (R-01, U-08).
- Two batches share the number 0001; see `tasks/README.md`.
- Cloud project threads load the agent definitions but allow one layer of subagents and do not run the scope guard. There the main session starts every agent itself, and scope is checked by reviewer and validator.

## Next step
After approval: remove the approval condition from the tasks, then set TASK-0002-009, 008, 004 and 003 to READY, and run at most three at once.
