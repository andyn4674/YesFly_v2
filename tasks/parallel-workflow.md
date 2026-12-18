# Make parallel task assignment and PR verification safer

- **Status:** In progress
- **Role:** Coder
- **Owner:** Orchestrator
- **Baseline commit:** `ada11cc`
- **Branch:** `chore/parallel-workflow`
- **Worktree:** `.worktrees/parallel-workflow`
- **Owned paths:** `scripts/start_task_worktree.py`, `tests/tasks/test_start_task_worktree.py`, `.github/workflows/regression.yml`, `tasks/README.md`, `agents/orchestrator.md`, `tasks/parallel-workflow.md`

## Acceptance criteria

- [ ] Starting a task checks active worktrees for overlapping paths and duplicate Compose projects or ports before creating the worktree.
- [ ] Two starters cannot claim the same resources while an assignment is in progress. Independent tasks start from their recorded commits.
- [ ] The regression workflow cancels a superseded run for the same PR. Other PRs, main, manual and scheduled runs use separate groups.
- [ ] The merge workflow requires PRs to be tested with the latest main and records the server-side rule or any blocker.
