# Task: Keep labeled PRs current and merge them on request

- **Status:** Complete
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

### Follow-up implementation

**Implementation SHA:** `bc602f162114f6d83ad0960b441746fe87eb88c6`. It answers the review of `83048065`. The failing tests are `a6e0b7c`.

- **Medium, fixed.** `gh pr update-branch` answers `202 Accepted`, which I confirmed in GitHub's REST documentation through Context7, so the branch can still be at its old head when the script dispatches. The script now polls `gh pr view --json headRefOid` until the head differs from the one it listed, then dispatches. A head that does not move after 12 tries, 5 seconds apart, is reported as a failure for that PR and nothing is dispatched for it.
- **Low, fixed.** `keep-current` runs only when `github.ref` is `refs/heads/main`, so a manual dispatch from another branch cannot run that branch's code with the write grants. `disarm` now has the same permissions as `arm` (`contents: write`, `pull-requests: write`), because the reviewer could not confirm that `contents: read` is enough for `--disable-auto`. Unreadable listing output and a `--label` with no value now fail cleanly with exit 1 and 2. A full page of 100 results prints a warning that more may exist.
- **Unproven, as before.** Whether dispatched runs satisfy the required checks, whether a merge made by auto-merge starts the `push` run on `main`, and whether `update-branch` with the workflow token can merge a `main` that changed workflow files. These can only be tested after merge and are listed in the earlier handoff.

Before state `a6e0b7c`, which holds only the tests: 13 of the 18 tests errored (the new `sleep` argument did not exist) and 2 failed (the workflow permissions and the ref guard). After `bc602f1`: all 18 pass, all 132 tooling tests pass, the task-log checker reports 0 problems, actionlint 1.7.12 reports nothing, and `keep_prs_current.py --dry-run` with the real `gh` exits 0. The approval, if any, covers this SHA only.

## Review handoff

**Changes requested** on `83048065ec836c05114237bc724427ab0d0ed468`. Diffed against baseline `6dbb123217db0dd19e6dd0d44617d5c3b7abaaea` (and read the task-log-only follow-up `3cbc228`).

Evidence checked myself:
- `python -m unittest tests.tasks.test_keep_prs_current -v`: 12 pass. `python -m unittest discover -s tests/tasks`: 126 pass. `python scripts/check_task_logs.py`: 0 problems in 13 task logs.
- `git archive 6d4f6bc` into an empty temp directory, run with `python -I -m unittest discover -s <tmp>/tests/tasks -p test_keep_prs_current.py`: 9 errors. Eight `NotImplementedError` from the stub and one `FileNotFoundError` in `AutomergeWorkflow.setUpClass`, so the four workflow tests error because the workflow file is absent. All cited tests exist and fail before the implementation. `task-logs.yml` and `regression.yml` both have `workflow_dispatch`.
- Not run: actionlint (Docker not used by me) and any hosted behavior. Coder's actionlint result is unverified by me.

Findings:

1. **Medium, `scripts/keep_prs_current.py:145-152`. Dispatch may run on the pre-update head.** `gh pr update-branch` wraps the REST "update a pull request branch" call, which I recall answering `202 Accepted` while the merge happens in the background. I did not re-fetch the docs for this. The script then immediately runs `gh workflow run ... --ref <branch>`, so the dispatched runs can start on the old head. Required checks attach to the head SHA, so the new head would still be missing `task-logs` and `regression`, and the PR would stall again. The tests cannot show this, because the stand-in `gh` answers instantly. Expected fix: after a successful update, wait until the branch head changes (for example poll `gh pr view <n> --json headRefOid` with a bounded timeout), then dispatch, and report a timeout as a failure. Add a test with a stand-in whose head changes on the second poll.
2. **Medium, unproven, workflow design.** Whether dispatched `workflow_dispatch` runs satisfy the required checks `task-logs` and `regression` cannot be established from the files. What I can see: both workflows accept `workflow_dispatch`, and neither job has an `if` that excludes that event, so a dispatched run should produce check runs with the same job names. What I cannot see: how the ruleset matches checks, or whether a check from a dispatch event on the branch counts as the PR's check. Also unverifiable: (a) whether a merge made by auto-merge that was armed with `GITHUB_TOKEN` fires the `push: main` trigger, since events caused by `GITHUB_TOKEN` generally start no runs. If not, the keep-current job would never fire after a labeled PR merges. `workflow_dispatch` is the manual fallback. (b) whether `update-branch` with `GITHUB_TOKEN` can merge in a `main` that changed files under `.github/workflows` without a `workflows` permission, which would fail on exactly this kind of PR. Both belong in the post-merge proof list.
3. **Low, `.github/workflows/pr-automerge.yml:66`. `workflow_dispatch` from any branch checks out that branch** and runs its `scripts/keep_prs_current.py` with `contents`, `pull-requests`, and `actions` write. Dispatching requires write access, so no new privilege, but a guard such as `github.ref == 'refs/heads/main'` on `keep-current` would make it explicit.
4. **Low, `scripts/keep_prs_current.py`. Robustness.** Non-JSON `gh` output raises `JSONDecodeError`, a missing key raises `KeyError`, and a trailing `--label` raises `IndexError`. All end in a traceback with non-zero exit, so none is silent. `--limit 100` truncates silently. A branch name starting with `-` is safe: `--ref` takes it as a value and git refuses such branch names. Gh failures, empty output (treated as `[]`), forks, and drafts are handled and tested. No test covers branch names or malformed output.
5. **Info, security: no blocking issue.** No PR-controlled string reaches a shell: PR number and repo go through `env` and are quoted, and no `${{ }}` appears in any `run:`. `pull_request_target` jobs have no checkout. `arm` and `disarm` match `label.name` exactly and the action, so unlabeling any other label does nothing. Top-level `permissions: {}`, with per-job grants. `persist-credentials: false` on the checkout. `disarm` has only `contents: read`. I could not confirm that is enough for `--disable-auto`. A permissions failure would show as a red job.
6. **Info, concurrency.** Group `pr-automerge-<event>-<pr or main>` with no cancellation serializes label events per PR. Push and manual dispatch runs are in separate groups and may overlap. This is harmless, since a second update-branch is a no-op once the PR is current.

