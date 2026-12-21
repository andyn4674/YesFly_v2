"""Exercise the pull request scope classifier, including its command line."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/pr_scope.py"
sys.path.insert(0, str(ROOT / "scripts"))

import pr_scope  # noqa: E402


class Classify(unittest.TestCase):
    def test_docs_tasks_and_the_root_readme_are_docs_only(self):
        for paths in (["docs/spec.md"], ["tasks/thing.md"], ["README.md"],
                      ["docs/a/b.png", "tasks/x.md", "README.md"]):
            with self.subTest(paths=paths):
                self.assertEqual(pr_scope.classify(paths), "docs-only")

    def test_everything_else_is_full(self):
        for path in ("app/main.py", "tests/api/test_x.py", "data/generated/austin-demo.json",
                     "requirements-e2e.txt", "Dockerfile", "compose.yaml", ".github/workflows/regression.yml",
                     "scripts/merge_gate.py", "AGENTS.md", "agents/coder.md", ".gitignore"):
            with self.subTest(path=path):
                self.assertEqual(pr_scope.classify([path]), "full")

    def test_lookalikes_are_full(self):
        for path in ("web/docs/x.md", "Docs/x.md", "DOCS/x.md", "Tasks/x.md", "readme.md", "Readme.md",
                     "web/README.md", "docs", "docsx/a.md", "tasks", "README.md.bak", "README.mdx"):
            with self.subTest(path=path):
                self.assertEqual(pr_scope.classify([path]), "full")

    def test_an_empty_list_is_full(self):
        self.assertEqual(pr_scope.classify([]), "full")

    def test_uncertain_path_forms_are_full(self):
        for path in ("docs/../app/main.py", "../docs/x.md", "/docs/x.md", "docs\\x.md", 'docs/"x".md',
                     "docs/'x'.md", "docs/a\tb.md", "docs/a\nb.md", "docs/a\x00b.md", "docs/a\x7fb.md",
                     "", "docs/./x.md", "docs//x.md"):
            with self.subTest(path=path):
                self.assertEqual(pr_scope.classify([path]), "full")

    def test_docs_plus_code_is_full(self):
        self.assertEqual(pr_scope.classify(["docs/spec.md", "app/main.py"]), "full")

    def test_the_forcing_paths_are_the_ones_outside_the_whitelist(self):
        self.assertEqual(pr_scope.forcing_paths(["docs/a.md", "app/x.py", "../y"]), ["app/x.py", "../y"])
        self.assertEqual(pr_scope.forcing_paths(["docs/a.md"]), [])
        self.assertEqual(pr_scope.forcing_paths([]), [])


class GitRepo(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.repo = Path(scratch.name) / "repo"
        self.repo.mkdir()
        self.scratch = Path(scratch.name)
        self.git("init", "-b", "main")
        self.write("docs/a.md", "alpha line one\nalpha line two\nalpha line three\nalpha four\n")
        self.write("app/code.py", "print('x')\n")
        self.write("README.md", "readme\n")
        self.base = self.commit("Base")
        self.git("checkout", "-b", "work")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Scope", "-c", "user.email=scope@example.invalid",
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

    def head(self):
        return self.git("rev-parse", "HEAD")

    def cli(self, *args, output=None):
        env = {k: v for k, v in os.environ.items() if k != "GITHUB_OUTPUT"}
        if output is not None:
            env["GITHUB_OUTPUT"] = str(output)
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args], cwd=self.repo, capture_output=True, text=True,
            encoding="utf-8", check=False, env=env,
        )


class ChangedPaths(GitRepo):
    def test_lists_the_paths_changed_since_the_merge_base(self):
        self.write("docs/b.md", "b\n")
        self.commit("Docs")
        self.assertEqual(pr_scope.changed_paths(self.base, self.head(), cwd=self.repo), ["docs/b.md"])

    def test_three_dot_diff_ignores_changes_that_landed_on_the_base_branch(self):
        self.git("checkout", "main")
        self.write("app/other.py", "base side\n")
        new_base = self.commit("Base moves on")
        self.git("checkout", "work")
        self.write("docs/b.md", "b\n")
        self.commit("Docs")
        self.assertEqual(pr_scope.changed_paths(new_base, self.head(), cwd=self.repo), ["docs/b.md"])

    def test_a_rename_out_of_docs_lists_both_sides_and_is_full(self):
        self.git("mv", "docs/a.md", "app/a.md")
        self.commit("Move out of docs")
        paths = pr_scope.changed_paths(self.base, self.head(), cwd=self.repo)
        self.assertEqual(sorted(paths), ["app/a.md", "docs/a.md"])
        self.assertEqual(pr_scope.classify(paths), "full")

    def test_a_rename_into_docs_lists_both_sides_and_is_full(self):
        self.git("mv", "app/code.py", "docs/code.py")
        self.commit("Move into docs")
        paths = pr_scope.changed_paths(self.base, self.head(), cwd=self.repo)
        self.assertEqual(sorted(paths), ["app/code.py", "docs/code.py"])
        self.assertEqual(pr_scope.classify(paths), "full")

    def test_a_rename_inside_docs_is_docs_only(self):
        self.git("mv", "docs/a.md", "docs/b.md")
        self.commit("Rename inside docs")
        paths = pr_scope.changed_paths(self.base, self.head(), cwd=self.repo)
        self.assertEqual(pr_scope.classify(paths), "docs-only")

    def test_a_git_error_raises(self):
        with self.assertRaises(pr_scope.ScopeError):
            pr_scope.changed_paths("0" * 40, self.head(), cwd=self.repo)


class CommandLine(GitRepo):
    def output(self):
        return self.scratch / "out"

    def test_a_docs_only_diff_writes_docs_only_true(self):
        self.write("docs/b.md", "b\n")
        self.commit("Docs")
        out = self.output()
        result = self.cli(self.base, self.head(), output=out)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(out.read_text(encoding="utf-8").split(), ["docs_only=true"])
        self.assertIn("docs-only", result.stdout)

    def test_a_full_diff_writes_false_and_names_the_forcing_paths(self):
        self.write("docs/b.md", "b\n")
        self.write("app/new.py", "n\n")
        self.commit("Mixed")
        out = self.output()
        result = self.cli(self.base, self.head(), output=out)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(out.read_text(encoding="utf-8").split(), ["docs_only=false"])
        self.assertIn("app/new.py", result.stdout)
        self.assertNotIn("docs/b.md", result.stdout)

    def test_a_git_error_gives_full_and_says_why(self):
        out = self.output()
        result = self.cli("0" * 40, self.head(), output=out)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(out.read_text(encoding="utf-8").split(), ["docs_only=false"])
        self.assertIn("full", result.stdout.lower())

    def test_missing_shas_give_full(self):
        for args in ((), ("", ""), (self.base, "")):
            with self.subTest(args=args):
                out = self.scratch / f"out{len(args)}{bool(args and args[-1])}"
                result = self.cli(*args, output=out)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(out.read_text(encoding="utf-8").split(), ["docs_only=false"])

    def test_no_github_output_still_prints_the_decision(self):
        self.write("docs/b.md", "b\n")
        self.commit("Docs")
        result = self.cli(self.base, self.head())
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("docs-only", result.stdout)


if __name__ == "__main__":
    unittest.main()
