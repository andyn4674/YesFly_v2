# Tasks

One Markdown file per task. The `Status` line in each task file is the only record of its status. Statuses are defined in [AGENTS.md](../AGENTS.md#agent-instructions-and-task-tracking).

## Index

There is no stored index, so nothing needs updating when a status changes and parallel branches cannot conflict over one. Generate the current table from the task files:

```text
python scripts/check_task_logs.py --index
```

It lists each task's title, role (or owner), status, branch, and the SHA from its latest `**Passed**` verdict, read from the header fields above the first `##` heading. The Task log checks workflow prints the same table in each run's summary.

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

- **Baseline commit:** <full SHA of the commit that holds the agreed interfaces, taken before this task file is added>
  The commit that adds this task file is the child of the baseline, and the worktree starts there. A task file cannot name its own commit.
- **Branch:** `<branch>`
- **Worktree:** `.worktrees/<name>` beneath the project root
- **Owned paths:** `<repository-relative path>`, `tasks/<short-name>.md`
- **Compose project and port:** `<project name>`, `<host port>` (unique among open tasks; not 8080)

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

## Start parallel work

Commit each Ready task before creating its worktree. Use the task's starting commit and the shared assignment command from the local clone:

```text
python scripts/start_task_worktree.py tasks/<short-name>.md <start-sha>
```

The starter holds a lock in the Git common directory while checking task assignments in registered worktrees and creating the checkout. It rejects overlapping owned paths and conflicting Compose projects or ports. Claims stay in place until the worktree is closed out, including while its PR awaits merge. Restore or close out an unavailable registered worktree before assigning another task. If another assignment holds the lock, wait for its worktree to appear and retry. This coordinates chats sharing one clone. Use one orchestrator to coordinate shared paths and interface decisions across separate clones.

## Evidence rules

Work steps and acceptance criteria are checkboxes. The assigned agent ticks a box only when the item is done, and puts the evidence on the same line:

```markdown
- [x] Returns 400 for a negative altitude. Evidence: `tests/api/test_flight_check.py::test_negative_altitude` fails at `ef62f83~1`, passes at `ef62f83`.
- [ ] Overlap returns both IDs.
```

- A ticked box needs `Evidence:` followed by a test name, a command in backticks, or a commit SHA of at least 7 characters. Keep it on one line.
- Every cited SHA must exist in the repository. Write `<sha>~1` for the parent of a commit.
- Cite a test as `path/to/test_file.py::Class::test_name`. The checker reads that file at the commit the evidence names and rejects the box if the file is missing or the class or test is not defined there with `def` or `class`. A name that appears only in a comment or string does not count. It reads the last SHA on the line that has no `~N` suffix, or `HEAD` if there is none, so put the commit where the test passes last.
- A box that cites a test also names a before state, written `<sha>~N`, where the test fails. The checker requires the reference and that the commits differ in something other than `tasks/`. It cannot run the test, so it does not prove the test failed there. QA reruns it.
- A task in `Ready for review`, `Ready for QA`, or `Complete` has no unticked boxes. Remove or reword an item that no longer applies, and say why in the handoff.
- A coding task in `Ready for QA` has an `**Approved** for \`<sha>\`` line in the review handoff. A coding task in `Complete` also has a `**Passed** for \`<sha>\`` line for the same SHA, in the QA handoff.
- Commits made after an approved SHA that change only `tasks/` do not restart review or QA. Anything else does. QA checks this with `git diff --quiet <approved-sha> HEAD -- . ':(exclude)tasks'`.
- Reviewers diff the implementation against the task's baseline commit. Expect the task file itself, and nothing else under `tasks/`, to differ between the baseline and the worktree's starting commit.
- Evidence is a claim. The reviewer checks that the cited test exists and exercises the criterion. QA reruns the cited command on the approved SHA and records its own result.

`scripts/check_task_logs.py` enforces the format rules, checks that open tasks do not share a Compose project name or host port, and runs in the Task log checks workflow. Run it locally with `python scripts/check_task_logs.py`, and its own tests with `python -m unittest discover -s tests/tasks`. It checks form only. A well-formed but wrong note still needs a reviewer to catch it. Task logs written before this format have no checkboxes. The checker holds them to the status, SHA, and index rules but not the verdict rule.

## Features with several tasks

A feature made of several tasks opens one PR into `main`.

- The integration branch is `feat/<name>`. Work branches are `feat/<name>-<task>`, because a Git ref cannot be both `feat/x` and `feat/x/y`. Each task log names its work branch, and work branches never open PRs.
- A feature-level log `tasks/<name>.md` names the integration branch in `Branch` and lists the component logs under `Dependencies`. Its Review handoff and QA handoff hold the `Approved` and `Passed` verdicts for the integrated implementation SHA, and the merge gate judges that log. The gate never sees the component logs.
- The orchestrator merges component work into the integration branch locally. Review fixes and follow-ups go on the same branch and PR.
- Open the PR as a draft. Mark it ready only after integration QA has passed and the human approves, because ready arms auto-merge.
- `close_out.py` keeps a work branch until the feature merges and the branch is reachable from `main`.
- A change to the gate is judged by `main`'s gate, so the PR that introduces it must satisfy the existing rules. The new rules apply to the PRs after it.

A PR whose whole diff is under `docs/` or `tasks/`, or is the root `README.md`, needs none of this. See `scripts/pr_scope.py`.

## Worktree close-out

Run this from the `main` checkout after a coding task's PR merges:

```text
python scripts/close_out.py            # dry run: lists what would be removed and why others are kept
python scripts/close_out.py --apply    # removes them
```

It removes a worktree and its local branch only when the branch is reachable from `main`, the worktree is clean, and any task log naming the branch has Status `Complete`. A merged, clean branch that no log names, such as a chore branch, is removed too. With the repository's post-merge hook enabled (`git config core.hooksPath .githooks`), it runs `--apply` automatically after each merge or pull on `main`. It also stops the task's Compose project when Docker is installed. GitHub's "delete branch on merge" setting deletes the remote branch. The steps below are the manual version, for a branch the script keeps.

1. Confirm the task's branch is reachable from the integration target: `git merge-base --is-ancestor <branch> <integration-branch>`.
2. Confirm the worktree is clean: `git -C .worktrees/<name> status --porcelain` prints nothing.
3. Stop any Compose stack for the task's project: `docker compose -p <project> down`.
4. Remove the worktree: `git worktree remove .worktrees/<name>`. Keep the branch unless the human asks to delete it.
5. If a check fails, leave the worktree in place and note why in the task log.

Scratch checkouts for one-off checks (detached `pull-check` or `map-check-<sha>` worktrees) are not tasks. Remove them when the check is recorded. Do not put screenshots, scripts, or other loose files directly under `.worktrees/`. Use the scratchpad or a task's owned paths instead.
