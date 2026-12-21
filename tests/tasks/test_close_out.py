import contextlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import close_out as co  # noqa: E402


def entry(**over):
    base = {"branch": "feature/x", "path": ".worktrees/x", "merged": True, "clean": True, "status": "Complete"}
    base.update(over)
    return base


class Decide(unittest.TestCase):
    def test_a_merged_clean_complete_branch_is_removable(self):
        self.assertEqual(co.decide(entry()), [])

    def test_an_unmerged_branch_is_kept(self):
        self.assertIn("not merged", " ".join(co.decide(entry(merged=False))))

    def test_a_dirty_worktree_is_kept(self):
        self.assertIn("uncommitted", " ".join(co.decide(entry(clean=False))))

    def test_a_branch_with_no_worktree_ignores_cleanliness(self):
        self.assertEqual(co.decide(entry(path=None, clean=False)), [])

    def test_a_merged_clean_branch_with_no_task_log_is_removable(self):
        self.assertEqual(co.decide(entry(status=None)), [])

    def test_an_unmerged_branch_with_no_task_log_is_still_kept(self):
        self.assertEqual(len(co.decide(entry(status=None, merged=False))), 1)

    def test_a_task_that_is_not_complete_is_kept(self):
        self.assertIn("In progress", " ".join(co.decide(entry(status="In progress"))))

    def test_every_reason_is_reported(self):
        self.assertEqual(len(co.decide(entry(merged=False, clean=False, status="Ready"))), 3)


def run(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


LOG = "# Task: {n}\n\n- **Status:** {s}\n- **Role:** Coder\n- **Branch:** `{b}`\n\n## Work\n"


class RepoHelpers:
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="closeout_"))
        self.addCleanup(lambda: shutil.rmtree(self.root, ignore_errors=True))
        self.repo = self.root / "repo"
        self.repo.mkdir()
        run(self.repo, "init", "-q", "-b", "main")
        run(self.repo, "config", "user.email", "t@example.com")
        run(self.repo, "config", "user.name", "T")
        run(self.repo, "config", "commit.gpgsign", "false")
        (self.repo / "tasks").mkdir()
        self.commit("base")

    def commit(self, message):
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-q", "--allow-empty", "-m", message)

    def log(self, name, status, branch):
        (self.repo / "tasks" / f"{name}.md").write_text(LOG.format(n=name, s=status, b=branch), encoding="utf-8")

    def branch_with_worktree(self, name, merge):
        run(self.repo, "worktree", "add", "-q", "-b", name, f".worktrees/{name}", "main")
        wt = self.repo / ".worktrees" / name
        (wt / (name.replace("/", "_") + ".txt")).write_text("x", encoding="utf-8")
        run(wt, "add", "-A")
        run(wt, "commit", "-q", "-m", name)
        if merge:
            run(self.repo, "merge", "-q", "--no-ff", "-m", f"merge {name}", name)
        return wt

    def run_main(self, *args, cwd=None):
        old = os.getcwd()
        os.chdir(cwd or self.repo)
        self.addCleanup(lambda: os.chdir(old))
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = co.main(["close_out.py", *args])
        os.chdir(old)
        return code, out.getvalue()

    def branches(self):
        return set(run(self.repo, "branch", "--format=%(refname:short)").split())


