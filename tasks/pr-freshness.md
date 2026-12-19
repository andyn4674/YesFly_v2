# Task: Keep labeled PRs current and merge them on request

- **Status:** Ready for review
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** none
- **Spec:** `AGENTS.md`, `tasks/README.md` and the orchestrator merge step in `agents/orchestrator.md`
- **Baseline commit:** `6dbb123217db0dd19e6dd0d44617d5c3b7abaaea`
- **Branch:** `chore/pr-freshness`
- **Worktree:** `.worktrees/pr-freshness`
- **Owned paths:** `scripts/keep_prs_current.py`, `tests/tasks/test_keep_prs_current.py`, `.github/workflows/pr-automerge.yml`, `README.md`, `agents/orchestrator.md`, `tasks/pr-freshness.md`

## Objective

An approved PR should not sit behind `main`. Adding the `automerge` label arms auto-merge, and a push to `main` brings every labeled PR up to date and reruns its required checks.

## Work

- [x] Write the failing tests for the keep-current script, using an injected stand-in for `gh`. Evidence: `6d4f6bc` holds the tests and a stub, and they error at `6d4f6bc~0` against the stub.
- [x] Implement `scripts/keep_prs_current.py`. Evidence: `83048065e`.
- [x] Add `.github/workflows/pr-automerge.yml`, then document it in `README.md` and `agents/orchestrator.md`. Evidence: `python -m unittest tests.tasks.test_keep_prs_current` at `83048065e`.

## Acceptance criteria

- [x] Only open, non-draft PRs that carry the `automerge` label and whose merge state is `BEHIND` are updated. Others are left alone and listed as skipped with the reason. Evidence: `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_prs_that_are_not_behind_are_left_alone_with_a_reason` and `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_only_prs_with_the_label_are_requested` fail at `6d4f6bc~0`, pass at `83048065e`.
- [x] After an update the script dispatches the `task-logs` and `regression` workflows on that PR's branch, because a branch updated with `GITHUB_TOKEN` starts no workflow runs by itself. A failed update or dispatch makes the script exit non-zero and is reported without stopping the other PRs. Evidence: `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_a_behind_labeled_pr_is_updated_then_its_required_workflows_are_dispatched`, `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_a_failed_update_is_reported_and_the_other_prs_still_run` and `tests/tasks/test_keep_prs_current.py::KeepPrsCurrent::test_a_failed_dispatch_is_reported_and_the_other_workflow_is_still_dispatched` fail at `6d4f6bc~0`, pass at `83048065e`.
- [x] The workflow arms `gh pr merge --auto --merge` when the `automerge` label is added, runs only trusted base-branch code (`pull_request_target`, no checkout of PR code), and updates labeled PRs on every push to `main`. Evidence: `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_labeling_runs_trusted_base_branch_code_without_checking_out_the_pr`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_removing_the_label_turns_auto_merge_off`, `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_a_push_to_main_runs_the_keep_current_script` and `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_event_data_never_reaches_a_shell_command_directly` error at `6d4f6bc~0` because the workflow file does not exist, and pass at `83048065e`.

## Verification and handoff

Run `python -m unittest discover -s tests/tasks -p test_keep_prs_current.py -v`, the full tooling suite, the task-log checker, and actionlint (`rhysd/actionlint:1.7.12`). The hosted behavior cannot be proven before merge, because `pull_request_target` and `workflow_dispatch` run workflow files from `main`. State that plainly in the handoff, and name the PR used afterward to prove it.

## Implementation handoff

**Implementation SHA:** `83048065ec836c05114237bc724427ab0d0ed468`. Branch `chore/pr-freshness`. The tests and a stub are `6d4f6bc`, on the assignment commit `ee61523`.

`scripts/keep_prs_current.py` lists open, labeled PRs, updates each one that is `BEHIND`, and dispatches `task-logs.yml` and `regression.yml` on its branch. `.github/workflows/pr-automerge.yml` has three jobs: `arm` turns on auto-merge when the `automerge` label is added, `disarm` turns it off when the label is removed, and `keep-current` runs the script on every push to `main`. README and the orchestrator's merge step describe it.

Design points:
- A branch updated with `GITHUB_TOKEN` starts no workflow runs, per GitHub's documentation (fetched through Context7). `workflow_dispatch` is the documented exception, so the script dispatches the two required workflows after each update. That dispatched runs satisfy the required checks on the new head commit is the assumption most in need of proof.
- The label jobs use `pull_request_target`, so they run this file from `main` and never check out PR code. PR data reaches the shell only through environment variables.
- The tests inject a stand-in for `gh` instead of a fake executable on PATH, which is awkward on Windows.

Checks run:
- `python -m unittest tests.tasks.test_keep_prs_current`: 12 pass. Before, all errored (eight at the stub, one at the missing workflow file, which also hid the four workflow tests).
- `python -m unittest discover -s tests/tasks`: 126 pass.
- `python scripts/check_task_logs.py`: 0 problems.
- actionlint 1.7.12 (Docker image `rhysd/actionlint:1.7.12`): no findings.
- `python scripts/keep_prs_current.py --dry-run` with the real `gh`: authenticated, exits 0, reports no PR with the label.

Not proven, and cannot be before merge: `pull_request_target` and `workflow_dispatch` run workflow files from `main`. After merge, create the `automerge` label, then label a real PR that is approved and prove three things: auto-merge arms, a PR that falls behind is updated, and the dispatched `task-logs` and `regression` runs satisfy the required checks so it merges. If the third fails, the fallback is a token that can trigger workflows, such as a fine-grained personal access token stored as a secret. That needs the human's decision.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
