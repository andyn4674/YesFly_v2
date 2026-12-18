# Make parallel task assignment and PR verification safer

- **Status:** Complete
- **Role:** Coder
- **Owner:** Orchestrator
- **Baseline commit:** `ada11cc`
- **Branch:** `chore/parallel-workflow`
- **Worktree:** `.worktrees/parallel-workflow`
- **Owned paths:** `scripts/start_task_worktree.py`, `tests/tasks/test_start_task_worktree.py`, `.github/workflows/regression.yml`, `.githooks/pre-push`, `tasks/README.md`, `agents/orchestrator.md`, `tasks/parallel-workflow.md`

## Acceptance criteria

- [x] Starting a task checks active worktrees for overlapping paths and duplicate Compose projects or ports before creating the worktree. Evidence: `python -m unittest discover -s tests/tasks -p test_start_task_worktree.py` checks branch-local claims and a live port.
- [x] Two starters cannot claim the same resources while an assignment is in progress. Independent tasks start from their recorded commits. Evidence: `python -m unittest discover -s tests/tasks -p test_start_task_worktree.py` checks the held lock from a second process and checks out two independent assignments.
- [x] The regression workflow cancels a superseded run for the same PR. Other PRs, main, manual and scheduled runs use separate groups. Evidence: `actionlint .github/workflows/regression.yml` passed. The group contains the event plus the PR number or run ID.
- [x] The merge workflow requires PRs to be tested with the latest main and records the server-side rule or any blocker. Evidence: `GET /repos/andyn4674/YesFly_v2/rules/branches/main` reported strict required checks enabled with both existing contexts.

## Implementation handoff

The first three starter regressions failed before the command existed. All five starter cases and all 103 task-tooling tests passed after implementation. The task-log and port checks reported zero problems. Workflow lint passed using actionlint 1.7.12. GitHub ruleset 29867248 was verified directly. This is a tooling task without an app Compose assignment.

## Review handoff

**Changes requested** on `fc1d123693f8e2bba1badc79ff660ad5f9cfea57`. The starter released a completed claim before worktree close-out, skipped an unavailable registered worktree, and compared port spellings without normalization.

## Follow-up implementation

Three new regressions reproduced the review findings before the fix. Claims now survive until close-out, an unavailable registered worktree stops assignment, and ports are compared by numeric value. All eight starter tests and all 106 task-tooling tests passed.

**Approved** for `2e137e2c6efd96a02de34e3828fe82d49a3727d1`. The reviewer checked the cumulative diff and ran all eight starter tests.

## QA handoff

**Passed** for `2e137e2c6efd96a02de34e3828fe82d49a3727d1`. QA ran `python -B -m unittest discover -s tests/tasks -v` in the clean checkout and on a Git archive of the approved SHA. Both runs passed 106 tests. QA also verified the three before-state regression cases, checked the task logs and ports, ran actionlint, and verified GitHub's strict required checks for `main`. This task had no app Compose assignment.

## Integration handoff

The orchestrator accepted the verified tooling change. GitHub enforces the latest-base merge check through the existing ruleset. The repository changes go through the PR's required checks and human merge approval.

The first push was blocked by the existing pre-push hook. Its Git environment leaked into tests that create scratch repositories, altering local Git metadata. The local main and task branch were restored to their verified commits, the prior hooks path and identity were restored, and only test-created registrations and refs were removed. A scratch-only regression reproduced the inherited-environment failure before the hook was corrected.

The hook now clears the Git-local environment in the test subprocess. All 107 tooling tests passed after the fix, including the local push from a disposable worktree with Git environment variables set. Port and task-log checks reported zero problems, and workflow lint passed again.

**Approved** for `14da6a092d940db78a6f3bdbcc53d228e9451c3c`. Review confirmed the hook clears Git variables in the test subprocess and the regression pushes only to a disposable local repository.

**Passed** for `14da6a092d940db78a6f3bdbcc53d228e9451c3c`. Independent QA verified the exact checkout, all 107 tooling tests, and zero task-log or port problems. The new regression passed on an archive of the approved commit and reproduced the Git environment leak with the previous hook.
