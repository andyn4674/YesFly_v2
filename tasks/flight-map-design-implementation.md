# Implement the Austin flight map design

- **Status:** Complete
- **Owner:** Frontend coder
- **Baseline:** `91d667f`
- **Branch and worktree:** `feature/flight-map-design`, `.worktrees/flight-map-design`
- **Owned paths:** `web/`, `tests/e2e/test_austin.py`, design handoff and task records
- **Compose:** `yesfly-map-design`, port `8085`
- **Dependencies:** [Visual handoff](../docs/austin-map-design.md), [feature contract](../docs/first-feature.md)

## Acceptance

- Apply the approved flight map visual direction on desktop and mobile using the existing synthetic layers and lookup endpoint.
- On mobile, place a pin, enter a flight, and see status, reason, and sources in a bottom sheet. Keep the legend available through Layers.
- Show a compact flight summary and Edit after a completed lookup. Edit restores the selected pin, time, and altitude. A changed input invalidates the previous result.
- Use readable status text with distinct restriction, unknown coverage, and request failure states. Keep demo labeling, accessible coordinate input, and case-specific validation.
- Verify the new Playwright case fails on the baseline and passes after implementation. Run component and browser regressions, independent QA, and GitHub Actions on the review PR.

## Handoff

- Baseline check on `91d667f` with only the test changes applied. `python -m pytest tests/e2e/test_austin.py -k "mobile_result_sheet or input_edits" --base-url http://127.0.0.1:8085 --browser-channel chrome` failed both cases because the existing UI had no Edit flight details control after a successful lookup.
- After implementation, all 29 Playwright checks passed against the real Compose app at port 8085. The fixture-backed desktop and mobile browser checks also passed.
- Compose component suites passed for data (5), API (6), and frontend (2). Inspected live map screenshots at 1440 × 900, 390 × 844, and 320 × 640 against the approved design and scope decisions.

## Review and follow-up

- **Changes requested** on `b91e9dda6e7b9e4618453f609ef227f6366337bf`. In Chrome at 667 × 375, the successful lookup focused the result heading below the visible part of the sheet. The new landscape regression failed with a viewport intersection of zero before the fix.
- The result card now scrolls just enough to bring the focused heading into view. All 30 Playwright cases passed after the fix, including the landscape reproduction.
- **Approved** on `f851df4598cf809e73503cedfe0e203c6c380578`. The reviewer verified a visible, focused result at 1440 × 900, 390 × 844, 320 × 640, and 667 × 375 using the live Compose app.

## QA and integration

- **Passed** on the same `f851df4598cf809e73503cedfe0e203c6c380578` with a clean checkout. `python -m pytest tests/e2e --base-url http://127.0.0.1:8085 --browser-channel chrome --output test-results/qa -q` passed all 30 tests.
- `docker compose -p yesfly-map-design run --rm app python -m unittest discover -s tests/<suite>` passed 5 data, 6 API, and 2 frontend tests.
- Exploratory Chrome checks at 1440 × 900 desktop, 390 × 844 portrait, and 667 × 375 landscape verified demo labeling, the outside-coverage result, Edit preserving the pin and inputs, and request failure appearing separately. The Layers control opened and closed on both touch layouts.
- The [GitHub Actions run](https://github.com/andyn4674/YesFly_v2/actions/runs/50168173346) passed on this implementation commit in [PR #6](https://github.com/andyn4674/YesFly_v2/pull/6). The orchestrator accepted the implementation for review and left the localhost stack running for [feedback](flight-map-feedback.md).
