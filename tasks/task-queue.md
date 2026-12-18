# Task: Generate the assignment queue and agent briefs

- **Status:** Ready for review
- **Role:** Coder
- **Owner:** Codex
- **Dependencies:** `tasks/parallel-workflow.md`
- **Spec:** `AGENTS.md` and `tasks/README.md`
- **Baseline commit:** `110b9c290028c94eea273d6c14271338779e0e0c`
- **Branch:** `chore/task-queue`
- **Worktree:** `.worktrees/task-queue`
- **Owned paths:** `scripts/task_queue.py`, `tests/tasks/test_task_queue.py`, `.github/workflows/task-logs.yml`, `docs/task-queue.md`, `AGENTS.md`, `tasks/task-queue.md`

## Objective

Derive an actionable queue and role briefs from the Markdown task logs, with no separate state file.

## Acceptance criteria

- [x] The queue identifies ready, waiting, blocked, and in-progress work, plus review and QA handoffs with the correct recorded commit. Missing dependencies or stale handoff evidence remain visible. Evidence: `tests/tasks/test_task_queue.py::TaskQueueTests::test_queue_explains_dependencies_and_recognizes_independent_tasks`, `tests/tasks/test_task_queue.py::TaskQueueTests::test_review_qa_and_integration_use_only_current_handoff` and `tests/tasks/test_task_queue.py::TaskQueueTests::test_code_examples_and_historical_approval_cannot_supply_a_handoff` fail at `4867012~0`, pass at `400937e`.
- [x] An optional local worktree view includes branch-owned task logs from concurrent assignments. A brief provides the task scope, worktree, exact SHA when applicable, criteria, and verification commands. Evidence: `tests/tasks/test_task_queue.py::TaskQueueTests::test_worktree_queue_and_brief_use_the_branch_owned_log` fails at `4867012~0`, passes at `400937e`.
- [x] The task-log Actions summary publishes the queue alongside the existing index. Evidence: `tests/tasks/test_task_queue.py::TaskQueueTests::test_task_log_workflow_publishes_the_queue_after_the_index` errors at `4867012~0` (no queue step), passes at `400937e`.

## Verification and handoff

Run `python -m unittest discover -s tests/tasks -p test_task_queue.py -v`, the full tooling suite, the task-log checker, and actionlint. Exercise the queue and a brief against real task logs. Verify the hosted task-log job on the PR.

## Implementation handoff

**Implementation SHA:** `400937eb587115b58d33e99fd036a34678b013dd`. Branch `chore/task-queue`, based on `4867012` (the failing tests) and `b4911b6` (this task file).

`scripts/task_queue.py` prints the queue (`--worktrees` adds branch-owned logs from registered worktrees) and `--brief <task>` prints the next agent's brief. The Task log checks workflow appends the queue to the run summary after the index. `docs/task-queue.md` documents it.

Checks run:
- `python -m unittest discover -s tests/tasks -p test_task_queue.py -v`: at `4867012` the four starter tests failed with 9 failing subtests. After the implementation and one added workflow test, all 5 pass.
- `python -m unittest discover -s tests/tasks`: 112 tests pass.
- `python scripts/check_task_logs.py`: 0 problems in 11 task logs.
- actionlint 1.7.12 (Docker image `rhysd/actionlint:1.7.12`): no findings.
- Ran the queue, the `--worktrees` queue, and `--brief tasks/task-queue.md` against the real task logs. Output was correct.

Not run: the hosted task-log job (needs the PR). The `--worktrees` view was exercised against real worktrees but only in a test and against this checkout. The coder continued unfinished work from an earlier Codex session. The reviewer should read `scripts/task_queue.py` fresh, because its logic was written before this session.

Open issue: `AGENTS.md` is listed in the owned paths but needed no change.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
