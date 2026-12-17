# Task: Implement the Austin–Bergstrom Flight Check API

- **Status:** Complete
- **Role:** Coder — API
- **Owner:** Austin API coder (`api`)
- **Branch:** `feature/aus-demo-api`
- **Worktree:** `.worktrees/aus-api` beneath the project root
- **Owned paths:** `yesfly/`, `tests/api/`, this task log
- **Compose project and port:** `yesfly-aus-api`, `8082`
- **Baseline commit:** `2fd556349ae1bf694163ff7e28a0a34c1a4055b3`
- **Spec:** `docs/first-feature.md`
- **Owned scope:** Flight-check endpoint, request validation, lookup logic, and API checks.
- **Dependencies:** Shared contract fixtures and Compose baseline for implementation. Normalized demo data and named example points for integrated verification.

## Objective

Implement `POST /api/flight-check` using the normalized demo coverage and restriction layers.

## Work

1. Accept `latitude`, `longitude`, `plannedAt`, and `altitudeFtAgl`. Return HTTP 400 for missing or invalid inputs, including out-of-range coordinates, an invalid timestamp, or a negative altitude.
2. Check coverage before evaluating restriction polygons. Return `unknown` for points outside coverage.
3. For covered points, evaluate every matching polygon at the submitted time and altitude. A sample altitude restriction applies when the proposed altitude exceeds its limit. For the timed rule, treat the start as inclusive and the end as exclusive.
4. Return the agreed response fields: `status`, `reason`, `matchedRestrictionIds`, and `sources`. Include all applicable restriction IDs and their sources when rules overlap. For a covered point with no applicable rule, return `no_restriction_found` and identify the synthetic dataset checked.
5. Build against the shared fixtures while the data task is underway. Connect the normalized data output when it is available.

## Acceptance criteria

- At 150 ft AGL, the 100 ft example point returns `restriction_applies`. The 200 ft example point outside the timed footprint returns `no_restriction_found`.
- At 150 ft AGL, the example point in the 200 ft area under the timed footprint returns `restriction_applies` at `18:00Z` and `no_restriction_found` at `20:00Z` on January 15, 2027.
- An outside-coverage point returns `unknown`. Invalid inputs return HTTP 400.
- A check that triggers both a static and timed rule returns both IDs and their sources.

## Verification and handoff

Run the documented API checks with Docker Compose. Record the commands, results, and implementation commit SHA. Include a working example request and response in the handoff to the orchestrator for the frontend coder. Follow the review readiness criteria in `AGENTS.md` and the coder role.

Use `docker compose -p yesfly-aus-api run --rm --build app python -m unittest discover -s tests/api`. Set `YESFLY_DATA_PATH=fixtures/contract/austin-sample.json` for standalone service checks and `YESFLY_PORT=8082` for its host port. The app runs as `python -m yesfly.server` and listens on container port 8080. Serve files only from `web/` and the contracted dataset endpoint.

## Implementation handoff

- Implementation SHA `ef62f8307bbca73edd443c5a5f596fb7b6cf843a`.
- Implemented request validation, closed-edge geometry lookup, strict altitude thresholds, timed rule windows, provenance, and same-origin web and data serving.
- The documented Compose test command passed all six tests, including all 13 shared cases, malformed and invalid input checks, the overlap explanation, and polygon-hole and multipolygon cases.
- Started the fixture-backed service with `docker compose -p yesfly-aus-api up -d --wait`. Posted `{"latitude":30.20,"longitude":-97.68,"plannedAt":"2027-01-15T18:00:00Z","altitudeFtAgl":150}`. HTTP 200 returned `restriction_applies` with `sample-zone-100` and `sample-zone-timed` and all three source references. The fixture-backed Compose stack was stopped after the check.
- The integrated browser and normalized data check is pending integration.

## Review handoff

**Approved** for `ef62f8307bbca73edd443c5a5f596fb7b6cf843a` against `2fd556349ae1bf694163ff7e28a0a34c1a4055b3`. Reviewed the implementation and its test coverage for typed validation errors, closed boundaries, strict altitude limits, the inclusive start and exclusive end, overlap provenance, and unknown coverage. The same-origin web and data routes match the shared contract. No blocking findings. This review inspected the existing tests and coder evidence. Independent execution is assigned to QA.

## QA handoff

**Passed** for `ef62f8307bbca73edd443c5a5f596fb7b6cf843a`. `git rev-parse HEAD` matched the approved SHA and `git diff --name-only HEAD` showed only this task log.

- `docker compose -p yesfly-aus-api-qa run --rm --build app python -m unittest discover -s tests/api -v` passed all six tests, covering the 13 contract cases plus malformed input, overlap explanation, same-origin routes, and polygon geometry checks.
- With `YESFLY_DATA_PATH=fixtures/contract/austin-sample.json` and `YESFLY_PORT=8182`, `docker compose -p yesfly-aus-api-qa up -d --wait` reported healthy. An independent Python `urllib.request` check retrieved `/demo-data.json` and compared it to the selected dataset. It posted all 13 entries in `fixtures/contract/lookup-cases.json` to `/api/flight-check` and matched expected HTTP codes, statuses, IDs, source objects, and typed error fields. The west and east points differed at 150 ft, only one rule applied at 150 ft on the shared edge and both applied at 250 ft, the exact limit returned no restriction, the timed start was included and the end excluded, overlap preserved both IDs and all sources, and outside coverage returned empty IDs and sources.
- `docker compose -p yesfly-aus-api-qa down` stopped the isolated QA stack. Real-frontend and generated-data verification remains part of integration QA.

## Integration handoff

The orchestrator closed this assignment after integrated QA passed on `82ff69a3d9c700faa9117bd4e87213cab035f8b5`. See the [integration record](first-feature-integration.md).
