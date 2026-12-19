# Task: Make close-out explain a worktree it cannot remove

- **Status:** Ready for review
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** none
- **Spec:** `AGENTS.md` and `tasks/README.md`
- **Baseline commit:** `6dbb123217db0dd19e6dd0d44617d5c3b7abaaea`
- **Branch:** `chore/close-out-hints`
- **Worktree:** `.worktrees/close-out-hints`
- **Owned paths:** `scripts/close_out.py`, `tests/tasks/test_close_out.py`, `tasks/close-out-hints.md`

## Objective

On Windows, removing a worktree fails with "Permission denied" when any process, often a shell or editor, has that folder open. Close-out should say so and how to recover, and should skip a worktree its own process is inside.

## Work

- [x] Write the failing tests. Evidence: `eac8323` holds the four tests and they fail at `eac8323~0` against the old script.
- [x] Implement the change in `scripts/close_out.py`. Evidence: `f66e7d4e3`.

## Acceptance criteria

- [x] A finished branch that is checked out where close-out runs is kept with a reason that says to switch to the base branch and rerun, instead of being skipped silently. Evidence: `tests/tasks/test_close_out.py::OnARealRepository::test_a_finished_branch_you_are_on_is_kept_with_a_reason` fails at `eac8323~0`, passes at `f66e7d4e3`.
- [x] When `git worktree remove` fails with a permission or in-use error, the output says another program may have the folder open, names the path, and says to close it and rerun `close_out.py --apply`. The branch is kept and the exit code is non-zero, as before. Evidence: `tests/tasks/test_close_out.py::OnARealRepository::test_a_worktree_git_cannot_delete_is_kept_with_a_recovery_hint` and `tests/tasks/test_close_out.py::OnARealRepository::test_a_folder_another_process_holds_open_is_kept_then_removed_once_released` fail at `eac8323~0`, pass at `f66e7d4e3`.
- [x] After a failed removal that left an empty directory behind, a later run removes the empty leftover directory, and only an empty one. Evidence: `tests/tasks/test_close_out.py::OnARealRepository::test_an_empty_leftover_folder_is_removed_but_a_full_one_is_not` fails at `eac8323~0`, passes at `f66e7d4e3`.

## Verification and handoff

Run `python -m unittest discover -s tests/tasks -p test_close_out.py -v`, the full tooling suite, and the task-log checker. The handoff must say how the permission error was reproduced, or that it could not be reproduced and was simulated.

## Implementation handoff

**Implementation SHA:** `f66e7d4e315fae044306f0d4208c8514e87c37a7`. Branch `chore/close-out-hints`. The failing tests are `eac8323`, on the assignment commit `18e22a7`.

Criterion 1 changed from the assignment. It said to skip a worktree when the process's own directory is inside it. That case was already handled, because `gather` skips the branch that is checked out, so the new rule reports it instead of skipping it silently. The Permission denied seen in the last two merges came from a different process holding the folder, which close-out cannot detect in advance, so the recovery hint and the leftover sweep are what help.

Reproduction: `test_a_folder_another_process_holds_open_is_kept_then_removed_once_released` starts a Python process with its working directory in the worktree. On this Windows machine, `git worktree remove` then failed with `Permission denied`, which is the error from the real merges. The test is skipped on other systems, where the hint is covered by a simulated failure.

A bug in the first implementation was caught by that test: the empty-folder sweep raised `PermissionError` while the program still held the folder. It now reports the folder and exits 1.

Checks run:
- `python -m unittest tests.tasks.test_close_out`: 19 pass before the four new tests, and 23 pass after. All four new tests failed at `eac8323`.
- `python -m unittest discover -s tests/tasks`: 118 pass.

Not run: the task-log checker and the hosted checks, which need the commit. Not changed: `tasks/README.md` and `README.md`, which describe close-out in general terms and are not owned paths.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
