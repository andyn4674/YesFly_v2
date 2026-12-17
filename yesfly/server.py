"""Serve the YesFly demo and its same-origin lookup API."""

import json
import mimetypes
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from .lookup import FlightLookup, InvalidRequest


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = "data/generated/austin-demo.json"
MAX_REQUEST_BYTES = 65536


def reject_json_constant(value):
    raise ValueError(f"Invalid JSON constant {value}")


class DemoHandler(BaseHTTPRequestHandler):
    def send_bytes(self, status, content_type, data):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def send_json(self, status, result):
        self.send_bytes(status, "application/json; charset=utf-8", json.dumps(result).encode("utf-8"))

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path == "/demo-data.json":
            self.send_bytes(200, "application/json; charset=utf-8", self.server.demo_data)
            return

        web_root = self.server.web_root
        relative_path = "index.html" if path == "/" else unquote(path).lstrip("/")
        try:
            file_path = (web_root / relative_path).resolve()
            if not file_path.is_relative_to(web_root) or not file_path.is_file():
                self.send_error(404)
                return
            data = file_path.read_bytes()
        except (OSError, ValueError):
            self.send_error(404)
            return

        content_type = mimetypes.guess_type(file_path)[0] or "application/octet-stream"
        self.send_bytes(200, content_type, data)

    do_HEAD = do_GET

    def read_json(self):
        try:
            size = int(self.headers.get("Content-Length", ""))
            if not 0 < size <= MAX_REQUEST_BYTES:
                raise ValueError("Unsupported request size")
            raw = self.rfile.read(size).decode("utf-8")
            return json.loads(raw, parse_constant=reject_json_constant)
        except (ValueError, RecursionError) as error:
            raise InvalidRequest("Send a valid JSON object.") from error

    def do_POST(self):
        if self.path.partition("?")[0] != "/api/flight-check":
            self.send_error(404)
            return

        try:
            result = self.server.lookup.check(self.read_json())
        except InvalidRequest as error:
            self.send_json(400, error.response())
        else:
            self.send_json(200, result)


class DemoServer(ThreadingHTTPServer):
    def __init__(self, address, data_path, web_root):
        self.demo_data = data_path.read_bytes()
        self.lookup = FlightLookup(json.loads(self.demo_data))
        self.web_root = web_root.resolve()
        super().__init__(address, DemoHandler)


def main():
    data_path = PROJECT_ROOT / os.environ.get("YESFLY_DATA_PATH", DEFAULT_DATA_PATH)
    try:
        server = DemoServer(("0.0.0.0", 8080), data_path, PROJECT_ROOT / "web")
    except (OSError, ValueError, KeyError) as error:
        raise SystemExit(f"Could not start the YesFly demo using {data_path}: {error}") from error

    with server:
        server.serve_forever()


if __name__ == "__main__":
    main()
