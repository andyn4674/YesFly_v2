# Task: Make close-out explain a worktree it cannot remove

- **Status:** Ready for QA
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

### Follow-up implementation

**Implementation SHA:** `c12b280ff162f9caf8ad837396237cf9d0c55795`. It fixes the **High** finding and one **Low** finding from the review of `f66e7d4`. The failing tests are `222b29a`.

The reviewer was right: `empty_leftovers` excluded only folders equal to a registered worktree path, so `--apply` would have removed empty folders inside a live worktree, such as an empty `build/`. I reproduced it before fixing it: with `.worktrees/wt` registered, `wt/build` and `wt/src/emptysub` were both returned. The sweep now skips any folder at or under a registered worktree. A first version of the fix also skipped everything, because the main checkout is registered and contains `.worktrees`. The existing leftover tests caught that, and the main checkout is now excluded from the protected set. A failed sweep message no longer ends in a dangling `. ` when the error is not a lock error.

Before state `222b29a`, which holds only the three new tests: all three failed (`test_empty_folders_inside_a_live_worktree_are_never_removed`, `test_a_leftover_beside_a_live_nested_worktree_is_removed_but_the_live_one_is_not` and `test_a_failed_sweep_message_has_no_dangling_punctuation`). After `c12b280`: 26 close-out tests pass, 121 tooling tests pass, the task-log checker reports 0 problems, and the original reproduction returns only the real leftover. Not run: the hosted checks. The approval, if any, covers this SHA only. The earlier SHA `f66e7d4` was not approved.

## Review handoff

**Changes requested** on `f66e7d4e315fae044306f0d4208c8514e87c37a7`.

Diffed against `6dbb123`. Checks run by the reviewer: `python -m unittest tests.tasks.test_close_out -v` 23 pass (including the Windows holder-process test); `python -m unittest discover -s tests/tasks` 118 pass; `python scripts/check_task_logs.py` 0 problems. At `eac8323` extracted with `git archive` into a temp directory and run with `python -I`, the four cited tests fail (23 run, 4 failures). The cited tests exist and exercise their criteria.

Findings:

1. **High, data loss.** `empty_leftovers` in `scripts/close_out.py` uses `base.rglob("*")` and excludes only folders that exactly equal a registered worktree path. It therefore descends into registered worktrees and returns empty folders inside them. With `--apply`, `main` runs `rmdir` on them. Reproduction: `empty_leftovers(root, [root/".worktrees"/"wt"])` with `.worktrees/wt/src/emptysub` and `.worktrees/wt/build` (both empty) returns both. They would be removed from a live worktree, for example an empty `build` or `node_modules/x` directory that a tool expects. This breaks the criterion "a leftover directory, and only an empty one" and the requirement to never touch a registered worktree. Expected: only direct children of `.worktrees` (or, for branches containing `/`, only folders with no registered worktree at or below them and none above them) are candidates, and nothing inside a registered worktree is. Add a test with an empty subfolder inside a live worktree.
2. **Low.** The folder sweep prints `kept empty folder ...` with a trailing `. ` when the error text does not match `LOCKED`. Cosmetic.
3. **Low, test gap.** No test covers the sweep with a branch name containing `/` (nested `.worktrees/feature/x`) or an empty parent of a registered worktree.

Otherwise fine: `decide` reports `current` only when no other reason applies. `gather` now lists the checked-out branch, `current` is False for a detached HEAD, and the base branch is still skipped first. Exit codes are 1 for a failed removal and 0 for a kept current branch. LOCKED markers are lower-cased against lower-cased stderr.

The reworded criterion 1 hides no gap. Skipping the branch already existed, so reporting it is the new behavior.

### Follow-up review

**Approved** for `c12b280ff162f9caf8ad837396237cf9d0c55795`. This is the verdict for the follow-up SHA; the earlier **Changes requested** on `f66e7d4` stands for that SHA.

Diffed against `6dbb123`, with attention to `f66e7d4..c12b280`. Checks run by the reviewer: `python -m unittest tests.tasks.test_close_out -v` 26 pass; `python -m unittest discover -s tests/tasks` 121 pass; `python scripts/check_task_logs.py` 0 problems. At `222b29a` (`git archive` into a temp directory, `python -I`), 26 run and the 3 new tests fail. The earlier High finding is fixed: nothing at or under a registered worktree is a candidate, and the main checkout (equal to or a parent of `.worktrees`) is dropped from the protected set so it cannot make the sweep return nothing. The dry run and `--apply` use the same `empty_leftovers` list.

Own probe (Windows, temp repo layout): with the main checkout and `.worktrees/feature/x` registered, only the empty sibling `feature/ghost` is listed, not `x/build`. Upper-case, forward-slash registered paths gave the same result. An empty registered worktree folder and an empty parent of a registered worktree are protected or kept as expected. A junction to a live worktree is protected. The protected set is empty only when git reports no linked worktrees, which then protects nothing inside `.worktrees`, as intended.

Findings:

1. **Low, no action required.** A junction under `.worktrees` that points to an empty folder outside is listed as an empty leftover. `rmdir` on a junction removes only the link, so no data is lost. No test covers symlinks or junctions.
2. **Low, test gap.** The nested-name test covers `feature/ghost` beside a live `feature/x`, but no test covers case or slash differences in registered paths. The probe above shows they work.

Not run: the hosted checks.

## QA handoff

Pending.

## Integration handoff

Pending.
