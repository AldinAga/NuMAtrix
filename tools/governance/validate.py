"""Check agent definitions, the agent registry and task files, and render the overviews.

Usage:
  python tools/governance/validate.py           check only; exit code 1 on errors
  python tools/governance/validate.py --write   also rewrite REGISTRY.md and BOARD.md
"""
import argparse
import json
import re
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

SECTIONS = ["Responsibilities", "Write scope", "Inputs", "Deliverables", "Acceptance criteria",
            "Testing", "Security", "Reporting", "Escalation", "Definition of Done"]
STATUSES = ["BACKLOG", "READY", "IN_PROGRESS", "BLOCKED", "REVIEW", "TESTING",
            "ACCEPTED", "REJECTED", "COMPLETED"]
RISKS = ["LOW", "MEDIUM", "HIGH"]
TASK_FIELDS = ["id", "title", "batch", "parent", "agent", "objective", "business_context", "inputs",
               "allowed_files", "dependencies", "expected_output", "acceptance_criteria",
               "required_tests", "risk", "status", "evidence", "reviewer", "validator",
               "known_limitations"]
REQUIRED_CONTENT = ["title", "objective", "business_context", "expected_output",
                    "acceptance_criteria", "required_tests"]
TASK_ID = re.compile(r"TASK-(\d{4})-\d{3}")
SUBTASK_ID = re.compile(r"SUBTASK-(\d{4})-(\d{3})-\d{3}")
NOT_STARTED = ("BACKLOG", "BLOCKED")
DONE = ("ACCEPTED", "COMPLETED")
ACTIVE = ("IN_PROGRESS", "REVIEW", "TESTING")


def covers(scope: str, path: str) -> bool:
    return scope == "**" or path == scope or (scope.endswith("/") and path.startswith(scope))


def overlap(a: str, b: str) -> bool:
    return covers(a, b) or covers(b, a)


def read_definition(path: Path) -> tuple[dict, str]:
    _, head, body = path.read_text(encoding="utf-8").split("---\n", 2)
    fields = dict(line.split(": ", 1) for line in head.strip().splitlines())
    return fields, body


def scope_in(body: str) -> list[str]:
    section = body.split("## Write scope\n", 1)[1].split("\n\n", 1)[0]
    return re.findall(r"^- `(.+)`$", section, re.M)


def check_agents(agents: list[dict], definitions: dict[str, tuple[dict, str]]) -> list[str]:
    errors = []
    names = [a["name"] for a in agents]
    for key in ("id", "name"):
        values = [a[key] for a in agents]
        errors += [f"duplicate agent {key}: {v}" for v in sorted({v for v in values if values.count(v) > 1})]
    errors += [f"{n}: definition without registry entry" for n in definitions if n not in names]
    by_name = {a["name"]: a for a in agents}
    for a in agents:
        name = a["name"]
        if a["reports_to"] != "owner" and a["reports_to"] not in by_name:
            errors.append(f"{name}: unknown superior {a['reports_to']}")
        if name not in definitions:
            errors.append(f"{name}: no definition in .claude/agents")
            continue
        fields, body = definitions[name]
        if not fields["description"].startswith('"'):
            errors.append(f"{name}: quote the description, a colon in it breaks YAML")
        errors += [f"{name}: missing section '{s}'" for s in SECTIONS if f"## {s}\n" not in body]
        if a["id"] not in body:
            errors.append(f"{name}: definition does not state {a['id']}")
        if a["kind"] == "orchestrator":
            continue
        if scope_in(body) != a["write"]:
            errors.append(f"{name}: write scope differs from the registry")
        if bool(a["gate"]) != ("## Gate\n" in body):
            errors.append(f"{name}: gate differs from the registry")
        tools = fields["tools"].split(", ")
        if bool(a["write"]) != ("Write" in tools):
            errors.append(f"{name}: Write tool does not match its write scope")
    return errors


