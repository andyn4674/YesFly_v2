# Task: Merge every PR automatically once review and QA are recorded

- **Status:** Complete
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/automerge-trigger-fix.md`, `tasks/automerge-permissions-test.md`
- **Spec:** this file, `tasks/pr-freshness.md` and `.github/workflows/pr-automerge.yml`
- **Baseline commit:** `133bc25d874bc4075c4654c7a5f81f0c378599ac`
- **Branch:** `chore/merge-gate`
- **Worktree:** `.worktrees/merge-gate`
- **Owned paths:** `scripts/merge_gate.py`, `tests/tasks/test_merge_gate.py`, `.github/workflows/task-logs.yml`, `.github/workflows/pr-automerge.yml`, `scripts/keep_prs_current.py`, `tests/tasks/test_keep_prs_current.py`, `README.md`, `agents/orchestrator.md`, `tasks/merge-gate.md`

## Objective

The human chose to stop adding the `automerge` label by hand. Auto-merge should turn on for every ordinary PR, and the required `task-logs` check should refuse the merge unless the workflow in `AGENTS.md` was followed. The human's approval then lives in the process, not in a label.

## Design decisions, already made

- **Gate.** A new `scripts/merge_gate.py` runs as a step of the existing `task-logs` job, so the set of required checks does not change and no ruleset edit is needed. For a PR it finds the task log whose `Branch` field names the PR's head branch, and passes only when all of these hold: the log's Status is `Complete`; it has a review verdict (a line starting `**Approved** for` and a backticked SHA) and a QA verdict (`**Passed** for` and a backticked SHA) for the same SHA; that SHA is an ancestor of the PR head; and nothing outside `tasks/` changed between that SHA and the head. Reuse the parsing and changed-files helpers in `scripts/check_task_logs.py` and `scripts/task_queue.py` instead of writing new ones.
- **Who the gate skips.** Dependabot PRs (their own auto-merge flow stays as it is) and pushes to `main`, `workflow_dispatch` and schedule runs. A non-Dependabot PR with no task log naming its branch fails with a message that says to add one, so chore and docs PRs get a small task file too.
- **Where the script runs from.** The step runs the base branch's copy of `merge_gate.py`, checked out into a separate directory, against the PR's task log, so a PR cannot change the rule that judges it. State in the handoff that a PR can still edit the workflow file itself, because a `pull_request` run uses the PR's workflow, and that only a ruleset-level control or human review closes that. Do not claim more than the gate does.
- **Arming.** `pr-automerge.yml` also arms auto-merge when a PR is opened, reopened or marked ready for review, for a non-draft PR from this repository that Dependabot did not open. Keep the label as a manual path and keep the disarm job. Keep the same-repository guard, the empty top-level `permissions`, no checkout of PR code, and the rule that event data reaches a shell only through env.

## Work

- [x] Write failing tests in `tests/tasks/test_merge_gate.py` for each gate rule: passes with Complete, Approved and Passed for one ancestor SHA; fails for a status other than Complete, a missing or mismatched verdict, a SHA that is not an ancestor, a non-`tasks/` change after the SHA, and no task log for the branch; skips Dependabot and non-PR events. Run them and watch them fail. Evidence: `tests/tasks/test_merge_gate.py::MergeGate::test_passes_with_complete_approved_and_passed_for_one_ancestor_sha`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_status_is_not_complete`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_without_a_review_verdict`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_without_a_qa_verdict`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_the_verdicts_name_different_shas`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_the_approved_sha_is_not_an_ancestor_of_the_head`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_a_file_outside_tasks_changed_after_the_approved_sha`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_and_says_to_add_a_log_when_no_task_log_names_the_branch`, `tests/tasks/test_merge_gate.py::MergeGate::test_skips_dependabot`, `tests/tasks/test_merge_gate.py::MergeGate::test_skips_events_that_are_not_pull_requests`, failing at `4b96b76~1`, passing at `4b96b76`.
- [x] Implement `scripts/merge_gate.py` and the step in `task-logs.yml`, using the base copy. Evidence: `tests/tasks/test_merge_gate.py::TaskLogsWorkflow::test_the_gate_runs_from_a_separate_checkout_of_the_base_branch`, `tests/tasks/test_merge_gate.py::TaskLogsWorkflow::test_event_data_reaches_the_gate_only_through_env`, failing at `4b96b76~1`, passing at `4b96b76`.
- [x] Change the workflow tests in `tests/tasks/test_keep_prs_current.py` to expect arming on opened, reopened and ready_for_review, and watch them fail. Then change `pr-automerge.yml`. Evidence: `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_arming_also_happens_when_a_pr_is_opened_reopened_or_made_ready`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_opening_arms_only_a_non_draft_pr_that_dependabot_did_not_open`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_the_label_path_still_arms_and_disarm_is_unchanged`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_labeling_triggers_on_pull_request_and_never_checks_out_pr_code`, failing at `13d1ca6~1`, passing at `13d1ca6`.
- [x] Document the flow in `README.md` and `agents/orchestrator.md`, including the limit above. Evidence: 510d73e.
- [x] Extend `scripts/keep_prs_current.py` to also update and dispatch for open, non-draft, same-repository PRs with auto-merge enabled, handling a labeled and armed PR once, and extend the FakeGh tests first. Evidence: `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_the_listing_asks_for_open_prs_with_their_labels_and_auto_merge_state`, `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_a_pr_with_neither_the_label_nor_auto_merge_is_ignored`, `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_a_custom_label_selects_prs_with_that_label_and_armed_ones`, `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_a_pr_with_auto_merge_on_and_no_label_is_updated_and_dispatched`, `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_a_pr_that_is_both_labeled_and_armed_is_handled_once`, `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_an_armed_draft_or_fork_pr_is_still_skipped_with_a_reason`, the first three failing at `d7143e5~1`, all passing at `d7143e5`.
- [x] Update the README sentence and the `pr-automerge.yml` comment that said only labeled PRs are kept current, and add the `KEEP_CURRENT_TOKEN` expiry guidance to `agents/orchestrator.md`. Evidence: d7143e5.

## Acceptance criteria

- [x] Each gate rule above is covered by a test that fails before the implementation. Evidence: `tests/tasks/test_merge_gate.py::MergeGate::test_passes_with_complete_approved_and_passed_for_one_ancestor_sha`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_status_is_not_complete`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_without_a_review_verdict`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_without_a_qa_verdict`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_the_verdicts_name_different_shas`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_the_approved_sha_is_not_an_ancestor_of_the_head`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_when_a_file_outside_tasks_changed_after_the_approved_sha`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_and_says_to_add_a_log_when_no_task_log_names_the_branch`, `tests/tasks/test_merge_gate.py::MergeGate::test_skips_dependabot`, `tests/tasks/test_merge_gate.py::MergeGate::test_skips_events_that_are_not_pull_requests`, failing at `4b96b76~1`, passing at `4b96b76`.
- [x] The gate runs inside the `task-logs` job from the base copy of the script, never skips a non-Dependabot PR silently, and prints why it failed. Evidence: `tests/tasks/test_merge_gate.py::TaskLogsWorkflow::test_the_gate_runs_from_a_separate_checkout_of_the_base_branch`, `tests/tasks/test_merge_gate.py::TaskLogsWorkflow::test_event_data_reaches_the_gate_only_through_env`, `tests/tasks/test_merge_gate.py::MergeGate::test_fails_and_says_to_add_a_log_when_no_task_log_names_the_branch`, failing at `4b96b76~1`, passing at `4b96b76`.
- [x] A non-draft PR from this repository gets auto-merge on open, and the existing guards and the label path still hold. Evidence: `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_arming_also_happens_when_a_pr_is_opened_reopened_or_made_ready`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_opening_arms_only_a_non_draft_pr_that_dependabot_did_not_open`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_the_label_path_still_arms_and_disarm_is_unchanged`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_labeling_triggers_on_pull_request_and_never_checks_out_pr_code`, failing at `13d1ca6~1`, passing at `13d1ca6`.
- [x] The full tooling suite, the task-log checker and actionlint (`rhysd/actionlint:1.7.12`) pass. Evidence: `python -m unittest discover -s tests/tasks`, `python scripts/check_task_logs.py` and the actionlint command in the handoff, run at 510d73e.
- Pending, not a checkbox until a draft PR exists (the checker rejects unticked boxes in review): a live check on the draft PR: the gate passes on this task's own PR once its log is Complete, and fails on a throwaway draft PR with an incomplete log. Record both run ids in prose, not on checkbox lines. Evidence: the PR number and the run ids, in the handoff.

## Verification and handoff

Run `python -m unittest tests.tasks.test_merge_gate tests.tasks.test_keep_prs_current -v`, `python -m unittest discover -s tests/tasks`, `python scripts/check_task_logs.py` and actionlint. This task's own PR must pass the gate, which is a useful check of the design. Open the PR as a draft only after the orchestrator says so; until then do not push. Record unrun checks. State the limit above in the handoff.

## Implementation handoff

Implementation commit: `510d73e` (`510d73ef88910272e6688042395897595a1a19ba`). Only `tasks/` changes follow it. Commits: tests `5bd34d5` (failing), gate script and `task-logs.yml` step `4b96b76`, `pr-automerge.yml` `13d1ca6`, docs `510d73e`.

Summary:
- `scripts/merge_gate.py` reads GATE_EVENT, GATE_ACTOR, GATE_BRANCH and GATE_HEAD from the environment, reuses `TaskLog` and `as_commit` (task_queue) and `git_changed_between` (check_task_logs), and prints every reason it fails. It skips non-pull_request events and Dependabot. It fails when no log names the branch (the message says to add one), when more than one does, or on any rule in the task. Verdict lines must be `**Approved** for` or `**Passed** for` followed by a backticked SHA, and the latest line wins.
- `task-logs.yml` checks out the PR base SHA into `base/` (pull_request only) and runs `python base/scripts/merge_gate.py` with event data passed only through env.
- `pr-automerge.yml` also arms on opened, reopened and ready_for_review for a non-draft PR from this repository whose author is not `dependabot[bot]`. The label arm path, disarm job, same-repository guard, empty top-level permissions, no PR-code checkout and env-only event data are unchanged.
- README and orchestrator instructions describe the flow and the limit.

Checks, all from this worktree:
- Before the implementation, `python -m unittest tests.tasks.test_merge_gate tests.tasks.test_keep_prs_current` at `5bd34d5` ran 36 tests with 17 failures: ten gate tests (script missing), two `task-logs.yml` workflow tests, and the arming tests in `test_keep_prs_current.py`.
- After `13d1ca6` the same command passes. `python -m unittest discover -s tests/tasks` ran 157 tests, OK. `python scripts/check_task_logs.py` reported 0 problems in 17 task logs. In PowerShell, `docker run --rm -v "${PWD}:/repo" -w /repo rhysd/actionlint:1.7.12` exited 0 with no findings.

Unrun checks and pending items:
- The live check is pending until a draft PR exists. Nothing was pushed. It needs the gate to pass on this task's own PR once its log is Complete, and to fail on a throwaway draft PR with an incomplete log. The PR number and both run ids will be recorded here in prose. The criterion is a plain bullet in the file, not a checkbox, because the checker rejects unticked boxes in Ready for review.
- Bootstrap: the base commit has no `scripts/merge_gate.py`, so this task's own PR has no base copy to run. The step then prints "Merge gate not run" and passes, so this PR will not exercise the gate. The first PR after it merges will. The live pass and fail checks need the gate on main first, or the orchestrator can accept a manual run of the branch script.
- Not simulated locally: the hosted-runner behaviour of the base checkout and the `opened` arming itself.

Stated limit: a `pull_request` run uses the PR's own workflow files, so a PR can still edit `task-logs.yml` (for example remove the gate step) or `pr-automerge.yml`. The gate protects against a PR changing the script that judges it, not the workflow that calls it. Only human review of workflow changes or a ruleset-level control closes that.

Other findings for the orchestrator:
- `scripts/keep_prs_current.py` lists only PRs with the `automerge` label, so a PR armed on open without the label will not be brought up to date after another merge and can stall behind the branch-current rule. Not changed here, since it is outside the stated design.
- The gate reads the task log from the PR merge-ref checkout, and checks ancestry and changes against the PR head SHA.

### Second round

The coordinator extended the task after the first handoff. The bootstrap behaviour (the gate step passes with a notice when the base commit has no `scripts/merge_gate.py`) was accepted as is.

Implementation commit: `d7143e5` (`d7143e58be672e5f0592f5509f9700bd7a1ec9d7`), which supersedes `510d73e`. Commits: failing tests `87de919`, implementation, workflow comment and docs `d7143e5`. Only `tasks/` changes follow it.

Summary:
- `scripts/keep_prs_current.py` lists all open PRs once, with the `labels` and `autoMergeRequest` fields (both are listed by the gh manual for `gh pr list --json`, checked with Context7), and keeps those that carry the label or have auto-merge on. A PR that is both appears once in the listing, so it is handled once. Skip reasons (draft, fork, conflicts, not behind), exit codes, the head-moved wait, dry-run output and the truncation warning are unchanged. The empty message is now "No open PR carries the automerge label or has auto-merge on." The truncation warning now speaks of open PRs, since the listing is no longer filtered by label, so a repository with more than 100 open PRs can truncate sooner.
- The README sentence and the `pr-automerge.yml` comment now say labeled or armed PRs. Not changed: the keep-current job still uses GITHUB_TOKEN and no secret.
- `agents/orchestrator.md` has a short note on the `KEEP_CURRENT_TOKEN` expiry (no later than 2027-03-20) and what to do. No workflow uses the secret.

Checks: before the implementation, `python -m unittest tests.tasks.test_keep_prs_current` at `87de919` ran 29 tests with 3 failures (the listing fields, the ignored unlabeled and unarmed PR, and the custom label test). The other new tests pass there because the stand-in gh returns every PR regardless of the filter, so they guard the selection logic rather than prove the old listing. After `d7143e5` they pass (OK). `python -m unittest discover -s tests/tasks` ran 162 tests, OK. `python scripts/check_task_logs.py` reported 0 problems in 17 task logs. actionlint `rhysd/actionlint:1.7.12` via PowerShell exited 0.

Unrun: the live check against GitHub (pending until a draft PR exists, as above) and a real `gh pr list` call to see the new JSON fields against this repository.

## Review handoff

**Approved** for `d7143e58be672e5f0592f5509f9700bd7a1ec9d7`

Reviewed the whole branch diff against baseline `133bc25` (HEAD `b7ef2c1` differs from the reviewed SHA only under `tasks/`). The reviewed SHA supersedes `510d73e`.

Evidence:
- Before states differ outside `tasks/`: `4b96b76~1` is `5bd34d5` (tests only, no `scripts/merge_gate.py`), `13d1ca6~1` is `4b96b76`, `d7143e5~1` is `87de919`. Archived `5bd34d5` and ran `python -m unittest tests.tasks.test_merge_gate tests.tasks.test_keep_prs_current`: 36 tests, 17 failures (ten gate tests, two `task-logs.yml` tests, the three `AutomergeWorkflow` arming tests, and the keep-current tests that the cited arming evidence lists). Archived `87de919` and ran `tests.tasks.test_keep_prs_current`: 29 tests, 3 failures, matching the handoff.
- At `d7143e5`: `python -m unittest discover -s tests/tasks` ran 162 tests, OK; `python scripts/check_task_logs.py` reported 0 problems in 17 task logs. Not rerun by me: actionlint (docker).
- Gate rules: Complete status, Approved and Passed verdicts resolved with `as_commit` and compared as full commits, `git merge-base --is-ancestor`, `git diff --name-only approved head` restricted to `tasks/`, zero or two logs for the branch fail, Dependabot and non-`pull_request` events skip. Event data is read only from `GATE_*` env. Each rule has a test.
- `task-logs.yml`: base checkout uses `github.event.pull_request.base.sha`, `path: base`, `persist-credentials: false`, pull_request only. `python base/scripts/merge_gate.py` puts `base/scripts` first on `sys.path`, so the helper imports (`check_task_logs`, `task_queue`) are also the base copies. Permissions stay `contents: read`. Event data reaches the shell only through env. The bootstrap pass ("Merge gate not run") tests a file in the base checkout, which a PR cannot alter, so it stops applying once the gate is on `main`. It is not a bypass after bootstrap. A PR that edits the workflow can still remove the step, which README and orchestrator state honestly.
- `pr-automerge.yml`: arm on opened, reopened and ready_for_review requires same repository, `draft == false` and author not `dependabot[bot]`. The label path, disarm, empty top-level `permissions`, no checkout and env-only data are unchanged.
- `keep_prs_current.py`: one unfiltered listing, then `wanted()` (label or `autoMergeRequest`), so a labeled and armed PR appears once. Draft, fork and conflict skips, exit codes, head-moved wait, dry-run and the truncation warning are preserved. The three tests that fail before the change cover the listing fields, the ignored unlabeled and unarmed PR, and the custom label. FakeGh ignoring the filter means the others guard selection logic, not the old command. I judge that sufficient because the selection is now pure Python over the listing. The `gh` field names come from the manual as recorded in the handoff; a real `gh pr list` call is unrun.
- Docs: README and `agents/orchestrator.md` state that a PR can still edit the workflow files and that only human review or a ruleset closes it. The token note is accurate (2026-12-20 plus 90 days is 2027-03-20; the creation date and lifetime are the coder's statement and I could not verify them), says no workflow uses the secret, and tells the human to rotate it and never to ask for, print, store or log the value.

Non-blocking observations, for the orchestrator to route or defer:
1. Low. `scripts/merge_gate.py:20-21` with `task_queue.TaskLog.latest`: the latest matching line wins, so a later `**Changes requested** for` or `**Failed** for` on the same SHA does not revoke an earlier `**Approved**` or `**Passed**` line. Reproduced with a synthetic log (Approved then Changes requested, Passed then Failed for one SHA): the gate extracts both SHAs. Status must still be `Complete`, so the orchestrator's check is the backstop. Because both lines must name the same SHA and the quoted-line case can only substitute an older SHA that must still equal the other verdict, the known deferred quoted-verdict issue fails closed here, except that indentation of four or more spaces still matches `^\s*`. A tighter rule (a later non-Approved verdict in the section voids it) would close the first case.
2. Info. The gate trusts a PR-authored log: a PR that adds its own log with self-written verdicts passes. This is inherent to the design and covered by the stated limit (human review of the PR).
3. Info. keep-current now lists all open PRs, so with more than 100 open PRs a labeled or armed one can fall outside the page; the warning is printed.

## QA handoff

QA of the approved SHA. Approved SHA `d7143e58be672e5f0592f5509f9700bd7a1ec9d7`. Checked-out HEAD `a74b6c285fc54b61dbcb60b9f4f2daaa7753178d`. `git diff --quiet d7143e5 HEAD -- . ':(exclude)tasks'` exits 0, so the only difference is under `tasks/`. The second-round commits are the same code that the reviewer approved.

**Passed** for `d7143e58be672e5f0592f5509f9700bd7a1ec9d7`

Commands and results, run from the worktree unless noted:
- `python -m unittest tests.tasks.test_merge_gate tests.tasks.test_keep_prs_current -v`: 41 tests, OK. Every test named in the acceptance criteria and in the Work evidence is in this run and passes.
- `python -m unittest discover -s tests/tasks`: 162 tests, OK.
- `python scripts/check_task_logs.py`: 0 problems in 17 task logs.
- actionlint, `MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/repo" -w /repo rhysd/actionlint:1.7.12`: exit 0, no output. Docker was available.
- Before states, from `git archive` extracted into the QA scratch directory and run with `python -I` (Windows paths):
  - `5bd34d5`, both target modules: 36 tests, 17 failures. The failing tests are the 10 gate tests, 2 `TaskLogsWorkflow` tests, and 5 arming and labeling tests in `AutomergeWorkflow`. This matches the coder's claim.
  - `87de919`, both target modules: 41 tests, 3 failures, all in `KeepPrsCurrent`: the listing fields, the unlabeled and unarmed PR being ignored, and the custom label. This matches the claim.
  - `d7143e5`: 41 tests, OK.
