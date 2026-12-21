# YesFly_v2

An interactive map to help recreational drone flyers in the United States check a proposed flight location. Users will be able to see which airspace rules and restrictions apply, why they apply, and whether FAA authorization is required. The first release will be a web app, with Android and iOS apps planned later.

## What users can do

- Find a location using their device's current location, an address search, or a pin placed directly on the map.
- Check the location for a planned flight time and altitude.
- View applicable airspace classes, altitude information, and temporary restrictions. Where data is available, show takeoff and landing rules for the selected site separately from airspace rules.
- Open a restriction to see its description, effective time, source, and when the data was last refreshed. Show when coverage is incomplete or a source is stale or unavailable.

## Pages

| Page | Purpose |
| --- | --- |
| Home | Explain what the project does, who it serves, and what information the map covers. |
| Flying Guide | Explain basic FAA recreational flying rules, airspace classes, and when to request authorization. Explain how to take the Recreational UAS Safety Test (TRUST) and carry proof of passage when flying under the recreational exception. |
| Flight Map | Provide the interactive map, location search, and lookup results. |
| Profile (planned) | Let users save and revisit previous lookups. Recheck saved locations against current data when reopened. |

## How the map handles restrictions

1. **Ingest and normalize source data.** Start by evaluating the FAA's geospatial datasets, including UAS Facility Maps and airspace boundaries, and official sources for temporary restrictions. Convert records to a common format with geometry, rule type, airspace class where applicable, altitude limits and reference (such as above ground level), effective times, description, and source references.
2. **Combine equivalent polygons.** Merge adjacent or overlapping pieces when they represent the same rule and match on airspace class where applicable, altitude limits and reference, effective times, description, and applicable exceptions. Retain the source references for each merged area.
3. **Keep distinct rules visible.** Around an airport, neighboring grid cells with equivalent rules and the same altitude value can appear as one area. Cells with different altitude values or authorization conditions retain their boundaries, even within the same airspace class. Where a temporary restriction overlaps an existing layer, show both and explain how they affect the proposed flight.
4. **Evaluate the lookup.** Check the selected location, time, and altitude against the applicable layers. Possible results include “Restriction applies,” “FAA authorization required,” “No restriction found in checked sources,” and “Status unavailable.” FAA facility-map altitude values can inform an authorization request. Flight authorization comes through the FAA's authorization process. [FAA UAS Facility Maps](https://www.faa.gov/uas/commercial_operators/uas_facility_maps/faq) · [Airspace authorization for recreational flyers](https://www.faa.gov/uas/recreational_flyers/authorization)

## First milestone

Build a web prototype for one U.S. region using sample data. A user can place a pin and see a result with a reason and source. The prototype should demonstrate equivalent polygons merging, different altitude limits retaining their boundaries, and missing coverage displaying as unknown.


### Austin demo development

Run these commands from the relevant worktree. Copy `.env.example` to `.env` and set `YESFLY_PORT` to the assigned host port if running multiple stacks. Use the assigned Compose project name in place of `yesfly-aus`.

```sh
docker compose -p yesfly-aus up --build -d
docker compose -p yesfly-aus run --rm app python -m unittest discover -s tests/data
docker compose -p yesfly-aus run --rm app python -m unittest discover -s tests/api
docker compose -p yesfly-aus run --rm app python -m unittest discover -s tests/frontend
docker compose -p yesfly-aus down
```

Open `http://localhost:8080` while the stack is running, or use the port set in `.env`. The [feature spec](docs/first-feature.md) links the synthetic lookup cases and design handoff. The [integration record](tasks/first-feature-integration.md) lists the verified commits and browser checks.

### Browser regression tests

Start the Compose app using the command above. In a Python 3.12 virtual environment, install the browser test dependencies and run the checks against the running app.

```sh
python -m pip install -r requirements-e2e.txt
python -m playwright install chromium
python -m pytest tests/e2e --base-url http://127.0.0.1:8080 --tracing retain-on-failure --screenshot only-on-failure
```

Use the port assigned to your Compose stack if it differs from 8080. The browser suite uses the generated Austin dataset and the real lookup endpoint. On failure, find the trace and screenshot in `test-results/`. GitHub Actions runs the three Compose component suites and the browser suite on PRs to `main` and pushes to `main`. A PR whose whole diff is under `docs/` or `tasks/`, or is the root `README.md`, skips them: the `regression` job still reports and passes. Download the failure artifacts from the workflow run. QA still verifies the reviewed commit and records its verdict in the task log.

### Visual review

For PRs that affect the map or its demo inputs, open the **Austin visual review** check and use **Download six screenshots** in the run summary. The packet includes `commit.txt` with the exact PR head SHA and PNGs of the initial map, a restriction result, and unknown coverage at desktop and mobile sizes. The fixed basemap style keeps the captures independent of live tiles. The lookup uses the real API and synthetic Austin data. Use the screenshots alongside the [design handoff](docs/austin-map-design.md) for manual review.

With the Compose app running and the Playwright dependencies installed, generate the same views locally. Substitute your assigned port if needed.

```sh
python -m pytest tests/e2e/visual_review.py --base-url http://127.0.0.1:8080 --output test-results/visual-review
```

### Task log checks

Task logs under `tasks/` follow the format and evidence rules in [tasks/README.md](tasks/README.md). These commands need only Python 3.12 and Git, not Docker. Run them from the repository root.