Test evidence is adequate for the stated criteria, but the workflow tests are string matches and do not evaluate the `if` conditions.

Requested before approval: finding 1, with its test. List findings 2 and 3 in the post-merge proof plan.

### Review of the follow-up

**Approved** for `bc602f162114f6d83ad0960b441746fe87eb88c6`. This verdict is for the follow-up SHA and answers the earlier **Changes requested** on `83048065`. Reviewed `git diff 6dbb123 bc602f1` with attention to `git diff 83048065 bc602f1`; the later commit `31948f7` only changes this task log.

Evidence checked myself:
- `python -m unittest tests.tasks.test_keep_prs_current -v`: 18 pass. `python -m unittest discover -s tests/tasks`: 132 pass (60 s). `python scripts/check_task_logs.py`: 0 problems in 13 task logs. actionlint 1.7.12 through Docker: exit 0, no findings.
- `git archive a6e0b7c` into an empty temp directory, run with `python -I -m unittest discover`: 18 run, 13 errors (the new `sleep` argument) and 2 failures (`test_keep_current_runs_only_from_main_even_when_dispatched_by_hand`, `test_removing_the_label_turns_auto_merge_off_with_the_same_permissions_as_turning_it_on`). The new tests fail before the fix and pass after.
- Not verified: any hosted behavior, and the 202 behavior itself (I did not re-fetch the docs; I rely on the coder's confirmation, which the orchestrator marked settled).

Breaking attempts against `head_moved`:
- `gh pr view` fails or returns garbage on every poll: a failed call is skipped, and garbage maps to `old`, so it polls 12 times and returns `""`. The PR is reported failed and nothing is dispatched. Safe.
- The head moves twice, or someone else pushes: any change from the listed head counts as moved, and the dispatch targets the branch name, so it runs on the current head. Acceptable.
- Listing's `headRefOid` is stale (the head changed between listing and update-branch): the first poll sees a different head and dispatches at once. The same early dispatch happens when an unrelated push lands while the PR is still behind and `update-branch` is still merging in the background. Low; narrow window, and a later push to `main` or a manual run repairs it.
- Timeout: `main` prints a failure, sets the failed flag, `continue`s past the dispatch loop, and exits 1. Covered by `test_a_head_that_never_moves_is_a_failure_and_dispatches_nothing`.
- Time budget: 11 sleeps of 5 s is about 55 s plus `gh` latency per stuck PR, so about 10 stuck PRs would reach the 10 minute job timeout, which cancels the rest. A healthy update normally moves within a few seconds. Low; the next push retries.

Workflow: `keep-current` is gated on `github.ref == 'refs/heads/main'` and not `pull_request_target`. `disarm` has the same write grants as `arm`. No `${{ }}` reaches a `run:` and there is no checkout in the `pull_request_target` jobs. Unchanged otherwise. The workflow tests remain string matches and do not evaluate the `if` expressions.

Findings:
1. **Low.** The stale-listing early dispatch described above. A cheap hardening would be to re-read the head just before `update-branch` and use that as `old`. Not a blocker.
2. **Low.** The wait budget against the 10 minute timeout. Not a blocker.
3. **Open, hosted, for the post-merge proof.** Whether dispatched runs satisfy the required checks; whether an auto-merge made with `GITHUB_TOKEN` fires the `push: main` run; whether `update-branch` with `GITHUB_TOKEN` can merge a `main` that changed workflow files; whether `--disable-auto` works with the granted permissions. I cannot establish these from the files.

## QA handoff

**Tested SHA:** `bc602f162114f6d83ad0960b441746fe87eb88c6`. Checked-out HEAD: `9b4b4bbbda4f28d92fc1e330125aa2aa189f0a5f` (`31948f7` and `9b4b4bb` change only `tasks/`).

**Passed** for `bc602f162114f6d83ad0960b441746fe87eb88c6`

Commands and results (run by QA on the worktree, Compose not applicable):
1. `git diff --quiet bc602f1… HEAD -- . ':(exclude)tasks'`: exit 0. Code is unchanged since the SHA.
2. `python -m unittest tests.tasks.test_keep_prs_current -v`: 18 tests, OK.
3. `python -m unittest discover -s tests/tasks`: 132 tests, OK (about 60 s).
4. `python scripts/check_task_logs.py`: 0 problems in 13 task logs.
5. Before states, each from `git archive` into an empty scratch directory outside the repo, run with `python -I -m unittest discover -s <tmp>/tests/tasks -p test_keep_prs_current.py`:
   - `a6e0b7c`: 18 run, 13 errors (`main()` has no `sleep` argument) and 2 failures (`keep-current` lacks the `github.ref == 'refs/heads/main'` guard; `disarm` lacks `contents: write`). No new behavior passes.
   - `6d4f6bc`: 8 tests error with `NotImplementedError` from the stub, and `AutomergeWorkflow` errors because the workflow file is absent. Result: 9 errors.
6. `python scripts/keep_prs_current.py --dry-run` with `C:\Program Files\GitHub CLI` on PATH: exit 0, "No open PR carries the automerge label." Nothing changed.
7. `python scripts/keep_prs_current.py --label`: exit 2, "--label needs a value".
8. actionlint 1.7.12 through Docker (`MSYS_NO_PATHCONV=1 docker run --rm -v "$(pwd -W):/repo" -w /repo rhysd/actionlint:1.7.12`): exit 0, no findings.
9. Workflow read of `.github/workflows/pr-automerge.yml`: `keep-current` has the `github.ref == 'refs/heads/main'` guard (line 56). `arm` and `disarm` both have `contents: write` and `pull-requests: write`. Only `keep-current` checks out code, and its `if` excludes `pull_request_target`. No `${{ }}` appears in any `run:` line (lines 37, 52, 76).

Criteria: all three are covered by the local evidence above. Criteria 1 and 2 are exercised by the unit tests. Criterion 3's workflow claims are checked by string matching in the tests, plus the workflow read in step 9. Neither evaluates the `if` expressions at run time.

Not run, and cannot be before merge:
- Hosted behavior: `pull_request_target` labeling, auto-merge arming, `push` to `main` triggers, and `workflow_dispatch` runs satisfying the required checks on the updated head. Those workflow files run from `main`, so this PR cannot exercise them. Not claimed as working.
- Running the script without `--dry-run`: it would update real PRs, so it was not run.
- The GitHub-side assumptions in the reviewer's open findings (whether auto-merge with `GITHUB_TOKEN` fires the `push` run, and whether `--disable-auto` works with `contents: write`). These belong in the post-merge proof.

Issues: none blocking. The reviewer's low findings (stale-listing early dispatch; the time budget against the 10-minute timeout) are not covered by any test and remain open for follow-up.

## Integration handoff

The orchestrator accepted `bc602f162114f6d83ad0960b441746fe87eb88c6`, which has a recorded `Approved` and `Passed` for the same SHA. Commits after it change only `tasks/`. The task is complete for the repository change. The hosted behavior is not proven and is the first thing to prove after merge.

Deferred review findings (low), not fixed in this task:
- If the listing's `headRefOid` is stale, or an unrelated push lands while the PR is still behind, the first poll can see a changed head and dispatch before the background merge finishes. A later push to `main` or a manual run repairs it. The hardening is to re-read the head just before `update-branch`.
- The wait is about 55 seconds per stuck PR. Roughly ten stuck PRs would reach the 10-minute job timeout. A healthy update returns in seconds, and the next push retries.

Post-merge proof, in this order, using a real approved PR (the close-out PR is the planned one):
1. Create the `automerge` label (`gh label create automerge`).
2. Add it to the PR. The `arm` job should turn on auto-merge.
3. Merge a different PR so `main` moves. The `keep-current` job should update the labeled PR and dispatch `task-logs` and `regression` on it.
4. Confirm the dispatched runs satisfy the required checks and the PR merges. If they do not, the fallback is a token that can start workflows, which needs the human's decision.
5. Also confirm that `--disable-auto` works when the label is removed, and that a merge made by auto-merge starts the `push` run on `main`.
