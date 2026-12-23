# ADR-0011: Agent organization defined in the repository

- Status: Proposed
- Date: 2026-12-23
- Decider: owner

## Context
The owner asked for a permanent, hierarchical organization of specialized agents (`REPORTED`, request of 2026-12-23). Claude Code offers file-based agent definitions and nested delegation, but agents do not run between sessions (`VERIFIED`, official documentation and a test run, see the batch report).

## Decision
- 50 agent definitions in `.claude/agents`, with `docs/agents/registry.json` as the source for identity, hierarchy, write scope and gates.
- The main session acts as Master Orchestrator. Persistence comes from task files, the handover document and Git.
- A hook limits file edits to the agent's scope and keeps `src/` and `tests/` closed until Phase 2 is approved.
- A validator checks definitions, registry and tasks, locally and in CI.
- The regulatory group had no director in the request. The Security Director shown in the owner's diagram leads it, as Security and Compliance Director. The Chief Software Architect fills the diagram's Architecture Director.

## Consequences
Clear responsibility, enforced review separation and restartable work. In return: more files to maintain, a higher token cost for delegated work, and short descriptions of all agents loaded in every session. Shell commands can bypass the hook, so review of the diff stays necessary.

## Alternatives
- Agent teams: experimental, no nesting, teammates do not survive a session.
- A few general agents: cheaper, but without the separation of duties that financial work needs.
- Instructions only, without hook and validator: rules would depend on attention.

## Validation
BATCH-0002 shows whether delegation finds errors that a single session misses. Agents without a task after three batches are proposed for removal.
