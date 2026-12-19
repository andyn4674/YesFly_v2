# Task: Publish Austin map screenshots for PR review

- **Status:** Complete
- **Role:** Coder (test automation)
- **Owner:** Codex
- **Dependencies:** Austin map and synthetic lookup fixtures on main
- **Spec:** `docs/austin-map-design.md`
- **Baseline commit:** 110b9c290028c94eea273d6c14271338779e0e0c
- **Branch:** `chore/visual-review`
- **Worktree:** `.worktrees/visual-review`
- **Owned paths:** `.github/workflows/visual-review.yml`, `.gitignore`, `tests/e2e/visual_review.py`, `README.md`, `tasks/visual-review.md`
- **Compose project and port:** `yesfly-visual-review`, `8094`

## Objective

Give reviewers a repeatable visual review packet from the exact PR head commit.

## Work

- [x] Capture the map with Chromium and configure publication as an Actions artifact. Evidence: `python -m pytest tests/e2e/visual_review.py --base-url http://127.0.0.1:8094 --output test-results/visual-review` and `actionlint .github/workflows/visual-review.yml`.

## Acceptance criteria

- [x] The capture produces desktop and mobile images of the initial map, a restriction result, and unknown coverage, using the fixed test basemap and real synthetic lookup API. Evidence: `tests/e2e/visual_review.py::test_capture_review_screenshot` fails at `57d119ba16adac9e6c2f2b7632e70e4e4853bda4~1` and passes at `57d119ba16adac9e6c2f2b7632e70e4e4853bda4`.
- [x] The workflow configures artifact publication for relevant PRs, with the PNGs, checked-out SHA, and a download link in the run summary. Evidence: `actionlint .github/workflows/visual-review.yml` passed; verify delivery on the PR run.

## Verification and handoff

Run `python -m pytest tests/e2e/visual_review.py --base-url http://127.0.0.1:8094 --output test-results/visual-review`, workflow lint, task log checks, and hosted PR verification.

## Implementation handoff

Implementation `57d119ba16adac9e6c2f2b7632e70e4e4853bda4`. The workflow builds the PR head and publishes the review packet independently of the required regression job.

- Before capture was implemented, all six cases reached the missing PNG assertion with `--browser-channel msedge`. A repeat from an archive of the test-first commit with pinned Chromium reproduced all six expected failures. After implementation, all six passed with pinned Chromium and produced images at the expected dimensions.
- The existing Austin browser suite passed 35 checks against the Compose app. Workflow lint passed. `git check-ignore -v -- test-results/visual-review/mobile-initial.png` confirmed the generated files are ignored.
- Hosted artifact delivery is pending the PR run.
- Follow-up implementation `122fec0128d7167528cbb8373f974b8da36649be` adds `/debug.log` for the local Chromium diagnostic produced during QA. `git check-ignore -v -- debug.log` verified the new rule.

## Review handoff

**Approved** for `57d119ba16adac9e6c2f2b7632e70e4e4853bda4` by the reviewer against `110b9c290028c94eea273d6c14271338779e0e0c`. The reviewer checked the six view and PNG assertions, the fixed HTTP cases, the exact head checkout, run isolation, artifact upload, and the unchanged required regression workflow. Hosted delivery remains to be verified on the PR.

**Approved** for `122fec0128d7167528cbb8373f974b8da36649be` after confirming the only implementation delta is the root-only ignore rule. A nested `tests/debug.log` remains uncovered.

## QA handoff

**Passed** for `57d119ba16adac9e6c2f2b7632e70e4e4853bda4`. Independent QA ran pinned Chromium against the Compose demo, replayed the six expected failures from the test-first archive, verified six correct PNG dimensions from the implementation archive, and passed actionlint and task-log checks. The mobile unknown marker is visible, with its on-map badge partially clipped. The full result heading remains visible in the sheet.

**Passed** for `122fec0128d7167528cbb8373f974b8da36649be`. QA reran all six cases with `--output test-results/visual-qa-final`, checked the exact SHA outside task logs, and confirmed the root log and screenshot output are ignored while nested `examples/debug.log` is uncovered. The already-linted workflow is identical.

## Integration handoff

Integrated at `122fec0128d7167528cbb8373f974b8da36649be` on the PR branch, which contains current `origin/main`. The six captures and the 35 existing browser checks passed against the integrated Compose demo. Hosted artifact delivery is checked on the PR run.
