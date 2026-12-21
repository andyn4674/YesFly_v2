# Task: Throwaway probe that the merge gate fails an incomplete log

- **Status:** In progress
- **Role:** Orchestrator
- **Owner:** Orchestrator session
- **Dependencies:** None
- **Spec:** `tasks/merge-gate-hardening.md`
- **Branch:** `chore/gate-fail-probe`
- **Worktree:** `.worktrees/gate-fail-probe`
- **Owned paths:** `tasks/gate-fail-probe.md`

## Objective

Prove on GitHub that the merge gate fails a PR whose task log is not Complete. Close this PR and delete the branch afterwards. Never merge it.

## Work

- [ ] Open this as a draft and read the gate result.
