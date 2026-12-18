# Austin flight map design handoff

The map is a synthetic exhibit centered on Austin–Bergstrom (AUS). OpenFreeMap provides geographic context underneath the normalized sample coverage and limits. The result panel evaluates the selected flight against the YesFly lookup service.

## Desktop

```text
┌─────────────────────────────────────────────────────────────────────────────────┐
│ YesFly         Flight map                                                       │
├─────────────────────────────────────────────────┬───────────────────────────────┤
│ Austin–Bergstrom                     Demo data   │ Flight check                  │
│ Click the map to place or move a pin.            │                               │
│                                                 │ Selected location             │
│             ┌ - - demo coverage - - ┐           │ 30.19° N, 97.67° W            │
│             │                       │           │ [Enter coordinates ▾]         │
│             │   ┌──────┬──────┐     │           │                               │
│             │   │100 ft│200 ft│     │           │ Planned flight time (UTC)     │
│             │   │ ┌////📍///┐ │     │           │ [Jan 15, 2027  18:00]         │
│             │   │ └////│////┘ │     │           │ Altitude (ft AGL)             │
│             │   └──────┴──────┘     │           │ [150                        ] │
│             └ - - - - - - - - - - - ┘           │ [Check flight               ] │
│                                                 │                               │
│ Legend    ┄ Coverage    ▨ Timed sample limit     │ Result              Demo data │
│           ■ 100 ft AGL   □ 200 ft AGL            │ ⚠ Restriction applies         │
│ Timed limit · 50 ft AGL                          │ Reason from the API           │
│ Jan 15, 2027 · 18:00–20:00 UTC                   │ Applicable sample rules       │
│                                                 │ Sources                       │
└─────────────────────────────────────────────────┴───────────────────────────────┘
```

## Mobile

```text
┌────────────────────────────────┐
│ YesFly            Flight map   │
│ Austin–Bergstrom   Demo data   │
│ Tap the map to place a pin.    │
│ ┌────────────────────────────┐ │
│ │     ┌ - ┬ - ┬ - ┐          │ │
│ │     │100│200│   │          │ │
│ │     │╱╱╱📍╱╱│   │          │ │
│ │     └ - ┴ - ┴ - ┘          │ │
│ └────────────────────────────┘ │
│ Legend · coverage / limits     │
│ Timed limit · 50 ft AGL        │
│ Jan 15 · 18:00–20:00 UTC       │
│                                │
│ Flight check                   │
│ Selected location              │
│ [Enter coordinates ▾]          │
│ Planned flight time (UTC)      │
│ [                            ] │
│ Altitude (ft AGL)               │
│ [                            ] │
│ [Check flight                ] │
│                                │
│ Result               Demo data │
│ Coverage unknown               │
│ Reason from the API            │
│ No sources checked.            │
└────────────────────────────────┘
```