def check_closed(files: list[str], closed_paths: list[str]) -> list[str]:
    """Closed paths may hold only their README.md. This also runs in CI, where no hook is active."""
    return [f"{f}: {c} is closed until the owner approves the exit of Phase 2 (ADR-0001)"
            for f in files for c in closed_paths if covers(c, f) and f != c + "README.md"]


def is_plain(path: str) -> bool:
    segments = path.removesuffix("/").split("/")
    return not set(path) & set("\\:*") and not {"", ".", ".."} & set(segments)


def check_tasks(tasks: dict[str, dict], agents: list[dict], closed_paths: list[str]) -> list[str]:
    errors = []
    by_name = {a["name"]: a for a in agents}
    for stem, t in tasks.items():
        missing = [f for f in TASK_FIELDS if f not in t]
        if missing:
            errors.append(f"{stem}: missing {', '.join(missing)}")
            continue
        tid = t["id"]
        errors += [f"{tid}: empty {f}" for f in REQUIRED_CONTENT if not t[f]]
        errors += [f"{tid}: allowed file must be a plain relative path: {f}" for f in t["allowed_files"] if not is_plain(f)]
        if tid != stem:
            errors.append(f"{stem}: file name differs from id {tid}")
        sub = SUBTASK_ID.fullmatch(tid)
        match = sub or TASK_ID.fullmatch(tid)
        if not match:
            errors.append(f"{tid}: invalid id")
        elif not re.match(rf"BATCH-{match[1]}(-|$)", t["batch"]):
            errors.append(f"{tid}: id does not match {t['batch']}")
        if sub and t["parent"] != f"TASK-{sub[1]}-{sub[2]}":
            errors.append(f"{tid}: parent must be TASK-{sub[1]}-{sub[2]}")
        if t["parent"] not in tasks and (sub or t["parent"] != t["batch"]):
            errors.append(f"{tid}: unknown parent {t['parent']}")
        if t["status"] not in STATUSES:
            errors.append(f"{tid}: invalid status {t['status']}")
        if t["risk"] not in RISKS:
            errors.append(f"{tid}: invalid risk {t['risk']}")
        for role in ("agent", "reviewer", "validator"):
            who = t[role]
            if who not in by_name and not (role != "agent" and who == "owner") and not (role == "validator" and who is None):
                errors.append(f"{tid}: unknown {role} {who}")
        if t["agent"] in (t["reviewer"], t["validator"]):
            errors.append(f"{tid}: {t['agent']} cannot review its own work")
        if t["risk"] == "HIGH" and t["validator"] in (None, t["reviewer"]):
            errors.append(f"{tid}: HIGH risk needs a validator other than the reviewer")
        agent = by_name.get(t["agent"])
        if agent:
            errors += [f"{tid}: {f} is outside the scope of {t['agent']}" for f in t["allowed_files"]
                       if not any(covers(s, f) for s in agent["write"])]
        if t["status"] not in NOT_STARTED:
            errors += [f"{tid}: is {t['status']} but {f} is a closed path" for f in t["allowed_files"]
                       if any(covers(c, f) and f != c + "README.md" for c in closed_paths)]
        for dep in t["dependencies"]:
            if TASK_ID.fullmatch(dep) or SUBTASK_ID.fullmatch(dep):
                if dep == tid:
                    errors.append(f"{tid}: depends on itself")
                elif dep not in tasks:
                    errors.append(f"{tid}: unknown dependency {dep}")
                elif t["status"] not in NOT_STARTED and tasks[dep].get("status") not in DONE:
                    errors.append(f"{tid}: is {t['status']} but {dep} is not done")
            elif t["status"] not in NOT_STARTED:
                errors.append(f"{tid}: is {t['status']} but this condition is still open: {dep}")
        if t["status"] in DONE and not t["evidence"]:
            errors.append(f"{tid}: {t['status']} without evidence")
    active = [t for t in tasks.values() if all(f in t for f in TASK_FIELDS) and t["status"] in ACTIVE]
    for a, b in combinations(active, 2):
        # A subtask works inside the files of its parent.
        if a["parent"] == b["id"] or b["parent"] == a["id"]:
            continue
        shared = [f for f in a["allowed_files"] if any(overlap(f, g) for g in b["allowed_files"])]
        if shared:
            errors.append(f"{a['id']} and {b['id']} are active on the same files: {', '.join(shared)}")
    return errors


