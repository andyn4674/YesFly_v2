import os
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "start_task_worktree.py"
sys.path.insert(0, str(SCRIPT.parent))

from start_task_worktree import assignment_lock  # noqa: E402


class TaskWorktreeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "YesFly test")
        self.git("config", "user.email", "test@example.com")
        self.git("commit", "-qm", "Baseline", "--allow-empty")
        self.baseline = self.git("rev-parse", "HEAD").strip()

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.repo, text=True)

    def task(self, name, owned, project=None, port=None):
        self.git("switch", "--detach", "-q", self.baseline)
        path = self.repo / "tasks" / f"{name}.md"
        path.parent.mkdir(exist_ok=True)
        text = (
            f"# Task: {name}\n\n- **Status:** Ready\n- **Branch:** `feature/{name}`\n"
            f"- **Worktree:** `.worktrees/{name}`\n- **Owned paths:** `{owned}`, `tasks/{name}.md`\n"
        )
        if project:
            text += f"- **Compose project and port:** `{project}`, `{port}`\n"
        path.write_text(text, encoding="utf-8")
        self.git("add", "tasks")
        self.git("commit", "-qm", f"Assign {name}")
        return self.git("rev-parse", "HEAD").strip()

    def start(self, name, start, cwd=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT), f"tasks/{name}.md", start],
            cwd=cwd or self.repo, capture_output=True, text=True, check=False,
        )

    def test_rejects_overlapping_path_across_task_branches(self):
        first = self.task("map", "web/")
        second = self.task("ui", "web/map.js")
        self.assertEqual(self.start("map", first).returncode, 0)
        rejected = self.start("ui", second)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("web/map.js", rejected.stderr)
        self.assertIn("feature/map", rejected.stderr)
        self.assertFalse((self.repo / ".worktrees/ui").exists())

    def test_rejects_duplicate_compose_project_and_port(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        first = self.task("map", "web/", "yesfly-map", port)
        second = self.task("api", "yesfly/", "yesfly-map", port)
        self.assertEqual(self.start("map", first).returncode, 0)
        rejected = self.start("api", second)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("yesfly-map", rejected.stderr)
        self.assertIn(str(port), rejected.stderr)

    def test_running_service_keeps_its_port(self):
        with socket.socket() as service:
            service.bind(("127.0.0.1", 0))
            service.listen()
            port = service.getsockname()[1]
            first = self.task("map", "web/", "yesfly-map", port)
            rejected = self.start("map", first)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn(f"Host port {port} is already in use", rejected.stderr)

    def test_second_starter_is_blocked_until_first_claim_finishes(self):
        first = self.task("map", "web/")
        with assignment_lock(self.repo / ".git"):
            rejected = self.start("map", first)
            self.assertIn("Another task is being assigned", rejected.stderr)
            self.assertFalse((self.repo / ".worktrees/map").exists())
        self.assertEqual(self.start("map", first).returncode, 0)

    def test_independent_tasks_start_at_their_recorded_commits(self):
        first = self.task("map", "web/")
        second = self.task("api", "yesfly/")
        self.assertEqual(self.start("map", first).returncode, 0)
        map_tree = self.repo / ".worktrees/map"
        self.assertEqual(self.start("api", second, cwd=map_tree).returncode, 0)
        for name, sha in (("map", first), ("api", second)):
            self.assertEqual(self.git("-C", f".worktrees/{name}", "rev-parse", "HEAD").strip(), sha)

    def test_completed_worktree_keeps_its_paths_until_close_out(self):
        first = self.task("map", "web/")
        second = self.task("ui", "web/map.js")
        self.assertEqual(self.start("map", first).returncode, 0)
        log = self.repo / ".worktrees/map/tasks/map.md"
        log.write_text(log.read_text(encoding="utf-8").replace("**Status:** Ready", "**Status:** Complete"),
                       encoding="utf-8")
        rejected = self.start("ui", second)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("feature/map", rejected.stderr)

    def test_unavailable_registered_worktree_blocks_new_assignments(self):
        first = self.task("map", "web/")
        second = self.task("api", "yesfly/")
        self.assertEqual(self.start("map", first).returncode, 0)
        original = (self.repo / ".worktrees/map").resolve()
        relocated = (self.repo / ".worktrees/relocated").resolve()
        self.assertTrue(original.is_relative_to(self.repo.resolve()))
        self.assertTrue(relocated.is_relative_to(self.repo.resolve()))
        original.rename(relocated)
        rejected = self.start("api", second)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("Registered worktree for feature/map is unavailable", rejected.stderr)

    def test_leading_zero_cannot_bypass_port_claim_or_reservation(self):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        first = self.task("map", "web/", "yesfly-map", port)
        second = self.task("api", "yesfly/", "yesfly-api", f"0{port}")
        reserved = self.task("data", "data/", "yesfly-data", "08080")
        self.assertEqual(self.start("map", first).returncode, 0)
        with self.subTest(case="duplicate"):
            rejected = self.start("api", second)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn(f"Host port {port} is claimed", rejected.stderr)
        with self.subTest(case="reserved"):
            rejected = self.start("data", reserved)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("Host port 8080 is reserved", rejected.stderr)

    def test_pre_push_clears_worktree_git_environment_for_tests(self):
        self.git("worktree", "add", "-q", "-b", "feature/hook", ".worktrees/hook", self.baseline)
        checkout = self.repo / ".worktrees/hook"
        test_dir = checkout / "tests/tasks"
        test_dir.mkdir(parents=True)
        (test_dir / "test_hook_environment.py").write_text(
            "import os\nimport unittest\n\n"
            "class HookEnvironment(unittest.TestCase):\n"
            "    def test_git_environment(self):\n"
            "        self.assertFalse('GIT_DIR' in os.environ, 'GIT_DIR leaked into the tests')\n"
            "        self.assertFalse('GIT_WORK_TREE' in os.environ, 'GIT_WORK_TREE leaked into the tests')\n",
            encoding="utf-8",
        )
        hooks = self.repo / ".git/hooks"
        hook = hooks / "pre-push"
        hook.write_bytes((SCRIPT.parents[1] / ".githooks/pre-push").read_bytes().replace(b"\r\n", b"\n"))
        hook.chmod(0o755)
        self.git("config", "core.hooksPath", str(hooks))
        remote = self.repo / "target.git"
        self.git("init", "-q", "--bare", str(remote))
        git_dir = self.git("-C", str(checkout), "rev-parse", "--absolute-git-dir").strip()
        result = subprocess.run(
            ["git", "push", str(remote), "HEAD:refs/heads/feature/hook"],
            cwd=checkout, env={**os.environ, "GIT_DIR": git_dir, "GIT_WORK_TREE": str(checkout)},
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Ran 1 test", result.stderr)


if __name__ == "__main__":
    unittest.main()
