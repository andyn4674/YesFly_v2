# Task: Test that the automerge workflow grants no permissions by default

- **Status:** Ready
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

- [ ] Add a test in `AutomergeWorkflow` that the top-level `permissions: {}` is present and that each of `arm`, `disarm` and `keep-current` declares its own `permissions:` block. Prove it can fail: record a commit in which the test exists and the workflow lacks the top-level line, and show the test failing there. Then show it passing on the unchanged workflow. Evidence: the test name and both SHAs.

## Acceptance criteria

- [ ] Removing the top-level `permissions: {}`, or a job's own `permissions:` block, makes the new test fail. Evidence: the test name, failing at a recorded commit.
- [ ] The workflow file in the final commit is byte-identical to `main`, and the full tooling suite and the task-log checker pass. Evidence: the commands, recorded in the handoff.

## Verification and handoff

Run `python -m unittest tests.tasks.test_keep_prs_current -v`, `python -m unittest discover -s tests/tasks` and `python scripts/check_task_logs.py`. The failing commit may change the workflow only to demonstrate the failure, and the next commit must restore it, so `git diff main -- .github/workflows/pr-automerge.yml` is empty at the handoff SHA. Record any unrun check.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
