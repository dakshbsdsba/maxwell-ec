"""Smoke tests for the static Shannon's Demon UI server."""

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


def test_index_is_served():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/") as response:
            html = response.read().decode("utf-8")
        assert "Shannon's Demon" in html
        assert "Portfolio equity curve" in html
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_static_assets_are_served():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/static/app.js"
        ) as response:
            script = response.read().decode("utf-8")
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/static/style.css"
        ) as response:
            styles = response.read().decode("utf-8")
        assert "function simulatePath" in script
        assert 'input[type="range"]' in styles
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_missing_path_returns_404():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/missing")
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("expected HTTP 404")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
