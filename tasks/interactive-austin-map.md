# Interactive Austin basemap

- **Status:** Complete
- **Owner:** Frontend coder
- **Baseline:** `c31f645`
- **Branch and worktree:** `feature/interactive-austin-map`, `.worktrees/interactive-austin-map`
- **Owned scope:** Web map renderer, bundled map library, browser tests, design and feature spec updates
- **Compose:** `yesfly-interactive-map`, port `8086`
- **Dependencies:** [Flight Map design handoff](../docs/austin-map-design.md), interactive design export at `d59b146`, and the existing Austin dataset and lookup API

## Acceptance criteria

- Render OpenFreeMap Liberty underneath the normalized synthetic Austin rules. Keep demo labeling and visible attribution on desktop and mobile.
- Support pan, zoom, reset, and a draggable pin. Camera changes preserve the result. A changed pin invalidates the result and updates the selected coordinates.
- Retain the flight check, coordinate entry, and local grid if the basemap fails.
- Use a local style fixture for automated basemap tests and verify real provider tiles separately.

## Verification handoff

- Before implementation, the new Playwright fallback case failed on `c31f645` because the UI had no basemap failure state. Ran `python -m pytest tests/e2e/test_basemap.py -k style_failure --base-url http://127.0.0.1:8086 --browser-channel chrome`.
- After implementation, `python -m pytest tests/e2e --base-url http://127.0.0.1:8086 --browser-channel chrome --tracing retain-on-failure --screenshot only-on-failure` passed all 33 cases.
- Compose component checks passed (5 data, 6 API, 2 frontend). The fixture-backed desktop and mobile browser harness passed.
- Checked OpenFreeMap Liberty directly in Chrome at 1440 × 900 and 390 × 844. Both displayed real tiles, the synthetic overlays, visible attribution, and the real lookup result. The map library and stylesheet are served locally.

## Review follow-up

- **Changes requested** on `97a7a0a77165456d2dc381c3b2bf4668ccb4c127`. Double-click zoom changed coordinates and cleared the result. The open landscape result sheet covered the Zoom out and Reset buttons. Both new Playwright regressions failed before the follow-up.
- Camera gestures now cancel the pending single-click selection. In short landscape view, the camera buttons sit in a row above the sheet. Both regressions and the full 35-case Playwright suite passed after the changes.
- **Changes requested** on `656435e0a5ba40f08ddac2d46499c624bf298754`. Chrome recognized a slow double-click after the single-click timer fired. The revised regression failed before the fix because the nautical scale changed. Pin placement now handles clicks directly, and zoom uses the wheel, pinch gesture, or buttons.

## Review and QA

- **Approved** and **Passed** on `5837dcc7f14ea6347698b852ea629718956b452d`. Review verified slow double-click pin placement, wheel zoom preserving the completed lookup, and landscape Zoom out and Reset controls above the sheet.
- Independent QA ran `python -m pytest tests/e2e --base-url http://127.0.0.1:8086 --browser-channel chrome --output test-results/qa -q` and passed all 35 tests. `docker compose -p yesfly-interactive-map run --rm app python -m unittest discover -s tests/<suite>` passed all 13 component checks for data, API and frontend.
- Verified live OpenFreeMap tiles, attribution and the real lookup in Chrome on desktop and mobile. The live map also passed wheel and pinch zoom checks with the lookup still visible. The Compose demo remains available at `http://127.0.0.1:8086`.
