# Task: Merge every PR automatically once review and QA are recorded

- **Status:** Ready for review
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/automerge-trigger-fix.md`, `tasks/automerge-permissions-test.md`
- **Spec:** this file, `tasks/pr-freshness.md` and `.github/workflows/pr-automerge.yml`
- **Baseline commit:** `133bc25d874bc4075c4654c7a5f81f0c378599ac`
- **Branch:** `chore/merge-gate`
- **Worktree:** `.worktrees/merge-gate`
- **Owned paths:** `scripts/merge_gate.py`, `tests/tasks/test_merge_gate.py`, `.github/workflows/task-logs.yml`, `.github/workflows/pr-automerge.yml`, `tests/tasks/test_keep_prs_current.py`, `README.md`, `agents/orchestrator.md`, `tasks/merge-gate.md`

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

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
