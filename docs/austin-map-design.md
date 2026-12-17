# Austin flight map design handoff

The map is a self-contained synthetic exhibit centered on Austin–Bergstrom (AUS). A geographic grid and the normalized GeoJSON give it context without network requests. The map shows sample coverage and limits. The result panel evaluates the selected flight.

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

At widths around 900 px and above, use a flexible map column and a roughly 340–380 px form column. Below that, stack the map, always-visible legend, form, then result. Reserve about 300 px of height for the map on narrow screens and let the document scroll. Controls should have around 44 px touch targets and visible focus. Use a simple system sans-serif, a cool neutral background, dark ink, and a navy submit button. Keep result headings in text and ensure foreground and background contrast.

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

## Assets and handoff

The desktop and mobile wireframes above are the design export. The frontend uses inline SVG, CSS, and the shared sample GeoJSON for map graphics. A simple path pin, dashed stroke, and hatch pattern can be drawn locally. Claude Design was unavailable in the connected tools and local installation checks. No shared contract changes are requested.