At widths around 900 px and above, use a flexible map column and a roughly 340–380 px form column. Below that, stack the map, always-visible legend, form, then result. Reserve about 300 px of height for the map on narrow screens and let the document scroll. Controls should have around 44 px touch targets and visible focus. For colors, type, and component styling, follow [Visual direction](#visual-direction-approved-canvas) below, which replaces the earlier navy submit button and system-sans-serif guidance. Keep result headings in text and ensure foreground and background contrast.

## Map and pin

- Draw a dashed coverage outline, two differently colored and outlined static limit areas, and a translucent hatch with a distinct outline for the timed footprint. Render the actual normalized boundaries, including polygon holes and multipolygons. Put the timed overlay above static limits without hiding their shared edge. Use text labels or keyed legend entries, with the 50 ft AGL limit and its UTC window under the legend. Display “Inactive at selected time” beside the timed-layer label when the selected time falls outside its window and “Active at selected time” during the window. For a missing or invalid time show the window alone.
- Keep enough visible map margin outside the footprint to test missing coverage. The wireframe has illustrative geometry. Fit the real normalized coverage and preserve its aspect ratio. Place the airport label as a geographic reference and avoid drawing invented roads or imagery. Provide an accessible name and description for the map and keep underlying decorative layers from capturing pointer events.
- A click or tap in the map places or moves one pin. Map taps select the underlying location even in overlapping layers. Touch scrolling continues to work and a swipe does not place a pin. Display selected coordinates immediately and allow explicit entry through “Enter coordinates” with labeled latitude and longitude fields and a “Set pin” action. This supports keyboard operation and exact fixture or boundary coordinates. Keep the actual selected precision for lookup and use friendly rounding only in the readout.
- Default date and altitude to Jan 15, 2027 at 18:00 UTC and 150 ft AGL as reproducible demo settings. Start without a pin. Label the time explicitly as UTC and interpret a timezone-less date-time control as UTC when building the request. Label the altitude in feet above ground level. Use the contracted numeric range and precision when validating altitude. Permit checks outside coverage so users can observe the unknown state.

## Result and form states

Display “Demo data” in the map heading and beside every result panel heading. Use “Synthetic flight check for demonstration only” as persistent explanatory copy near the form.

| State | Exact key copy | Behavior |
| --- | --- | --- |
| Initial | “Place a pin to start.” | Show edit controls and form defaults. A submit without a pin focuses the location control and displays a corrective message. |
| Ready | “Check flight” | Submit the location, time, and altitude as a snapshot. |
| Loading | “Checking flight…” | Keep that snapshot, suppress duplicate submits, and announce progress politely. |
| Validation | “Check the highlighted fields.” | Display field messages, including contracted HTTP 400 messages, near the affected controls. Associate each message with its field and focus the first invalid control. Use “Place a pin on the map or enter coordinates.” for missing location. |
| Restriction | “Restriction applies” | Show API reason, any locally resolved matching rule labels and limits, and every returned source display name. Use separate lines for overlapping matches. |
| Covered and clear | “No restriction found in sample data” | Show the API reason and checked source names. |
| Outside coverage | “Coverage unknown” | Show the API reason and “No sources checked.” when the API sends empty sources. |
| Request failure | “Could not check flight” | Use “Try again.” as recovery copy and keep the submitted inputs. This state covers network failure or an unexpected API response. |
| Layers unavailable | “Could not load demo map layers” | Let users retry loading layers. Keep lookup errors distinct from the map-layer error. |
| Selection edited | “Flight details changed. Run a new check.” | Clear any prior result and invalidate any in-flight response for the old selection. Editing a draft coordinate only changes the selection when “Set pin” succeeds. |

Use a polite live region for loading and completed check updates and keep keyboard focus predictable after submit. Sources are plain names from the response. Display all IDs when local label resolution is unavailable. The response shape only needs status, reason, matching IDs and sources. The typed validation response supplies field feedback. Local layers provide map geometry and optional result rule labels.

## Visual direction (approved canvas)

The Claude Design canvas sets the look, layout, and interaction model for the flight map. It is a visual direction built on illustrative data, not a replacement for this spec.

- **Canvas:** <https://claude.ai/artifact/FS3PfUw98ZMsHJdx7JcW5r> (“YesFly Flight Map”, version 10, 2026-12-17). The link is private. The owner must share it from the page's Share menu before other agents can open it.
- **Export:** [flight-map-design.pdf](design/flight-map-design.pdf), nine pages, one per frame in the order of the State examples table below. [design/README.md](design/README.md) maps pages to frames.
- **Precedence:** where the canvas and the sections above disagree on copy, defaults, states, data, or contracts, the sections above win. [Differences from the canvas](#differences-from-the-canvas) lists each gap and what to build.

### Design tokens

| Token | Value | Use |
| --- | --- | --- |
| Primary green | `#12b24e` | Primary buttons, logo mark, “Demo data” badge, active-nav indicator, checkboxes. Text on it is white. |
| Green text | `#0e6b28` | Green used as text on white: “Demo data” tag, active mobile tab, text links. |
| Ink | `#1b1d21` | Body text and headings. |
| Muted | `#5a6068` | Secondary text, placeholders, meta lines. |
| Borders | `#dcdee2` (surfaces), `#c4c7cd` (controls) | Cards, panels, inputs. |
| Surfaces | `#ffffff`, `#f5f5f3`, `#f7f7f6` | Panels, source box, empty and summary states. |
| Selection | `#1456d9` | Pin only. |
| Restricted | text `#9b1c1c`, fill `#fdecea`, border `#e8a8a3` | “Restriction applies” badge and map ring. |
| Unknown | text `#374151`, fill `#f3f4f6`, dashed border `#6b7280` | “Coverage unknown” badge and card. |
| Failure | text `#7a3b00`, fill `#fff3e0`, border `#e0a96d` | “Could not check flight” badge. |
| Map layers | purple `#7a3fb5` (airspace limits), orange `#d97706` hatch (timed limit), grey `#5b6168` dashed (coverage boundary) | Reserve strong colors for layers, selection, and status. Map the two static limits and the timed limit to the sample layers by legend text, never color alone. |
| Typeface | Inter, Helvetica, sans-serif | One family. Weights 400, 500, 600. |
| Type sizes | 11 (tags), 12 (labels, meta), 13 (secondary), 14 (body, controls), 16 (card heading), 18 (panel heading, unknown-state heading) | Line height 20 for 14, 24 for 16 and 18. |
| Spacing scale | 4, 8, 12, 16, 24 px | Gaps and padding. |
| Corner radius | 2 px (badges, tags, chips), 3 px (buttons, inputs, small cards), 4 px (result cards, sheet top) | Sharp corners. Round only the user icon and the pin's ground shadow. |
| Control size | Desktop inputs 40 px, desktop primary button 44 px. Mobile inputs 44 px, primary button 48 px. Map zoom buttons 44 px. | Meets the 44 px touch target. |

**Open contrast issue.** White text on `#12b24e` is about 2.7:1, below the 4.5:1 target for normal text. It is acceptable at button size, but weak for the 12 px badge. Either darken the green to about `#0a9b42` (about 3.5:1) or accept the trade-off. The orchestrator should decide. This is not yet resolved.

**Fonts.** The application uses Helvetica or Arial from the device. The OpenFreeMap style supplies the basemap label fonts.

### Map renderer: MapLibre and OpenFreeMap

The canvas map is styled after the OpenFreeMap Liberty basemap. I matched its colors and road hierarchy by eye. It is not a tile render, so the real map will differ in detail. Build the map with these rules:

- **Library and style:** MapLibre GL JS with the OpenFreeMap vector style `https://tiles.openfreemap.org/styles/liberty`. Positron and Bright are alternatives if a quieter basemap is needed behind the layers.
- **Demo layers:** add the normalized coverage and limit GeoJSON as sources after the map's `load` event and draw them as fill and line layers. Insert them below the first symbol layer (`map.addLayer(layer, firstSymbolId)`) so basemap labels stay readable. Draw the timed layer above the static limits.
- **Pin:** one draggable `maplibregl.Marker`. A default draggable marker is keyboard accessible. Place and move it from the map `click` event's `lngLat`, and keep “Enter coordinates” and “Set pin” as the keyboard alternative. Use the underlying location when layers overlap. Keep the marker's text chip for the status.
- **Controls:** zoom in, zoom out, and the layers popover match the canvas. A MapLibre navigation control can supply zoom.
- **Attribution:** MapLibre adds it automatically. Keep it visible: “MapLibre · © OpenFreeMap © OpenMapTiles · Data from OpenStreetMap”. On mobile place it just above the bottom sheet, not under it.
- **Labeling:** the basemap is real OpenStreetMap data and the layers on it are synthetic. Keep the “Demo data” label and the “synthetic layers, not FAA data” chip so the basemap cannot make the layers look official.
- **Fonts:** basemap labels use the glyphs from the OpenFreeMap style, not Inter. Only the app's own UI uses the Inter stack.
- **Failure:** if the style or tiles fail to load, keep the demo layers on a plain background and show a non-blocking “Basemap unavailable” notice. Lookup keeps working. Keep this separate from the “Could not load demo map layers” state.
- **Tests:** do not call the tile service in tests. Stub the style with an empty style, and test layers and pin behavior against that.

**Decision for the orchestrator:** this adds a third-party service and loads tiles over the network, which conflicts with the intro's “self-contained, no network requests” goal. It also replaces the “no invented roads” rule, because the basemap now supplies real roads. Accept both or keep a local-only map.

### Desktop layout (1440 × 900)

- **Header (56 px):** YesFly mark and name, navigation (Home, Flying, Map with Map active and underlined in green), address search, a green “Demo data” badge, and a circular account button.
- **Map (flexible, left):** largest element. Overlays: hint chip at top left (“Click the map to drop a pin”, then “Drag the pin, or click elsewhere to move it”), zoom controls at top right, layers legend at bottom left, a persistent “Demo data · synthetic layers, not FAA data” chip at bottom center, and a scale bar at bottom right. The pin carries a text chip with the status.
- **Side panel (400 px, right):** the form and the result together. Order: “Flight check” heading, Location, Date and Time, Altitude, Check button, then the result card.
- **After a check:** the date, time, altitude, and button collapse into a one-line “Result for …” summary with an Edit button. This leaves room for the result.
- **Result card order:** status badge, one-line headline, reason, key facts, **Source box**, and “Map information only. This is not FAA authorization.”
- **Link to the map:** a restriction outlines the matching rule's footprint on the map and tags it “Applies here · <rule id>”. Unknown coverage tags the coverage boundary.

### Mobile layout (390 × 844)

- **Header (52 px):** mark and name, “Demo data” badge, search button.
- **Map:** fills the space between header and tab bar. Zoom, zoom out, and layers buttons sit at top right.
- **Tab bar (56 px):** Home, Flying, Map (active), Account (circle).
- **Bottom sheet over the map:** three heights, so the pin stays visible above it.
  - Peek (about 192 px): “No pin placed” and a disabled Check button.
  - Form (about 404 px): location, date, time, altitude, Check button.
  - Result (about 596 px): collapse button, one-line input summary with Edit, status badge, headline and reason, then the Source box, then details below the fold.

### State examples

Each is a frame on the canvas, desktop and mobile. PDF pages: desktop 1–4 (initial, restricted, unknown, failure), mobile 5–9 (initial, form, restricted, unknown, failure).

| State | Canvas frame | What it demonstrates |
| --- | --- | --- |
| Initial, no pin | Desktop · Initial; Mobile · Initial | Empty location row, disabled Check button, “No result yet” card explaining that a status, reason, and source will appear. |
| Pin placed, form open | Mobile · Pin placed, panel open | Pin visible above the sheet, form filled with defaults. |
| Restriction | Desktop · Restricted result; Mobile · Restricted | Red badge with a text label and icon, reason, source with demo rule id, ring on the map. |
| Unknown coverage | Desktop · Unknown coverage; Mobile · Unknown coverage | Grey dashed card, larger icon, strong first line, two separate boxes: solid “Checked” and dashed “Not checked”, source box labeled “Sources checked”, “Move pin into coverage” action. |
| Request failure | Desktop · Request failure; Mobile · Request failure | Amber badge, “No status received”, saved inputs, “Try again” and “Copy details”, source shown as “Not reached”. |

### Interaction notes

1. **Drop a pin.** A click or tap places the pin. The location row fills with coordinates and the Check button enables. Click elsewhere or drag the pin to move it. Clear removes it.
2. **Set inputs.** Defaults come from [Map and pin](#map-and-pin). Out-of-range altitude shows an inline message.
3. **Check.** The button shows progress and the result card shows a loading placeholder. Status, reason, and source arrive together. Focus moves to the result heading and the update is announced politely. The pin gets a matching text chip.
4. **Unknown coverage is a result, not an error.** It states what was and was not checked, never says “clear”, and offers “Move pin into coverage”, which pans to the nearest covered area.
5. **Request failure** keeps the pin and inputs. “Try again” repeats the same request. “Copy details” copies the error code and request id. No status is shown.
6. **Mobile sheet.** Dragging the handle or tapping the chevron collapses it. Tapping the map in any state moves the pin and drops the sheet to peek. After a check the sheet rises to result height. Edit returns to the form with values kept. The layers button opens the legend as a popover.

### Copy rules

- Always show a text label with each status. Never rely on color alone.
- Keep “Demo data” visible at all times: in the header, beside each result heading, in the Source box, and on the map. Synthetic layers are labeled as synthetic.
- Every result includes a Source box with the source display name, rule id when available, that it is synthetic, effective time, and the check date. Unknown coverage lists “Sources checked”. A failed request shows “Not reached”.
- Never describe missing or unknown coverage as clear. Say what was not checked.
- Show “Map information only. This is not FAA authorization.” in each result.
- Show overlapping rules as separate lines, for example “Also here: …”.
- Use sentence case for headings and buttons. Badges are uppercase with letter spacing.

### Differences from the canvas

The canvas uses illustrative content. Build these items to the spec, not the mockup. Items marked **Decision** change the spec and need the orchestrator's approval.

| Canvas shows | Build |
| --- | --- |
| Rule names and limits such as “Class C inner ring”, “DEMO-C-AUS-INNER”, a 400 ft demo limit, and a demo temporary restriction | The sample layers and limits from the normalized GeoJSON (100 ft and 200 ft AGL static limits, 50 ft AGL timed limit). Use the contracted altitude range. |
| Date “Dec 18, 2026”, time “2:30 PM CST”, altitude 200 ft | Defaults and UTC labeling from [Map and pin](#map-and-pin): Jan 15, 2027 at 18:00 UTC and 150 ft AGL. |
| Badges “Restricted”, “Unknown”, “Check failed”; button “Check flight status” | Exact copy from [Result and form states](#result-and-form-states): “Restriction applies”, “Coverage unknown”, “Could not check flight”, “Check flight”. |
| Unknown heading “Not checked. Don't assume it's clear.” | Use “Coverage unknown” and “No sources checked.” as the key copy. **Decision:** whether the extra line may appear as secondary text. |
| Basemap in the OpenFreeMap Liberty style, with Austin-area roads, lakes, and labels drawn by hand | Render the real normalized boundaries over live OpenFreeMap tiles with MapLibre (see [Map renderer](#map-renderer-maplibre-and-openfreemap)). The canvas geometry, placement, and the circular Class C layers are illustrative. **Decision:** accept the third-party basemap and network use. Until accepted, the earlier rule stands: no invented roads or imagery, and no network requests. |
| Address search field | No search in the first milestone. Use “Enter coordinates” with latitude and longitude fields and “Set pin”. **Decision:** whether to add search later. |
| Home and Flying navigation items | Placeholders. Only Map is in scope. **Decision:** hide them or show them disabled. |
| Result stays on screen after an input edit, dimmed as stale | “Selection edited” clears the prior result and invalidates the in-flight response. The spec governs. |
| Form collapses to a one-line summary with Edit after a check | Visual proposal. Editing still follows “Selection edited”. **Decision:** accept the collapse. |
| Mobile bottom sheet over a full-height map, layers in a popover | The spec stacks map, always-visible legend, form, then result below about 900 px. **Decision:** the sheet layout is a proposed change. Do not build it until accepted. Keep the legend visible if it is. |
| Side panel 400 px wide | The spec says a roughly 340–380 px form column. **Decision:** pick one. |
| Layer legend with “Temporary restriction (demo)” | Keep the layer labels from the sample data, including the timed-limit active and inactive text. |

### Implementation decisions

The [flight map implementation task](../tasks/flight-map-design-implementation.md) adopts the following choices where the wireframes, canvas and interaction notes differ.

- Use a 400 px desktop panel and a mobile bottom sheet. The sheet opens the form when a pin is set, shows the result after a successful check, and can be collapsed with its button. Keep the legend visible on desktop and available through Layers on mobile.
- Collapse the form after a successful check. Edit restores the original inputs, and a change invalidates the result. Keep the form available after a request failure so the same check can be retried.
- Keep the spec's unknown-coverage and failure wording, and use distinct text and styles for each state. Use a darker green for white button text, dark green text on light badges, and a local Helvetica/Arial font stack.
- Use normalized demo geometry and the agreed API. Keep navigation placeholders, address search, account controls, and copy-details actions outside the flight-map scope.

### Interactive basemap

- Use MapLibre GL JS and OpenFreeMap Liberty. Draw the normalized GeoJSON below the basemap's first symbol layer, with the timed hatch above the static limits.
- Fit the initial view and Reset to Austin to the demo coverage. Support mouse and touch panning, scroll and pinch zoom, zoom buttons, and a nautical scale. Clicks and taps place the pin.
- Use one draggable pin, with coordinate entry as the keyboard alternative. Panning, zooming, or resetting the camera preserves the pin and result. Setting or dragging the pin updates the flight and invalidates the previous result.
- Keep map attribution above the mobile sheet and identify the overlays as synthetic. If the style, tiles, or renderer fail, show “Basemap unavailable” and keep the grid, local layers, and lookup available.

## Assets and handoff

The desktop and mobile wireframes above remain the structural reference. The approved Claude Design canvas is the visual reference. Its export is [docs/design/flight-map-design.pdf](design/flight-map-design.pdf). The frontend uses inline SVG, CSS, and the shared sample GeoJSON for map graphics. A simple path pin, dashed stroke, and hatch pattern can be drawn locally. The differences table lists the open decisions. No shared contract changes are requested.
