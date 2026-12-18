# Tasks

One Markdown file per task. The orchestrator owns this index and the statuses below. Update the row when a task log changes status, and keep each row's status equal to the `Status` line in its task file. Statuses are defined in [AGENTS.md](../AGENTS.md#agent-instructions-and-task-tracking).

## Index

| Task | Role | Status | Branch | Worktree | Verified SHA |
| --- | --- | --- | --- | --- | --- |
| [first-feature-research](first-feature-research.md) | Researcher | Complete | n/a | n/a | n/a |
| [first-feature-design](first-feature-design.md) | Designer | Complete | n/a | n/a | n/a |
| [first-feature-data](first-feature-data.md) | Coder — Data | Complete | `feature/aus-demo-data` | `.worktrees/aus-data` | see task log |
| [first-feature-api](first-feature-api.md) | Coder — API | Complete | `feature/aus-demo-api` | `.worktrees/aus-api` | `ef62f83` |
| [first-feature-frontend](first-feature-frontend.md) | Coder — Frontend | Complete | `feature/aus-demo-ui` | `.worktrees/aus-ui` | see task log |
| [first-feature-integration](first-feature-integration.md) | Orchestrator | Complete | `feature/aus-demo` | `.worktrees/aus-integration` | `82ff69a` |
| [flight-map-design-implementation](flight-map-design-implementation.md) | Coder — Frontend | Complete | `feature/flight-map-design` | `.worktrees/flight-map-design` | see task log |
| [flight-map-feedback](flight-map-feedback.md) | Orchestrator | Ready | n/a | n/a | n/a |

Rows marked "see task log" were not filled in when this index was created. Fill them from the task's QA handoff.

## Task template

Copy this into `tasks/<short-name>.md`. Delete lines that do not apply to the role. Research and design tasks have no branch, worktree, or SHA.

```markdown
# Task: <imperative title>

- **Status:** Backlog | Ready | In progress | Blocked | Ready for review | Ready for QA | Complete
- **Role:** Researcher | Designer | Coder — Data | Coder — API | Coder — Frontend | Orchestrator
- **Owner:** <agent or session name>
- **Dependencies:** <task files or handoffs that must exist first>
- **Spec:** <path to the feature spec section>

Coding tasks only:

- **Baseline commit:** <full SHA that contains the agreed interfaces>
- **Branch:** `<branch>`
- **Worktree:** `.worktrees/<name>` beneath the project root
- **Owned paths:** <paths this task may change, including this task log>
- **Compose project and port:** `<project name>`, `<host port>`

## Objective

<One or two sentences.>

## Work

- [ ] <Step. Tick it when done and add `Evidence:` as described below.>

## Acceptance criteria

- [ ] <Testable statement with input and expected result. Name the first test to write.>

## Verification and handoff

<Exact commands to run from the worktree. State what the handoff must contain.>

## Implementation handoff

<Coder: SHA, summary, test command, failing result before, passing result after, unrun checks, open issues.>

## Review handoff

<Reviewer: SHA reviewed, base SHA, verdict (Approved | Changes requested | Blocked), findings with file and line.>

## QA handoff

<QA: SHA tested and checked-out SHA, commands, fixtures, expected and actual results, verdict (Passed | Failed | Blocked), unverified criteria.>

## Integration handoff

<Orchestrator: integration SHA, QA result, date closed.>
```

Keep the section headings above exactly as written. Each role writes only to its own section so that edits from different roles do not collide.

## Evidence rules

Work steps and acceptance criteria are checkboxes. The assigned agent ticks a box only when the item is done, and puts the evidence on the same line:

```markdown
- [x] Returns 400 for a negative altitude. Evidence: `tests/api/test_flight_check.py::test_negative_altitude` fails at `ef62f83~1`, passes at `ef62f83`.
- [ ] Overlap returns both IDs.
```

- A ticked box needs `Evidence:` followed by a test name, a command in backticks, or a commit SHA of at least 7 characters. Keep it on one line.
- Every cited SHA must exist in the repository. Write `<sha>~1` for the parent of a commit.
- A task in `Ready for review`, `Ready for QA`, or `Complete` has no unticked boxes. Remove or reword an item that no longer applies, and say why in the handoff.
- A coding task in `Ready for QA` has an `**Approved** for \`<sha>\`` line in the review handoff. A coding task in `Complete` also has a `**Passed** for \`<sha>\`` line for the same SHA, in the QA handoff.
- Evidence is a claim. The reviewer checks that the cited test exists and exercises the criterion. QA reruns the cited command on the approved SHA and records its own result.

`scripts/check_task_logs.py` enforces the format rules and runs in the Task log checks workflow. Run it locally with `python scripts/check_task_logs.py`, and its own tests with `python -m unittest discover -s tests/tasks`. It checks form only. A well-formed but wrong note still needs a reviewer to catch it. Task logs written before this format have no checkboxes. The checker holds them to the status, SHA, and index rules but not the verdict rule.

## Worktree close-out

Run this when the orchestrator marks a coding task `Complete`.

1. Confirm the task's branch is reachable from the integration target: `git merge-base --is-ancestor <branch> <integration-branch>`.
2. Confirm the worktree is clean: `git -C .worktrees/<name> status --porcelain` prints nothing.
3. Stop any Compose stack for the task's project: `docker compose -p <project> down`.
4. Remove the worktree: `git worktree remove .worktrees/<name>`. Keep the branch unless the human asks to delete it.
5. If a check fails, leave the worktree in place and note why in the task log.

Scratch checkouts for one-off checks (detached `pull-check` or `map-check-<sha>` worktrees) are not tasks. Remove them when the check is recorded. Do not put screenshots, scripts, or other loose files directly under `.worktrees/`. Use the scratchpad or a task's owned paths instead.
