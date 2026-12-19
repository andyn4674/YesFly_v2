"""Exercise task scheduling and handoffs through the operator CLI."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent


SCRIPT = Path(__file__).resolve().parents[2] / "scripts/task_queue.py"


class TaskQueueTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name) / "repo"
        self.repo.mkdir()
        (self.repo / "tasks").mkdir()
        (self.repo / "AGENTS.md").write_text("Task policy\n", encoding="utf-8")
        self.git("init", "-b", "main")
        self.git("add", "AGENTS.md")
        self.git("commit", "-m", "Baseline")
        self.baseline = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Task queue tests", "-c",
             "user.email=queue@example.invalid", "-c", "commit.gpgsign=false", *args],
            cwd=self.repo, check=True, capture_output=True, text=True, encoding="utf-8",
        ).stdout.strip()

    def write_task(self, name, content, root=None):
        path = (root or self.repo) / "tasks" / f"{name}.md"
        path.parent.mkdir(exist_ok=True)
        path.write_text(dedent(content).lstrip(), encoding="utf-8")

    def command(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], cwd=self.repo,
            capture_output=True, text=True, encoding="utf-8", check=False,
        )

    def test_queue_explains_dependencies_and_recognizes_independent_tasks(self):
        self.write_task("design", """
            # Design
            - **Status:** In progress
            - **Owner:** Designer
        """)
        self.write_task("map", """
            # Implement map
            - **Status:** Ready
            - **Dependencies:** [Design](design.md), `tasks/missing.md`, and [spec](../docs/spec.md)
        """)
        self.write_task("data", """
            # Data
            - **Status:** Ready
            - **Owner:** Data coder
        """)
        self.write_task("api", """
            # API
            - **Status:** Ready
            - **Owner:** API coder
        """)
        self.write_task("feedback", """
            # Feedback
            - **Status:** Blocked
            - **Blocker:** Need a participant
        """)
        result = self.command()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("| `tasks/api.md` | API coder | Ready | Start |", result.stdout)
        self.assertIn("| `tasks/data.md` | Data coder | Ready | Start |", result.stdout)
        self.assertIn("`tasks/design.md` (In progress)", result.stdout)
        self.assertIn("`tasks/missing.md` (missing)", result.stdout)
        self.assertIn("Need a participant", result.stdout)
        self.assertNotIn("spec.md", result.stdout)
        self.write_task("design", "# Design\n- **Status:** Complete\n")
        self.write_task("missing", "# Existing handoff\n- **Status:** Complete\n")
        unblocked = self.command()
        self.assertIn("| `tasks/map.md` | — | Ready | Start |", unblocked.stdout)
        self.assertNotIn("| `tasks/design.md` |", unblocked.stdout)

    def test_review_qa_and_integration_use_only_current_handoff(self):
        self.git("commit", "--allow-empty", "-m", "Implementation")
        implementation = self.git("rev-parse", "HEAD")
        for stage, approval, qa, expected in [
            ("Ready for review", "", "", f"Review `{implementation}`"),
            ("Ready for QA", f"**Approved** for `{self.baseline}`", "", "Approval does not match"),
            ("Ready for QA", f"**Approved** for `{implementation}`", "", f"QA `{implementation}`"),
            ("Ready for QA", f"**Approved** for `{implementation}`",
             f"**Passed** for `{implementation}`", f"Integrate `{implementation}`"),
            ("Ready for QA", f"**Approved** for `{implementation}`\n**Changes requested**", "",
             "Approval is missing"),
        ]:
            with self.subTest(stage=stage, expected=expected):
                self.write_task("component", f"""
                    # Component
                    - **Status:** {stage}
                    - **Branch:** `feature/component`

                    ## Implementation handoff
                    **Implementation SHA:** `{implementation[:9]}`

                    ## Review handoff
                    ## QA handoff
                """)
                path = self.repo / "tasks/component.md"
                log = path.read_text(encoding="utf-8")
                path.write_text(
                    log.replace("## QA handoff", f"{approval}\n\n## QA handoff\n{qa}"),
                    encoding="utf-8",
                )
                result = self.command()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn(expected, result.stdout)
        result = self.command("--brief", "component")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Approval is missing", result.stderr)

    def test_worktree_queue_and_brief_use_the_branch_owned_log(self):
        self.write_task("component", f"""
            # Implement map
            - **Status:** Ready
            - **Role:** Coder — Frontend
            - **Owner:** Map coder
            - **Branch:** `feature/component`
            - **Worktree:** `.worktrees/component`
            - **Baseline commit:** `{self.baseline}`
            - **Owned paths:** `web/app.js`
            - **Spec:** `docs/spec.md`

            ## Acceptance criteria
            - [ ] The map renders.

            ## Verification and handoff
            ```sh
            python -m unittest discover -s tests/frontend
            ```
        """)
        self.git("add", "tasks/component.md")
        self.git("commit", "-m", "Add assignment")
        start = self.git("rev-parse", "HEAD")
        worktree = self.repo / ".worktrees/component"
        self.git("worktree", "add", "-b", "feature/component", str(worktree), start)
        path = worktree / "tasks/component.md"
        path.write_text(
            path.read_text(encoding="utf-8").replace("**Status:** Ready", "**Status:** In progress"),
            encoding="utf-8",
        )
        self.write_task("unowned", "# Irrelevant\n- **Status:** Ready\n", root=worktree)

        main_queue = self.command()
        self.assertIn("| Ready | Start |", main_queue.stdout)
        local_queue = self.command("--worktrees")
        self.assertEqual(local_queue.returncode, 0, local_queue.stderr)
        self.assertIn("| In progress | In progress |", local_queue.stdout)
        self.assertNotIn("unowned", local_queue.stdout)
        result = self.command("--worktrees", "--brief", "tasks/component.md")
        self.assertEqual(result.returncode, 0, result.stderr)
        for expected in ("agents/coder.md", str(worktree.resolve()), "docs/spec.md",
                         self.baseline, start, "web/app.js", "The map renders.",
                         "python -m unittest discover -s tests/frontend"):
            self.assertIn(expected, result.stdout)

    def test_code_examples_and_historical_approval_cannot_supply_a_handoff(self):
        self.write_task("component", f"""
            # Component
            - **Status:** Ready for QA
            - **Branch:** `feature/component`

            ## Implementation handoff
            **Implementation SHA:** `{self.baseline}`

            ## Review handoff
            ```
            **Approved** for `{self.baseline}`
            ```

            ## Integration handoff
            **Approved** for `{self.baseline}`
        """)
        result = self.command()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Approval is missing", result.stdout)

    def test_a_plain_task_path_in_dependencies_still_makes_the_task_wait(self):
        self.write_task("design", "# Design\n- **Status:** In progress\n")
        self.write_task("map", """
            # Map
            - **Status:** Ready
            - **Dependencies:** tasks/design.md, docs/tasks/other.md and tasks/absent.md
        """)
        result = self.command()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("`tasks/design.md` (In progress)", result.stdout)
        self.assertIn("`tasks/absent.md` (missing)", result.stdout)
        self.assertNotIn("other.md", result.stdout)

    def test_a_windows_style_task_path_selects_the_brief(self):
        self.write_task("component", """
            # Component
            - **Status:** Ready
            - **Role:** Coder
        """)
        for spelling in ("tasks\\component.md", ".\\tasks\\component.md"):
            with self.subTest(spelling=spelling):
                result = self.command("--brief", spelling)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Coder brief for tasks/component.md", result.stdout)

    def test_task_log_workflow_publishes_the_queue_after_the_index(self):
        workflow = (SCRIPT.parents[1] / ".github/workflows/task-logs.yml").read_text(encoding="utf-8")
        index = workflow.index("check_task_logs.py --index")
        queue = workflow.index("task_queue.py")
        self.assertLess(index, queue)
        step = workflow[queue:]
        self.assertIn('>> "$GITHUB_STEP_SUMMARY"', step)
        self.assertNotIn("--brief", step)


if __name__ == "__main__":
    unittest.main()
