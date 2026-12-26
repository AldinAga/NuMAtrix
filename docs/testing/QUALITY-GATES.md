# Quality gates

A task moves forward only when the gate is met with evidence: a command and its result, a file, or a named approval.

| Gate | From -> to | Requirement |
|---|---|---|
| G1 Ready | BACKLOG -> READY | Objective, allowed files, acceptance criteria and tests are written; dependencies are done; the agent's gate is open |
| Start | READY -> IN_PROGRESS | The agent is assigned and no active task uses the same files |
| G2 Self-review | IN_PROGRESS -> REVIEW | Author ran the required tests and listed known limitations |
| G3 Independent review | REVIEW -> TESTING | A reviewer who did not take part gives APPROVE; no blocking finding is open |
| G4 Tests | TESTING -> ACCEPTED | Tests repeated on the integrated branch; for HIGH risk the validator has signed off |
| G5 Batch | ACCEPTED -> COMPLETED | Documents, registries and handover updated; pull request open |
| G6 Owner | Pull request -> `main` | The owner approves. A phase change, an Accepted ADR and any production step need separate, explicit approval |

Any open task goes to BLOCKED when a dependency fails, with the reason in `known_limitations`. It returns to the earlier status when the reason is resolved and recorded.

A rejected task goes to REJECTED with the reason, then back to READY or closed.

## Risk

| Risk | Applies to | Review |
|---|---|---|
| HIGH | Money, VAT, stock quantity or value, fiscal receipts, SEF, migration, authentication, deployment | Reviewer and a separate domain validator |
| MEDIUM | Shared contracts, schema, tools whose output others rely on | Reviewer |
| LOW | Documents without rules or figures, prototypes | Reviewer |

Analysis that defines a financial, fiscal, SEF or stock rule is HIGH: a wrong specification produces wrong code.

## Domain validators

| Domain | Validator |
|---|---|
| Finance, VAT, stock value, prices, migration totals | `financial-reconciliation-specialist` |
| Fiscal and SEF requirements | `legal-compliance-specialist`, and the accountant for interpretation |
| Security and access | `cybersecurity-specialist` |
| Performance claims | `performance-engineer` |

If the validator is the author, the QA Director names another one.

## Commands

```bash
python tools/governance/validate.py
python -m unittest discover -s tools/governance/tests
python -m unittest discover -s tools/metadata/tests
python tools/config/validate_config.py
python -m unittest discover -s tools/config/tests
dotnet test prototypes/white-label/NexORIS.Prototype.Tests
dotnet run --project prototypes/white-label/NexORIS.Desktop.Tests   # Windows
```

CI runs the same commands on each pull request and the user interface tests on Windows. Such tests do not replace the independent visual review of pictures. Architecture tests and parity tests join when that code exists.
