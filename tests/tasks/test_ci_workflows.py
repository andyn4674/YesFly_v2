"""Check the CI workflows by their text, and run the classify step's shell for real."""

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github/workflows"
GATED = "steps.scope.outputs.docs_only != 'true'"


def steps_of(text):
    """Split a one-job workflow into its step blocks (steps start with six spaces and a dash)."""
    body = text[text.index("\n    steps:\n") + len("\n    steps:\n"):]
    blocks, current = [], []
    for line in body.splitlines():
        if line.startswith("      - ") and current:
            blocks.append("\n".join(current))
            current = []
        current.append(line)
    blocks.append("\n".join(current))
    return blocks


def run_block(step):
    lines = step.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "run: |")
    body = []
    for line in lines[start + 1:]:
        if line.strip() and not line.startswith(" " * 10):
            break
        body.append(line[10:])
    return "\n".join(body)


class RegressionWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (WORKFLOWS / "regression.yml").read_text(encoding="utf-8")
        cls.steps = steps_of(cls.text)

    def test_the_job_keeps_its_name_so_the_required_check_still_reports(self):
        self.assertIn("\n  regression:\n", self.text)
        self.assertNotIn("\n    name:", self.text.split("\n    steps:")[0])

    def test_it_still_runs_on_every_pull_request_push_schedule_and_dispatch(self):
        triggers = self.text[self.text.index("\non:"): self.text.index("\npermissions:")]
        for trigger in ("pull_request:", "push:", "schedule:", "workflow_dispatch:"):
            self.assertIn(trigger, triggers)
        self.assertNotIn("paths:", triggers)
        self.assertNotIn("paths-ignore:", triggers)

    def test_the_checkout_has_the_full_history_the_diff_needs(self):
        self.assertIn("fetch-depth: 0", self.steps[0])

    def test_the_classifier_comes_from_a_separate_checkout_of_the_base_commit(self):
        base = next(s for s in self.steps if "path: base" in s)
        self.assertIn("github.event.pull_request.base.sha", base)
        self.assertIn("github.event_name == 'pull_request'", base)
        self.assertIn("persist-credentials: false", base)
        scope = self.scope_step()
        self.assertIn("base/scripts/pr_scope.py", run_block(scope))
        self.assertNotIn("\n          python scripts/pr_scope.py", run_block(scope))

    def scope_step(self):
        return next(s for s in self.steps if "id: scope" in s)

    def test_event_data_reaches_the_classifier_only_through_env(self):
        scope = self.scope_step()
        self.assertNotIn("${{", run_block(scope))
        for name in ("EVENT:", "PR_BASE:", "PR_HEAD:"):
            self.assertIn(name, scope)
        self.assertIn("github.event.pull_request.head.sha", scope)

    def after_scope(self):
        index = self.steps.index(self.scope_step())
        return self.steps[index + 1:]

    def test_every_step_after_the_classifier_is_skipped_or_run_by_its_decision(self):
        notice = [s for s in self.after_scope() if "docs_only == 'true'" in s]
        self.assertEqual(len(notice), 1, "one step says why the rest was skipped")
        for step in self.after_scope():
            if step in notice:
                continue
            with self.subTest(step=step.splitlines()[0]):
                self.assertIn(GATED, step)

    def test_the_heavy_steps_are_all_present_and_gated(self):
        heavy = {"docker compose up": False, "unittest discover -s tests/api": False,
                 "playwright": False, "pytest tests/e2e": False, "upload-artifact": False,
                 "docker compose logs": False, "docker compose down": False}
        for step in self.after_scope():
            for needle in heavy:
                if needle in step:
                    heavy[needle] = True
                    self.assertIn(GATED, step, needle)
        self.assertTrue(all(heavy.values()), heavy)

    def test_failure_and_teardown_steps_keep_their_original_conditions_too(self):
        for needle, cond in (("docker compose logs", "failure()"), ("upload-artifact", "failure()"),
                             ("docker compose down", "always()")):
            step = next(s for s in self.after_scope() if needle in s)
            self.assertIn(cond, step)

    def run_classify(self, event, with_base_copy=False):
        bash = shutil.which("bash")
        if not bash:
            self.skipTest("bash is not available")
        with tempfile.TemporaryDirectory() as scratch:
            out = Path(scratch) / "out"
            out.write_text("", encoding="utf-8")
            if with_base_copy:
                (Path(scratch) / "base/scripts").mkdir(parents=True)
                (Path(scratch) / "base/scripts/pr_scope.py").write_text(
                    "import os\nopen(os.environ['GITHUB_OUTPUT'], 'a').write('docs_only=true\\n')\n",
                    encoding="utf-8")
            env = {**os.environ, "EVENT": event, "PR_BASE": "a" * 40, "PR_HEAD": "b" * 40,
                   "GITHUB_OUTPUT": str(out)}
            result = subprocess.run(
                [bash, "-c", run_block(self.scope_step())], cwd=scratch, capture_output=True, text=True,
                encoding="utf-8", check=False, env=env,
            )
            return result, out.read_text(encoding="utf-8").split()

    def test_a_missing_base_copy_falls_back_to_the_full_path_and_says_so(self):
        result, outputs = self.run_classify("pull_request")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(outputs, ["docs_only=false"])
        self.assertIn("base/scripts/pr_scope.py", result.stdout)
        self.assertIn("full", result.stdout.lower())

    def test_events_that_are_not_pull_requests_are_always_full(self):
        for event in ("push", "schedule", "workflow_dispatch"):
            with self.subTest(event=event):
                result, outputs = self.run_classify(event, with_base_copy=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(outputs, ["docs_only=false"])

    def test_a_pull_request_with_a_base_copy_runs_it(self):
        result, outputs = self.run_classify("pull_request", with_base_copy=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(outputs, ["docs_only=true"])


class TaskLogsWorkflowScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (WORKFLOWS / "task-logs.yml").read_text(encoding="utf-8")

    def test_the_job_keeps_its_name_and_has_no_path_filter(self):
        self.assertIn("\n  task-logs:\n", self.text)
        triggers = self.text[self.text.index("\non:"): self.text.index("\npermissions:")]
        self.assertNotIn("paths", triggers)
        self.assertIn("pull_request:", triggers)

    def test_the_gate_receives_the_pull_request_base_sha_through_env(self):
        self.assertIn("GATE_BASE: ${{ github.event.pull_request.base.sha }}", self.text)
        for line in self.text.splitlines():
            if line.strip().startswith("run:"):
                self.assertNotIn("${{", line)

    def test_the_checks_still_run_for_every_pull_request(self):
        for needle in ("python -m unittest discover -s tests/tasks", "python scripts/check_task_logs.py",
                       "python base/scripts/merge_gate.py", "check_task_logs.py --index", "scripts/task_queue.py"):
            self.assertIn(needle, self.text)
        self.assertNotIn("docs_only", self.text)


if __name__ == "__main__":
    unittest.main()
