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
  "latitude": 30.2672,
  "longitude": -97.7431,
  "plannedAt": "2027-01-15T18:00:00Z",
  "altitudeFtAgl": 150
}
```

Example response for a synthetic restriction:

```json
{
  "status": "restriction_applies",
  "reason": "The planned altitude exceeds the 100 ft AGL limit in this sample area.",
  "matchedRestrictionIds": ["sample-zone-a"],
  "sources": [
    {
      "id": "sample-airspace",
      "name": "Synthetic sample airspace dataset"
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

## Work split

| Task | Owner | Deliverable |
| --- | --- | --- |
| `tasks/first-feature-data.md` | Data coder | Coverage and restriction fixtures, normalization, and polygon merging. |
| `tasks/first-feature-api.md` | API coder | Lookup endpoint, input validation, and evaluation of sample rules. |
| [Frontend task](../tasks/first-feature-frontend.md) | Frontend coder | Map, pin selection, time and altitude inputs, and result states. Build against agreed response fixtures while the API is in development. |

The orchestrator owns this spec and coordinates changes to the shared contract. Commit small shared contract fixtures and the minimum Docker Compose setup before creating the coder worktrees. The data task delivers the full demo geometry and named lookup points. Link the agreed design handoff here when it is ready.

Before assigning implementation, capture expected fixture results for a point on a shared polygon boundary, a lookup at the altitude limit, and the exact start and end of the timed rule. Specify how an unknown response represents sources and matched restriction IDs, and agree on the validation error shape the frontend consumes.

## Acceptance criteria

- Two adjacent sample polygons with equivalent rules appear as one area, with both source references preserved.
- Adjacent polygons in the same sample airspace class with limits of 100 ft and 200 ft AGL stay distinct. A lookup at 150 ft returns different results on the two sides.
- A timed sample restriction affects the result during its effective window. Checking the same spot outside that window excludes the timed rule.
- A pin outside sample coverage displays an unknown result. A failed API request displays a request error.
- On the integrated branch, QA can start the app with Docker Compose, place a pin, and see the result from the real lookup endpoint.