- Gate, run by hand on synthetic git repos in the QA scratch directory with `python -I`, `scripts/` on `sys.path`, and the `GATE_*` variables set. Printed reasons:
  - PASS, Complete with Approved and Passed for one ancestor SHA, only `tasks/` changed after it: `Merge gate passed: tasks/feat.md is Complete with review and QA for one SHA that the head extends only within tasks/.` exit 0.
  - FAIL, status `Ready for QA`: `Status is Ready for QA, not Complete.` exit 1.
  - FAIL, mismatched verdict SHAs: `Review and QA verdicts are not for the same SHA (...).` exit 1.
  - FAIL, no log names the branch: `no task log under tasks/ has Branch \`other/y\`. Add a small task file for this PR (see tasks/README.md)...` exit 1.
  - FAIL, a non-`tasks/` change after the SHA: `Files outside tasks/ changed after the approved SHA ...: notes.txt. A new implementation SHA needs new review and QA.` exit 1.
  - SKIP, actor `dependabot[bot]`: `Merge gate skipped: Dependabot PRs use their own auto-merge flow.` exit 0.
  - SKIP, event `push`: `Merge gate skipped: the push event is not a pull request.` exit 0.
  - The not-an-ancestor rule was not run by hand. The unit test covers it.
- `python scripts/keep_prs_current.py --dry-run` against the real repository: exit 0, `No open PR carries the automerge label or has auto-merge on.` No PR is open, so the new `labels` and `autoMergeRequest` fields were accepted by `gh` but not exercised on a real PR.
- Workflow read:
  - `task-logs.yml`: the gate step runs `python base/scripts/merge_gate.py` from a `base/` checkout of `github.event.pull_request.base.sha`, with `persist-credentials: false` and only on `pull_request`. Event data reaches the step only through `env`. The top-level permission is `contents: read`.
  - `pr-automerge.yml`: top-level `permissions: {}`. The arm job runs only for a `pull_request` from the same repository, and then for the `automerge` label, or for `opened`, `reopened` or `ready_for_review` with `draft == false` and author not `dependabot[bot]`. The arm and disarm jobs have no checkout. The keep-current job checks out only on a `main` push or dispatch and has `persist-credentials: false`. Event data reaches shells only through `env`.

