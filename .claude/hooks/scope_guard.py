"""PreToolUse hook: keep file edits inside the scope that the agent registry allows.

Covers the Edit, Write and NotebookEdit tools. It does not see files written by
shell commands; reviewers check those in the diff. Any failure blocks the edit.
"""
import json
import sys
from pathlib import Path


def covers(scope: str, rel: str) -> bool:
    return scope == "**" or rel == scope or (scope.endswith("/") and rel.startswith(scope))


def repo_root(path: Path):
    """Nearest ancestor with a .git entry, so that worktrees resolve to their own root."""
    return next((p for p in path.parents if (p / ".git").exists()), None)


def decide(registry: dict, rel: str, agent: str | None, is_subagent: bool) -> str | None:
    """Return the reason for a denial, or None if the edit is allowed."""
    closed = next((c for c in registry["closed_paths"] if covers(c, rel)), None)
    if closed and rel != closed + "README.md":
        return f"{closed} is closed until the owner approves the exit of Phase 2 (ADR-0001)."
    entry = next((a for a in registry["agents"] if a["name"] == agent), None)
    if entry:
        if any(covers(s, rel) for s in entry["write"]):
            return None
        scope = ", ".join(entry["write"]) or "nothing (read-only)"
        return f"{agent} may write {scope}. {rel} is outside its scope; escalate to {entry['reports_to']}."
    if is_subagent:
        return f"Subagent '{agent}' is not in docs/agents/registry.json. Return the result to the caller instead of writing files."
    return None


def main() -> int:
    # Events are UTF-8; the default stdin encoding on Windows is not.
    event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    tool_input = event["tool_input"]
    target = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not target:
        return 0
    path = Path(event["cwd"], target).resolve()
    root = repo_root(path)
    project = Path(__file__).resolve().parents[2]
    if root is None or not (root / "docs/agents/registry.json").exists():
        return 0  # outside this repository, for example a scratch directory
    registry = json.loads((project / "docs/agents/registry.json").read_text(encoding="utf-8"))
    rel = path.relative_to(root).as_posix()
    reason = decide(registry, rel, event.get("agent_type"), "agent_id" in event)
    if reason:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # exit code 2 blocks; any other failure would let the edit through
        print(f"Scope guard failed, edit blocked: {error!r}", file=sys.stderr)
        sys.exit(2)
