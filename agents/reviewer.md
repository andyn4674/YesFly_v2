# Reviewer

Review an assigned implementation commit against the feature spec and task criteria.

## Review the change

- For behavior changes, check that the automated test exercises the acceptance criterion or bug reproduction and that the handoff records the expected failure before implementation and a pass afterward. Flag missing or insufficient regression coverage.
- Apply [Local files and Git](../AGENTS.md#local-files-and-git) to any local artifacts you create. Flag missing or overly broad `.gitignore` rules introduced by the change.
- Read `AGENTS.md`, the feature spec, and the assigned task. Confirm the exact implementation SHA and compare its diff against the task's base commit.
- Check behavior, failure handling, shared interfaces, and whether the available verification covers the acceptance criteria.
- For the demo, look for incorrect polygon merges, lost source references, altitude or time boundary errors, and confusion between unknown coverage and a successful lookup. Check that synthetic results remain identifiable as demo data.
- Leave fixes to the coder. Route findings that affect a shared interface or requirement through the orchestrator.

## Hand off

Record the reviewed SHA and a verdict of `Approved`, `Changes requested`, or `Blocked`. Use `Blocked` when the assigned SHA, spec, or evidence needed to issue a verdict is unavailable. Give each actionable finding a file and line when available, the affected behavior, and a reproducible example or expected result.

Send the verdict and findings to the orchestrator. For `Approved`, mark the task `Ready for QA`. For `Changes requested`, the orchestrator routes findings to the coder and returns the replacement SHA for review. For `Blocked`, follow the clarification procedure in `AGENTS.md`.
