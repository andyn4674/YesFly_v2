import json
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

import probe_basemap as p  # noqa: E402

GOOD = {"version": 8, "sources": {"openmaptiles": {"type": "vector"}}, "layers": [{"id": "water"}]}


class Handler(BaseHTTPRequestHandler):
    routes = {}

    def do_GET(self):
        status, body = self.routes.get(self.path, (404, b"not found"))
        self.send_response(status)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Probe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = HTTPServer(("127.0.0.1", 0), Handler)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def probe(self, status, body):
        Handler.routes = {"/style": (status, body if isinstance(body, bytes) else json.dumps(body).encode())}
        return p.probe(self.base + "/style", timeout=3)

    def test_a_valid_style_passes(self):
        self.assertEqual(self.probe(200, GOOD), [])

    def test_a_server_error_fails(self):
        errors = self.probe(503, b"down")
        self.assertEqual(len(errors), 1)
        self.assertIn("503", errors[0])

    def test_a_missing_style_fails(self):
        errors = self.probe(404, b"gone")
        self.assertIn("404", errors[0])

    def test_a_body_that_is_not_json_fails(self):
        errors = self.probe(200, b"<html>maintenance</html>")
        self.assertIn("JSON", errors[0])

    def test_a_style_with_no_layers_fails(self):
        errors = self.probe(200, {**GOOD, "layers": []})
        self.assertTrue(any("layers" in e for e in errors))

    def test_a_style_with_no_sources_fails(self):
        errors = self.probe(200, {**GOOD, "sources": {}})
        self.assertTrue(any("sources" in e for e in errors))

    def test_an_unreachable_host_fails_without_raising(self):
        errors = p.probe("http://127.0.0.1:1/style", timeout=2)
        self.assertEqual(len(errors), 1)
        self.assertIn("could not reach", errors[0])

    def test_the_url_is_read_from_the_app_source(self):
        source = 'const libertyStyle = "https://example.test/styles/x";\n'
        self.assertEqual(p.style_url_from(source), "https://example.test/styles/x")

    def test_the_real_app_source_yields_a_url(self):
        text = (Path(__file__).resolve().parents[2] / "web" / "basemap.js").read_text(encoding="utf-8")
        self.assertTrue(p.style_url_from(text).startswith("https://"))

    def test_a_source_without_the_constant_is_reported(self):
        self.assertIsNone(p.style_url_from("const other = 1;"))


if __name__ == "__main__":
    unittest.main()
