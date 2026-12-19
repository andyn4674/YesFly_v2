# Task: Generate the assignment queue and agent briefs

- **Status:** Complete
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

### Follow-up implementation

**Implementation SHA:** `3f3c160db47024fc0a1d09bdccb55a55942a709f`. It fixes review findings 1 and 2 on `400937e`. Findings 3 and 4 are deferred as follow-ups.

- A plain `tasks/<name>.md` path in `Dependencies` now makes a task wait (`PLAIN_TASK_REF`). A path inside a longer one, such as `docs/tasks/other.md`, is ignored.
- `--brief` accepts `tasks\name.md` and `.\tasks\name.md`.

Before state `3fe2c17`, which holds only the two new tests: `test_a_plain_task_path_in_dependencies_still_makes_the_task_wait` failed, and `test_a_windows_style_task_path_selects_the_brief` failed for both spellings ("Unknown task"). After `3f3c160`: all 7 task-queue tests pass, all 114 tooling tests pass, and the task-log checker reports 0 problems. Not run: actionlint (the workflow is unchanged) and the hosted job. The approval below covers `400937e` only. This SHA needs a fresh review and QA.

## Review handoff

**Approved** for `400937eb587115b58d33e99fd036a34678b013dd`

Base: `110b9c290028c94eea273d6c14271338779e0e0c`. The diff changes only the owned paths (the script, its test, the workflow, `docs/task-queue.md` and this log).

Checks run by the reviewer:
- `python -m unittest discover -s tests/tasks -p test_task_queue.py -v`: 5 pass.
- `python -m unittest discover -s tests/tasks`: 112 pass.
- `python scripts/check_task_logs.py`: 0 problems in 11 task logs.
- At a detached checkout of `4867012`, the same test file fails with 9 failing subtests ("Task queue is not implemented yet"). The cited tests exist, and each exercises its criterion.
- `python scripts/task_queue.py --worktrees` and `--brief tasks/task-queue.md` against real logs: the output is correct and names the exact SHA.

Read `scripts/task_queue.py` in full. Handoff parsing ignores fenced examples and uses the latest match, and a verdict counts only when its SHA resolves to the implementation commit. A malformed log gives a message or exit 1, not a traceback. Table cells escape `|`, and task text only reaches git as a validated hex SHA or a task file name.

