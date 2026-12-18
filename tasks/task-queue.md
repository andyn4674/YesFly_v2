# Task: Generate the assignment queue and agent briefs

- **Status:** Ready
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

- [ ] The queue identifies ready, waiting, blocked, and in-progress work, plus review and QA handoffs with the correct recorded commit. Missing dependencies or stale handoff evidence remain visible.
- [ ] An optional local worktree view includes branch-owned task logs from concurrent assignments. A brief provides the task scope, worktree, exact SHA when applicable, criteria, and verification commands.
- [ ] The task-log Actions summary publishes the queue alongside the existing index.

## Verification and handoff

Run `python -m unittest discover -s tests/tasks -p test_task_queue.py -v`, the full tooling suite, the task-log checker, and actionlint. Exercise the queue and a brief against real task logs. Verify the hosted task-log job on the PR.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
