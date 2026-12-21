"""Exercise the merge gate through its command line against throwaway repositories."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/merge_gate.py"
BRANCH = "feature/thing"


def task_text(status="Complete", approved=None, passed=None, branch=BRANCH):
    lines = [
        "# Task: Thing", "",
        f"- **Status:** {status}",
        f"- **Branch:** `{branch}`", "",
        "## Review handoff", "",
    ]
    lines.append(f"**Approved** for `{approved}`." if approved else "Pending.")
    lines += ["", "## QA handoff", ""]
    lines.append(f"**Passed** for `{passed}`." if passed else "Pending.")
    return "\n".join(lines) + "\n"


class MergeGate(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name)
        self.git("init", "-b", "main")
        (self.repo / "tasks").mkdir()
        self.write("app.txt", "one\n")
        self.commit("Baseline")
        self.git("checkout", "-b", BRANCH)
        self.write("app.txt", "two\n")
        self.impl = self.commit("Implement")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Gate", "-c", "user.email=gate@example.invalid",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.repo, check=True, capture_output=True, text=True, encoding="utf-8",
        ).stdout.strip()

    def write(self, name, text):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-m", message)
        return self.git("rev-parse", "HEAD")

    def log(self, **kwargs):
        self.write("tasks/thing.md", task_text(**kwargs))
        return self.commit("Record the log")

    def gate(self, event="pull_request", actor="andy", branch=BRANCH):
        env = {
            **os.environ,
            "GATE_EVENT": event,
            "GATE_ACTOR": actor,
            "GATE_BRANCH": branch,
            "GATE_HEAD": self.git("rev-parse", "HEAD"),
        }
        return subprocess.run(
            [sys.executable, str(SCRIPT)], cwd=self.repo, capture_output=True, text=True,
            encoding="utf-8", check=False, env=env,
        )

    def test_passes_with_complete_approved_and_passed_for_one_ancestor_sha(self):
        self.log(approved=self.impl, passed=self.impl)
        result = self.gate()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_fails_when_status_is_not_complete(self):
        self.log(status="Ready for QA", approved=self.impl, passed=self.impl)
        result = self.gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Complete", result.stdout)

    def test_fails_without_a_review_verdict(self):
        self.log(passed=self.impl)
        result = self.gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Approved", result.stdout)

    def test_fails_without_a_qa_verdict(self):
        self.log(approved=self.impl)
        result = self.gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("Passed", result.stdout)

    def test_fails_when_the_verdicts_name_different_shas(self):
        self.write("app.txt", "three\n")
        other = self.commit("Another change")
        self.log(approved=self.impl, passed=other)
        result = self.gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("same", result.stdout)

    def test_fails_when_the_approved_sha_is_not_an_ancestor_of_the_head(self):
        self.git("checkout", "-b", "side", "main")
        self.write("app.txt", "side\n")
        side = self.commit("Side")
        self.git("checkout", BRANCH)
        self.log(approved=side, passed=side)
        result = self.gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("ancestor", result.stdout)

    def test_fails_when_a_file_outside_tasks_changed_after_the_approved_sha(self):
        self.log(approved=self.impl, passed=self.impl)
        self.write("app.txt", "late edit\n")
        self.commit("Late edit")
        result = self.gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("app.txt", result.stdout)

    def test_fails_and_says_to_add_a_log_when_no_task_log_names_the_branch(self):
        self.write("tasks/other.md", task_text(branch="some/other"))
        self.commit("Unrelated log")
        result = self.gate()
        self.assertEqual(result.returncode, 1)
        self.assertIn("task log", result.stdout)
        self.assertIn(BRANCH, result.stdout)

    def test_skips_dependabot(self):
        result = self.gate(actor="dependabot[bot]")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("skip", result.stdout.lower())

    def test_skips_events_that_are_not_pull_requests(self):
        for event in ("push", "workflow_dispatch", "schedule"):
            with self.subTest(event=event):
                result = self.gate(event=event)
                self.assertEqual(result.returncode, 0, result.stdout)
                self.assertIn("skip", result.stdout.lower())


class TaskLogsWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / ".github/workflows/task-logs.yml").read_text(encoding="utf-8")

    def test_the_gate_runs_from_a_separate_checkout_of_the_base_branch(self):
        self.assertIn("github.event.pull_request.base.sha", self.text)
        self.assertIn("path: base", self.text)
        self.assertIn("python base/scripts/merge_gate.py", self.text)

    def test_event_data_reaches_the_gate_only_through_env(self):
        for line in self.text.splitlines():
            if line.strip().startswith("run:"):
                self.assertNotIn("${{", line, line)
        for name in ("GATE_EVENT", "GATE_ACTOR", "GATE_BRANCH", "GATE_HEAD"):
            self.assertIn(name + ":", self.text)


if __name__ == "__main__":
    unittest.main()
