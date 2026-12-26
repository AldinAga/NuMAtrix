# Delegation and ownership

## What the platform really provides

Checked on 2026-12-23 against the [subagent documentation](https://code.claude.com/docs/en/sub-agents) and with Claude Code 2.1.357, which listed all 50 definitions at session start. The definitions must belong to the folder in which the session started: the bootstrap session started one folder above the repository and could not call them.

| Need | Supported | How this project uses it |
|---|---|---|
| Permanent specialists | Yes, as definitions in `.claude/agents/**.md` | 50 definitions at that check, 58 since BATCH-0003; the subfolders only sort them, the `name` field is the identity |
| Agents that keep running between sessions | No. An agent exists only while it works on a call | State lives in `tasks/`, `docs/HANDOVER.md` and Git |
| NexORIS Master Orchestrator | Yes, as the main session | `claude --agent master-orchestrator`, or any session that follows its definition |
| Subagents that start subagents | Documented: three layers below the main session by default. In a cloud project thread the host limits this to one layer (`CLAUDE_CODE_MAX_SUBAGENT_SPAWN_DEPTH=1`), and the test subagent had no `Agent` tool | Director, specialist, dynamic subagent where available; otherwise every request goes back to the orchestrator |
| Limiting whom a subagent may call | No. `Agent(type)` lists work only in the main session | Rules below, checked by review |
| Limiting which files an agent may edit | Not as an agent setting; possible with a hook | `.claude/hooks/scope_guard.py` |
| Isolated parallel edits | Yes, `isolation: worktree` on the call | Used when two writers run at once; `worktree.baseRef` is `head`, so they start from the batch branch |
| Agent teams | Experimental, off by default, no nesting | Not used |

### Cloud project thread or local session

According to the [projects documentation](https://code.claude.com/docs/en/claude-projects), the two differ:

| | Cloud project thread | Local or Remote Control session in the clone |
|---|---|---|
| Agent definitions, `CLAUDE.md` | Loaded | Loaded |
| Scope guard, `src/` closure by hook, force-push rule | **Not active** | Active |
| Subagents that start subagents | No, one layer | Yes, up to three layers |

In a cloud thread the scope rules therefore rest on the task file, the reviewer and `validate.py`. The validator reports any file in a closed path, also in CI.

## Chain of delegation

```
owner -> master-orchestrator -> director -> specialist -> dynamic subagent
```

- The orchestrator may call a specialist directly for a single, clear task.
- A specialist asks its director for help from another group; the director asks the orchestrator.
- If nested delegation is not available, a director returns a plan of calls (agent, task file, brief) and the orchestrator starts those agents.
- At the third layer the `Agent` tool is never available. That agent finishes the work itself or returns the request.
- Every call costs a separate context. Do not start an agent for something that a few commands can answer.

## The brief

Every call contains: the task file path, the goal, what is already known, allowed files, and the form of the answer. A reviewer gets the diff and the criteria, never the author's conclusion.

## Dynamic subagents

Create one only when a task needs narrower expertise and has a defined result.

1. Define a `SUBTASK-XXXX-YYY-ZZZ` file if the subagent produces a deliverable. A short lookup needs none.
2. Start `general-purpose` or `Explore` with a brief that states the specialization, for example "Firebird trigger analyst".
3. The scope guard blocks file edits by unregistered agents. The subagent returns its result, and the calling agent writes it.
4. If the same specialization is needed in a third batch, propose a permanent agent: definition, registry entry, `validate.py --write`, pull request.

An unused permanent agent is removed the same way.

## Ownership of tasks and files

- One JSON file per task in `tasks/<BATCH>/`; see [the task format](../../tasks/README.md).
- A task has one agent, who may write only `allowed_files`, inside the scope in [REGISTRY.md](REGISTRY.md).
- Two active tasks may not share files. `validate.py` reports it as an error.
- Directors and the orchestrator change task status. The reviewer's verdict is recorded as evidence.

## What the scope guard does not cover

- Cloud project threads, where repository hooks do not run.
- Files written by shell commands. The reviewer compares the diff with `allowed_files`.
- A hook that cannot start or times out, for example without `python` on the `PATH`: Claude Code shows a hook error and allows the edit. Continuous integration still runs the validator.
- A folder that has not been trusted: Claude Code then ignores the project hooks. Start `claude` once in the clone and accept the trust question.
- Work done outside Claude Code.
