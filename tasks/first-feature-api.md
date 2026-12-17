# Task: Implement the Austin–Bergstrom Flight Check API

- **Status:** Backlog
- **Role:** Coder — API
- **Proposed branch:** `feature/aus-demo-api`
- **Proposed worktree:** `../drone-api`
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
