# First Feature — Check a Flight Location

## Goal

Build a web prototype that lets a recreational drone flyer drop a pin, enter a planned flight time and altitude, and see a status, a reason, and a source.

## Demo region

Center the prototype on Austin–Bergstrom International Airport (AUS / KAUS) in Austin, Texas. Use synthetic restriction polygons and label the map and lookup results as demo data.

Include adjacent polygons with identical rules that should merge, neighboring polygons with different altitude values that should stay separate, and a timed restriction that overlaps both. Include an area outside demo coverage to test the unknown result.

## User flow

1. Open the map and see the sample coverage area and restriction layers.
2. Drop or move a pin to select a location.
3. Enter a planned flight time and an altitude in feet above ground level (AGL).
4. Run the check and display the status, reason, and source. Show distinct loading, request error, and unknown-coverage states.

## Shared data contract

Use GeoJSON polygons or multipolygons with coordinates in `[longitude, latitude]` order. Define sample coverage separately from restrictions so the lookup can distinguish a covered location with no matching restriction from a location with no coverage.

Each restriction record contains:

| Field | Meaning |
| --- | --- |
| `id` | Stable restriction identifier |
| `geometry` | GeoJSON polygon or multipolygon |
| `ruleType` | Rule category, such as `altitude_limit` |
| `airspaceClass` | Airspace class where the source provides one |
| `maxAltitudeFtAgl` | Maximum altitude for the sample rule, in feet AGL |
| `startsAt`, `endsAt` | UTC timestamps for a timed rule. Use `null` for an open endpoint. |
| `description` | Human-readable explanation |
| `sources` | Source identifiers and display names |

Merge adjacent or overlapping polygons when they represent the same rule and match on rule type, airspace class, altitude limit, effective times, and description. Preserve the source references from every piece. Keep different rules separate, even if they share an airspace class or overlap.

## Lookup API

`POST /api/flight-check`

```json
{
  "latitude": 30.18,
  "longitude": -97.69,
  "plannedAt": "2027-01-15T18:00:00Z",
  "altitudeFtAgl": 150
}
```

Example response for a synthetic restriction:

```json
{
  "status": "restriction_applies",
  "reason": "The planned altitude exceeds the 100 ft AGL limit in this sample area.",
  "matchedRestrictionIds": ["sample-zone-100"],
  "sources": [
    {
      "id": "sample-airspace-west-a",
      "name": "Synthetic west sample cell A"
    },
    {
      "id": "sample-airspace-west-b",
      "name": "Synthetic west sample cell B"
    }
  ]
}
```

| Status | When to return it |
| --- | --- |
| `restriction_applies` | At least one sample rule applies at the selected location, time, and altitude. |
| `no_restriction_found` | The location is within sample coverage and no sample rule applies to the proposed flight. |
| `unknown` | The location is outside sample coverage. |

Return a validation error for missing or invalid input. In the UI, display `no_restriction_found` as “No restriction found in sample data.”

### Demo contract decisions

- Use closed polygon boundaries. A point on a shared edge belongs to both polygons. Evaluate each rule independently and include only the rules it triggers. The same closed-boundary convention applies to coverage and polygon-hole rings. An interior point of a hole is outside that polygon.
- A sample altitude rule applies above its limit. Exactly at the limit, the rule does not apply. For all rules, `startsAt` is inclusive, `endsAt` is exclusive, and a null endpoint has no bound. These choices define the synthetic evaluation only.
- Requests are JSON objects. Coordinates and altitude are finite JSON numbers, with latitude in `[-90, 90]`, longitude in `[-180, 180]` and altitude greater than or equal to zero. `plannedAt` is an ISO 8601 UTC date-time with seconds, a trailing `Z`, and optional fractional seconds up to six digits. Extra keys may be ignored.
- Evaluated lookups return HTTP 200. Unknown results have `matchedRestrictionIds: []` and `sources: []`. Covered results without an applicable rule have an empty ID list and identify the synthetic dataset from `coverage.sources`. For applicable rules, sort IDs and deduplicated sources by ID. The reason explains every applicable limit, including a timed rule when present.
- Invalid JSON, non-object bodies, and invalid or missing inputs return HTTP 400 with `{"error":{"code":"invalid_request","message":"…","fields":{}}}`. For invalid fields, `fields` maps request field names to their displayable messages. Malformed bodies use an empty `fields` object. The frontend shows other failed requests separately from unknown coverage.
- The normalized package at `data/generated/austin-demo.json` contains `coverage: {geometry, sources}` and `restrictions: [...]`. Polygon rings are closed in WGS84 coordinates. Each demo rule uses `ruleType: "altitude_limit"`, a numeric `maxAltitudeFtAgl`, `airspaceClass` as a string or `null`, and nullable UTC time bounds. Altitude reference is always AGL and the synthetic rules have no exceptions or authorization conditions. The output retains all source IDs from merged pieces. Full fixtures use the stable IDs and example points in the [lookup cases](../fixtures/contract/lookup-cases.json).
- The Python service serves the web UI from `web/`, the normalized package at `GET /demo-data.json`, and the lookup at `POST /api/flight-check` on the same origin. `YESFLY_DATA_PATH` can select a contract fixture for component development. Integration uses the default normalized path and real endpoint. OpenFreeMap provides the basemap. YesFly serves the synthetic geography locally and uses a grid when the basemap is unavailable.

The [small contract dataset](../fixtures/contract/austin-sample.json) supports standalone API and UI work. The [lookup cases](../fixtures/contract/lookup-cases.json) capture expected statuses, IDs, sources, and error bodies. Reasons and validation message text in the cases are illustrative. Production data ingestion, live-source freshness, authorization, and real flight advice are outside this demo.

See the [accepted design handoff](austin-map-design.md) for desktop and mobile interactions and [source research](austin-source-research.md) for evidence and deferred live-data questions.

## Work split

| Task | Owner | Deliverable |
| --- | --- | --- |
| `tasks/first-feature-data.md` | Data coder | Coverage and restriction fixtures, normalization, and polygon merging. |
| `tasks/first-feature-api.md` | API coder | Lookup endpoint, input validation, and evaluation of sample rules. |
| [Frontend task](../tasks/first-feature-frontend.md) | Frontend coder | Map, pin selection, time and altitude inputs, and result states. Build against agreed response fixtures while the API is in development. |

The orchestrator owns this spec and coordinates changes to the shared contract. The data task delivers the full demo geometry and named lookup points.

## Acceptance criteria

- Two adjacent sample polygons with equivalent rules appear as one area, with both source references preserved.
- Adjacent polygons in the same sample airspace class with limits of 100 ft and 200 ft AGL stay distinct. A lookup at 150 ft returns different results on the two sides.
- A timed sample restriction affects the result during its effective window. Checking the same spot outside that window excludes the timed rule.
- A pin outside sample coverage displays an unknown result. A failed API request displays a request error.
- On the integrated branch, QA can start the app with Docker Compose, place a pin, and see the result from the real lookup endpoint.
