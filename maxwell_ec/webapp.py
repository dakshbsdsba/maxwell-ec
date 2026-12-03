"""Local HTTP server for the simulation UI."""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from .ui_service import defaults, run_experiment

WEB_ROOT = Path(__file__).resolve().parent / "web"
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
}
MAX_BODY_BYTES = 1_000_000


class Handler(BaseHTTPRequestHandler):
    """Serve the UI assets and the JSON simulation API."""

    def do_GET(self) -> None:
        """Serve the page, static assets, or the defaults endpoint."""
        path = urlparse(self.path).path
        if path == "/api/defaults":
            self._send_json(200, defaults())
            return
        if path == "/":
            self._send_file("index.html")
            return
        if path.startswith("/static/"):
            prefix = len("/static/")
            self._send_file(path[prefix:])
            return
        self._send_json(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:
        """Run one simulation request."""
        if urlparse(self.path).path != "/api/run":
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            length = 0
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(400, {"ok": False, "error": "invalid request body"})
            return
        try:
            payload = json.loads(self.rfile.read(length))
            result = run_experiment(payload)
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_json(400, {"ok": False, "error": str(exc)})
            return
        self._send_json(200, {"ok": True, "result": result})

    def _send_json(self, status: int, payload: dict) -> None:
        """Write a JSON response."""
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, name: str) -> None:
        """Write a file from the packaged web directory."""
        path = (WEB_ROOT / name).resolve()
        if not path.is_relative_to(WEB_ROOT) or not path.is_file():
            self._send_json(404, {"ok": False, "error": "not found"})
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type",
            CONTENT_TYPES.get(path.suffix, "application/octet-stream"),
        )
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args) -> None:
        """Keep the terminal quiet during normal UI use."""


def serve(host: str = "127.0.0.1", port: int = 8765) -> None:
    """Start the local UI server.

    Args:
        host: Bind address. The default is loopback only.
        port: TCP port.
    """
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://{host}:{port}"
    print(f"Maxwell lab running at {url}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
