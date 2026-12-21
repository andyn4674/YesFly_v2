# Task: Make the merge gate fail closed and honour revoked verdicts

- **Status:** Complete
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

**Approved** for `38fad8c82b160e0ecb42df793e827a118f3f0971`

Reviewed the diff from baseline `08302fd` to `38fad8c`. The head `bfe4345` differs from it only under `tasks/`.

Evidence checked:

- Before and after. `234a0a5` (`38fad8c~2`) differs from `38fad8c` in `scripts/merge_gate.py`, the workflow, README and orchestrator text. I ran `python -m unittest tests.tasks.test_merge_gate` on an extracted copy of `234a0a5`: 25 tests, 10 failures (revoke for `for` and `on`, abbreviated SHA, indented quote, and both workflow fail-closed tests). At `38fad8c`: 25 tests OK. The cited evidence tests exist and fail before as recorded.
- `python -m unittest discover -s tests/tasks`: 175 tests OK. `python scripts/check_task_logs.py`: 0 problems in 18 task logs. actionlint not rerun by me; the coder's run is recorded above.
- Compatibility. Old `TaskLog.latest` and new `standing_verdict` give identical review and QA verdicts for every `tasks/*.md` (0 differences). `python scripts/merge_gate.py` with `GATE_BRANCH=chore/merge-gate` passes at `d7143e58be672e5f0592f5509f9700bd7a1ec9d7` and at the log's last commit.
- Adversarial cases, each under LF and CRLF, all as specified: a later negative for the same SHA revokes (full, abbreviated, either direction); a negative for another SHA does not; a later positive restores; a fenced, 4-space, tab or nested-list (4+) negative is ignored; a positive at 1 to 3 spaces counts and one at 4 spaces does not; several rounds (old SHA then a new one) leave the newest positive standing.
- Deviation. Reading `log.sections[name]` directly is sound. It uses the same name precedence as `TaskLog.section`, goes through the same `markdown_lines` fence reader, and only avoids the `.strip()` that would drop the indent of the first line.
- Workflow. The missing-base branch prints a reason and runs `exit 1`; the other branches are unchanged (non-PR events skip, base checkout of the base SHA, env-only event data, `contents: read`). There is no remaining pass-when-missing path. GitHub Actions docs (Context7) confirm the default Linux shell is `bash -e {0}` and a non-zero exit fails the step. The local-bash test of the step's `run:` script is sufficient for the shell logic. It cannot show that the checkout and `if:` wiring behave on a hosted runner, which the pending live PR checks cover.
- Docs. README and `agents/orchestrator.md` describe the revocation rule, the indent and fence rule and the fail-closed step, and keep the limit that a PR can still edit the workflow files.

Non-blocking observations, no change required for approval:

1. `scripts/merge_gate.py:21-24`. Negative lines need the lowercase 40-hex backticked form and the words `for` or `on`. `**Changes requested** of`, `**Changes requested:**`, or an uppercase SHA do not revoke. Already stated as a limit in the handoff; consider adding it to the README.
2. `scripts/task_queue.py` `FENCE` accepts any indent, so a 4-space-indented line starting with three backticks opens a fence and hides a later real negative verdict. This is old behaviour that the new revocation rule now relies on. Low risk; worth a follow-up.

## QA handoff

**Passed** for `38fad8c82b160e0ecb42df793e827a118f3f0971`

QA ran on approved SHA `38fad8c82b160e0ecb42df793e827a118f3f0971`. The checked-out HEAD is `88bebf63d70a82bcc5dd9a0e1c43c46b1cc1ee51`, which differs from it only under `tasks/`. `git diff --quiet 38fad8c HEAD -- . ':(exclude)tasks'` exits 0. Checks ran in the worktree, and before-state checks ran on `git archive 234a0a5` extracted to scratch.

Commands and results:

