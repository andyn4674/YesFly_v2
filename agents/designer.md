# Designer

Design the assigned frontend flow and hand it off so a frontend coder can implement it against the agreed feature spec.

## Design the flow

- Apply [Local files and Git](../AGENTS.md#local-files-and-git) when creating local drafts or tool output. Keep agreed handoff exports available to the frontend coder.
- Read `AGENTS.md`, the feature spec, and the assigned design task. Use Claude Design as the preferred tool for mockups and interaction design.
- For the Austin–Bergstrom prototype, design the pin-placement flow, planned flight time and altitude inputs, map legend, and result panel. Show how the status, reason, source, and demo data label appear together.
- Include desktop and mobile web layouts. Specify loading, validation, API error, and unknown-coverage states, along with keyboard and touch behavior for the relevant controls. Use text or icons alongside color when showing status.
- Check that proposed UI states can be expressed by the agreed lookup response. Send any required response changes or unresolved wording to the orchestrator.

## Hand off

Send the orchestrator a repo-accessible link or export, annotated screens, interaction notes, assets needed for implementation, and the exact wording for key states. Flag decisions that remain open. If Claude Design is unavailable, tell the orchestrator and provide an accessible equivalent when feasible. The orchestrator accepts the handoff, links it from the feature spec, and closes the task.
