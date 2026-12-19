# Task: Make close-out explain a worktree it cannot remove

- **Status:** Ready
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

- [ ] Write the failing tests.
- [ ] Implement the change in `scripts/close_out.py`.

## Acceptance criteria

- [ ] When the current directory is inside a worktree that would be removed, `close_out.py --apply` keeps it and its branch and says to change directory and rerun. A dry run reports the same.
- [ ] When `git worktree remove` fails with a permission or in-use error, the output says another program may have the folder open, names the path, and says to close it and rerun `close_out.py --apply`. The branch is kept and the exit code is non-zero, as before.
- [ ] After a failed removal that left an empty directory behind, a later run removes the empty leftover directory, and only an empty one.

## Verification and handoff

Run `python -m unittest discover -s tests/tasks -p test_close_out.py -v`, the full tooling suite, and the task-log checker. The handoff must say how the permission error was reproduced, or that it could not be reproduced and was simulated.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