Not verified, and not failed:
- Live PR check: the gate on this task's own PR, and the throwaway draft PR that must fail. Pending, to be run by the orchestrator. No run ids exist yet.
- The hosted runner's behaviour for the base checkout and the `opened` arming. Not simulated.
- The known and accepted items: the bootstrap "Merge gate not run" pass, a later `Changes requested` or `Failed` line not revoking an earlier verdict, and a PR editing the workflow files.

## Integration handoff

The orchestrator checked the review and QA verdicts against `d7143e58be672e5f0592f5509f9700bd7a1ec9d7`. Only `tasks/` files changed after it. The task is Complete once the pull request's required checks pass and the human approves the merge.

The live check cannot run before the merge. `main` has no `scripts/merge_gate.py`, so on this PR the gate step prints "Merge gate not run" and passes. The live proof moves to the first pull requests after the merge: one with a Complete log must pass the gate, and one with an incomplete log must fail it. The orchestrator records those run results against that task.

Follow-ups, not blocking:
- Remove the "Merge gate not run" fallback so a missing script fails the check, with a test.
- A later `Changes requested` or `Failed` verdict on the same SHA does not revoke an earlier `Approved` or `Passed`. A quoted verdict line indented four or more spaces is still accepted.
- Wire the `KEEP_CURRENT_TOKEN` secret into the keep-current job, with a live test that an updated branch starts its checks without approval.
