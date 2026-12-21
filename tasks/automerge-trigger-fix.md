# Task: Make the automerge label job start

- **Status:** Complete
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/pr-freshness.md`
- **Spec:** `tasks/pr-freshness.md` and `.github/workflows/pr-automerge.yml`
- **Baseline commit:** `1ad1373050fa9b530194342c8faa3fc5f753f4d8`
- **Branch:** `chore/automerge-trigger-fix`
- **Worktree:** `.worktrees/automerge-trigger-fix`
- **Owned paths:** `.github/workflows/pr-automerge.yml`, `tests/tasks/test_keep_prs_current.py`, `tasks/automerge-trigger-fix.md`

## Objective

Every `pull_request_target` run of the PR automerge workflow ended in `startup_failure` with no jobs and no message, so adding the `automerge` label never turned on auto-merge. Switch the label jobs to a trigger that can be tested on the PR itself, and prove the jobs start.

## Work

- [x] Change the workflow tests to expect the new trigger, and watch them fail. Evidence: `08b9aa7` holds the changed tests, and three tests, four failures counting subtests, fail at `08b9aa7~0` against the old workflow.
- [x] Change `.github/workflows/pr-automerge.yml`. Evidence: `a7c6ac3`.
- [x] Open the PR as a draft, add the label, and confirm the `arm` job starts. Remove the label and confirm the `disarm` job starts. Evidence: `a7c6ac3` on PR 29. The `arm` and `disarm` jobs both ran there, and the run ids are in the implementation handoff.

## Acceptance criteria

- [x] The label jobs trigger on `pull_request` with the `labeled` and `unlabeled` types, only run for a PR from this repository, never check out PR code, and keep every other guard from the first version. Evidence: `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_labeling_triggers_on_pull_request_and_never_checks_out_pr_code`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_label_jobs_run_only_for_a_pull_request_from_this_repository` and `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_keep_current_never_runs_for_a_pull_request_event` fail at `08b9aa7~0`, pass at `a7c6ac3`.
- [x] A labeled draft PR shows the `arm` job running instead of `startup_failure`. Evidence: `a7c6ac3` on PR 29, with the run id in the implementation handoff.

## Verification and handoff

Run `python -m unittest tests.tasks.test_keep_prs_current -v`, the full tooling suite, the task-log checker, and actionlint (`rhysd/actionlint:1.7.12`). The handoff names the draft PR and the run ids that show the jobs starting. A draft PR cannot have auto-merge enabled, so the `arm` step is expected to fail while the job itself starts. State the security trade-off: a `pull_request` workflow runs the version of the file in the PR, so the label must only be added after the human has approved that PR's contents.

## Implementation handoff

**Implementation SHA:** `a7c6ac33ac3a54068022f804682e8b7abf264c0a`. Branch `chore/automerge-trigger-fix`. The failing tests are `08b9aa7`, on the assignment commit `64e141d`.

The merged workflow used `pull_request_target`. Every run of it ended in `startup_failure` with zero jobs and no message, whether the label was added or removed (runs 50691375872, 50691453615 and 50691501113). The cause was never shown in any log. I switched the label jobs to `pull_request`, added a same-repository guard to both, and kept every other guard. This PR was opened as a draft so labeling it could not turn on a real merge.

Live result on this PR (PR 29):
- Adding `automerge` started run 50693121830 on the `pull_request` event. The `arm` job ran, and `keep-current` and `disarm` were skipped. Its `Turn on auto-merge` step failed with `Pull request is a draft (enablePullRequestAutoMerge)`, which is the expected refusal for a draft.
- Removing the label started run 50693209422. The `disarm` job ran. Its step failed with `Can't disable auto-merge for this pull request`, because no auto-merge was set.
- `main` still has the old workflow, so a `pull_request_target` run also fired for each label event and ended in `startup_failure` (for example 50693122125). That stops once this merges.
- This confirms that `pull_request_target` was the cause, and that the jobs start. It does not show that `--disable-auto` succeeds on a PR whose auto-merge is armed, and it does not show a successful arm, which needs a non-draft PR.

Open issue: removing the label from a PR that never had auto-merge makes the `disarm` job fail, which shows as a red run. It is noise, not data loss. Making `disarm` check `autoMergeRequest` first would fix it.

Not changed: the problem that checks dispatched after a branch update do not satisfy the merge box. That needs a human approval of the held runs, or a token that can start workflows, and is the human's decision.

Checks run: `python -m unittest tests.tasks.test_keep_prs_current` passes 20, actionlint 1.7.12 reports nothing, and the task-log checker reports 0 problems. The full tooling suite runs in the pre-push hook. Not run: hosted checks on the final commit.

Trade-off for the reviewer: a `pull_request` workflow runs the version of the file in the PR, so the label must only be added after the human approves that PR's contents.

## Review handoff

**Approved** for `a7c6ac33ac3a54068022f804682e8b7abf264c0a`

