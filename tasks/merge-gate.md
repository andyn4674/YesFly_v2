# Task: Merge every PR automatically once review and QA are recorded

- **Status:** Ready
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/automerge-trigger-fix.md`, `tasks/automerge-permissions-test.md`
- **Spec:** this file, `tasks/pr-freshness.md` and `.github/workflows/pr-automerge.yml`
- **Baseline commit:** `133bc25d874bc4075c4654c7a5f81f0c378599ac`
- **Branch:** `chore/merge-gate`
- **Worktree:** `.worktrees/merge-gate`
- **Owned paths:** `scripts/merge_gate.py`, `tests/tasks/test_merge_gate.py`, `.github/workflows/task-logs.yml`, `.github/workflows/pr-automerge.yml`, `tests/tasks/test_keep_prs_current.py`, `README.md`, `agents/orchestrator.md`, `tasks/merge-gate.md`

## Objective

The human chose to stop adding the `automerge` label by hand. Auto-merge should turn on for every ordinary PR, and the required `task-logs` check should refuse the merge unless the workflow in `AGENTS.md` was followed. The human's approval then lives in the process, not in a label.

## Design decisions, already made

- **Gate.** A new `scripts/merge_gate.py` runs as a step of the existing `task-logs` job, so the set of required checks does not change and no ruleset edit is needed. For a PR it finds the task log whose `Branch` field names the PR's head branch, and passes only when all of these hold: the log's Status is `Complete`; it has a review verdict (a line starting `**Approved** for` and a backticked SHA) and a QA verdict (`**Passed** for` and a backticked SHA) for the same SHA; that SHA is an ancestor of the PR head; and nothing outside `tasks/` changed between that SHA and the head. Reuse the parsing and changed-files helpers in `scripts/check_task_logs.py` and `scripts/task_queue.py` instead of writing new ones.
- **Who the gate skips.** Dependabot PRs (their own auto-merge flow stays as it is) and pushes to `main`, `workflow_dispatch` and schedule runs. A non-Dependabot PR with no task log naming its branch fails with a message that says to add one, so chore and docs PRs get a small task file too.
- **Where the script runs from.** The step runs the base branch's copy of `merge_gate.py`, checked out into a separate directory, against the PR's task log, so a PR cannot change the rule that judges it. State in the handoff that a PR can still edit the workflow file itself, because a `pull_request` run uses the PR's workflow, and that only a ruleset-level control or human review closes that. Do not claim more than the gate does.
- **Arming.** `pr-automerge.yml` also arms auto-merge when a PR is opened, reopened or marked ready for review, for a non-draft PR from this repository that Dependabot did not open. Keep the label as a manual path and keep the disarm job. Keep the same-repository guard, the empty top-level `permissions`, no checkout of PR code, and the rule that event data reaches a shell only through env.

## Work

- [ ] Write failing tests in `tests/tasks/test_merge_gate.py` for each gate rule: passes with Complete, Approved and Passed for one ancestor SHA; fails for a status other than Complete, a missing or mismatched verdict, a SHA that is not an ancestor, a non-`tasks/` change after the SHA, and no task log for the branch; skips Dependabot and non-PR events. Run them and watch them fail. Evidence: test names and a before-state SHA.
- [ ] Implement `scripts/merge_gate.py` and the step in `task-logs.yml`, using the base copy. Evidence: test names and SHA.
- [ ] Change the workflow tests in `tests/tasks/test_keep_prs_current.py` to expect arming on opened, reopened and ready_for_review, and watch them fail. Then change `pr-automerge.yml`. Evidence: test names and SHAs.
- [ ] Document the flow in `README.md` and `agents/orchestrator.md`, including the limit above. Evidence: SHA.

## Acceptance criteria

- [ ] Each gate rule above is covered by a test that fails before the implementation. Evidence: test names, failing at a recorded commit.
- [ ] The gate runs inside the `task-logs` job from the base copy of the script, never skips a non-Dependabot PR silently, and prints why it failed. Evidence: test names.
- [ ] A non-draft PR from this repository gets auto-merge on open, and the existing guards and the label path still hold. Evidence: test names.
- [ ] The full tooling suite, the task-log checker and actionlint (`rhysd/actionlint:1.7.12`) pass. Evidence: commands in the handoff.
- [ ] A live check on the draft PR: the gate passes on this task's own PR once its log is Complete, and fails on a throwaway draft PR with an incomplete log. Record both run ids in prose, not on checkbox lines. Evidence: the PR number and the run ids, in the handoff.

## Verification and handoff

Run `python -m unittest tests.tasks.test_merge_gate tests.tasks.test_keep_prs_current -v`, `python -m unittest discover -s tests/tasks`, `python scripts/check_task_logs.py` and actionlint. This task's own PR must pass the gate, which is a useful check of the design. Open the PR as a draft only after the orchestrator says so; until then do not push. Record unrun checks. State the limit above in the handoff.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
