# Austin demo integration

- **Status:** Complete
- **Owner:** Orchestrator
- **Dependencies:** [Data](first-feature-data.md), [API](first-feature-api.md), and [frontend](first-feature-frontend.md) commits, each approved and passed at the same SHA
- **Baseline commit:** `2fd556349ae1bf694163ff7e28a0a34c1a4055b3`
- **Branch and worktree:** `feature/aus-demo`, `.worktrees/aus-integration`
- **Compose project and host port:** `yesfly-aus-integration`, `8080`

## Acceptance and verification

Integrate the approved components and verify the integration SHA through Docker Compose and a browser using the real endpoint and the generated dataset. Run all three component suites and exercise the shared lookup cases. Confirm that merged regions retain provenance, unlike limits retain visible boundaries, and overlapping applicable rules and sources appear together. Verify pin placement and movement, exact-time and altitude cases, outside coverage, API failure, validation, and demo labeling on desktop and mobile.

Record the integration SHA, checked-out SHA, commands, fixtures, and QA verdict. If implementation changes during conflict resolution, return the affected changes for review and QA. Close the component assignments only after integration QA passes.

## Handoff log

- Orchestrator verified worktree writes, Compose configuration, image build, Shapely 2.1.2 import, and access to the 13 shared lookup cases from a container at the baseline. The Docker daemon was started through approved access and Git metadata mutations used approved access.

## Integration QA handoff

**Passed** for `82ff69a3d9c700faa9117bd4e87213cab035f8b5`. `git rev-parse HEAD` matched the assigned SHA. `git status --short` showed only this task log as untracked.

- Started `docker compose -p yesfly-aus-integration up --build -d --wait` on `8080` using `data/generated/austin-demo.json`, the default normalized dataset. Compose reported the app healthy. A supplemental HTTP check confirmed `/demo-data.json` exactly matched the generated JSON in the worktree.
- `docker compose -p yesfly-aus-integration run --rm app python -m unittest discover -s tests/<suite>` passed for `data` (5 tests), `api` (6 tests), and `frontend` (2 tests).
- Set `PYTHONPATH` to the scratch `../qa-python` install and ran `python ../qa-verify-austin.py` from the integration worktree. All 13 HTTP cases against the actual server matched expected HTTP codes, lookup statuses, rule IDs, sources, and validation field names. Desktop Chrome verified four map layers, demo labels, pointer and coordinate pin placement, loading and completion against the live endpoint, all 11 valid fixture results and source names, exact boundaries, overlapping rules, timed legend state, stale-result invalidation, invalid input feedback, and request failure distinct from unknown coverage. The mobile touch smoke also passed.
- In a supplemental Playwright run at a 390 × 844 touch viewport, all 11 valid cases also passed through the live endpoint, with reasons and sources rendered. Mobile pin movement invalidated the prior result. Invalid altitude displayed field feedback and an intentionally aborted request displayed the failure state.
- The verified Compose stack remains running at `http://localhost:8080`.

## Orchestrator closure

The integration commit retains all three verified component SHAs as parents. Each assignment was closed after integration QA passed.

| Component | Approved and passed SHA |
| --- | --- |
| Data | `370415c5c72484a64140a40a1882e482468aab4f` |
| API | `ef62f8307bbca73edd443c5a5f596fb7b6cf843a` |
| Frontend | `f95ef0094285e422be693d76674bbd33cddf93ad` |
