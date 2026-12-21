# Task: Simplify the agentic workflow in one change

- **Status:** Ready
- **Role:** Coder
- **Owner:** Orchestrator session
- **Dependencies:** `tasks/merge-gate.md`, `tasks/merge-gate-hardening.md`, `tasks/pr-freshness.md`
- **Spec:** this file, `AGENTS.md`, `agents/orchestrator.md`, `.github/workflows/`, `scripts/merge_gate.py`
- **Baseline commit:** `ee787b7cf2a0cbbf9b1a2541e2d42b386200a723`
- **Branch:** `chore/workflow-simplification`
- **Worktree:** `.worktrees/workflow-simplification`
- **Owned paths:** `scripts/pr_scope.py`, `tests/tasks/test_pr_scope.py`, `scripts/merge_gate.py`, `tests/tasks/test_merge_gate.py`, `.github/workflows/regression.yml`, `.github/workflows/task-logs.yml`, `.github/workflows/pr-automerge.yml`, `tests/tasks/test_keep_prs_current.py`, `tests/tasks/test_ci_workflows.py`, `README.md`, `AGENTS.md`, `agents/orchestrator.md`, `agents/coder.md`, `tasks/README.md`, `tasks/workflow-simplification.md`

## Objective

Three simplifications, as one reviewed change. Nothing is pushed until the human approves.

1. **Pause automatic keep-current.** `pr-automerge.yml` stops running `scripts/keep_prs_current.py` on a push to `main`. The `workflow_dispatch` trigger stays as the manual route. Strict required checks stay in the ruleset. The human approval step stays: arm-on-ready and the `automerge` label are unchanged. `KEEP_CURRENT_TOKEN` stays unwired.
2. **Docs-only path.** A PR whose whole diff is under `docs/`, under `tasks/`, or is the root `README.md` skips the Compose build, the application suites and Playwright, and the merge gate does not demand a task log with review and QA for it. Anything else, or anything uncertain, runs the full path.
3. **One PR per feature.** Document one feature integration branch and one PR into `main`, with component branches as work branches.

## Design decisions, already made

- **Classifier.** A new `scripts/pr_scope.py` exposes `classify(paths)` and a command line. `classify` returns docs-only only for a non-empty list in which every path is `README.md` at the root or starts with `docs/` or `tasks/`. It is a whitelist, so everything else is full. Treat as uncertain, and so full: an empty list, a path with `..`, a leading `/`, a backslash, a quote or control character, or different case such as `Docs/` or `readme.md`. The command line takes the PR base and head SHAs, computes the changed paths with `git diff --name-only --no-renames <base>...<head>` (three dots, merge base; `--no-renames` lists both sides of a rename, so a rename across the docs boundary is full), prints the decision and the paths that forced the full path, and writes `docs_only=true` or `docs_only=false` to `$GITHUB_OUTPUT` when set. Any git error, missing SHA or non-pull-request event prints why and gives `docs_only=false`.
- **Where it runs from.** The base branch's copy, from a separate checkout, as `merge_gate.py` does, so a PR cannot change the rule that judges it. If the base copy is absent the step falls back to the full path and says so. That is how this very change is judged, since `main` has no `pr_scope.py` yet.
- **regression.yml.** The job keeps the name `regression` and runs on every pull request, push, schedule and dispatch, so the required check always reports. A first step classifies. Every later step that builds, tests or uploads has `if: steps.scope.outputs.docs_only != 'true'`, including the failure-artifact and Compose-stop steps. For a docs-only PR the job passes after printing why the rest was skipped. Non-pull-request events are always full. The checkout needs full history for the diff (`fetch-depth: 0`).
- **task-logs.yml.** It keeps running the checker's tests, the task-log check, the gate and the summaries for every PR, docs-only or not, because they take seconds. The gate step also receives `GATE_BASE: ${{ github.event.pull_request.base.sha }}` through env.
- **merge_gate.py.** After the existing skips (non-PR, Dependabot), the gate classifies the PR diff with `pr_scope`. A docs-only PR passes, printing that it is docs-only and which rule applied, with no task log required. Everything else keeps today's rules, unchanged: exactly one log naming the head branch, Complete, Approved and Passed for one SHA, that SHA an ancestor, only `tasks/` changed after it. A missing `GATE_BASE` or any diff error means full. Do not loosen the rule for changes after approval: a docs change after approval on a full-path PR still needs fresh review and QA.
- **Multi-task features.** The gate already resolves `Branch and worktree` and needs exactly one task log naming the PR head branch, so a feature-level log whose Branch is the integration branch works with no gate change. Component logs name work branches that never open PRs, so the gate never sees them. Document the convention: integration branch `feat/<name>`, work branches `feat/<name>-<task>` (a Git ref cannot be both `feat/x` and `feat/x/y`), a feature-level task log `tasks/<name>.md` whose Branch is the integration branch and whose Review handoff and QA handoff sections hold the verdicts for the integrated implementation SHA, with the component logs listed as Dependencies. Component work is merged into the integration branch locally. Review fixes and follow-ups go on the same branch and PR. Open the PR as a draft and mark it ready only when integration QA has passed and the human approves, because ready arms auto-merge. Say how `close_out.py` treats work branches (kept until the feature merges). Explain the transition: CI uses `main`'s gate for the PR that introduces a gate change, so that PR must satisfy the existing rules, and the new rules apply to the PRs after it.
- **Manual update.** Document that when a PR is next to merge the orchestrator updates it with `gh pr update-branch <n>` under the human's own credentials, which starts the required checks normally, then waits for them. The manual `workflow_dispatch` of `PR automerge` remains, but a branch it updates through `GITHUB_TOKEN` can have its `pull_request` checks held at `action_required`, so it is the second choice. Remove the text that says a push to `main` updates PRs. Keep the `KEEP_CURRENT_TOKEN` note in `agents/orchestrator.md` as is.

