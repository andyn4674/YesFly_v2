import json
import unittest
from datetime import datetime
from pathlib import Path

from shapely.geometry import Point, box, mapping, shape

from data.normalize import OUTPUT_PATH, RAW_PATH, normalize


CONTRACT_DIR = Path("fixtures/contract")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def active_at(rule, planned_at):
    start = datetime.fromisoformat(rule["startsAt"]) if rule["startsAt"] else None
    end = datetime.fromisoformat(rule["endsAt"]) if rule["endsAt"] else None
    return (start is None or start <= planned_at) and (end is None or planned_at < end)


class DemoDataTests(unittest.TestCase):
    def setUp(self):
        self.raw = load(RAW_PATH)
        self.demo = load(OUTPUT_PATH)

    def test_generated_package_matches_normalizer_and_contract(self):
        regenerated = json.dumps(normalize(self.raw), indent=2) + "\n"
        self.assertEqual(OUTPUT_PATH.read_text(encoding="utf-8"), regenerated)
        contract = load(CONTRACT_DIR / "austin-sample.json")
        self.assertEqual(self.demo["coverage"], contract["coverage"])
        self.assertEqual(len(self.demo["restrictions"]), 3)
        for actual, expected in zip(self.demo["restrictions"], contract["restrictions"], strict=True):
            with self.subTest(rule=actual["id"]):
                actual_geometry = shape(actual["geometry"])
                expected_geometry = shape(expected["geometry"])
                self.assertTrue(actual_geometry.is_valid)
                self.assertTrue(actual_geometry.equals(expected_geometry))
                self.assertEqual(
                    {key: value for key, value in actual.items() if key != "geometry"},
                    {key: value for key, value in expected.items() if key != "geometry"},
                )

    def test_merging_is_independent_of_input_order(self):
        self.raw["restrictions"].reverse()
        self.assertEqual(json.loads(json.dumps(normalize(self.raw))), self.demo)

    def test_equal_integer_and_decimal_altitude_limits_merge(self):
        self.raw["restrictions"][1]["maxAltitudeFtAgl"] = 100.0
        self.assertEqual(json.loads(json.dumps(normalize(self.raw))), self.demo)

    def test_equivalent_overlap_merges_but_disconnected_piece_stays_separate(self):
        west, west_b, *_ = self.raw["restrictions"]
        west_b["geometry"] = mapping(box(-97.7, 30.165, -97.67, 30.225))
        west_c = {
            **west_b,
            "id": "sample-zone-100-c",
            "geometry": mapping(box(-97.73, 30.155, -97.72, 30.16)),
        }
        self.raw["restrictions"].append(west_c)
        by_id = {rule["id"]: rule for rule in normalize(self.raw)["restrictions"]}
        self.assertEqual(set(by_id), {
            "sample-zone-100", "sample-zone-100-c", "sample-zone-200", "sample-zone-timed"
        })
        self.assertEqual(len(by_id["sample-zone-100"]["sources"]), 2)
        self.assertTrue(shape(by_id["sample-zone-100"]["geometry"]).equals(
            box(-97.71, 30.165, -97.67, 30.225)
        ))

    def test_demo_contains_published_points_and_provenance(self):
        for case in load(CONTRACT_DIR / "lookup-cases.json"):
            if case["httpStatus"] != 200:
                continue
            with self.subTest(case=case["id"]):
                request, expected = case["request"], case["response"]
                point = Point(request["longitude"], request["latitude"])
                planned_at = datetime.fromisoformat(request["plannedAt"])
                coverage = self.demo["coverage"]
                covered = shape(coverage["geometry"]).covers(point)
                self.assertEqual(covered, expected["status"] != "unknown")
                applicable = [
                    rule for rule in self.demo["restrictions"]
                    if covered
                    and shape(rule["geometry"]).covers(point)
                    and active_at(rule, planned_at)
                    and request["altitudeFtAgl"] > rule["maxAltitudeFtAgl"]
                ]
                self.assertEqual([rule["id"] for rule in applicable], expected["matchedRestrictionIds"])
                if applicable:
                    sources_by_id = {
                        source["id"]: source
                        for rule in applicable
                        for source in rule["sources"]
                    }
                    sources = sorted(sources_by_id.values(), key=lambda source: source["id"])
                else:
                    sources = coverage["sources"] if covered else []
                self.assertEqual(sources, expected["sources"])
