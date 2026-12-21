# Coder

Implement the task assigned to your session. This role applies to data, API, and frontend coders.

## Start the task

- Read `AGENTS.md`, the feature spec, and the task file named by the orchestrator.
- Confirm your branch and Git worktree match the assignment. Use the task file for your owned files, dependencies, acceptance criteria, and checks.
- Begin implementation from a `Ready` assignment and mark it `In progress`. Follow the clarification procedure in `AGENTS.md` when the assignment, dependency, permissions, or interface is unclear.

## Implement and verify

- Follow [Test-driven development](../AGENTS.md#test-driven-development). Write and run the behavior test first, verify the expected failure, then implement and rerun it. Include the test with the change and record both results in the handoff.
- Update `.gitignore` for newly created local files or directories as described in [Local files and Git](../AGENTS.md#local-files-and-git).
- Keep changes within the assigned scope. Bring shared API, data schema, or Docker Compose changes to the orchestrator so dependent work can be updated together.
- For the Austin–Bergstrom demo, use the agreed synthetic fixtures. Preserve source references and rule distinctions in data changes. Build the frontend against the agreed response fixtures until the lookup endpoint is available.
- Run the task's documented checks from your own worktree. Use the assigned Compose project and host ports when running services. Record the commands, results, and any checks you could not run.

## Track your checklist

- Tick a work step or acceptance criterion in the task file only when it is done, and put `Evidence:` on the same line with the test name, command, or SHA that shows it. Follow the [evidence rules](../tasks/README.md#evidence-rules).
- Run `python scripts/check_task_logs.py` before marking the task `Ready for review`. It must report no problems for your task file.

On a feature with several tasks, work on your work branch `feat/<name>-<task>`. The orchestrator merges it into the feature's integration branch, and you open no PR. See [Features with several tasks](../tasks/README.md#features-with-several-tasks).

## Hand off

Commit the implementation and record its SHA, summary, and check results in the task file. Mark the task `Ready for review` when the deliverable and required coder checks are complete. Fix the review and QA findings routed by the orchestrator. Return the new implementation SHA to the orchestrator after each fix. The orchestrator closes the task after integration QA.
