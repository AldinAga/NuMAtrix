# Git workflow and integration

## Branches

| Branch | Purpose | Who merges |
|---|---|---|
| `main` | Accepted state only | The owner, or the orchestrator when the owner asks for that merge |
| `batch/NNNN-short-name` | One batch, one pull request | Orchestrator integrates into it |
| `claude/...` | The same role, when a cloud session is given a fixed branch name | Orchestrator |
| Worktree branches | One parallel task, local and short-lived | Orchestrator, after review |

## Steps

1. Branch from current `main`. The first commit contains the task files.
2. Sequential tasks commit on the batch branch. Parallel writers use a worktree each.
3. One commit per task where practical, in Conventional Commits, with `Batch:` and `Task:` in the footer.
4. The reviewer checks the diff of the task before it is merged into the batch branch.
5. Merge worktree branches one at a time and run the gates after each. The author of the later change resolves conflicts; the reviewer looks at the result again.
6. Open the pull request into `main` with the batch report. Merge with a merge commit so that the task commits stay visible.
7. Tag the merge `batch-NNNN`.

## Rules

- No force push to a shared branch. `.claude/settings.json` denies the direct forms `git push --force` and `git push -f` in local sessions. Other spellings, and cloud threads, are not covered, so the rule itself is what counts.
- No direct commit to `main`.
- To undo integrated work, use `git revert`, not history rewriting.

GitHub does not offer branch protection for this private repository on the current plan (checked 2026-12-23, HTTP 403). These rules are therefore kept by discipline and by CI results, not enforced by GitHub.