def render_registry(registry: dict) -> str:
    out = ["# Agent registry", "",
           "Generated from `registry.json` by `tools/governance/validate.py --write`. Do not edit.", "",
           f"{len(registry['agents'])} permanent agents. A gate is a condition that must be met before the agent does the gated work.", "",
           "Closed paths, for every agent: " + ", ".join(f"`{p}`" for p in registry["closed_paths"]) + ".", ""]
    groups = list(dict.fromkeys(a["group"] for a in registry["agents"]))
    for g in groups:
        out += [f"## {g.capitalize()}", "", "| ID | Agent | Role | Reports to | May write | Gate |", "|---|---|---|---|---|---|"]
        for a in registry["agents"]:
            if a["group"] == g:
                folder = "" if g == "orchestration" else g + "/"
                link = f"[{a['name']}](../../.claude/agents/{folder}{a['name']}.md)"
                scope = "<br>".join(f"`{w}`" for w in a["write"]) or "read-only"
                out.append(f"| {a['id']} | {link} | {a['title']} | {a['reports_to']} | {scope} | {a['gate'] or ''} |")
        out.append("")
    return "\n".join(out)


def render_board(tasks: dict[str, dict]) -> str:
    out = ["# Task board", "",
           "Generated from the task files by `tools/governance/validate.py --write`. Do not edit.", ""]
    for batch in sorted({t["batch"] for t in tasks.values()}):
        rows = [t for t in tasks.values() if t["batch"] == batch]
        out += [f"## {batch}", "", "| Task | Title | Agent | Reviewer | Validator | Risk | Status |", "|---|---|---|---|---|---|---|"]
        out += [f"| [{t['id']}]({batch}/{t['id']}.json) | {t['title']} | {t['agent']} | {t['reviewer']} | {t['validator'] or ''} | {t['risk']} | {t['status']} |"
                for t in rows]
        out.append("")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="rewrite the generated overviews")
    args = parser.parse_args()

    registry = json.loads((ROOT / "docs/agents/registry.json").read_text(encoding="utf-8"))
    definitions, errors = {}, []
    for path in sorted((ROOT / ".claude/agents").rglob("*.md")):
        fields, body = read_definition(path)
        if fields["name"] in definitions:
            errors.append(f"{fields['name']}: defined twice")
        definitions[fields["name"]] = (fields, body)
    tasks = {}
    for path in sorted((ROOT / "tasks").rglob("*.json")):
        tasks[path.stem] = json.loads(path.read_text(encoding="utf-8"))
        if path.parent.name != tasks[path.stem].get("batch"):
            errors.append(f"{path.stem}: stored in {path.parent.name}, not in its batch folder")

    errors += check_agents(registry["agents"], definitions)
    errors += check_tasks(tasks, registry["agents"], registry["closed_paths"])
    files = [p.relative_to(ROOT).as_posix() for c in registry["closed_paths"] for p in (ROOT / c).rglob("*") if p.is_file()]
    errors += check_closed(files, registry["closed_paths"])
    if not errors:
        for path, text in ((ROOT / "docs/agents/REGISTRY.md", render_registry(registry)),
                           (ROOT / "tasks/BOARD.md", render_board(tasks))):
            if args.write:
                path.write_text(text, encoding="utf-8", newline="\n")
            elif not path.exists() or path.read_text(encoding="utf-8") != text:
                errors.append(f"{path.relative_to(ROOT).as_posix()} is out of date; run with --write")

    for e in errors:
        print("ERROR", e)
    print(f"{len(registry['agents'])} agents, {len(tasks)} tasks, {len(errors)} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
