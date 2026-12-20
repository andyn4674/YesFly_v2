# Task: Make the automerge label job start

- **Status:** Ready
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

- [ ] Change the workflow tests to expect the new trigger, and watch them fail.
- [ ] Change `.github/workflows/pr-automerge.yml`.
- [ ] Open the PR as a draft, add the label, and confirm the `arm` job starts. Remove the label and confirm the `disarm` job starts.

## Acceptance criteria

- [ ] The label jobs trigger on `pull_request` with the `labeled` and `unlabeled` types, only run for a PR from this repository, never check out PR code, and keep every other guard from the first version.
- [ ] A labeled draft PR shows the `arm` job running instead of `startup_failure`.

## Verification and handoff

Run `python -m unittest tests.tasks.test_keep_prs_current -v`, the full tooling suite, the task-log checker, and actionlint (`rhysd/actionlint:1.7.12`). The handoff names the draft PR and the run ids that show the jobs starting. A draft PR cannot have auto-merge enabled, so the `arm` step is expected to fail while the job itself starts. State the security trade-off: a `pull_request` workflow runs the version of the file in the PR, so the label must only be added after the human has approved that PR's contents.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
