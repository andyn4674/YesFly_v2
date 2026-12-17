import json
import tempfile
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path

from yesfly.lookup import FlightLookup
from yesfly.server import DemoServer


FIXTURES = Path(__file__).resolve().parents[2] / "fixtures" / "contract"
DATASET_PATH = FIXTURES / "austin-sample.json"
CASES = json.loads((FIXTURES / "lookup-cases.json").read_bytes())
VALID_FLIGHT = CASES[0]["request"]


class FlightCheckHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        root = Path(directory.name)
        web_root = root / "web"
        web_root.mkdir()
        (web_root / "index.html").write_text("Austin demo", encoding="utf-8")
        (root / "private.txt").write_text("private file", encoding="utf-8")
        cls.server = DemoServer(("127.0.0.1", 0), DATASET_PATH, web_root)
        cls.addClassCleanup(cls.server.server_close)
        thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        thread.start()
        cls.addClassCleanup(thread.join)
        cls.addClassCleanup(cls.server.shutdown)

    def make_request(self, method, path, body=None):
        connection = HTTPConnection(*self.server.server_address, timeout=5)
        try:
            connection.request(method, path, body)
            response = connection.getresponse()
            return response.status, response.getheader("Content-Type"), response.read()
        finally:
            connection.close()

    def post(self, body):
        status, content_type, data = self.make_request("POST", "/api/flight-check", body)
        self.assertEqual(content_type, "application/json; charset=utf-8")
        return status, json.loads(data)

    def test_contract_cases(self):
        for case in CASES:
            with self.subTest(case=case["id"]):
                status, body = self.post(json.dumps(case["request"]))
                self.assertEqual(status, case["httpStatus"])
                expected = case["response"]
                self.assertEqual(body.keys(), expected.keys())
                if status == 400:
                    error = body["error"]
                    self.assertEqual(error["code"], expected["error"]["code"])
                    self.assertEqual(error["fields"].keys(), expected["error"]["fields"].keys())
                    self.assertTrue(error["message"])
                else:
                    self.assertEqual(body["status"], expected["status"])
                    self.assertEqual(body["matchedRestrictionIds"], expected["matchedRestrictionIds"])
                    self.assertEqual(body["sources"], expected["sources"])
                    self.assertTrue(body["reason"])

    def test_invalid_fields_are_identified(self):
        cases = [
            ({}, sorted(VALID_FLIGHT)),
            ({**VALID_FLIGHT, "latitude": True}, ["latitude"]),
            ({**VALID_FLIGHT, "longitude": -181}, ["longitude"]),
            ({**VALID_FLIGHT, "altitudeFtAgl": "150"}, ["altitudeFtAgl"]),
            ({**VALID_FLIGHT, "plannedAt": "2027-02-30T18:00:00Z"}, ["plannedAt"]),
            ({**VALID_FLIGHT, "plannedAt": "2027-01-15T18:00:00+00:00"}, ["plannedAt"]),
            ({**VALID_FLIGHT, "plannedAt": "2027-01-15T18:00Z"}, ["plannedAt"]),
        ]
        for payload, fields in cases:
            with self.subTest(payload=payload):
                status, body = self.post(json.dumps(payload))
                self.assertEqual(status, 400)
                self.assertEqual(body["error"]["code"], "invalid_request")
                self.assertEqual(sorted(body["error"]["fields"]), fields)

    def test_malformed_requests_have_a_json_error(self):
        for payload in (b"", b"{", b"[]", b'"\xff"', b'{"altitudeFtAgl": NaN}'):
            with self.subTest(payload=payload):
                status, body = self.post(payload)
                self.assertEqual(status, 400)
                self.assertEqual(body["error"]["code"], "invalid_request")
                self.assertEqual(body["error"]["fields"], {})

    def test_overlap_reason_mentions_both_limits(self):
        case = next(case for case in CASES if case["id"] == "overlap")
        status, body = self.post(json.dumps(case["request"]))
        self.assertEqual(status, 200)
        self.assertIn("100 ft AGL", body["reason"])
        self.assertIn("50 ft AGL timed", body["reason"])

    def test_static_ui_and_dataset_are_served_on_the_same_origin(self):
        status, content_type, data = self.make_request("GET", "/")
        self.assertEqual((status, content_type, data), (200, "text/html", b"Austin demo"))
        status, content_type, data = self.make_request("GET", "/demo-data.json")
        self.assertEqual((status, content_type), (200, "application/json; charset=utf-8"))
        self.assertEqual(data, DATASET_PATH.read_bytes())
        status, _, _ = self.make_request("GET", "/%2e%2e/private.txt")
        self.assertEqual(status, 404)


class GeometryTests(unittest.TestCase):
    def test_multi_polygon_with_hole_and_closed_boundary(self):
        dataset = json.loads(DATASET_PATH.read_bytes())
        coverage = dataset["coverage"]["geometry"]
        coverage["coordinates"].append([
            [-97.72, 30.17], [-97.70, 30.17], [-97.70, 30.19], [-97.72, 30.19], [-97.72, 30.17],
        ])
        isolated = [[[-97.59, 30.17], [-97.58, 30.17], [-97.58, 30.19], [-97.59, 30.19], [-97.59, 30.17]]]
        dataset["coverage"]["geometry"] = {
            "type": "MultiPolygon", "coordinates": [coverage["coordinates"], isolated],
        }
        lookup = FlightLookup(dataset)
        cases = [(-97.71, "unknown"), (-97.70, "restriction_applies"), (-97.585, "no_restriction_found")]
        for longitude, expected_status in cases:
            with self.subTest(longitude=longitude):
                body = {**VALID_FLIGHT, "longitude": longitude}
                self.assertEqual(lookup.check(body)["status"], expected_status)