## Work

- [ ] Write failing tests first, commit them and watch them fail for the right reasons. `tests/tasks/test_pr_scope.py`: docs-only for a docs path, a tasks path and the root README; full for application code, a fixture, a dependency file, a Docker file, a `.github/` path, a `scripts/` path, a nested `docs/` lookalike such as `web/docs/x.md`, `Docs/x.md`, `README.md` in a subfolder, an empty list and each uncertain path form; docs plus code is full; a rename from `docs/a.md` to `web/a.md` and the reverse are full, using a real temporary git repository for the rename cases; the command line writes `docs_only` to a file given as `$GITHUB_OUTPUT` and gives full on a git error. `tests/tasks/test_merge_gate.py`: a docs-only PR passes with no task log; a docs-plus-code PR with no log fails; a docs-only PR passes without `GATE_BASE` only if the diff can be computed from `GATE_HEAD`, otherwise full; a workflow or gate change is full; the existing rules are unchanged, including that a code change after approval fails. `tests/tasks/test_ci_workflows.py`: `regression.yml` keeps the job name `regression`, still runs on pull requests, pushes, schedule and dispatch, classifies from the base copy, and gates every build, test, upload and teardown step on `docs_only`; `task-logs.yml` keeps the job name `task-logs` and passes `GATE_BASE`. `tests/tasks/test_keep_prs_current.py`: `pr-automerge.yml` has no `push` trigger, still has `workflow_dispatch`, and keep-current still only runs on `main`. Evidence: test names and a before-state SHA.
- [ ] Implement `scripts/pr_scope.py`, the gate change and the three workflow changes. Evidence: test names and SHA.
- [ ] Update `README.md`, `AGENTS.md`, `agents/orchestrator.md`, `agents/coder.md` and `tasks/README.md` for all three changes, with the convention and transition above. Remove the claims that a push to `main` updates PRs and that every PR needs a full task log. Evidence: SHA.

## Acceptance criteria

- [ ] `pr-automerge.yml` has no automatic keep-current trigger, keeps `workflow_dispatch`, and still arms only as before. Evidence: test names, failing at a recorded commit.
- [ ] The classifier treats a PR as docs-only only when every changed path, including both sides of a rename, is under `docs/` or `tasks/` or is the root `README.md`, and treats an uncertain diff as full. Evidence: test names, failing at a recorded commit.
- [ ] `regression` and `task-logs` report a result on every pull request, and a docs-only PR skips the Compose build, application suites and Playwright. Evidence: test names, failing at a recorded commit.
- [ ] The gate passes a docs-only PR with no task log and keeps every existing rule for the rest, including fresh review and QA after an implementation change. Evidence: test names, failing at a recorded commit.
- [ ] The multi-task feature convention is documented and the gate is shown, with a test, to judge a feature log that names an integration branch and lists component logs as Dependencies. Evidence: test name and SHA.
- [ ] The full tooling suite, the task-log checker and actionlint (`rhysd/actionlint:1.7.12`) pass. Evidence: commands in the handoff.

## Verification and handoff

Run `python -m unittest tests.tasks.test_pr_scope tests.tasks.test_merge_gate tests.tasks.test_ci_workflows tests.tasks.test_keep_prs_current -v`, `python -m unittest discover -s tests/tasks`, `python scripts/check_task_logs.py` and actionlint. Do not push and do not open a PR: the human approves that. In the handoff, list which GitHub behaviours still need a live test (a docs-only PR skipping the heavy steps while both checks report; a docs-plus-code PR running them; a rename across the docs boundary; a workflow change running the full path; keep-current with no push trigger) and any GitHub setting that would need to change (expected: none, since both required check names are unchanged). State the limit that a PR can still edit the workflow files, so only human review or a ruleset closes that, and that `docs/`, `README.md` and `tasks/` edits now merge without review or QA.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.
