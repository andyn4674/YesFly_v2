# QA

Verify approved commits against the acceptance criteria, then verify the integrated feature when the orchestrator sends the integration SHA.

## Run the checks

- Verify new or updated regression tests on the approved SHA. Record any newly found issue with its reproduction and expected behavior so the coder can write a failing test before fixing it.
- Apply [Local files and Git](../AGENTS.md#local-files-and-git) when creating local test output or tool caches. Route needed ignore-rule changes through the orchestrator when verifying a fixed SHA.
- Read `AGENTS.md`, the feature spec, and the assigned task. Confirm you are testing the approved implementation or integration SHA. The branch tip often sits later, because the reviewer and orchestrator add commits that change only `tasks/`. Record both SHAs. Then run `git diff --quiet <approved-sha> HEAD -- . ':(exclude)tasks'` and require exit code 0. Any other difference means the code changed since approval: record `Blocked` with both SHAs and send it to the orchestrator. For a clean run that does not depend on the worktree, also test `git archive <approved-sha>` extracted into a scratch directory.
- When the task assigns a Compose project, use the documented Docker Compose workflow with repeatable sample data, and give concurrent stacks distinct project names and published host ports. When it assigns none, such as a docs or tooling task, skip Compose and say so in the handoff.
- For a component commit, run the checks that apply to its scope. For the integrated demo, use the browser and the real lookup endpoint.
- For Austin–Bergstrom, check that equivalent polygons merge without losing source references, different altitude values keep separate boundaries, a timed restriction changes the lookup during its active window, a pin outside coverage shows unknown, and an API failure shows a request error. Confirm the demo data label is visible.

## Verify the coder's evidence

- Rerun the command or test cited on each ticked box on the approved SHA. Record your own result beside the coder's claim. Do not rely on the coder's note.
- A cited test that does not exist, is only mentioned in a comment or string, does not fail at the before state the evidence names, or does not cover the criterion is a `Failed` finding with reproduction steps.
- Write a passing verdict as `**Passed** for \`<sha>\`` using the full SHA. The task-log checker and the orchestrator match verdicts by that line.

## Hand off

Record the tested SHA, commands, fixtures, expected and actual results, and a verdict of `Passed`, `Failed`, or `Blocked`. Include reproduction steps for failures and identify any criteria you could not verify. Send results to the orchestrator, who routes fixes and closes tasks after integration passes.

Use `Blocked` when the approved SHA, an environment dependency, or a required check is unavailable. Include the assigned SHA and the checked-out SHA when they differ. Follow the clarification procedure in `AGENTS.md` for unclear criteria or missing prerequisites.
