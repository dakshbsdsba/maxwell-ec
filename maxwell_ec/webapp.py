"""Local static server for the Shannon's Demon simulation UI."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

WEB_ROOT = Path(__file__).resolve().parent / "web"
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
}


class Handler(BaseHTTPRequestHandler):
    """Serve the single-page UI and its static assets."""

    def do_GET(self) -> None:
        """Serve the page or a file from the packaged web directory."""
        path = urlparse(self.path).path
        if path == "/":
            self._send_file("index.html")
            return
        if path.startswith("/static/"):
            prefix = len("/static/")
            self._send_file(path[prefix:])
            return
        self._send_error(404)

    def _send_file(self, name: str) -> None:
        """Write a file from the packaged web directory."""
        path = (WEB_ROOT / name).resolve()
        if not path.is_relative_to(WEB_ROOT) or not path.is_file():
            self._send_error(404)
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

    def _send_error(self, status: int) -> None:
        """Write a minimal plain-text error."""
        body = b"not found"
        self.send_response(status)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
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
    print(f"Shannon's Demon running at {url}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
