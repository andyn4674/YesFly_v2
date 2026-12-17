"""Serve the UI and the shared contract cases for isolated browser checks."""
import argparse
import json
from datetime import datetime
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONTRACT = ROOT / "fixtures" / "contract"


def case_key(request):
    return (
        request["latitude"],
        request["longitude"],
        datetime.fromisoformat(request["plannedAt"]),
        request["altitudeFtAgl"],
    )


CASES = {
    case_key(case["request"]): case
    for case in json.loads((CONTRACT / "lookup-cases.json").read_text(encoding="utf-8"))
    if case["httpStatus"] == 200
}


class FixtureHandler(SimpleHTTPRequestHandler):
    def send_json(self, status, body):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/demo-data.json":
            self.send_json(200, (CONTRACT / "austin-sample.json").read_bytes())
        else:
            super().do_GET()

    def do_POST(self):
        if self.path != "/api/flight-check":
            self.send_error(404)
            return
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        case = CASES.get(case_key(payload))
        if case:
            self.send_json(case["httpStatus"], json.dumps(case["response"]).encode())
        else:
            self.send_json(503, b'{"message":"No matching contract fixture."}')


def serve(port):
    return ThreadingHTTPServer(("127.0.0.1", port), partial(FixtureHandler, directory=ROOT / "web"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8083)
    with serve(parser.parse_args().port) as server:
        server.serve_forever()
