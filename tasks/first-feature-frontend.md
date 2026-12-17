# Task: Build the Austin–Bergstrom Demo Map UI

- **Status:** In progress
- **Role:** Coder — Frontend
- **Owner:** Austin frontend coder (`ui`)
- **Branch:** `feature/aus-demo-ui`
- **Worktree:** `.worktrees/aus-ui` beneath the project root
- **Owned paths:** `web/`, `tests/frontend/`, this task log
- **Compose project and port:** `yesfly-aus-ui`, `8083`
- **Baseline commit:** `2fd556349ae1bf694163ff7e28a0a34c1a4055b3`
- **Spec:** `docs/first-feature.md`
- **Owned scope:** Map screen, pin interaction, flight-check form, API client, result display, and frontend checks.
- **Dependencies:** Agreed design handoff, response fixtures, and Compose baseline for implementation. Normalized demo layers and working lookup endpoint for integrated verification.

## Objective

Let a user place a pin near Austin–Bergstrom, enter a proposed flight time and altitude, and see a clearly labeled demo result.

## Work

1. Use the agreed design handoff linked from the feature spec. Center the map on Austin–Bergstrom and render the supplied coverage and restriction layers. Keep a visible `Demo data` label on the map and the result.
2. Let the user place or move a pin and enter a flight time and altitude in feet AGL. Show the time zone used by the input and send the selected instant to the API as UTC.
3. Build the result panel against the shared response fixtures. Connect it to `POST /api/flight-check` using the agreed contract. Display the returned status, reason, and source when available.
4. Handle loading, invalid inputs, unknown coverage, and request failures. When the user changes the pin, time, or altitude, clear the old result or visibly mark it as belonging to the previous check.
5. Make the map and form usable on desktop and mobile web. Use text alongside color for result states.

## Acceptance criteria

- A user can place a pin, submit a time and altitude, and see the status, reason, and source from the lookup response.
- The UI displays `No restriction found in sample data` for `no_restriction_found` and `Coverage unknown` for `unknown`. A failed request displays a separate error state.
- Moving the pin or editing flight details makes clear that the previous result belongs to a different check.
- On the integrated branch, the screen works through Docker Compose using the real lookup endpoint and the normalized demo layers.

## Verification and handoff

Run the documented frontend checks and verify the map flow in a browser. Record the commands, results, and implementation commit SHA. Include the browser verification steps and any checks that depend on the integrated API. Mark the task `Ready for review`.

Use `docker compose -p yesfly-aus-ui run --rm --build app python -m unittest discover -s tests/frontend` and the browser with a fixture-backed harness in `tests/frontend/`. Keep fixture handling confined to the harness. Use `YESFLY_PORT=8083` if exposing the standalone Compose service.

## Coder handoff

- Implemented the offline SVG map, pin selection by map and coordinates, UTC and AGL inputs, and result states. The UI requests `GET /demo-data.json` and `POST /api/flight-check` on the current origin.
- Compose frontend checks passed (2 tests). Headless Chrome passed desktop and mobile checks using `python tests/frontend/browser_check.py --browser "C:/Program Files/Google/Chrome/Application/chrome.exe"` and the worktree-local Playwright installation. The browser check covers pin interaction, field validation, source names, timed activity, outside coverage, and request failure.
- Real API and normalized-layer verification belongs to the integrated worktree. The browser harness serves only the contract fixtures.
