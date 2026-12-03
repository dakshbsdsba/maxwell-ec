"""Smoke tests for the local laboratory server."""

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


def _get(port, path):
    with urllib.request.urlopen(
        f"http://127.0.0.1:{port}{path}", timeout=20
    ) as response:
        return response.read()


def test_index_serves_every_section():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        html = _get(port, "/").decode("utf-8")
        assert "Portfolio equity curve" in html
        assert "Szilard engine" in html
        assert "Flashing ratchet" in html
        assert "Maxwell's demon" in html
        assert "Experiment results" in html
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_static_assets_are_served():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        script = _get(port, "/static/js/portfolio.js").decode("utf-8")
        styles = _get(port, "/static/style.css").decode("utf-8")
        assert "PortfolioLab" in script
        assert 'input[type="range"]' in styles
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_portfolio_endpoint_returns_a_path():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        body = _get(port, "/api/portfolio?steps=21&sigma=0.4&assets=2&every=5")
        data = json.loads(body)
        assert len(data["series"]["rebalanced"]) == 22
        assert len(data["series"]["hold"]) == 22
        assert data["series"]["rebalanced"][0] == data["market"]["capital"]
        assert data["market"]["regime"] == "zero_log"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_binomial_endpoint_returns_explicit_moves():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        body = _get(
            port,
            "/api/portfolio?model=binomial&steps=10&assets=1&weight=0.5"
            "&every=1&up=1&down=0.5&probability=0.5",
        )
        data = json.loads(body)
        assert data["market"]["model"] == "binomial"
        assert data["market"]["up"] == 1.0
        assert len(data["series"]["rebalanced"]) == 11
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_demon_endpoint_returns_frames():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        data = json.loads(_get(port, "/api/demon?steps=1000&particles=40&door=0.3"))
        assert len(data["frames"]) == 25
        assert len(data["frames"][0]) == 40
        assert data["config"]["demon"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_szilard_endpoint_returns_cycles():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        data = json.loads(_get(port, "/api/szilard?error=0.1&cycles=3"))
        assert len(data["cycles"]) == 3
        assert data["summary"]["information_bits"] < 1.0
        assert data["summary"]["fraction"] == 0.8
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_ratchet_endpoint_returns_frames():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        data = json.loads(_get(port, "/api/ratchet?particles=20&cycles=1&period=0.1"))
        assert len(data["frames"]["asymmetric"]) > 1
        assert len(data["frames"]["asymmetric"][0]) == 20
        assert "asymmetric" in data["current"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_summary_endpoint_reads_results():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        data = json.loads(_get(port, "/api/summary"))
        assert set(data) == {"szilard", "ratchet", "portfolio"}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_bad_parameter_returns_400():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        try:
            _get(port, "/api/portfolio?sigma=99")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
            assert b"sigma" in exc.read()
        else:
            raise AssertionError("expected HTTP 400")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def test_missing_path_returns_404():
    server, thread = _start_server()
    port = server.server_address[1]
    try:
        try:
            _get(port, "/missing")
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
        else:
            raise AssertionError("expected HTTP 404")
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
