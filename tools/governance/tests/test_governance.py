import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/governance"))

from validate import check_agents, check_closed, check_tasks, read_definition  # noqa: E402

REGISTRY = json.loads((ROOT / "docs/agents/registry.json").read_text(encoding="utf-8"))
AGENTS = REGISTRY["agents"]


def task(**changes):
    t = {"id": "TASK-0009-001", "title": "T", "batch": "BATCH-0009", "parent": "BATCH-0009",
         "agent": "sql-business-logic-specialist", "objective": "o", "business_context": "b", "inputs": [],
         "allowed_files": ["docs/business-rules/x.md"], "dependencies": [], "expected_output": "e",
         "acceptance_criteria": ["a"], "required_tests": ["t"], "risk": "LOW", "status": "READY",
         "evidence": [], "reviewer": "independent-code-reviewer", "validator": None, "known_limitations": []}
    return {**t, **changes}


def errors_for(*tasks):
    return " | ".join(check_tasks({t["id"]: t for t in tasks}, AGENTS, REGISTRY["closed_paths"]))


class TaskRules(unittest.TestCase):
    def test_valid_task_passes(self):
        self.assertEqual(errors_for(task()), "")

    def test_self_review_is_rejected(self):
        self.assertIn("own work", errors_for(task(reviewer="sql-business-logic-specialist")))

    def test_high_risk_needs_separate_validator(self):
        self.assertIn("HIGH risk", errors_for(task(risk="HIGH")))
        self.assertIn("HIGH risk", errors_for(task(risk="HIGH", validator="independent-code-reviewer")))
        self.assertEqual(errors_for(task(risk="HIGH", validator="financial-reconciliation-specialist")), "")

    def test_completion_needs_evidence(self):
        self.assertIn("without evidence", errors_for(task(status="COMPLETED")))

    def test_files_must_be_in_agent_scope(self):
        self.assertIn("outside the scope", errors_for(task(allowed_files=["SECURITY.md"])))

    def test_active_tasks_cannot_share_files(self):
        a = task(status="IN_PROGRESS", allowed_files=["docs/business-rules/"])
        b = task(id="TASK-0009-002", status="IN_PROGRESS")
        self.assertIn("same files", errors_for(a, b))
        self.assertNotIn("same files", errors_for(a, {**b, "status": "READY"}))

    def test_started_task_needs_finished_dependency(self):
        b = task(id="TASK-0009-002", status="IN_PROGRESS", dependencies=["TASK-0009-001"])
        self.assertIn("is not done", errors_for(task(), b))

    def test_open_condition_blocks_start(self):
        self.assertIn("still open", errors_for(task(dependencies=["Owner's approval"])))
        self.assertEqual(errors_for(task(dependencies=["Owner's approval"], status="BACKLOG")), "")

    def test_self_dependency_and_unknown_parent(self):
        self.assertIn("depends on itself", errors_for(task(dependencies=["TASK-0009-001"])))
        self.assertIn("unknown parent", errors_for(task(parent="nonsense")))

    def test_empty_content_is_rejected(self):
        self.assertIn("empty acceptance_criteria", errors_for(task(acceptance_criteria=[])))

    def test_path_tricks_are_rejected(self):
        for path in ("docs/business-rules/../../SECURITY.md", "docs/business-rules/./x.md", "docs/business-rules/*", "", "/etc/x", "docs\\x.md", "D:/x"):
            self.assertIn("plain relative path", errors_for(task(allowed_files=[path])), path)

    def test_started_task_cannot_use_closed_path(self):
        t = task(agent="csharp-dotnet-specialist", allowed_files=["src/x.cs"])
        self.assertIn("closed path", errors_for(t))
        self.assertEqual(errors_for({**t, "status": "BACKLOG"}), "")

    def test_files_in_closed_paths_are_reported(self):
        self.assertEqual(check_closed(["src/README.md", "docs/x.md"], ["src/"]), [])
        self.assertEqual(len(check_closed(["src/x.cs"], ["src/"])), 1)

    def test_batch_number_must_match(self):
        self.assertIn("does not match", errors_for(task(batch="BATCH-0008")))


class AgentRules(unittest.TestCase):
    def test_scope_difference_is_reported(self):
        path = ROOT / ".claude/agents/regulatory/sef-api-specialist.md"
        entry = next(a for a in AGENTS if a["name"] == "sef-api-specialist")
        definition = {"sef-api-specialist": read_definition(path)}
        superior = {**entry, "name": entry["reports_to"], "id": "AGT-999"}
        self.assertNotIn("sef-api-specialist: write scope", " ".join(check_agents([entry, superior], definition)))
        changed = {**entry, "write": ["src/"]}
        self.assertIn("sef-api-specialist: write scope", " ".join(check_agents([changed, superior], definition)))


class ScopeGuard(unittest.TestCase):
    def run_guard(self, path, **event):
        event = {"cwd": str(ROOT), "tool_name": "Write", "tool_input": {"file_path": str(path)}, **event}
        result = subprocess.run([sys.executable, str(ROOT / ".claude/hooks/scope_guard.py")],
                                input=json.dumps(event), capture_output=True, text=True, check=True)
        return "deny" in result.stdout

    def test_utf8_content_is_checked_under_any_locale(self):
        event = {"cwd": str(ROOT), "tool_name": "Write", "agent_type": "independent-code-reviewer", "agent_id": "1",
                 "tool_input": {"file_path": str(ROOT / "SECURITY.md"), "content": "Đorđe, početni račun, š ž ć"}}
        for encoding in ("cp1250", "cp1252", "utf-8"):
            result = subprocess.run([sys.executable, str(ROOT / ".claude/hooks/scope_guard.py")],
                                    input=json.dumps(event, ensure_ascii=False).encode("utf-8"), capture_output=True,
                                    env={**os.environ, "PYTHONIOENCODING": encoding})
            self.assertEqual(result.returncode, 0, encoding)
            self.assertIn(b'"deny"', result.stdout, encoding)

    def test_failure_blocks_the_edit(self):
        result = subprocess.run([sys.executable, str(ROOT / ".claude/hooks/scope_guard.py")],
                                input=b"not json", capture_output=True)
        self.assertEqual(result.returncode, 2)

    def test_agent_is_held_to_its_scope(self):
        who = {"agent_type": "sql-business-logic-specialist", "agent_id": "1"}
        self.assertFalse(self.run_guard(ROOT / "docs/business-rules/x.md", **who))
        self.assertTrue(self.run_guard(ROOT / "SECURITY.md", **who))
        self.assertTrue(self.run_guard(ROOT / "docs/business-rules/../../SECURITY.md", **who))

    def test_reviewer_writes_nothing(self):
        self.assertTrue(self.run_guard(ROOT / "docs/x.md", agent_type="independent-code-reviewer", agent_id="1"))

    def test_unregistered_subagent_cannot_write(self):
        self.assertTrue(self.run_guard(ROOT / "docs/x.md", agent_type="general-purpose", agent_id="1"))

    def test_production_code_is_closed_for_everyone(self):
        self.assertTrue(self.run_guard(ROOT / "src/App.cs"))
        self.assertTrue(self.run_guard(ROOT / "src/App.cs", agent_type="master-orchestrator"))
        self.assertFalse(self.run_guard(ROOT / "src/README.md"))

    def test_main_session_and_scratch_files_are_free(self):
        self.assertFalse(self.run_guard(ROOT / "docs/x.md"))
        self.assertFalse(self.run_guard("/nonexistent-scratch/x.md", agent_type="general-purpose", agent_id="1"))


if __name__ == "__main__":
    unittest.main()
