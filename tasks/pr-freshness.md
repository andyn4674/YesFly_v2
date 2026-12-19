# Task: Keep labeled PRs current and merge them on request

- **Status:** Ready
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** none
- **Spec:** `AGENTS.md`, `tasks/README.md` and the orchestrator merge step in `agents/orchestrator.md`
- **Baseline commit:** `6dbb123217db0dd19e6dd0d44617d5c3b7abaaea`
- **Branch:** `chore/pr-freshness`
- **Worktree:** `.worktrees/pr-freshness`
- **Owned paths:** `scripts/keep_prs_current.py`, `tests/tasks/test_keep_prs_current.py`, `.github/workflows/pr-automerge.yml`, `README.md`, `agents/orchestrator.md`, `tasks/pr-freshness.md`

## Objective

An approved PR should not sit behind `main`. Adding the `automerge` label arms auto-merge, and a push to `main` brings every labeled PR up to date and reruns its required checks.

## Work

- [ ] Write the failing tests for the keep-current script, using a fake `gh` on PATH.
- [ ] Implement `scripts/keep_prs_current.py`.
- [ ] Add `.github/workflows/pr-automerge.yml`, then document it in `README.md` and `agents/orchestrator.md`.

## Acceptance criteria

- [ ] Only open, non-draft PRs that carry the `automerge` label and whose merge state is `BEHIND` are updated. Others are left alone and listed as skipped with the reason.
- [ ] After an update the script dispatches the `task-logs` and `regression` workflows on that PR's branch, because a branch updated with `GITHUB_TOKEN` starts no workflow runs by itself. A failed update or dispatch makes the script exit non-zero and is reported without stopping the other PRs.
- [ ] The workflow arms `gh pr merge --auto --merge` when the `automerge` label is added, runs only trusted base-branch code (`pull_request_target`, no checkout of PR code), and updates labeled PRs on every push to `main`.

## Verification and handoff

Run `python -m unittest discover -s tests/tasks -p test_keep_prs_current.py -v`, the full tooling suite, the task-log checker, and actionlint (`rhysd/actionlint:1.7.12`). The hosted behavior cannot be proven before merge, because `pull_request_target` and `workflow_dispatch` run workflow files from `main`. State that plainly in the handoff, and name the PR used afterward to prove it.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
