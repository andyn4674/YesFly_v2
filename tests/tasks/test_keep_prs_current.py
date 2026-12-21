"""Exercise the keep-PRs-current script with a recorded stand-in for the gh command."""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import keep_prs_current as kpc  # noqa: E402


def pr(number, state="BEHIND", draft=False, fork=False, branch=None, labels=("automerge",), armed=False):
    return {
        "labels": [{"name": name} for name in labels],
        "autoMergeRequest": {"enabledBy": {"login": "someone"}} if armed else None,
        "number": number,
        "isDraft": draft,
        "mergeStateStatus": state,
        "headRefName": branch or f"chore/pr-{number}",
        "headRefOid": f"old{number}",
        "isCrossRepository": fork,
    }


class FakeGh:
    """Records every gh call. `failing` holds argument prefixes that should fail."""

    def __init__(self, prs, failing=(), heads=None):
        self.prs, self.failing, self.calls = prs, [tuple(f) for f in failing], []
        # Successive head SHAs a PR reports after update-branch. The last one repeats.
        self.heads = heads or {}

    def __call__(self, *args):
        self.calls.append(args)
        if any(args[: len(prefix)] == prefix for prefix in self.failing):
            return 1, "boom"
        if args[:2] == ("pr", "list"):
            return 0, json.dumps(self.prs)
        if args[:2] == ("pr", "view"):
            seen = self.heads.setdefault(int(args[2]), ["new" + args[2]])
            return 0, json.dumps({"headRefOid": seen.pop(0) if len(seen) > 1 else seen[0]})
        return 0, ""

    def writes(self):
        return [call for call in self.calls if call[:2] not in (("pr", "list"), ("pr", "view"))]


def run(gh, *argv):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = kpc.main(["keep_prs_current.py", *argv], gh=gh, sleep=lambda seconds: None)
    return code, out.getvalue()


