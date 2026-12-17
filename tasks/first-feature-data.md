# Task: Build the Austin–Bergstrom Demo Data

- **Status:** Ready for review
- **Role:** Coder — Data
- **Owner:** Austin data coder (`data`)
- **Branch:** `feature/aus-demo-data`
- **Worktree:** `.worktrees/aus-data` beneath the project root
- **Owned paths:** `data/`, `tests/data/`, this task log
- **Compose project and port:** `yesfly-aus-data`, `8081`
- **Baseline commit:** `2fd556349ae1bf694163ff7e28a0a34c1a4055b3`
- **Spec:** `docs/first-feature.md`
- **Owned scope:** Synthetic source fixtures, normalization, polygon merging, and data checks.
- **Dependencies:** Shared schema, contract fixtures, and Compose baseline.

## Objective

Produce normalized GeoJSON for the Austin–Bergstrom demo. Provide a coverage geometry and a restriction layer that the lookup API and map can use.

## Work

1. Create a synthetic coverage area and restriction polygons using GeoJSON coordinates in `[longitude, latitude]` order. Keep coverage geometry separate from restriction geometry.
2. Create two adjacent polygons with the same 100 ft AGL rule and a neighboring polygon with a 200 ft AGL rule. Give the two equivalent pieces distinct source references so the merge can demonstrate provenance preservation.
3. Add a synthetic timed restriction with a 50 ft AGL limit. Have it overlap both the 100 ft and 200 ft areas and run from `2027-01-15T18:00:00Z` to `2027-01-15T20:00:00Z`.
4. Normalize records using the feature spec. Merge adjacent or overlapping pieces only when their rules are equivalent. Preserve source references from each piece and assign a stable ID to the merged record.
5. Publish named example points for the 100 ft area, the 200 ft area outside the timed footprint, the 200 ft area inside the timed footprint, and a point outside coverage. Include coordinates and expected results in the handoff to the orchestrator for the API and frontend coders.

## Acceptance criteria

- The two equivalent 100 ft pieces produce one merged rule record with both source references.
- The 200 ft polygon retains its boundary. The timed polygon remains a separate, overlapping rule.
- Coverage and restriction outputs have valid geometry, stable IDs, and source names that identify the data as synthetic.
- The example points can be used to reproduce the same lookup results across the API and UI checks.

## Verification and handoff

Run the documented data checks in your worktree. Record the normalized output paths, example points, commands, results, and implementation commit SHA. Mark the task `Ready for review`.

Use `docker compose -p yesfly-aus-data run --rm --build app python -m unittest discover -s tests/data`. Use the stable IDs, source IDs and named coordinates in the shared fixtures. The data task owns raw sample cells and reproducible normalization to `data/generated/austin-demo.json`.

## Coder handoff

Implementation SHA `4452d7dc3a12013eb4426daa6bb443b478c9f0b2`.

The raw coverage and four restriction pieces are in [the synthetic input](../data/raw/austin-demo.json). `python -m data.normalize` regenerates [the API and map dataset](../data/generated/austin-demo.json). The west pieces merge into `sample-zone-100` and preserve both west sources. The neighboring 200 ft rule and overlapping timed 50 ft rule retain their own geometries and sources.

| Named point | Latitude | Longitude | Expected at 150 ft AGL and Jan 15, 2027, 18:00 UTC |
| --- | ---: | ---: | --- |
| West 100 ft area | 30.18 | -97.69 | `restriction_applies`, west 100 ft rule with both cell sources |
| East 200 ft area outside the timed footprint | 30.18 | -97.65 | `no_restriction_found`, sample dataset source |
| East 200 ft area inside the timed footprint | 30.20 | -97.66 | `restriction_applies`, timed 50 ft rule and source. At 20:00 UTC it returns `no_restriction_found`. |
| Outside demo coverage | 30.18 | -97.60 | `unknown`, empty IDs and sources |

The [shared cases](../fixtures/contract/lookup-cases.json) also cover shared edges, an exact altitude limit, and overlapping matches.

- `docker compose -p yesfly-aus-data run --rm --build app python -m data.normalize` generated the committed dataset.
- `docker compose -p yesfly-aus-data run --rm --build app python -m unittest discover -s tests/data` passed four tests.
- `git diff --cached --check` passed.

## Reviewer handoff

- `4452d7dc3a12013eb4426daa6bb443b478c9f0b2` — **Changes requested**.
- The data fixtures meet the named lookup cases and retain provenance. `git diff --check 2fd556349ae1bf694163ff7e28a0a34c1a4055b3 HEAD` passed. `docker compose -p yesfly-aus-data-review run --rm --build app python -m unittest discover -s tests/data` passed all four tests.
- `data/normalize.py:63` groups rules by serialized JSON, which distinguishes equal numeric altitudes such as `100` and `100.0`. In the raw fixture change the second west record's `maxAltitudeFtAgl` to `100.0` and call `normalize`. The output contains four records, including `sample-zone-100` and `sample-zone-100-b` with their sources split. Both are supported representations of the same altitude and the expected output is three records with both west sources on `sample-zone-100`. Compare rule fields by value and cover the equivalent numeric representations in the tests.

## Coder follow-up

The equivalence key now compares the altitude limit as a number. A regression check verifies that the two west cells still merge and preserve both sources when one uses `100` and the other uses `100.0`.

`docker compose -p yesfly-aus-data run --rm --build app python -m unittest discover -s tests/data` passed all five tests. The fixture regeneration check confirmed the committed dataset is reproducible. `git diff --cached --check` passed.
