# Task: Publish Austin map screenshots for PR review

- **Status:** In progress
- **Role:** Coder (test automation)
- **Owner:** Codex
- **Dependencies:** Austin map and synthetic lookup fixtures on main
- **Spec:** `docs/austin-map-design.md`
- **Baseline commit:** 110b9c290028c94eea273d6c14271338779e0e0c
- **Branch:** `chore/visual-review`
- **Worktree:** `.worktrees/visual-review`
- **Owned paths:** `.github/workflows/visual-review.yml`, `tests/e2e/visual_review.py`, `README.md`, `tasks/visual-review.md`
- **Compose project and port:** `yesfly-visual-review`, `8094`

## Objective

Give reviewers a repeatable visual review packet from the exact PR head commit.

## Work

- [ ] Capture the map with Chromium and publish an Actions artifact.

## Acceptance criteria

- [ ] The packet contains desktop and mobile captures of the initial map, a restriction result, and unknown coverage, using the fixed test basemap and real synthetic lookup API.
- [ ] Relevant PRs publish the six PNGs and checked-out SHA with a download link in the run summary.

## Verification and handoff

Run `python -m pytest tests/e2e/visual_review.py --base-url http://127.0.0.1:8094 --output test-results/visual-review`, workflow lint, task log checks, and hosted PR verification.

## Implementation handoff

Pending.

## Review handoff

Pending.

## QA handoff

Pending.

## Integration handoff

Pending.