Reviewer checks, diff against baseline `1ad1373`:
- Tests: `python -m unittest tests.tasks.test_keep_prs_current` passes 20 at the current branch head, whose workflow file equals `a7c6ac3`. At `08b9aa7` (tests only, old workflow) it fails with 4 failures: `test_labeling_triggers_on_pull_request_and_never_checks_out_pr_code`, `test_keep_current_never_runs_for_a_pull_request_event`, and `test_label_jobs_run_only_for_a_pull_request_from_this_repository` for `arm` and `disarm`. The before state differs outside `tasks/`.
- Security: top-level `permissions: {}` is kept. Write grants exist only on `arm`, `disarm` and `keep-current`. Both label jobs carry the `head.repo.full_name == github.repository` guard, contain no checkout, and pass PR data only through env. `keep-current` keeps `github.event_name != 'pull_request' && github.ref == 'refs/heads/main'`, so it cannot run for label events, and it is the only job with a checkout, which is not a PR checkout. `push` and `workflow_dispatch` triggers are unchanged.
- Task log: `python scripts/check_task_logs.py` reports 0 problems.

Noted, not blocking: removing the label from a PR with no armed auto-merge turns `disarm` red (deferred as agreed). The pull_request trade-off (a same-repository PR can edit this file and run it with write grants once labeled) is documented in the workflow comment and the handoff. The live arm and disarm run ids (50693121830, 50693209422) were not re-verified by the reviewer.

## QA handoff

**Passed** for `a7c6ac33ac3a54068022f804682e8b7abf264c0a`

Checked SHA: `a7c6ac33ac3a54068022f804682e8b7abf264c0a`. Branch tip: `ff8ac55be3ec637cb3f3fc3d601153d4db265b0c`. `git diff --quiet a7c6ac3 HEAD -- . ':(exclude)tasks'` exits 0, so the only later changes are under `tasks/`.

Commands and results (worktree, Windows, Python):
- `python -m unittest tests.tasks.test_keep_prs_current`: Ran 20, OK.
- `python -m unittest discover -s tests/tasks`: Ran 134, OK (43.8 s).
- `python scripts/check_task_logs.py`: 0 problems in 14 task logs, exit 0.
- Before state: `git archive 08b9aa7` extracted to a scratch directory, then `python -m unittest tests.tasks.test_keep_prs_current` run there: Ran 20, FAILED (failures=4). The failures are `test_keep_current_never_runs_for_a_pull_request_event`, `test_label_jobs_run_only_for_a_pull_request_from_this_repository` (arm and disarm subtests), and `test_labeling_triggers_on_pull_request_and_never_checks_out_pr_code`. This matches the cited evidence.
- After state: `git archive a7c6ac3` extracted to a scratch directory, same command: Ran 20, OK.

Workflow read (`.github/workflows/pr-automerge.yml` at a7c6ac3):
- Trigger is `pull_request` with `types: [labeled, unlabeled]`. No `pull_request_target` appears anywhere in the file.
- Top-level `permissions: {}` is present.
- `arm` and `disarm` both guard on `github.event.pull_request.head.repo.full_name == github.repository`, and both run `gh pr merge` with `--auto --merge` or `--disable-auto` using env-only PR data. Neither checks out code.
- `keep-current` is guarded by `github.event_name != 'pull_request' && github.ref == 'refs/heads/main'`, and is the only job with a checkout (`persist-credentials: false`).

Live evidence (`gh run list`/`gh run view`, all consistent with the task log):
- 50691375872, 50691453615, 50691501113: `pull_request_target`, `startup_failure`, zero jobs, on `chore/close-out-hints` (e7b2509).
- 50693121830: `pull_request`, head a7c6ac3, `arm` failed at "Turn on auto-merge" with `GraphQL: Pull request Pull request is a draft (enablePullRequestAutoMerge)`. `keep-current` and `disarm` skipped.
- 50693209422: `pull_request`, head a7c6ac3, `disarm` failed at "Turn off auto-merge" with `GraphQL: Can't disable auto-merge for this pull request`. `arm` and `keep-current` skipped. This is the known and deferred noise case.
- 50693122125 and 50693209390: `pull_request_target` `startup_failure` on a7c6ac3, consistent with the handoff note that `main` still carries the old trigger.
- 1ad1373 `main` runs (50691592821, 50691301689) are `workflow_dispatch` and `push`, both success, consistent with `keep-current` still working on main.

Criteria:
- Label jobs trigger on `pull_request`, limited to same-repository PRs, no PR checkout, other guards kept: verified above and by the tests.
- Labeled draft PR shows `arm` running instead of `startup_failure`: verified by run 50693121830.

Not run: actionlint 1.7.12 (not part of the QA read; the coder recorded it as clean). Hosted checks on a7c6ac3 beyond the PR 29 runs above. Known and deferred, not failed: disarm red with no armed auto-merge; no test asserts top-level `permissions: {}`.

Note for the orchestrator: my before-state extraction briefly used a `/tmp` directory from `mktemp`, which I removed afterward. Scratch copies are gone; no files were added to the repository.

## Integration handoff

The orchestrator checked the review and QA verdicts against `a7c6ac33ac3a54068022f804682e8b7abf264c0a`. Only `tasks/` files changed after it. The task is Complete once the pull request's required checks pass and the human approves the merge.

Follow-ups, not blocking:
- No test asserts the top-level `permissions: {}` in the workflow.
- `disarm` turns red when the label is removed from a pull request with no armed auto-merge. Check `autoMergeRequest` first.
- The label job runs the workflow file as it exists on the pull request, so add the `automerge` label only after approving that pull request's contents.
