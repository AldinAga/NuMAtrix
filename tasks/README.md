# Tasks

One JSON file per task: `tasks/<BATCH>/<TASK-ID>.json`. Overview: [BOARD.md](BOARD.md).

| Field | Content |
|---|---|
| `id` | `TASK-XXXX-YYY`, or `SUBTASK-XXXX-YYY-ZZZ`; `XXXX` is the batch number |
| `title`, `objective`, `business_context` | What, to what end, and why it matters to the company |
| `batch`, `parent` | Batch name; parent is the batch or, for a subtask, its task |
| `agent`, `reviewer`, `validator` | Names from the registry. `owner` may review or validate. `validator` is required for HIGH risk, otherwise `null` |
| `inputs`, `allowed_files` | What to read; what may be written |
| `dependencies` | Task IDs, or a condition in words such as `U-01`. Remove a condition when it is met and note it in `evidence`; a task cannot start with an open condition |
| `expected_output`, `acceptance_criteria`, `required_tests` | The result and how it is checked |
| `risk` | `LOW`, `MEDIUM`, `HIGH` |
| `status` | `BACKLOG`, `READY`, `IN_PROGRESS`, `BLOCKED`, `REVIEW`, `TESTING`, `ACCEPTED`, `REJECTED`, `COMPLETED` |
| `evidence`, `known_limitations` | Filled in during the work |

After a change run `python tools/governance/validate.py --write`.

Numbering note: two batches share the number 0001. `BATCH-0001` (discovery) has no task files. `BATCH-0001-AGENT-BOOTSTRAP` uses `TASK-0001-101` and up, so the two cannot be confused.