Findings, none blocking:
- Low. `scripts/task_queue.py:15`: `TASK_REF` matches a dependency only when it is backticked or a Markdown link. An unquoted `tasks/foo.md` in `Dependencies` is ignored, so a Ready task shows "Start" when it should be waiting. The checker is form-only, so nothing catches this. Suggest a note in `docs/task-queue.md`, or a "Dependencies not recognized" message.
- Low. `scripts/task_queue.py:254`: `--brief tasks\task-queue.md` (Windows form, from tab-completion) fails with "Unknown task". Normalise `\` to `/`.
- Low. `scripts/task_queue.py:21`: a quoted old verdict at the start of a line, after the current one, would win as the latest. Not a case in current logs.
- Low. In `--worktrees` mode a merged but unclosed worktree's stale log overrides the main copy of the task. Visible, not wrong.

Not run: the hosted task-log job (needs the PR) and actionlint (not installed locally; the coder's Docker run is not independently verified).

### Follow-up review

**Approved** for `3f3c160db47024fc0a1d09bdccb55a55942a709f`. This verdict is for the follow-up SHA only. It fixes findings 1 and 2 of the `400937e` review. Findings 3 and 4 stay deferred and were not reopened.

Reviewed the cumulative diff against `110b9c290028c94eea273d6c14271338779e0e0c` and the delta `400937e..3f3c160` (script, test, `docs/task-queue.md`; all owned paths).

Checks run by the reviewer:
- `python -m unittest discover -s tests/tasks -p test_task_queue.py -v`: 7 pass.
- `python -m unittest discover -s tests/tasks`: 114 pass.
- `python scripts/check_task_logs.py`: 0 problems in 11 task logs.
- Extracted `3fe2c17` (tests plus the `400937e` script) and ran the task-queue tests: 3 failures. `test_a_plain_task_path_in_dependencies_still_makes_the_task_wait` fails, and `test_a_windows_style_task_path_selects_the_brief` fails for both spellings. Both tests exercise their findings.
- Ran `TASK_REF` and `PLAIN_TASK_REF` on 15 strings. `PLAIN_TASK_REF` matches only `tasks/a.md` and `./tasks/a.md`, including after a space, comma, or `(`. It does not match a URL, `docs/tasks/a.md`, `../tasks/a.md`, `foo-tasks/a.md`, `x\tasks/a.md`, `a/./tasks/a.md`, `tasks/sub/a.md`, or `tasks/../a.md`. A backticked or linked dependency matches both patterns, and `dict.fromkeys` over the combined list counts it once.
- `--brief` normalisation: `\` becomes `/`, then one `./` and one `tasks/` are removed. The result is looked up as a key in the parsed `tasks` dict, so `..\x` or an absolute path gives "Unknown task" and cannot select another file or leave `tasks/`.

Findings, none blocking:
- Low. `tasks/task-queue.md` lines 49-51 (Follow-up implementation): the `--brief` spellings were written with `\t` and `\n` escapes, so the log shows a literal newline and tab instead of `tasks\name.md`. Replace with the real backslash paths. Task-log text only, not code.
- Info. `PLAIN_TASK_REF` also matches the `tasks/a.md` prefix of `tasks/a.mdx`. Not realistic in these logs.

Not run: the hosted task-log job (needs the PR) and actionlint (the workflow is unchanged in this delta).

## QA handoff

**Passed** for `3f3c160db47024fc0a1d09bdccb55a55942a709f`

- Tested SHA: `3f3c160db47024fc0a1d09bdccb55a55942a709f`. Checked-out SHA: `96d8b91b55e0d449de48c4189606d9fffc0cfc1e` (tasks-only commits after it).
- Scope check: `git diff --quiet 3f3c160db47024fc0a1d09bdccb55a55942a709f HEAD -- . ':(exclude)tasks'` exits 0.
- Compose: skipped. This task assigns no Compose project.

Commands and results (run by QA from the worktree):
- `python -m unittest discover -s tests/tasks -p test_task_queue.py -v`: 7 tests, all OK.
- `python -m unittest discover -s tests/tasks`: 114 tests, OK.
- `python scripts/check_task_logs.py`: 0 problems in 11 task log(s).
- `python scripts/task_queue.py`: `tasks/task-queue.md` is Ready for QA with `QA 3f3c160db47024fc0a1d09bdccb55a55942a709f`. `tasks/flight-map-feedback.md` is Ready, next step Start.
- `python scripts/task_queue.py --worktrees`: same output as above.
- `python scripts/task_queue.py --brief tasks/task-queue.md`: the brief names the worktree, baseline `110b9c290028c94eea273d6c14271338779e0e0c`, assignment `b4911b61a5c8fad957e0a02b271279eb36068610`, the implementation SHA `3f3c160db47024fc0a1d09bdccb55a55942a709f`, and all three criteria.
- `python scripts/task_queue.py --brief 'tasks\task-queue.md'`: same brief, exit 0.
- Before state: `git archive 3fe2c17` extracted into an empty scratch directory, with `scripts/task_queue.py` from `400937e` added. `python -I -m unittest discover -s tests/tasks -p test_task_queue.py -v` gives 3 failures: `test_a_plain_task_path_in_dependencies_still_makes_the_task_wait`, `test_a_windows_style_task_path_selects_the_brief` with `tasks\component.md`, and the same test with `.\tasks\component.md`. The other 4 tests pass there, as expected.
- `.github/workflows/task-logs.yml`: "Publish the task queue" (`python scripts/task_queue.py >> "$GITHUB_STEP_SUMMARY"`) follows "Publish the task index" (`check_task_logs.py --index >> "$GITHUB_STEP_SUMMARY"`).

Criteria:
- Criterion 1 (queue states, handoffs, dependencies): verified by the passing tests above and the real-log queue output.
- Criterion 2 (worktree view and brief): verified by the `--worktrees` and `--brief` output and the passing tests.
- Criterion 3 (Actions summary publishes the queue): verified by the workflow inspection and its passing test.

Not run or not verified:
- The hosted task-log job on the PR (needs the PR).
- actionlint (not run; the workflow is unchanged since `400937e`).
- Before states for the original three criteria at `4867012~0` were not rerun. They belong to the earlier `400937e` review, not this follow-up.

Issues: none found on `3f3c160`.

## Integration handoff

The orchestrator accepted `3f3c160db47024fc0a1d09bdccb55a55942a709f`, which has a recorded `Approved` and `Passed` for the same SHA. Commits after it change only `tasks/`. The hosted `task-logs` and `regression` checks pass on the PR, and the task-log job runs the new "Publish the task queue" step. The change merges to `main` after the human approves the PR. Review findings 3 and 4 on `400937e` are deferred follow-ups: a quoted old verdict at the start of a line can win as the latest, and with `--worktrees` a merged but unclosed worktree's log overrides the main copy.