class KeepPrsCurrent(unittest.TestCase):
    def test_a_behind_labeled_pr_is_updated_then_its_required_workflows_are_dispatched(self):
        gh = FakeGh([pr(7)])
        code, out = run(gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [
            ("pr", "update-branch", "7"),
            ("workflow", "run", "task-logs.yml", "--ref", "chore/pr-7"),
            ("workflow", "run", "regression.yml", "--ref", "chore/pr-7"),
        ])

    def test_the_listing_asks_for_open_prs_with_their_labels_and_auto_merge_state(self):
        gh = FakeGh([])
        run(gh)
        listing = next(call for call in gh.calls if call[:2] == ("pr", "list"))
        self.assertIn("open", listing)
        fields = listing[listing.index("--json") + 1].split(",")
        self.assertIn("labels", fields)
        self.assertIn("autoMergeRequest", fields)

    def test_a_pr_with_auto_merge_on_and_no_label_is_updated_and_dispatched(self):
        gh = FakeGh([pr(9, labels=(), armed=True)])
        code, out = run(gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [
            ("pr", "update-branch", "9"),
            ("workflow", "run", "task-logs.yml", "--ref", "chore/pr-9"),
            ("workflow", "run", "regression.yml", "--ref", "chore/pr-9"),
        ])

    def test_a_pr_with_neither_the_label_nor_auto_merge_is_ignored(self):
        gh = FakeGh([pr(10, labels=("docs",), armed=False)])
        code, out = run(gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [])
        self.assertNotIn("#10", out)
        self.assertIn("No open PR", out)

    def test_a_pr_that_is_both_labeled_and_armed_is_handled_once(self):
        gh = FakeGh([pr(11, armed=True)])
        code, out = run(gh)
        self.assertEqual(code, 0, out)
        self.assertEqual([c for c in gh.writes() if c[:2] == ("pr", "update-branch")], [("pr", "update-branch", "11")])
        self.assertEqual(len([c for c in gh.writes() if c[:2] == ("workflow", "run")]), 2)

    def test_an_armed_draft_or_fork_pr_is_still_skipped_with_a_reason(self):
        gh = FakeGh([pr(12, draft=True, labels=(), armed=True), pr(13, fork=True, labels=(), armed=True)])
        code, out = run(gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [])
        self.assertIn("draft", out)
        self.assertIn("fork", out)

    def test_a_custom_label_selects_prs_with_that_label_and_armed_ones(self):
        gh = FakeGh([pr(14, labels=("ship",)), pr(15, labels=("automerge",)), pr(16, labels=(), armed=True)])
        code, out = run(gh, "--label", "ship")
        self.assertEqual(code, 0, out)
        updated = [c[2] for c in gh.writes() if c[:2] == ("pr", "update-branch")]
        self.assertEqual(updated, ["14", "16"])

    def test_prs_that_are_not_behind_are_left_alone_with_a_reason(self):
        gh = FakeGh([pr(1, "CLEAN"), pr(2, "BLOCKED"), pr(3, "DIRTY"), pr(4, "UNKNOWN"),
                     pr(5, draft=True), pr(6, fork=True)])
        code, out = run(gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [])
        for number in range(1, 7):
            self.assertIn(f"#{number}", out)
        self.assertIn("conflicts", out)
        self.assertIn("draft", out)
        self.assertIn("fork", out)

    def test_a_failed_update_is_reported_and_the_other_prs_still_run(self):
        gh = FakeGh([pr(1), pr(2)], failing=[("pr", "update-branch", "1")])
        code, out = run(gh)
        self.assertEqual(code, 1)
        self.assertIn("#1", out)
        self.assertIn("boom", out)
        self.assertNotIn(("workflow", "run", "task-logs.yml", "--ref", "chore/pr-1"), gh.calls)
        self.assertIn(("workflow", "run", "regression.yml", "--ref", "chore/pr-2"), gh.calls)

    def test_a_failed_dispatch_is_reported_and_the_other_workflow_is_still_dispatched(self):
        gh = FakeGh([pr(3)], failing=[("workflow", "run", "task-logs.yml")])
        code, out = run(gh)
        self.assertEqual(code, 1)
        self.assertIn("task-logs.yml", out)
        self.assertIn(("workflow", "run", "regression.yml", "--ref", "chore/pr-3"), gh.calls)

    def test_a_failed_listing_exits_non_zero_and_changes_nothing(self):
        gh = FakeGh([], failing=[("pr", "list")])
        code, out = run(gh)
        self.assertEqual(code, 1)
        self.assertEqual(gh.writes(), [])

    def test_nothing_to_do_says_so(self):
        code, out = run(FakeGh([]))
        self.assertEqual(code, 0)
        self.assertIn("No open PR", out)

    def test_dry_run_lists_but_changes_nothing(self):
        gh = FakeGh([pr(8)])
        code, out = run(gh, "--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(gh.writes(), [])
        self.assertIn("would update #8", out)


    def test_dispatch_waits_until_the_branch_head_has_moved(self):
        gh = FakeGh([pr(5)], heads={5: ["old5", "old5", "new5"]})
        code, out = run(gh)
        self.assertEqual(code, 0, out)
        views = [i for i, call in enumerate(gh.calls) if call[:2] == ("pr", "view")]
        first_dispatch = next(i for i, call in enumerate(gh.calls) if call[:2] == ("workflow", "run"))
        self.assertEqual(len(views), 3)
        self.assertLess(views[-1], first_dispatch)

    def test_a_head_that_never_moves_is_a_failure_and_dispatches_nothing(self):
        gh = FakeGh([pr(6), pr(7)], heads={6: ["old6"]})
        code, out = run(gh)
        self.assertEqual(code, 1)
        self.assertIn("#6", out)
        self.assertIn("did not move", out)
        self.assertNotIn(("workflow", "run", "task-logs.yml", "--ref", "chore/pr-6"), gh.calls)
        self.assertIn(("workflow", "run", "task-logs.yml", "--ref", "chore/pr-7"), gh.calls)

    def test_unreadable_listing_output_is_a_clean_failure(self):
        class Garbled(FakeGh):
            def __call__(self, *args):
                self.calls.append(args)
                return 0, "<html>not json</html>"

        code, out = run(Garbled([]))
        self.assertEqual(code, 1)
        self.assertIn("unreadable", out)

    def test_a_label_option_without_a_value_is_a_usage_error(self):
        gh = FakeGh([])
        code, out = run(gh, "--label")
        self.assertEqual(code, 2)
        self.assertIn("--label needs a value", out)
        self.assertEqual(gh.calls, [])

    def test_a_full_page_of_results_is_flagged_as_possibly_truncated(self):
        code, out = run(FakeGh([pr(n, "CLEAN") for n in range(1, 101)]))
        self.assertEqual(code, 0)
        self.assertIn("100", out)
        self.assertIn("more", out)


class AutomergeWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / ".github/workflows/pr-automerge.yml").read_text(encoding="utf-8")

    def job(self, name):
        start = self.text.index(f"\n  {name}:")
        later = [self.text.find(f"\n  {other}:", start + 1) for other in ("arm", "disarm", "keep-current")]
        ends = [i for i in later if i > start]
        return self.text[start: min(ends) if ends else len(self.text)]

    def test_labeling_triggers_on_pull_request_and_never_checks_out_pr_code(self):
        # pull_request_target runs of this workflow ended in startup_failure with no jobs, so the
        # label jobs use pull_request, which can be tested on the PR itself.
        self.assertIn("pull_request:", self.text)
        self.assertNotIn("pull_request_target", self.text)
        self.assertIn("types: [labeled, unlabeled, opened, reopened, ready_for_review]", self.text)
        arm = self.job("arm")
        self.assertNotIn("actions/checkout", arm)
        self.assertIn("gh pr merge", arm)
        self.assertIn("--auto --merge", arm)
        self.assertIn("github.event_name == 'pull_request'", arm)
        self.assertIn("automerge", arm)

    def test_label_jobs_run_only_for_a_pull_request_from_this_repository(self):
        for name in ("arm", "disarm"):
            with self.subTest(job=name):
                self.assertIn("github.event.pull_request.head.repo.full_name == github.repository", self.job(name))

    def test_arming_also_happens_when_a_pr_is_opened_reopened_or_made_ready(self):
        arm = self.job("arm")
        for action in ("opened", "reopened", "ready_for_review"):
            self.assertIn(f"github.event.action == '{action}'", arm)

    def test_opening_arms_only_a_non_draft_pr_that_dependabot_did_not_open(self):
        arm = self.job("arm")
        self.assertIn("github.event.pull_request.draft == false", arm)
        self.assertIn("github.event.pull_request.user.login != 'dependabot[bot]'", arm)

    def test_the_label_path_still_arms_and_disarm_is_unchanged(self):
        arm = self.job("arm")
        self.assertIn("github.event.action == 'labeled' && github.event.label.name == 'automerge'", arm)
        self.assertIn("github.event.action == 'unlabeled'", self.job("disarm"))

    def test_keep_current_never_runs_for_a_pull_request_event(self):
        self.assertIn("github.event_name != 'pull_request'", self.job("keep-current"))

    def test_removing_the_label_turns_auto_merge_off_with_the_same_permissions_as_turning_it_on(self):
        disarm = self.job("disarm")
        self.assertIn("--disable-auto", disarm)
        self.assertIn("contents: write", disarm)
        self.assertIn("pull-requests: write", disarm)

    def test_keep_current_runs_only_from_main_even_when_dispatched_by_hand(self):
        self.assertIn("github.ref == 'refs/heads/main'", self.job("keep-current"))

    def triggers(self):
        return self.text[self.text.index("\non:"): self.text.index("\npermissions:")]

    def test_there_is_no_push_trigger_so_a_push_to_main_does_not_update_prs(self):
        triggers = self.triggers()
        self.assertNotIn("push:", triggers)
        self.assertNotIn("branches:", triggers)

    def test_the_manual_dispatch_trigger_stays(self):
        self.assertIn("workflow_dispatch:", self.triggers())

    def test_a_manual_dispatch_runs_the_keep_current_script(self):
        keep = self.job("keep-current")
        self.assertIn("python scripts/keep_prs_current.py", keep)
        self.assertIn("actions: write", keep)

    def test_nothing_is_granted_by_default_and_each_job_declares_its_own_permissions(self):
        self.assertIn("\npermissions: {}\n", self.text)
        for name in ("arm", "disarm", "keep-current"):
            with self.subTest(job=name):
                self.assertIn("\n    permissions:\n", self.job(name))

    def test_event_data_never_reaches_a_shell_command_directly(self):
        for line in self.text.splitlines():
            if line.strip().startswith(("run:", "gh ", "python ")):
                self.assertNotIn("${{", line, line)


if __name__ == "__main__":
    unittest.main()
