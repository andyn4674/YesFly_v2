# Task: Make the merge gate fail closed and honour revoked verdicts

- **Status:** Ready
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/merge-gate.md`
- **Spec:** `tasks/merge-gate.md` (Integration handoff follow-ups), `scripts/merge_gate.py` and `.github/workflows/task-logs.yml`
- **Baseline commit:** `08302fd2869c950bb058d450c2ca921dec96a0cf`
- **Branch:** `chore/merge-gate-hardening`
- **Worktree:** `.worktrees/merge-gate-hardening`
- **Owned paths:** `scripts/merge_gate.py`, `tests/tasks/test_merge_gate.py`, `.github/workflows/task-logs.yml`, `tests/tasks/test_check_task_logs.py`, `README.md`, `agents/orchestrator.md`, `tasks/merge-gate-hardening.md`

## Objective

The merge gate is on `main`, but two follow-ups from `tasks/merge-gate.md` remain.

1. **Fail closed.** The `task-logs` gate step prints "Merge gate not run" and passes when `base/scripts/merge_gate.py` is missing. That branch only existed because `main` had no script yet. Remove it, so a missing base copy fails the check with a message that says why.
2. **Revoked verdicts.** A later `**Changes requested** for` or `**Failed** for` line naming the same SHA does not cancel an earlier `**Approved** for` or `**Passed** for`. A quoted verdict line indented four or more spaces is also accepted. A later negative verdict for a SHA must revoke the positive one for that SHA, and an indented or fenced quote must count for nothing.

## Work

- [ ] Write failing tests first, in `tests/tasks/test_merge_gate.py` and wherever the workflow step is tested: a negative verdict after a positive one for the same SHA fails the gate, a negative verdict for a different SHA does not, a positive verdict after a negative one for the same SHA passes, a quoted or indented verdict line is ignored, and the workflow step has no pass-when-missing branch and fails with a message when the base copy is absent. Run them and watch them fail. Evidence: test names and a before-state SHA.
- [ ] Implement both changes. Evidence: test names and SHA.
- [ ] Update the README and `agents/orchestrator.md` where they describe the gate, and remove any text about the bootstrap fallback. Evidence: SHA.

## Acceptance criteria

- [ ] A later `Changes requested` or `Failed` line for the same SHA makes the gate fail, and a later positive verdict for that SHA restores a pass. Evidence: test names, failing at a recorded commit.
- [ ] An indented or fenced verdict line is ignored. Evidence: test names, failing at a recorded commit.
- [ ] The gate step fails closed when `base/scripts/merge_gate.py` is missing and prints why. Evidence: test names, failing at a recorded commit.
- [ ] The full tooling suite, the task-log checker and actionlint (`rhysd/actionlint:1.7.12`) pass. Evidence: commands in the handoff.
- [ ] This task's own pull request passes the gate on GitHub: the first live run of it. Evidence: the PR number and run id, in prose in the handoff, not on a checkbox line.
- [ ] A throwaway draft PR from a branch whose task log is not Complete fails the gate on GitHub, and the failing run shows the reason. Close that PR afterwards and delete its branch. Evidence: the PR number and run id, in prose.

## Verification and handoff

Run `python -m unittest tests.tasks.test_merge_gate -v`, `python -m unittest discover -s tests/tasks`, `python scripts/check_task_logs.py` and actionlint. This task's own PR is the first the gate judges, so its log must be Complete with `**Approved** for` and `**Passed** for` lines for the final implementation SHA before the PR leaves draft. The orchestrator pushes, opens the draft PR and runs the two live checks. Until told, do not push. Record unrun checks and state the remaining limit: a PR can still edit the workflow files, so only human review or a ruleset closes that.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
