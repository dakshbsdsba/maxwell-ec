"""Smoke tests for the local HTTP UI."""

import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from maxwell_ec.webapp import Handler


def _start_server():
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def test_index_and_defaults_are_served():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            html = response.read().decode("utf-8")
        assert "Maxwell Lab" in html
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/api/defaults"
        ) as response:
            data = json.load(response)
        assert "portfolio" in data
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_run_endpoint_returns_a_result():
    server, thread = _start_server()
    port = server.server_address[1]
    body = json.dumps(
        {
            "experiment": "round_trip",
            "params": {
                "gain_pct": 100,
                "loss_pct": 50,
                "cost_bps": 10,
                "weight": 0.5,
            },
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/run",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request) as response:
            payload = json.load(response)
        assert payload["ok"] is True
        assert payload["result"]["experiment"] == "round_trip"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_bad_parameter_returns_400():
    server, thread = _start_server()
    port = server.server_address[1]
    body = json.dumps(
        {"experiment": "portfolio", "params": {"volatility": 5.0}}
    ).encode("utf-8")
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/run",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        try:
            urllib.request.urlopen(request)
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
        else:
            raise AssertionError("expected HTTP 400")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