- `python -m unittest tests.tasks.test_merge_gate -v`: 25 tests, OK.
- `python -m unittest discover -s tests/tasks`: 175 tests, OK.
- `python scripts/check_task_logs.py`: 0 problems in 18 task logs, exit 0.
- actionlint: `MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/repo" -w /repo rhysd/actionlint:1.7.12`, exit 0, no output. Docker was available.
- Before state: `python -I` on the `234a0a5` extract, `tests.tasks.test_merge_gate`: 25 tests, 10 failures. They are the two revoke tests for `for` and `on`, the abbreviated-SHA revoke, the indented quote (3 subtests), and the two workflow fail-closed tests. This matches the coder's record.

Synthetic-repo checks of `scripts/merge_gate.py` through `python -I` on the `38fad8c` scripts. The `234a0a5` result is shown for comparison.

- (a) Complete, Approved and Passed for one ancestor SHA, only `tasks/` changed after: after PASS (exit 0), before PASS.
- (b) (a) plus a later `**Changes requested** for` for that SHA: after FAIL (exit 1), reason "The review handoff has no standing line starting **Approved** for ...". Before PASS, which is the bug.
- (c) (b) plus a later `**Approved** for` for that SHA: after PASS, before PASS.
- (d) `**Failed** on` for a different SHA only: after PASS, before PASS.
- (e1) A four-space indented `**Changes requested** for` after the Approved: after PASS, before PASS. The indented line is ignored.
- (e2) The same negative line inside a fenced block: after PASS, before PASS. Ignored.
- (e3) Only a four-space indented `**Approved** for` and no real verdict: after FAIL (exit 1), same review reason. Before PASS. This is an extra case.
- (f1) Status `Ready for QA`: FAIL, "Status is Ready for QA, not Complete." Same before and after.
- (f2) No task log names the branch: FAIL, "no task log under tasks/ has Branch `chore/x`". Same before and after.
- (f3) Actor `dependabot[bot]` with a pull_request event: SKIP, exit 0, "Dependabot PRs use their own auto-merge flow." Same before and after.
- (f4) Push event: SKIP, exit 0, "the push event is not a pull request." Same before and after.

Workflow step, extracted from `.github/workflows/task-logs.yml` and run with `bash -e`:

- Base copy absent: prints "Merge gate failed: base/scripts/merge_gate.py is missing from the base commit, so the gate cannot judge this pull request." and exits 1.
- Base copy present: runs `python base/scripts/merge_gate.py`, which prints the Passed message and exits 0.

Workflow read-through: there is no pass-when-missing path. The base copy comes from a separate checkout of `github.event.pull_request.base.sha` at `path: base`. Event data reaches the gate step only through its `env:` block. Top-level `permissions` is `contents: read`. Each checkout sets `persist-credentials: false`.

Verdict: Passed for the approved SHA. Two checks need a live GitHub run and are pending for the orchestrator, not failed. (1) This PR's own gate run on GitHub. (2) A throwaway draft PR whose branch log is not Complete, which should fail the gate on GitHub with the reason shown. The hosted-runner checkout and `if:` wiring are covered only by these live runs. Limit unchanged: a PR can still edit the workflow files. Known items from the brief were not failed.

## Integration handoff

The orchestrator checked the review and QA verdicts against `38fad8c82b160e0ecb42df793e827a118f3f0971`. Only `tasks/` files changed after it. The two live GitHub checks run after the pull request is open, and their results are recorded below. The task is Complete once the pull request's required checks pass and the human approves the merge.

Follow-ups, not blocking:
- Negative verdicts are only recognised in the lowercase backticked 40-hex form with `for` or `on`. The README could say so.
- `FENCE` in `scripts/task_queue.py` accepts any indent, so a line indented four spaces that starts with three backticks opens a fence and can hide a later real negative verdict. This predates this task.
- Wire the `KEEP_CURRENT_TOKEN` secret into the keep-current job, with a live test.

Live checks, run on GitHub:
- This task's own pull request (PR 32) passed the gate. The `task-logs` run was 50733429892, and its log shows `Merge gate passed: tasks/merge-gate-hardening.md is Complete with review and QA for one SHA that the head extends only within tasks/.`
- A throwaway draft pull request (PR 33) from a branch whose task log had Status In progress failed the gate. The `task-logs` run was 50734332728, and its log shows `Merge gate failed for tasks/gate-fail-probe.md:` and `Status is In progress, not Complete.` The PR was closed unmerged and its branch deleted.
