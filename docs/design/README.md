# Design exports

Visual reference for the Austin flight map. The spec is [docs/austin-map-design.md](../austin-map-design.md).

- **Export:** [flight-map-design.pdf](flight-map-design.pdf), exported from the Claude Design canvas on 2026-12-17. The PDF is a visual reference with illustrative data. Where it differs from the spec, the spec wins. See "Differences from the canvas" in the spec.
- **Canvas:** <https://claude.ai/artifact/FS3PfUw98ZMsHJdx7JcW5r> (private unless the owner shares it).

## Pages

| Page | Frame |
| --- | --- |
| 1 | Desktop · Initial (no pin) |
| 2 | Desktop · Restricted result |
| 3 | Desktop · Unknown coverage |
| 4 | Desktop · Request failure |
| 5 | Mobile · Initial |
| 6 | Mobile · Pin placed, panel open |
| 7 | Mobile · Restricted |
| 8 | Mobile · Unknown coverage |
| 9 | Mobile · Request failure |

The PDF holds only the nine frames. The canvas's interaction-note stickies are not in it. Those notes are copied into the spec.

## Interactive prototype

[web/prototype/flight-map.html](../../web/prototype/flight-map.html) is a single-file desktop and mobile prototype of the approved design. It uses MapLibre GL JS 5.6.0 (loaded from jsDelivr) with the OpenFreeMap Liberty style, and `web/prototype/maplibre-gl.css` is the matching stylesheet from that release. It lives in `web/`, so the demo server serves it. Start the app with Docker Compose as described in the README and open `http://localhost:8080/prototype/flight-map.html` (or the port in `.env`). It does not touch the real UI at `/`. The page needs network access for the library and the basemap tiles.

- **Data:** the prototype uses its own synthetic demo rules from the second design iteration: a 5 NM Class C inner ring, a 5–10 NM Class C shelf with a 700 ft AGL limit, and a timed demo TFR. It does **not** use `fixtures/contract/austin-sample.json`, and its coverage area is larger than the contract's. The lookup runs in the browser. These rules and the 700 ft limit are illustrative and are not part of the shared contract.
- **Basemap fallback:** if the OpenFreeMap style or tiles cannot load, it switches to an offline schematic Austin map with a grid and the same demo layers. The "Basemap" switch in the prototype bar forces this view.
- **Prototype bar:** the bar at the top (view, basemap, lookup failure, theme, sample pins) is for review only and is not part of the product UI.
- **Not wired up:** Home, Flying, and Account do nothing. Search accepts coordinates and a few demo place names.
