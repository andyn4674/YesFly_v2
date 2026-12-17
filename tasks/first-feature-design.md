# Austin demo map design

- **Status:** Ready for review
- **Role:** Designer
- **Owner:** Austin design agent
- **Dependencies:** [Feature spec](../docs/first-feature.md)
- **Owned files:** `docs/austin-map-design.md`, related handoff exports under `docs/`, this task log

Provide accessible desktop and mobile wireframes with map layers and legend, pin interaction, UTC time and AGL altitude controls, and result states. Include keyboard and touch interactions, validation, loading, request failure, unknown coverage, and stale-result handling. Show demo labeling and source display, including overlapping rules. Use Claude Design if accessible or provide a repo-accessible equivalent and report the fallback.

Send the orchestrator the handoff location and any proposed contract changes or open questions. Route decisions through the orchestrator and pause only affected work.

## Handoff

The [design export](../docs/austin-map-design.md) includes desktop and mobile wireframes, exact state wording, keyboard and touch interactions, overlap presentation, and assets. Claude Design was unavailable in the connected tools and local installation checks. The wireframes are the fallback. No contract changes or product decisions are pending. The orchestrator can accept the handoff and link it from the feature spec.

The orchestrator accepted and linked the export from the feature spec on 2026-12-16.

## Handoff 2: approved visual design (2026-12-17)

- **Status:** Ready for review. Reopened from Complete for the orchestrator to accept this addition.
- **Branch:** `feature/aus-baseline`. Not committed. No SHA yet.
- **Design:** Claude Design canvas <https://claude.ai/artifact/FS3PfUw98ZMsHJdx7JcW5r>, approved by the user on 2026-12-17. It is private until the owner shares it.
- **Spec updated:** [docs/austin-map-design.md](../docs/austin-map-design.md), new “Visual direction (approved canvas)” section with tokens, desktop and mobile layouts, state examples, interaction notes, copy rules, and a table of differences from the canvas.
- **Export:** [docs/design/flight-map-design.pdf](../docs/design/flight-map-design.pdf), nine pages (4 desktop, 5 mobile), exported by the owner on 2026-12-17. [docs/design/README.md](../docs/design/README.md) maps pages to frames. The PDF omits the canvas stickies. Their content is in the spec.
- **Checks run:** reviewed the exported PDF against the spec's tokens and states. I did not run the frontend. No code changed.
- **Export fixes (re-exported 2026-12-17):** the "Applies here" tag on the desktop restricted frame now sits below the ring and no longer covers the "Class C · inner 5 NM" label. The mobile unknown-coverage frame has a tighter gap above the Source box, and a fade at the sheet's bottom edge shows that the "Not checked" box scrolls.

### Decisions needed from the orchestrator

1. **Mobile layout.** The canvas uses a bottom sheet over a full-height map. The spec stacks map, legend, form, then result. Accept the sheet or keep the stack.
2. **Panel width.** The canvas panel is 400 px. The spec says about 340–380 px.
3. **Unknown-coverage copy.** The canvas adds “Not checked. Don't assume it's clear.” The spec's key copy is “Coverage unknown” and “No sources checked.”
4. **Navigation and search.** The canvas shows Home, Flying, an account button, and an address search. None are in the first milestone.
5. **Form collapse.** After a check the canvas collapses the form to a one-line summary with Edit. The spec clears the result when the selection is edited.
6. **Green contrast.** White text on the chosen green `#12b24e` is about 2.7:1. Darken it to about `#0a9b42`, or accept the trade-off.
7. **Fonts.** The canvas loads Inter from Google Fonts. The map is meant to make no network requests, so bundle Inter or fall back to Helvetica.

8. **Map renderer.** The canvas map is now styled after OpenFreeMap Liberty, and the spec's new "Map renderer: MapLibre and OpenFreeMap" section requires MapLibre GL JS with OpenFreeMap tiles. This adds a third-party service and runtime network requests. It conflicts with the spec's earlier "self-contained, no network requests" goal. It also replaces the "no invented roads" rule, because the basemap supplies real roads. Accept both, or keep a local-only map.

The canvas basemap is a hand-drawn approximation of Liberty, not a tile render. The frontend must render the real normalized GeoJSON over live tiles, and must not copy the canvas geometry. The PDF in `docs/design/` was re-exported on 2026-12-17 with the restyled basemap. No shared contract changes are requested.

### Interactive prototype (2026-12-17)

[docs/design/prototype/flight-map.html](../docs/design/prototype/flight-map.html) adds a single-file interactive prototype built with MapLibre GL JS and the OpenFreeMap Liberty style. See [docs/design/README.md](../docs/design/README.md) for how to run it. It uses prototype-only circular demo rules (Class C inner ring, Class C shelf, demo TFR), not the contract fixture, so the orchestrator should treat it as a visual and interaction reference only. It was checked by parsing the script and running the lookup against nine test points. It was not tested in a browser from this session, and live OpenFreeMap tiles could not load in the preview, so only the offline fallback map was available to review.
