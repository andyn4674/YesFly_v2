import json
import unittest
from threading import Thread
from urllib.request import Request, urlopen

from fixture_server import serve


class FrontendFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = serve(0)
        cls.address = f"http://127.0.0.1:{cls.server.server_port}"
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.thread.join()
        cls.server.server_close()

    def test_serves_page_and_demo_layers_on_one_origin(self):
        with urlopen(self.address) as response:
            self.assertIn("Austin–Bergstrom", response.read().decode())
        with urlopen(self.address + "/demo-data.json") as response:
            data = json.load(response)
            self.assertEqual(data["coverage"]["geometry"]["type"], "Polygon")
            self.assertEqual(len(data["restrictions"]), 3)

    def test_lookup_uses_shared_responses_and_accepts_ui_timestamp(self):
        request = Request(
            self.address + "/api/flight-check",
            data=json.dumps({
                "latitude": 30.18, "longitude": -97.69,
                "altitudeFtAgl": 150, "plannedAt": "2027-01-15T18:00:00.000Z",
            }).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urlopen(request) as response:
            result = json.load(response)
            self.assertEqual(result["status"], "restriction_applies")
            self.assertEqual(result["matchedRestrictionIds"], ["sample-zone-100"])