class OnARealRepository(RepoHelpers, unittest.TestCase):
    def test_dry_run_lists_but_changes_nothing(self):
        self.branch_with_worktree("feature/done", merge=True)
        self.log("done", "Complete", "feature/done")
        self.commit("logs")
        code, out = self.run_main()
        self.assertEqual(code, 0)
        self.assertIn("feature/done", out)
        self.assertIn("would remove", out)
        self.assertIn("feature/done", self.branches())
        self.assertTrue((self.repo / ".worktrees" / "feature" / "done").exists())

    def test_apply_removes_the_worktree_and_branch_but_keeps_the_rest(self):
        self.branch_with_worktree("feature/done", merge=True)
        self.branch_with_worktree("feature/open", merge=False)
        self.log("done", "Complete", "feature/done")
        self.log("open", "In progress", "feature/open")
        self.commit("logs")
        code, out = self.run_main("--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branches(), {"main", "feature/open"})
        self.assertFalse((self.repo / ".worktrees" / "feature" / "done").exists())
        self.assertTrue((self.repo / ".worktrees" / "feature" / "open").exists())
        self.assertIn("kept", out)

    def test_a_dirty_worktree_is_never_removed(self):
        wt = self.branch_with_worktree("feature/done", merge=True)
        self.log("done", "Complete", "feature/done")
        self.commit("logs")
        (wt / "scratch.txt").write_text("unsaved", encoding="utf-8")
        self.run_main("--apply")
        self.assertIn("feature/done", self.branches())
        self.assertTrue((wt / "scratch.txt").exists())

    def test_a_merged_branch_with_no_task_log_is_removed(self):
        self.branch_with_worktree("chore/docs", merge=True)
        self.commit("nothing to log")
        self.run_main("--apply")
        self.assertEqual(self.branches(), {"main"})

    def test_an_unmerged_branch_with_no_task_log_is_kept(self):
        self.branch_with_worktree("chore/wip", merge=False)
        self.run_main("--apply")
        self.assertIn("chore/wip", self.branches())

    def test_the_branch_you_are_on_is_never_removed(self):
        self.log("main", "Complete", "main")
        self.commit("logs")
        self.run_main("--apply")
        self.assertIn("main", self.branches())


    def test_a_finished_branch_you_are_on_is_kept_with_a_reason(self):
        wt = self.branch_with_worktree("feature/done", merge=True)
        self.log("done", "Complete", "feature/done")
        self.commit("logs")
        code, out = self.run_main("--apply", cwd=wt)
        self.assertEqual(code, 0, out)
        self.assertIn("feature/done", out)
        self.assertIn("checked out", out)
        self.assertIn("feature/done", self.branches())

    def test_a_worktree_git_cannot_delete_is_kept_with_a_recovery_hint(self):
        wt = self.branch_with_worktree("feature/done", merge=True)
        self.log("done", "Complete", "feature/done")
        self.commit("logs")
        real_git = co.git

        def refuse_removal(*args, cwd=None):
            if args[:2] == ("worktree", "remove"):
                return subprocess.CompletedProcess(
                    args, 1, "", f"error: failed to delete '{args[2]}': Permission denied")
            return real_git(*args, cwd=cwd)

        with mock.patch.object(co, "git", refuse_removal):
            code, out = self.run_main("--apply")
        self.assertEqual(code, 1, out)
        self.assertIn("another program", out)
        self.assertIn("close_out.py --apply", out)
        self.assertIn(wt.name, out)
        self.assertIn("feature/done", self.branches())

    def test_an_empty_leftover_folder_is_removed_but_a_full_one_is_not(self):
        (self.repo / ".worktrees" / "ghost").mkdir(parents=True)
        (self.repo / ".worktrees" / "full").mkdir()
        (self.repo / ".worktrees" / "full" / "keep.txt").write_text("x", encoding="utf-8")
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        self.assertIn("ghost", out)
        self.assertTrue((self.repo / ".worktrees" / "ghost").exists())
        self.run_main("--apply")
        self.assertFalse((self.repo / ".worktrees" / "ghost").exists())
        self.assertTrue((self.repo / ".worktrees" / "full" / "keep.txt").exists())


    def test_empty_folders_inside_a_live_worktree_are_never_removed(self):
        wt = self.branch_with_worktree("feature/open", merge=False)
        (wt / "build").mkdir()
        (wt / "src" / "emptysub").mkdir(parents=True)
        (wt / "src" / "keep.py").write_text("x", encoding="utf-8")
        self.log("open", "In progress", "feature/open")
        self.commit("logs")
        code, out = self.run_main("--apply")
        self.assertEqual(code, 0, out)
        self.assertTrue((wt / "build").is_dir())
        self.assertTrue((wt / "src" / "emptysub").is_dir())
        self.assertNotIn("build", out)

    def test_a_leftover_beside_a_live_nested_worktree_is_removed_but_the_live_one_is_not(self):
        wt = self.branch_with_worktree("feature/open", merge=False)
        (wt / "build").mkdir()
        (self.repo / ".worktrees" / "feature" / "ghost").mkdir()
        self.log("open", "In progress", "feature/open")
        self.commit("logs")
        self.run_main("--apply")
        self.assertFalse((self.repo / ".worktrees" / "feature" / "ghost").exists())
        self.assertTrue((wt / "build").is_dir())
        self.assertTrue(wt.is_dir())

    def test_a_failed_sweep_message_has_no_dangling_punctuation(self):
        (self.repo / ".worktrees" / "ghost").mkdir(parents=True)
        def refuse(path):
            raise OSError(5, "Something unexpected")

        with mock.patch.object(Path, "rmdir", refuse):
            code, out = self.run_main("--apply")
        self.assertEqual(code, 1, out)
        self.assertIn("kept     empty folder", out)
        self.assertFalse(out.rstrip().endswith("."), out)

    @unittest.skipUnless(os.name == "nt", "Windows refuses to delete a folder another process has open")
    def test_a_folder_another_process_holds_open_is_kept_then_removed_once_released(self):
        wt = self.branch_with_worktree("feature/done", merge=True)
        self.log("done", "Complete", "feature/done")
        self.commit("logs")
        holder = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"], cwd=wt)
        self.addCleanup(holder.kill)
        code, out = self.run_main("--apply")
        self.assertEqual(code, 1, out)
        self.assertIn("another program", out)
        holder.kill()
        holder.wait()
        code, out = self.run_main("--apply")
        self.assertEqual(code, 0, out)
        self.assertEqual(self.branches(), {"main"})
        self.assertFalse(wt.exists())


class PostMergeHook(RepoHelpers, unittest.TestCase):
    def setUp(self):
        super().setUp()
        hooks = Path(__file__).resolve().parents[2] / ".githooks"
        run(self.repo, "config", "core.hooksPath", hooks.as_posix())
        scripts = self.repo / "scripts"
        scripts.mkdir()
        for name in ("close_out.py", "check_task_logs.py"):
            shutil.copy(Path(__file__).resolve().parents[2] / "scripts" / name, scripts / name)
        self.commit("scripts")

    def test_merging_into_main_removes_a_finished_branch(self):
        wt = self.branch_with_worktree("feature/done", merge=False)
        self.log("done", "Complete", "feature/done")
        self.commit("logs")
        run(self.repo, "merge", "-q", "--no-ff", "-m", "merge done", "feature/done")
        self.assertEqual(self.branches(), {"main"})
        self.assertFalse(wt.exists())

    def test_merging_into_another_branch_removes_nothing(self):
        wt = self.branch_with_worktree("feature/done", merge=False)
        self.log("done", "Complete", "feature/done")
        self.commit("logs")
        run(self.repo, "checkout", "-q", "-b", "other")
        run(self.repo, "merge", "-q", "--no-ff", "-m", "merge done", "feature/done")
        self.assertIn("feature/done", self.branches())
        self.assertTrue(wt.exists())


class PrePushHook(unittest.TestCase):
    GOOD = "# Task: x\n\n- **Status:** In progress\n- **Role:** Orchestrator\n\n## Work\n\n- [ ] open item\n"
    BAD = GOOD.replace("In progress", "Ready for review")

    def setUp(self):
        root = Path(tempfile.mkdtemp(prefix="prepush_"))
        self.addCleanup(lambda: shutil.rmtree(root, ignore_errors=True))
        real = Path(__file__).resolve().parents[2]
        self.remote = root / "remote.git"
        run(root, "init", "-q", "--bare", "-b", "main", str(self.remote))
        self.repo = root / "repo"
        self.repo.mkdir()
        run(self.repo, "init", "-q", "-b", "main")
        for key, value in (("user.email", "t@example.com"), ("user.name", "T"), ("commit.gpgsign", "false")):
            run(self.repo, "config", key, value)
        run(self.repo, "config", "core.hooksPath", (real / ".githooks").as_posix())
        run(self.repo, "remote", "add", "origin", str(self.remote))
        (self.repo / "scripts").mkdir()
        (self.repo / "tasks").mkdir()
        for name in ("check_task_logs.py", "close_out.py"):
            shutil.copy(real / "scripts" / name, self.repo / "scripts" / name)

    def commit_log(self, text):
        (self.repo / "tasks" / "a.md").write_text(text, encoding="utf-8")
        run(self.repo, "add", "-A")
        run(self.repo, "commit", "-q", "-m", "work")

    def push(self, *refspec):
        return subprocess.run(["git", "push", "-q", "origin", *refspec], cwd=self.repo, capture_output=True, text=True)

    def test_valid_task_logs_allow_the_push(self):
        self.commit_log(self.GOOD)
        self.assertEqual(self.push("main").returncode, 0)

    def test_an_invalid_task_log_blocks_the_push(self):
        self.commit_log(self.BAD)
        result = self.push("main")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unticked", result.stdout + result.stderr)
        self.assertEqual(run(self.remote, "branch", "--list").strip(), "")

    def test_deleting_a_remote_branch_is_never_blocked(self):
        self.commit_log(self.GOOD)
        run(self.repo, "branch", "scratch")
        self.assertEqual(self.push("main", "scratch").returncode, 0)
        self.commit_log(self.BAD)
        self.assertEqual(self.push("--delete", "scratch").returncode, 0)


if __name__ == "__main__":
    unittest.main()
