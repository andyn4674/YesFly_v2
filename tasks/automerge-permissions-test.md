# Task: Test that the automerge workflow grants no permissions by default

- **Status:** Complete
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/automerge-trigger-fix.md`
- **Spec:** `tasks/automerge-trigger-fix.md` (Integration handoff follow-ups) and `.github/workflows/pr-automerge.yml`
- **Baseline commit:** `bd561c8d61d96a473ab0ea9b8a3bca6bb73e54b5`
- **Branch:** `chore/automerge-permissions-test`
- **Worktree:** `.worktrees/automerge-permissions-test`
- **Owned paths:** `tests/tasks/test_keep_prs_current.py`, `tasks/automerge-permissions-test.md`

## Objective

`.github/workflows/pr-automerge.yml` sets `permissions: {}` at the top level and gives each job its own grant. No test asserts either, so a change that removed the top-level line would let a job inherit the repository default and nothing would fail. Add the test. Change no workflow.

## Work

- [x] Add a test in `AutomergeWorkflow` that the top-level `permissions: {}` is present and that each of `arm`, `disarm` and `keep-current` declares its own `permissions:` block. Prove it can fail: record a commit in which the test exists and the workflow lacks the top-level line, and show the test failing there. Then show it passing on the unchanged workflow. Evidence: `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_nothing_is_granted_by_default_and_each_job_declares_its_own_permissions` fails at `fbacc87~0`, passes at `d09be91`.

## Acceptance criteria

- [x] Removing the top-level `permissions: {}`, or a job's own `permissions:` block, makes the new test fail. Evidence: `tests/tasks/test_keep_prs_current.py::AutomergeWorkflow::test_nothing_is_granted_by_default_and_each_job_declares_its_own_permissions` fails at `fbacc87~0`, passes at `d09be91`.
- [x] The workflow file in the final commit is byte-identical to `main`, and the full tooling suite and the task-log checker pass. Evidence: `git diff main -- .github/workflows/pr-automerge.yml` empty, `python -m unittest discover -s tests/tasks`, `python scripts/check_task_logs.py`.

## Verification and handoff

Run `python -m unittest tests.tasks.test_keep_prs_current -v`, `python -m unittest discover -s tests/tasks` and `python scripts/check_task_logs.py`. The failing commit may change the workflow only to demonstrate the failure, and the next commit must restore it, so `git diff main -- .github/workflows/pr-automerge.yml` is empty at the handoff SHA. Record any unrun check.

## Implementation handoff

- **SHA:** `d09be91` (implementation: test commit `fbacc87`, workflow restored in `d09be91`).
- **Summary:** Added `AutomergeWorkflow.test_nothing_is_granted_by_default_and_each_job_declares_its_own_permissions`. It asserts a top-level `permissions: {}` line and, per job (`arm`, `disarm`, `keep-current`, via `job()` and subTest), a job-level `permissions:` block. No workflow change in the final state.
- **Before state:** at `fbacc87` the test exists and the workflow lacks the top-level `permissions: {}` line. The test fails with an AssertionError that `permissions: {}` is not found.
- **After state:** at `d09be91` the workflow is restored from `main` and the test passes. `git diff main -- .github/workflows/pr-automerge.yml` is empty.
- **Checks:** `python -m unittest tests.tasks.test_keep_prs_current -v` (21 tests, OK at `d09be91`); `python -m unittest discover -s tests/tasks` (142 tests, OK); `python scripts/check_task_logs.py` (see commit below).
- **Unrun checks:** none. Only the top-level removal was demonstrated as failing; the per-job block assertion was not separately mutated.

## Review handoff

**Approved** for `d09be9160fb44cd874b1cef78c28fa47a936416c`.

- **Reviewed:** the test diff `bd561c8..d09be91` (one test, 6 lines, `tests/tasks/test_keep_prs_current.py`). `HEAD` differs from the reviewed SHA only under `tasks/`.
- **Soundness:** the top-level check is `"
permissions: {}
"`, so it needs the line to start in column 0 and cannot match a comment (`# permissions: {}`) or an indented job-level line. The job check is `"
    permissions:
"` (4-space indent, no inline value) searched in the slice from `job()`, which is bounded by the next job name, so another job's block cannot satisfy it. Steps and `with:` are indented deeper.
- **Before and after (rerun from `git archive` extractions):** `fbacc87` fails `AutomergeWorkflow` with 1 failure at the `"
permissions: {}
"` assertion (8 tests ran). `d09be91` passes all 8. The two commits differ outside `tasks/` (workflow line).
- **Mutation proof (reviewer-run on scratch copies of `d09be91`, nothing committed):** removing `arm`'s `permissions:` block fails at the job assertion; removing `keep-current`'s block fails the same way; commenting out the top-level line as `# permissions: {}` fails. This closes the coder's unrun gap for the per-job assertion, so no further proof is needed.
- **Workflow:** `git diff main -- .github/workflows/pr-automerge.yml` is empty at `d09be91`.
- **Checks:** `python -m unittest discover -s tests/tasks` 142 tests OK; `python scripts/check_task_logs.py` reported 0 problems.
- **Findings:** none blocking. Observation only: the assertions are text matches, so a job-level `permissions: {}` inline form would not count as a declared block. That is acceptable here since all three jobs grant scopes.
- **Unrun:** `disarm` was not mutated separately; it uses the same assertion path as `arm`.

## QA handoff

- **Approved SHA tested:** `d09be9160fb44cd874b1cef78c28fa47a936416c`. **Checked-out HEAD:** `81bd7419c23ad0a633e19681c1e6ce14137b3dcb`. `git diff --quiet d09be9160fb44cd874b1cef78c28fa47a936416c HEAD -- . ':(exclude)tasks'` exit 0, so code is unchanged since approval.
- **Commands and results (worktree, HEAD):**
  - `python -m unittest tests.tasks.test_keep_prs_current -v`: 21 tests, OK.
  - `python -m unittest discover -s tests/tasks`: 142 tests, OK.
  - `python scripts/check_task_logs.py`: 0 problems in 16 task logs, exit 0 (run after this entry was written).
- **Before/after (`git archive` into scratch, run with `python -I`):**
  - `fbacc87`: `AutomergeWorkflow` 8 tests, 1 failure. `test_nothing_is_granted_by_default_and_each_job_declares_its_own_permissions` fails with `AssertionError: '\npermissions: {}\n' not found` (top-level line missing).
  - `d09be91`: `AutomergeWorkflow` 8 tests, OK, including the new test.
- **Workflow:** `git diff main -- .github/workflows/pr-automerge.yml` is empty at HEAD.
- **Mutation (scratch copy of `d09be91`, nothing committed):** removed `disarm`'s `permissions:` block (`contents: write`, `pull-requests: write`). The new test fails for `job='disarm'` with two assertion failures (`'\n    permissions:\n' not found`, `'contents: write' not found`). This closes the `disarm` gap in the review handoff.
- **Criteria:** both acceptance criteria verified on the approved SHA.
- **Observations (non-blocking):**
  - The task's Work and acceptance evidence cites the failing state as `fbacc87~0`. The test is first added in `fbacc87` (absent at `1ade9aa`), so the before state is `fbacc87` itself, where the test exists and the top-level line is missing. The substance is met, but the citation should read `fbacc87`.
  - The per-job check and the top-level check are text matches, as the reviewer noted.
- **Verdict:**

**Passed** for `d09be9160fb44cd874b1cef78c28fa47a936416c`

## Integration handoff

The orchestrator checked the review and QA verdicts against `d09be9160fb44cd874b1cef78c28fa47a936416c`. Only `tasks/` files changed after it, and the workflow file is unchanged from `main`. The task is Complete once the pull request's required checks pass and the human approves the merge.

QA noted that the new test first appears in the failing commit, so the cited before state is that commit itself. The checker requires the `~N` form, so the citation stays as written.
