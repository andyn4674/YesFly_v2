# Austin demo source research

Sources checked December 16, 2026. Austin–Bergstrom is the geographic reference for the prototype. The coverage outline, polygons, altitude values, time window, and lookup results are all synthetic. Use synthetic IDs and display names in the demo response. The FAA references below are for future source evaluation.

## Source register

| Source and publisher | Coverage and format | Fields and freshness to preserve |
| --- | --- | --- |
| FAA Aeronautical Information Services, 28-Day NASR Subscription and open-data dictionary | The subscription includes Class B, C, D, and E airspace shapefiles. The FAA AIP includes Austin–Bergstrom in its list of Class C locations. The published designation is the reference for checking the applicable geometry. [NASR cycle](https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/2026-11-26/) · [FAA data dictionary, Class Airspace](https://aeronav.faa.gov/Open_Data_Supp/Data_Dictionary.pdf#page=26) · [FAA AIP, Controlled Airspace](https://www.faa.gov/air_traffic/publications/atpubs/aip_html/chap3_section_2.html) | Preserve feature ID, class, horizontal shape, upper and lower limit values, units, reference codes, and inclusion qualifiers. Select the effective cycle for the planned instant. The index listed November 26, 2026 as current and December 24, 2026 as preview. The annual FAA order and subsequent amendments are separate checks for effective designations. [NASR index](https://www.faa.gov/air_traffic/flight_info/aeronav/aero_data/NASR_Subscription/) · [FAA JO 7400.11M](https://www.faa.gov/regulations_policies/orders_notices/index.cfm/go/document.current/documentNumber/7400.11) · [Published amendments](https://www.faa.gov/air_traffic/publications/airspace_amendments/) |
| FAA UAS Facility Maps | Published grid polygons around airports in covered controlled airspace. The ArcGIS polygon layer advertises JSON, GeoJSON, and PBF. The FAA FAQ describes grid coverage for Class B, C, D and Class E surface areas. [FAA Facility Maps FAQ, questions 13–17](https://www.faa.gov/uas/commercial_operators/uas_facility_maps/faq) · [FAA facility-map service metadata](https://services6.arcgis.com/ssFJjBXIUyZDrSYZ/arcgis/rest/services/FAA_UAS_FacilityMap_Data/FeatureServer/layers) | Preserve the grid polygon, `CEILING` in feet AGL, available identifiers such as `GLOBALID`, and airport associations. Verify identifier stability across publications before relying on it. The FAQ says updates follow the 56-day chart cycle and the publication includes an effective date. A per-feature effective date was not verified in the service metadata. [FAA Facility Maps FAQ, questions 11–12 and 17](https://www.faa.gov/uas/commercial_operators/uas_facility_maps/faq) |
| FAA Temporary Flight Restrictions website and underlying NOTAMs | The site documents active and scheduled notices, with JSON/XML summary downloads. Use the published notice detail to interpret each affected area and its applicable conditions. The list includes categories such as hazards, security, public gatherings, and VIP. [FAA TFR site help](https://tfr.faa.gov/tfr3/AboutTFRWebsite.pdf#page=1) · [FAA TFR guidance](https://www.faa.gov/uas/getting_started/temporary_flight_restrictions) | Index by notice ID and preserve affected area geometry, altitude bounds and references, effective times, authority, and exceptions as stated in the notice. The display reports a last update time in UTC. FAA help describes near-real-time removal of expired notices and directs users to the U.S. NOTAM Service to verify the latest data. Publication-to-feed and amendment/cancellation latency were not verified. [FAA TFR site help](https://tfr.faa.gov/tfr3/AboutTFRWebsite.pdf#page=1) |

## What each future layer supports

- **Airspace designation.** Apply the published horizontal and vertical extent to determine the relevant airspace. For the U.S. limited recreational exception, 49 U.S.C. § 44809(a)(5) specifies where prior authorization is required, including the airport-designated surface area of Class E. Retain the original altitude reference, such as MSL or surface, when ingesting a designation. [Statutory text](https://uscode.house.gov/us/usc/t49/s44809/) · [FAA recreational authorization guidance](https://www.faa.gov/uas/recreational_flyers/authorization)
- **Facility map grid.** Show grid values as inputs to the authorization process. The FAA describes potential consideration above a grid value with further coordination and safety analysis in the Facility Maps FAQ. Use the recreational guidance for the available recreational authorization channels. Keep grid information distinct from authorization status and from the demo’s strict altitude comparison. [FAA Facility Maps FAQ, questions 3 and 9–10](https://www.faa.gov/uas/commercial_operators/uas_facility_maps/faq) · [FAA recreational authorization guidance](https://www.faa.gov/uas/recreational_flyers/authorization)
- **Temporary restriction.** Represent each notice’s own geometry, altitude references, times, and exceptions. Continue displaying applicable designation or grid information where a notice overlaps. The demo’s single interval and AGL limit are test conventions. [FAA TFR site help, Details Page](https://tfr.faa.gov/tfr3/AboutTFRWebsite.pdf#page=5)

## Proposed synthetic acceptance cases

Coordinates and stable IDs come from the shared contract and data handoff. Times below are UTC on January 15, 2027. The seam cases assume the point lies outside the timed footprint and both polygons include their edge.

| Case | Expected outcome |
| --- | --- |
| Two adjacent equivalent 100 ft pieces | One normalized 100 ft area, retaining both source references. |
| 100 ft area outside timed footprint, 150 ft AGL | `restriction_applies`, with the merged 100 ft record and both source references. |
| 100 ft area outside timed footprint, exactly 100 ft AGL | `no_restriction_found`, with the synthetic dataset checked. |
| 200 ft area outside timed footprint, 150 ft AGL | `no_restriction_found`, with the synthetic dataset checked. The 100/200 ft boundary stays on the map. |
| Shared 100/200 ft edge | At 150 ft AGL, only the 100 ft rule triggers. At 250 ft AGL, both distinct rules trigger and both sets of sources appear. |
| 200 ft area inside timed footprint, 150 ft AGL | At `17:59:59Z` no rule triggers, at `18:00:00Z` the timed 50 ft rule triggers, and at `20:00:00Z` no rule triggers. |
| 100 ft area inside timed footprint, 150 ft AGL at `19:00:00Z` | Both the 100 ft and timed 50 ft records trigger, with sources for both rules. |
| Outside demo coverage | `unknown` with empty sources and matched IDs. |

## Open questions before live coverage

- Verify the exact Austin designation and effective amendments against the chosen NASR snapshot and retain the original references. Test an agreed source of terrain elevation and uncertainty handling before comparing AGL input against MSL limits.
- Establish how to detect complete, current Texas/Austin coverage by source. Confirm the effective date and stable key for production grid records. Verify feed completeness and freshness thresholds using measured arrival, amendment, replacement, and cancellation behavior. Define how the lookup reports gaps alongside supported findings.
- Define which notice schedules, authorization conditions, and exceptions the first live release can evaluate. Find authoritative land-manager coverage for takeoff and landing if site rules are added. Treat unsupported or missing coverage as uncertainty.

This review checked publication documentation and service metadata. It did not query live layers, reconcile specific Austin boundaries, or verify an actual flight or notice. The synthetic milestone can proceed without resolving the live-data questions above.
