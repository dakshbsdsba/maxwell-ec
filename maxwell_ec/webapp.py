"""Local web server for the Maxwell's Demon laboratory.

The server exposes the repository's own model modules as a small JSON API.
Every experiment shown in the browser is executed in Python by
:mod:`maxwell_ec.lab`, which in turn calls ``portfolio``, ``analytics``,
``szilard``, ``information``, and ``ratchet``. The browser draws the results.
It does not contain a second implementation of any model.
"""

from __future__ import annotations

import json
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .lab import (
    demon_payload,
    portfolio_monte_carlo,
    portfolio_payload,
    ratchet_payload,
    szilard_payload,
)

WEB_ROOT = Path(__file__).resolve().parent / "web"
RESULTS_ROOT = Path(__file__).resolve().parent.parent / "results"
CONTENT_TYPES = {
    ".html": "text/html; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".json": "application/json; charset=utf-8",
    ".png": "image/png",
    ".svg": "image/svg+xml",
}


def _number(
    query: dict[str, str], name: str, default: float, low: float, high: float
) -> float:
    """Read a bounded number from the query string.

    Args:
        query: Parsed query parameters.
        name: Parameter name.
        default: Value used when the parameter is absent.
        low: Inclusive lower bound.
        high: Inclusive upper bound.

    Returns:
        The parsed value.

    Raises:
        ValueError: If the value is not a number or lies outside the range.
    """
    raw = query.get(name)
    if raw is None or raw == "":
        return float(default)
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number") from exc
    if not low <= value <= high:
        raise ValueError(f"{name} must lie in [{low}, {high}]")
    return value


def _choice(query: dict[str, str], name: str, default: str, allowed: set[str]) -> str:
    """Read an enumerated string from the query string."""
    value = query.get(name, default)
    if value not in allowed:
        raise ValueError(f"{name} must be one of {sorted(allowed)}")
    return value


def _portfolio_args(query: dict[str, str]) -> dict:
    """Build the keyword arguments shared by both portfolio endpoints."""
    return {
        "sigma": _number(query, "sigma", 0.4, 0.01, 3.0),
        "steps": int(_number(query, "steps", 504, 10, 10000)),
        "n_assets": int(_number(query, "assets", 2, 1, 8)),
        "correlation": _number(query, "correlation", 0.0, -0.5, 0.95),
        "weight": _number(query, "weight", 0.5, 0.0, 1.0),
        "every": int(_number(query, "every", 21, 0, 800)),
        "fee": _number(query, "fee", 0.0, 0.0, 0.1),
        "regime": _choice(query, "regime", "zero_log", {"zero_log", "zero_arithmetic"}),
        "capital": _number(query, "capital", 10000.0, 100.0, 10_000_000.0),
        "model": _choice(query, "model", "gbm", {"gbm", "binomial"}),
        "up": _number(query, "up", 1.0, 0.0, 2.0),
        "down": _number(query, "down", 0.5, 0.0, 0.95),
        "probability": _number(query, "probability", 0.5, 0.05, 0.95),
    }


class Handler(BaseHTTPRequestHandler):
    """Serve the laboratory page, its assets, and the JSON API."""

    def do_GET(self) -> None:
        """Dispatch a GET request."""
        path = urlparse(self.path).path
        try:
            if path == "/":
                self._send_file(WEB_ROOT / "index.html")
            elif path.startswith("/static/"):
                prefix = len("/static/")
                self._send_file(WEB_ROOT / path[prefix:])
            elif path.startswith("/results/"):
                prefix = len("/results/")
                self._send_file(RESULTS_ROOT / path[prefix:])
            elif path.startswith("/api/"):
                self._send_api(path, parse_qs(urlparse(self.path).query))
            else:
                self._send_error(404, "not found")
        except ValueError as exc:
            self._send_json({"error": str(exc)}, status=400)
        except BrokenPipeError:
            pass
        except Exception:
            traceback.print_exc()
            self._send_error(500, "internal error")

    def _send_api(self, path: str, query: dict[str, list[str]]) -> None:
        """Answer one API request."""
        flat = {key: values[-1] for key, values in query.items()}
        if path == "/api/portfolio":
            self._send_json(portfolio_payload(**_portfolio_args(flat)))
        elif path == "/api/portfolio/mc":
            payload = portfolio_monte_carlo(
                **_portfolio_args(flat),
                paths=int(_number(flat, "paths", 200, 20, 500)),
            )
            self._send_json(payload)
        elif path == "/api/szilard":
            self._send_json(
                szilard_payload(
                    error_rate=_number(flat, "error", 0.0, 0.0, 0.5),
                    kT=_number(flat, "kt", 1.0, 0.05, 5.0),
                    n_cycles=int(_number(flat, "cycles", 60, 1, 200)),
                    seed=int(_number(flat, "seed", 11, 0, 1_000_000)),
                )
            )
        elif path == "/api/ratchet":
            self._send_json(
                ratchet_payload(
                    asymmetry=_number(flat, "asymmetry", 0.25, 0.0, 0.5),
                    barrier=_number(flat, "barrier", 2.0, 0.1, 10.0),
                    period=_number(flat, "period", 0.1, 0.01, 1.0),
                    duty=_number(flat, "duty", 0.5, 0.1, 0.9),
                    kT=_number(flat, "kt", 1.0, 0.05, 5.0),
                    n_particles=int(_number(flat, "particles", 90, 20, 300)),
                    n_cycles=int(_number(flat, "cycles", 8, 1, 40)),
                    seed=int(_number(flat, "seed", 5, 0, 1_000_000)),
                )
            )
        elif path == "/api/demon":
            self._send_json(
                demon_payload(
                    door=_number(flat, "door", 0.3, 0.1, 0.5),
                    threshold=_number(flat, "threshold", 1.0, 0.5, 1.8),
                    demon=bool(_number(flat, "demon", 1.0, 0.0, 1.0)),
                    steps=int(_number(flat, "steps", 8000, 1000, 20000)),
                    n_particles=int(_number(flat, "particles", 140, 40, 300)),
                    seed=int(_number(flat, "seed", 1, 0, 1_000_000)),
                )
            )
        elif path == "/api/summary":
            self._send_file(RESULTS_ROOT / "summary.json")
        else:
            self._send_error(404, "unknown endpoint")

    def _send_json(self, payload: dict, status: int = 200) -> None:
        """Write a JSON response."""
        body = json.dumps(payload, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        """Write a file if it resolves inside one of the allowed roots."""
        resolved = path.resolve()
        allowed = (WEB_ROOT.resolve(), RESULTS_ROOT.resolve())
        if not any(resolved.is_relative_to(root) for root in allowed):
            self._send_error(404, "not found")
            return
        if not resolved.is_file():
            self._send_error(404, "not found")
            return
        body = resolved.read_bytes()
        self.send_response(200)
        self.send_header(
            "Content-Type",
            CONTENT_TYPES.get(resolved.suffix, "application/octet-stream"),
        )
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def _send_error(self, status: int, message: str) -> None:
        """Write a minimal plain-text error."""
        body = message.encode("utf-8")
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
    print(f"Maxwell's Demon running at {url}")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