```sh
python -m unittest discover -s tests/tasks
python scripts/check_task_logs.py
python scripts/check_task_logs.py --index
python scripts/check_task_logs.py --check-ports
```

The fourth command is optional and local. It also reports ports that open tasks name which something on your machine already uses. CI does not run it.

After a task's PR merges, `python scripts/close_out.py` lists the finished worktrees and local branches it would remove, and `--apply` removes them. GitHub deletes the remote branch on merge. To run the cleanup automatically after every merge or pull on `main`, enable the repository's hooks once per clone with `git config core.hooksPath .githooks`. The same setting enables a pre-push hook that runs the checker's tests and the task log check (about 15 seconds) and blocks the push if either fails. Skip it once with `git push --no-verify`. Pushes that only delete remote branches are not checked. Also set `git config fetch.prune true` so deleted remote branches disappear from `git branch -r`.

Dependabot opens weekly update PRs for GitHub Actions, the Python dependencies and the Docker base image. They go through the same required checks. Patch and minor updates turn on auto-merge themselves and merge once both pass, and major updates wait for you. Pull requests open with the sections in `.github/pull_request_template.md`. Both `task-logs` and `regression` are required checks on `main`, and auto-merge is enabled. Once you approve a PR for merging, `gh pr merge <number> --auto --merge` merges it when both pass.

Auto-merge turns on by itself when a non-draft PR from this repository is opened, reopened or marked ready for review, except Dependabot PRs, which keep their own flow. The merge gate, a step of the required `task-logs` check, then refuses the merge until the PR's task log (the one whose `Branch` names the PR's head branch) is `Complete`, has an `**Approved** for` line in its review handoff and a `**Passed** for` line in its QA handoff for the same SHA that no later `**Changes requested**` or `**Failed**` line for that SHA revokes (a verdict starts its line or list item, with at most three spaces of indent, so an indented or fenced quote counts for nothing), that SHA is an ancestor of the PR head, and nothing outside `tasks/` changed after it. A PR whose whole diff is docs-only (`scripts/pr_scope.py`: every changed path, both sides of a rename, is under `docs/` or `tasks/` or is the root `README.md`) passes the gate with no task log, and so merges without review or QA. Anything else, or anything the classifier cannot determine, gets the full rules, and a PR with no such log fails with a message to add one. A feature made of several tasks opens one PR from an integration branch, described in [tasks/README.md](tasks/README.md#features-with-several-tasks). Your approval lives in that process, not in a label. The gate runs the base branch's copy of `scripts/merge_gate.py`, so a PR cannot change the rule that judges it. The step fails closed: if the base commit has no `scripts/merge_gate.py`, the check fails and says so. Limit: a `pull_request` run uses the PR's own workflow files, so a PR can still edit `task-logs.yml` or `pr-automerge.yml` itself. Only human review of workflow changes or a ruleset-level control closes that. The `automerge` label stays as a manual path, and removing it turns auto-merge off. A push to `main` does not update open PRs. When a PR is next to merge, update it with `gh pr update-branch <number>` under your own credentials, which starts the required checks normally, and wait for them. As a second choice, dispatch the `PR automerge` workflow by hand on `main`: it runs `python scripts/keep_prs_current.py`, whose branch updates use the workflow's token and can leave the PR's checks held at `action_required`. `--dry-run` shows what the script would do. The label must exist in the repository.

A nightly `Basemap probe` workflow runs `python scripts/probe_basemap.py`, which checks that the OpenFreeMap style in `web/basemap.js` answers with a well-formed style. The browser tests stub that request, so nothing else would notice an outage. It never runs on a PR, so an outside outage cannot block a merge.

The first command tests the checker. The second checks every task log. The third prints the current task index, which is generated from the logs and not stored. GitHub Actions runs the first two on every PR to `main` and every push to `main`, and publishes the index in the run summary. The `task-logs` check is required before merging into `main`.

## Open questions

- **Data access and coverage.** Which official datasets or APIs provide usable geometry, effective times, and update information? Which airspace classes, restrictions, and site rules can the first release cover?
- **FAA rule interpretation.** How should we represent altitude references, authorization requirements, exceptions, and overlapping rules? Which published FAA guidance supports each result?
- **Update cadence and geographic rollout.** Can national feeds be refreshed as a whole? Would pilot-region or state-by-state rollout make local coverage easier to verify? How often should each source refresh, and when should it be marked stale?
- **Temporary restrictions.** Which official feeds provide scheduled and short-notice Temporary Flight Restrictions (TFRs), including VIP movement restrictions? How quickly can new notices, amendments, and cancellations appear on the map after publication? What should the map show when a feed is delayed or unavailable? [FAA Temporary Flight Restrictions](https://www.faa.gov/uas/getting_started/temporary_flight_restrictions)
- **UI and UX.** How should the map show overlapping layers, time windows, altitude limits, authorization requirements, and unknown coverage when someone checks a spot in the field?

## FAA references

- [Recreational Flyers and Community-Based Organizations](https://www.faa.gov/uas/recreational_flyers)
- [The Recreational UAS Safety Test (TRUST)](https://www.faa.gov/uas/recreational_flyers/knowledge_test_updates)
- [B4UFLY services](https://www.faa.gov/uas/getting_started/b4ufly)
