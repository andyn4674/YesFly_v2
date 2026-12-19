# Task queue and agent briefs

`scripts/task_queue.py` derives what can start, what is waiting, and which commit needs review or QA from the Markdown task logs. It keeps no state file. Run it from the repository root with Python 3.12 and Git.

```sh
python scripts/task_queue.py                              # queue from this checkout
python scripts/task_queue.py --worktrees                  # also read logs owned by other registered worktrees
python scripts/task_queue.py --brief tasks/<task>.md      # brief for the task's next agent
```

## Next step column

| Status | Next step |
| --- | --- |
| `Ready` | `Start`, or `Waiting for` each dependency that is not `Complete` (a missing file is shown as `missing`). |
| `Backlog` | `Plan when ready`, or the same waiting list. |
| `Blocked` | The task's `Blocker` field. |
| `In progress` | `In progress`. |
| `Ready for review` | `Review <sha>`, using the SHA in the latest Implementation handoff. |
| `Ready for QA` | `QA <sha>` once the latest review verdict is `Approved` for that same SHA. `Integrate <sha>` once QA has `Passed` it. |

A dependency is recognized as a Markdown link to a task file, a backticked task file, or a plain `tasks/<name>.md` path. A path inside a longer path, such as `docs/tasks/x.md`, and a bare file name are not.

Tasks that are `Complete` are left out. Fenced code examples and earlier handoff sections never supply a SHA or verdict. If the SHA is missing, unresolvable, or the approval names a different commit, the queue says so instead of guessing.

## Briefs

A brief names the role file to read, owner, spec, dependencies, branch, worktree, baseline and assignment SHAs, owned paths, the SHA to verify for review or QA, and the objective, acceptance criteria and verification commands from the log. It refuses when the task has no actionable next step. The assignment SHA is the commit that added the task file, which is where its worktree starts.

## Worktrees

`--worktrees` reads each registered worktree's `tasks/` directory. A log counts only when its `Branch` field names that worktree's branch, so a stray copy of another task's log is ignored. Two branches claiming one task is an error. A worktree that is missing or prunable produces a warning on stderr.

## GitHub Actions

The `Task log checks` workflow appends the queue to the run summary after the task index.
