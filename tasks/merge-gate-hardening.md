# Task: Make the merge gate fail closed and honour revoked verdicts

- **Status:** Ready for review
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/merge-gate.md`
- **Spec:** `tasks/merge-gate.md` (Integration handoff follow-ups), `scripts/merge_gate.py` and `.github/workflows/task-logs.yml`
- **Baseline commit:** `08302fd2869c950bb058d450c2ca921dec96a0cf`
- **Branch:** `chore/merge-gate-hardening`
- **Worktree:** `.worktrees/merge-gate-hardening`
- **Owned paths:** `scripts/merge_gate.py`, `tests/tasks/test_merge_gate.py`, `.github/workflows/task-logs.yml`, `tests/tasks/test_check_task_logs.py`, `README.md`, `agents/orchestrator.md`, `tasks/merge-gate-hardening.md`

## Objective

The merge gate is on `main`, but two follow-ups from `tasks/merge-gate.md` remain.

1. **Fail closed.** The `task-logs` gate step prints "Merge gate not run" and passes when `base/scripts/merge_gate.py` is missing. That branch only existed because `main` had no script yet. Remove it, so a missing base copy fails the check with a message that says why.
2. **Revoked verdicts.** A later `**Changes requested** for` or `**Failed** for` line naming the same SHA does not cancel an earlier `**Approved** for` or `**Passed** for`. A quoted verdict line indented four or more spaces is also accepted. A later negative verdict for a SHA must revoke the positive one for that SHA, and an indented or fenced quote must count for nothing.

## Work

- [x] Write failing tests first, in `tests/tasks/test_merge_gate.py` and wherever the workflow step is tested: a negative verdict after a positive one for the same SHA fails the gate, a negative verdict for a different SHA does not, a positive verdict after a negative one for the same SHA passes, a quoted or indented verdict line is ignored, and the workflow step has no pass-when-missing branch and fails with a message when the base copy is absent. Run them and watch them fail. Evidence: `tests/tasks/test_merge_gate.py::MergeGate::test_a_later_changes_requested_for_the_same_sha_revokes_the_approval` fails at `38fad8c~2`, passes at `38fad8c`.
- [x] Implement both changes. Evidence: `tests/tasks/test_merge_gate.py::TaskLogsWorkflow::test_the_gate_step_fails_with_a_reason_when_the_base_copy_is_missing` fails at `38fad8c~2`, passes at `38fad8c`.
- [x] Update the README and `agents/orchestrator.md` where they describe the gate, and remove any text about the bootstrap fallback. Evidence: `38fad8c`. Neither file had bootstrap text; the only one was the comment in the workflow step, replaced at `9556b57`.

## Acceptance criteria

- [x] A later `Changes requested` or `Failed` line for the same SHA makes the gate fail, and a later positive verdict for that SHA restores a pass. Evidence: `tests/tasks/test_merge_gate.py::MergeGate::test_a_later_failed_for_the_same_sha_revokes_the_pass` fails at `38fad8c~2`, passes at `38fad8c`; `test_a_positive_verdict_after_a_negative_one_for_the_same_sha_passes` guards the restore.
- [x] An indented or fenced verdict line is ignored. Evidence: `tests/tasks/test_merge_gate.py::MergeGate::test_an_indented_quote_of_a_verdict_line_counts_for_nothing` fails at `38fad8c~2`, passes at `38fad8c`. The fenced test `test_a_fenced_verdict_line_counts_for_nothing` already passed before, because fences were already skipped; it is a guard.
- [x] The gate step fails closed when `base/scripts/merge_gate.py` is missing and prints why. Evidence: `tests/tasks/test_merge_gate.py::TaskLogsWorkflow::test_the_gate_step_has_no_pass_when_missing_branch` fails at `38fad8c~2`, passes at `38fad8c`.
- [x] The full tooling suite, the task-log checker and actionlint (`rhysd/actionlint:1.7.12`) pass. Evidence: `python -m unittest discover -s tests/tasks` ran 175 tests, OK, at `38fad8c`; checker and actionlint results are in the handoff.

## Verification and handoff

Run `python -m unittest tests.tasks.test_merge_gate -v`, `python -m unittest discover -s tests/tasks`, `python scripts/check_task_logs.py` and actionlint. This task's own PR is the first the gate judges, so its log must be Complete with `**Approved** for` and `**Passed** for` lines for the final implementation SHA before the PR leaves draft. The orchestrator pushes, opens the draft PR and runs the two live checks. Until told, do not push. Record unrun checks and state the remaining limit: a PR can still edit the workflow files, so only human review or a ruleset closes that.

## Implementation handoff

Implementation SHA: `38fad8c82b160e0ecb42df793e827a118f3f0971`. Commits: `234a0a5` failing tests, `9556b57` implementation, `38fad8c` README and orchestrator text. Nothing outside `tasks/` is expected to change after `38fad8c`.

Summary:

- `scripts/merge_gate.py`: new `standing_verdict` walks the review or QA section in order using the existing `markdown_lines` fence reader and keeps the latest positive verdict that no later `**Changes requested** (for|on)` or `**Failed** (for|on)` line for the same SHA revokes. SHAs are compared as resolved commits, so an abbreviated SHA revokes a full one. A verdict must start its line or list item with at most three spaces of indent, so indented and tab-indented quotes count for nothing. It reads the section lines directly because `TaskLog.section` strips the text and would hide the indent of a first line. Other messages and exit codes are unchanged apart from "no standing line" wording that names the revocation rule.
- `.github/workflows/task-logs.yml`: the missing-base-script branch now prints "Merge gate failed: base/scripts/merge_gate.py is missing from the base commit, ..." and runs `exit 1`. Base-copy checkout, no PR code in the gate step, env-only event data and `contents: read` are unchanged.
- README and `agents/orchestrator.md` describe both changes. Neither had bootstrap-fallback text.

Compatibility: every existing `tasks/*.md` gives the same review and QA verdicts under the old `latest` and the new `standing_verdict` (checked for all task logs, no difference), including `tasks/merge-gate.md`. I did not run the gate itself against that log at its implementation SHA.

Checks run:

- Tests first at `234a0a5`: `python -m unittest tests.tasks.test_merge_gate` ran 25 tests with 10 failures: the two revoke tests (4 subtests), the abbreviated-SHA revoke, the indented-quote test (3 subtests), and the two workflow tests that need the fail-closed step. The failures were the expected missing behaviour. The other new tests are guards that already passed.
- After, at `38fad8c`: `python -m unittest tests.tasks.test_merge_gate` ran 25 tests, OK.
- `python -m unittest discover -s tests/tasks` ran 175 tests, OK.
- `python scripts/check_task_logs.py` reported 0 problems in 18 task logs.
- actionlint 1.7.12 via Docker on the repository exited 0.

Unrun checks, pending for the orchestrator, who ticks them after running them:

- Pending: this task's own pull request passes the gate on GitHub, the first live run of it. Record the PR number and run id in prose.
- Pending: a throwaway draft PR from a branch whose task log is not Complete fails the gate on GitHub with the reason shown. Close that PR and delete its branch afterwards. Record the PR number and run id in prose.
- The workflow step's fail-closed branch is tested by running its `run:` script under local bash, not on a GitHub runner. That test skips when bash is missing.

Remaining limit: a `pull_request` run uses the PR's own workflow files, so a PR can still edit `task-logs.yml` and the gate step. Only human review of workflow changes or a ruleset closes that. Negative verdict lines also need the `for` or `on` wording to be recognized.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
